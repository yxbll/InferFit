"""Offline checks. The HTTP fixture is bound exclusively to loopback."""
import contextlib
import io
import json
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch, Mock
from zipfile import ZipFile

from inferfit import cli, auto, platforms, profile, remote, desktop, telemetry
from inferfit.i18n import LANG


def fake_hw():
    return dict(platform="TestOS",cpu="SYNTHETIC",threads=2,board={},gpus=[],
                available_gib=8,ram_gib=16,notes=[])


class Response(BaseHTTPRequestHandler):
    def log_message(self,*a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"data":[{"id":"demo"}]}')

    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        out=body["max_tokens"]
        n=body["messages"][0]["content"].count("\n")
        input_count=40 if not n else 2057 if n<150 else 4105
        self.send_response(200)
        self.send_header("Content-Type","text/event-stream")
        self.end_headers()
        for chunk in ("private","reply"):
            packet=dict(choices=[dict(delta=dict(content=chunk))],
                        usage=dict(prompt_tokens=input_count,completion_tokens=out,
                                   prompt_tokens_details=dict(cached_tokens=0)),
                        timings=dict(predicted_per_second=19.75,prompt_n=input_count))
            self.wfile.write(("data: "+json.dumps(packet)+"\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


class Native(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        for mock in (patch.object(Path,"home",return_value=self.root),
                     patch.object(profile,"TARGET",profile.DEFAULTS.copy()),
                     patch.object(auto.core,"hardware",side_effect=fake_hw),
                     patch.object(auto.probes,"host_sample",return_value={}),
                     patch.object(telemetry,"copy_benchmark",return_value={"status":"ok","gb_s":5})):
            mock.start()
            self.addCleanup(mock.stop)

    def run_command(self,*argv):
        output=io.StringIO()
        with contextlib.redirect_stdout(output),contextlib.redirect_stderr(output):
            code=cli.main(list(argv))
        self.assertEqual(code,0,output.getvalue())
        return output.getvalue()

    def test_preview_is_inert(self):
        out=self.run_command("--lang","en","local")
        self.assertIn("Preview only",out)
        self.assertIn("仅预览",self.run_command("local","memory","--lang","zh-CN"))
        auto.core.hardware.assert_not_called()
        telemetry.copy_benchmark.assert_not_called()
        self.assertFalse(list(self.root.iterdir()))

    def test_foreign_profile_refused(self):
        cfg=self.root/"local.json"
        cfg.write_text(json.dumps({"target":{"hostname":"another-fake-node"}}))
        with patch("sys.stderr",io.StringIO()):
            self.assertEqual(cli.main(["local","memory","--profile",str(cfg),"--run"]),2)
        auto.core.hardware.assert_not_called()
        telemetry.copy_benchmark.assert_not_called()

    def test_quick_stream_and_rebuild(self):
        server=HTTPServer(("127.0.0.1",0),Response)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        folder=self.root/"output"
        try:
            self.run_command("local","auto","--run","--quick","--port",str(server.server_port),
                             "--out",str(folder),"--lang","en")
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
        telemetry.copy_benchmark.assert_not_called()
        with ZipFile(folder/"InferFit-results.zip") as z:
            raw=z.read("results.json")
            data=json.loads(raw)
            self.assertEqual(data["execution"],"local")
            self.assertEqual(data["status"],"complete")
            self.assertEqual(len(data["rows"]),6)
            self.assertNotIn(b"private",raw)
            self.assertEqual(data["summary"][0]["server_decode_tps"]["median"],19.75)
            self.assertIn('id="en" checked',z.read("report.html").decode())
        rebuilt=self.root/"rebuilt"
        self.run_command("auto","--analyze",str(folder/"results.json"),"--out",str(rebuilt),"--lang","zh-CN")
        html=(rebuilt/"report.html").read_text(encoding="utf-8")
        self.assertIn('id="cn" checked',html)
        self.assertIn("Single-stream inference",html)
        self.assertIn("单并发",html)

    def test_inventory_and_copy(self):
        for mode in ("scan","memory"):
            out=self.root/mode
            self.run_command("local",mode,"--run","--out",str(out))
            self.assertTrue((out/"InferFit-local.zip").exists())
            self.assertIn("SYNTHETIC",(out/"report.html").read_text(encoding="utf-8"))
        telemetry.copy_benchmark.assert_called_once()

    def test_lock_release(self):
        with platforms.exclusive(self.root/"lock"):
            with self.assertRaises(BlockingIOError):
                with platforms.exclusive(self.root/"lock"):
                    self.fail("concurrent lock")
        with platforms.exclusive(self.root/"lock"):
            pass

    def test_windows_structs(self):
        kernel=Mock()
        def times(idle,system,user):
            idle._obj.value,system._obj.value,user._obj.value=40,70,30
            return 1
        def memory(ptr):
            self.assertEqual(ptr._obj.length,64)
            ptr._obj.total=2**34
            ptr._obj.available=2**33
            return 1
        kernel.GetSystemTimes.side_effect=times
        kernel.GlobalMemoryStatusEx.side_effect=memory
        with patch.object(platforms.ct,"windll",Mock(kernel32=kernel),create=True):
            self.assertEqual(platforms.windows_ticks(),{"cpu":(100,40)})
            self.assertEqual(platforms.windows_memory()["available"],2**33)
            kernel.GetSystemTimes.side_effect=None
            kernel.GetSystemTimes.return_value=0
            self.assertEqual(platforms.windows_ticks(),{})

    def test_desktop_separates_modes(self):
        for mode in desktop.LOCAL:
            args=desktop.arguments(False,mode,True,"8080","","unused",True,self.root)
            self.assertNotIn("--run",args)
            self.assertNotIn("--profile",args)
        for mode in desktop.REMOTE:
            args=desktop.arguments(True,mode,True,"1","ignore","target.json",False,self.root)
            self.assertNotIn("--port",args)
            self.assertIn("target.json",args)
            self.assertEqual("--quick" in args,mode=="auto")

    def test_remote_binary_transport(self):
        profile_path=self.root/"demo.local.json"
        profile_path.write_text(json.dumps({"ssh":{"host":"example.org","user":"demo"},
                                           "target":{"hostname":"example"}}))
        buf=io.BytesIO()
        with ZipFile(buf,"w") as z:
            z.writestr("results.json","{}")
        archive=self.root/"mock.pyz"
        archive.write_bytes(buf.getvalue())
        with patch.object(sys,"argv",[str(archive)]),patch.object(subprocess,"run") as send:
            send.return_value=subprocess.CompletedProcess([],0,stdout=buf.getvalue())
            self.run_command("--lang","en","remote","auto","--quick","--profile",str(profile_path),
                             "--out",str(self.root))
            self.assertIn("--lang en",send.call_args.args[0][-1])
            self.assertIn("--quick",send.call_args.args[0][-1])
            line,payload=send.call_args.kwargs["input"].split(b"\n",1)
            self.assertNotIn("ssh",json.loads(line))
            self.assertEqual(payload,archive.read_bytes())
            self.assertEqual(next(self.root.glob("*.zip")).read_bytes(),buf.getvalue())

    @unittest.skipUnless(sys.platform=="linux","Requires the Linux SSH receiver shell")
    def test_linux_receiver_bytes_and_language(self):
        # Execute only the receiver, using a tiny fixture archive rather than a benchmark.
        import platform
        cfg=self.root/"demo.local.json"
        cfg.write_text(json.dumps({"ssh":{"host":"example.org","user":"tester"},
                                   "target":{"hostname":platform.node()}}))
        token=LANG.set("en")
        try:
            args,wire=remote.command(cfg,"auto",True)
        finally:
            LANG.reset(token)
        program=io.BytesIO()
        with ZipFile(program,"w") as z:
            z.writestr("__main__.py", "import sys,os,json; print(json.dumps([sys.argv[1:],json.load(open(os.environ['INFERFIT_PROFILE']))]))")
        result=subprocess.run(["/bin/sh","-c",args[-1]],input=wire+program.getvalue(),
                              env=dict(os.environ,HOME=str(self.root)),capture_output=True,check=True)
        options,doc=json.loads(result.stdout)
        self.assertEqual(options,["--lang","en","--quick","--send"])
        self.assertEqual(set(doc),{"target"})

    def test_failed_request_has_diagnostic_report(self):
        with patch.object(auto,"models",side_effect=ConnectionRefusedError()):
            with contextlib.redirect_stderr(io.StringIO()),contextlib.redirect_stdout(io.StringIO()):
                out=self.root/"failure"
                status=cli.main(["local","auto","--run","--out",str(out)])
        self.assertEqual(status,2)
        self.assertIn("no_compatible_service",(out/"report.html").read_text(encoding="utf-8"))

    def test_desktop_language_and_mode_switch(self):
        try:
            import tkinter as tk
            root=tk.Tk()
        except ImportError:
            self.skipTest("Tk not installed")
        except tk.TclError:
            self.skipTest("No display")
        root.withdraw()
        states=[]
        def children(widget):
            for item in widget.winfo_children():
                yield item
                yield from children(item)
        def exercise():
            try:
                lang,target,mode=[w for w in children(root) if w.winfo_class()=="TCombobox"]
                states.append(target.current())
                for w,i in ((lang,1),(target,1),(mode,4),(lang,0),(target,0)):
                    w.current(i)
                    w.event_generate("<<ComboboxSelected>>")
                    root.update_idletasks()
                    states.append(mode.get())
            finally:
                root.destroy()
        with patch.object(tk,"Tk",return_value=root),patch.object(desktop,"child") as child:
            root.after(5,exercise)
            desktop.main(["--profile","example.local.json"])
            child.assert_not_called()
        self.assertEqual(states[0],1)
        self.assertIn("Expert placement",states)
        self.assertIn("专家调度",states)
        self.assertIn("快速推理",states[-1])
