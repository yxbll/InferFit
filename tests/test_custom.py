"""Custom single-stream plan tests, using only a synthetic loopback endpoint."""
import contextlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from inferfit import auto,cli,custom,localize,profile,remote,telemetry


class Demo(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"data":[{"id":"example"}]}')

    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append(body)
        text=body["messages"][0]["content"]
        n=body["max_tokens"]
        generated=text.startswith("批次")
        actual=n if generated else min(n,7)
        prompt=85+21*(text.count("\n")-1) if generated else 19
        packet=dict(choices=[dict(delta=dict(content="not-stored-reply"),
                                  finish_reason="length" if actual==n else "stop")],
                    usage=dict(prompt_tokens=prompt,completion_tokens=actual),
                    timings=dict(predicted_per_second=13.5))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(("data: "+json.dumps(packet)+"\n\ndata: [DONE]\n\n").encode())


class Custom(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.server=HTTPServer(("127.0.0.1",0),Demo)
        self.server.calls=[]
        thread=threading.Thread(target=self.server.serve_forever,args=(.02,),daemon=True)
        thread.start()
        self.addCleanup(thread.join,1)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        hw=dict(platform="Mock",cpu="test",threads=2,board={},gpus=[],ram_gib=8)
        for m in (patch.object(auto.core,"hardware",return_value=hw),patch.object(auto.probes,"host_sample",return_value={}),
                  patch.object(profile,"TARGET",profile.DEFAULTS.copy()),patch.object(Path,"home",return_value=self.root),
                  patch.object(telemetry,"copy_benchmark",side_effect=AssertionError("copy invoked"))):
            m.start()
            self.addCleanup(m.stop)

    def test_sizes(self):
        self.assertEqual(custom.lengths("2K,512，1500 4k"),[512,1500,2048,4096])
        self.assertEqual(custom.label(1536),"1536")
        self.assertEqual(custom.label(2048),"2K")
        for row in (dict(inputs="0"),dict(inputs="2K,2048"),dict(repeats=0),dict(temperature=float("nan")),
                    dict(temperature=True),dict(inputs="A"),dict(inputs=[8192],prompt="q"),
                    dict(prompt="  "),dict(unknown=True),dict(output=0),dict(port=65536)):
            with self.assertRaises(ValueError):
                custom.normalize(row)

    def call(self,**values):
        plan=self.root/"plan.json"
        plan.write_text(json.dumps(dict(values,port=self.server.server_port,model="example")),encoding="utf-8")
        out=self.root/"out"
        io_log=io.StringIO()
        with contextlib.redirect_stderr(io_log),contextlib.redirect_stdout(io_log):
            args=["local","auto","--custom",str(plan)]
            self.assertEqual(cli.main(args+["--dry-run"]),0)
            self.assertEqual(self.server.calls,[])
            self.assertEqual(cli.main(args+["--run","--out",str(out)]),0,io_log.getvalue())
            loaded=auto.load_result(out/"InferFit-results.zip")
            self.assertEqual(cli.main(["auto","--analyze",str(out/"results.json"),"--out",str(self.root/"offline")]),0)
        files=io_log.getvalue()+(out/"results.json").read_text(encoding="utf-8")+(out/"report.html").read_text(encoding="utf-8")
        self.assertNotIn("not-stored-reply",files)
        self.assertEqual(loaded["status"],"complete")
        return loaded,files

    def test_custom_literal(self):
        message="private-example\n第一行。\nsecond"
        d,files=self.call(prompt=message,repeats=2,output=128,temperature=.55,warmup=False)
        self.assertNotIn("private-example",files)
        self.assertEqual(len(self.server.calls),2)
        for body in self.server.calls:
            self.assertEqual(body["messages"][0]["content"],message)
            self.assertEqual(body["temperature"],.55)
        self.assertEqual(d["summary"][0]["completion_tokens"]["median"],7)
        self.assertEqual(d["analysis"]["groups"][0]["n"],2)
        self.assertEqual(d["calibration"],[])
        with self.assertRaises(ValueError):
            localize.compare(d,d)

    def test_multi_sizes(self):
        d,files=self.call(inputs="512, 1536",output=33,repeats=3)
        self.assertEqual(d["plan"],[[512,33,3],[1536,33,3]])
        self.assertEqual(len(d["rows"]),6)
        self.assertTrue(d["calibration"])
        self.assertEqual([g["n"] for g in d["analysis"]["groups"]],[3,3])
        self.assertIn("512 → 1536",files)
        self.assertTrue(d["warmup"])
        self.assertTrue(custom.validate_saved(d))
        d["plan"][0][2]=0
        self.assertFalse(custom.validate_saved(d))

    def test_single_packet_preserves_time_order(self):
        packet=b'data: {"choices":[{"delta":{"content":"x"}}]}\n'
        for instant in (.00057,.00058,.00059,.0006,.0007,.0008):
            with patch.object(auto.time,"monotonic",return_value=instant):
                r=auto.decode_stream([packet,b"data: [DONE]"],0)
            self.assertEqual(r["first_text_ms"]/1000,r["elapsed_to_last_s"])

    def test_one_token_request(self):
        d,_=self.call(prompt="single",output=1,repeats=1,warmup=False)
        self.assertEqual(d["rows"][0]["completion_tokens"],1)

    def test_remote_custom_framing(self):
        file=self.root/"profile.json"
        node=platform.node()
        file.write_text(json.dumps(dict(ssh=dict(user="example",host="example.org"),
                                        target=dict(hostname=node))),encoding="utf-8")
        marker="private-content\n# $test 😸"
        recipe=custom.normalize(dict(prompt=marker))
        args,frame,_=remote.prepare(file,"auto",recipe=recipe)
        self.assertNotIn("private-content",str(args))
        self.assertEqual(json.loads(frame)["recipe"],recipe)
        with self.assertRaises(ValueError):
            remote.prepare(file,"tune",recipe=recipe)
        if sys.platform=="linux":
            stream=io.BytesIO()
            with ZipFile(stream,"w") as z:
                z.writestr("__main__.py","import json,sys,os; print(json.dumps([json.load(sys.stdin),json.load(open(os.environ['INFERFIT_PROFILE']))]))")
            result=subprocess.run(["/bin/sh","-c",args[-1]],input=frame+stream.getvalue(),capture_output=True,check=True)
            options,target=json.loads(result.stdout)
            self.assertEqual(options,recipe)
            self.assertEqual(list(target),["target"])
