"""Only synthetic models and loopback fixtures. Never probe actual devices or services."""
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from inferfit import bridge, catalog, observer, providers, remote, chat
from inferfit.studio.store import Store,protect


class Fixture(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send(self,doc,status=200):
        body=json.dumps(doc).encode()
        self.send_response(status)
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.server.events.append((self.path,self.headers,None))
        if self.path=="/redirect/models":
            self.send_response(302)
            self.send_header("Location","/private")
            self.end_headers()
        elif self.path=="/denied/models":
            self.send({"error":"private-response"},401)
        elif self.path=="/api/tags":
            self.send(dict(models=[dict(name="tiny:latest")]))
        elif self.path.startswith("/v1beta/models"):
            if "pageToken" in self.path:
                self.send(dict(models=[dict(name="models/second")]))
            else:
                self.send(dict(models=[dict(name="models/gem",supportedGenerationMethods=["generateContent"]),
                                       dict(name="models/embed",supportedGenerationMethods=["embedContent"])],
                               nextPageToken="next"))
        elif self.path=="/v1/models":
            self.send(dict(data=[dict(id="demo/model"),dict(id="demo/model")]))
        else:
            self.send({},404)

    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.events.append((self.path,self.headers,body))
        if "event-stream" in self.headers.get("Accept","") or "ndjson" in self.headers.get("Accept",""):
            self.send_response(200)
            self.end_headers()
            def emit(obj,sse=True):
                self.wfile.write((b"data: " if sse else b"")+json.dumps(obj).encode()+b"\n\n")
            if self.path=="/v1/chat/completions":
                for part in ("hello", " world"):
                    emit({"choices":[{"delta":{"content":part}}]})
                emit({"choices":[{"delta":{},"finish_reason":"stop"}]})
                self.wfile.write(b"data: [DONE]\n\n")
            elif self.path=="/api/chat":
                emit({"message":{"content":"hello"},"done":False},False)
                emit({"message":{"content":" world"},"done":True,"eval_count":2},False)
            elif self.path=="/v1/messages":
                for part in ("hello", " world"):
                    emit({"type":"content_block_delta","delta":{"type":"text_delta","text":part}})
                emit({"type":"message_stop"})
            elif self.path=="/v1beta/models/gem:streamGenerateContent?alt=sse":
                emit({"candidates":[{"content":{"parts":[{"text":"hello"}]}}]})
                emit({"candidates":[{"content":{"parts":[{"text":" world"}]},"finishReason":"STOP"}]})
            return
        if self.path=="/v1/chat/completions":
            self.send(dict(choices=[{"message":{"content":"ok"}}],usage={"completion_tokens":1}))
        elif self.path=="/v1/messages":
            self.send(dict(content=[dict(type="text",text="ok")],usage=dict(output_tokens=1)))
        elif self.path=="/v1beta/models/gem:generateContent":
            self.send(dict(candidates=[dict(content=dict(parts=[dict(text="ok")]))],
                           usageMetadata=dict(candidatesTokenCount=1)))
        elif self.path=="/api/chat":
            self.send(dict(message=dict(content="ok"),eval_count=1))
        else:
            self.send({},404)


class ProviderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=ThreadingHTTPServer(("127.0.0.1",0),Fixture)
        cls.fixture.events=[]
        cls.url=f"http://127.0.0.1:{cls.fixture.server_port}"
        cls.bg=threading.Thread(target=cls.fixture.serve_forever,args=(.05,),daemon=True)
        cls.bg.start()

    @classmethod
    def tearDownClass(cls):
        cls.fixture.shutdown()
        cls.fixture.server_close()
        cls.bg.join(2)

    def test_four_protocols(self):
        for kind,name,header in (("openai","demo/model","Authorization"),("anthropic","demo/model","x-api-key"),
                                 ("gemini","gem","x-goog-api-key"),("ollama","tiny:latest","Authorization")):
            with self.subTest(kind=kind):
                models=providers.fetch_models(kind,self.url,"sample-key")
                self.assertIn(name,models)
                self.assertEqual(len(models),2 if kind=="gemini" else 1)
                result=providers.complete(kind,self.url,"sample-key",name,"test",40)
                self.assertEqual((result["text"],result["output_tokens"]),("ok",1))
                path,headers,body=self.fixture.events[-1]
                self.assertIn("sample-key",headers[header])
                self.assertNotIn("sample-key",path)
                self.assertNotIn("sample-key",json.dumps(body))
                if kind=="anthropic":
                    self.assertTrue(headers["anthropic-version"])
                if kind=="gemini":
                    self.assertEqual(models,["gem","second"])
                    self.assertEqual(body["generationConfig"]["maxOutputTokens"],40)

    def test_stream_translation(self):
        for protocol in providers.PROTOCOLS:
            chunks=[]
            messages=[dict(role="system",content="rule"),dict(role="user",content="first"),
                      dict(role="assistant",content="previous"),dict(role="user",content="hello")]
            d=chat.generate(protocol,self.url,"","gem",messages,delta=chunks.append)
            self.assertEqual(chunks,["hello"," world"])
            self.assertEqual(d["text"],"hello world")
            self.assertIsNotNone(d["first_s"])
            payload=self.fixture.events[-1][2]
            if protocol=="gemini":
                self.assertIn("systemInstruction",payload)
                self.assertEqual(payload["contents"][1]["role"],"model")
            elif protocol=="anthropic":
                self.assertEqual(payload["system"],"rule")
            else:
                self.assertEqual(payload["messages"],messages)

    def test_invalid_addresses(self):
        for url in ("file:///local","http://example.org","https://user:pass@example.org",
                    "https://example.org/v1?key=a","http://localhost:99999","https://example.org/a/../b"):
            with self.subTest(url=url),self.assertRaises(ValueError):
                providers.normalize("openai",url)

    def test_no_error_payload_or_redirect(self):
        before=len(self.fixture.events)
        for part in ("denied","redirect"):
            with self.assertRaises(providers.ProviderError) as e:
                providers.fetch_models("openai",self.url+"/"+part,"dummy")
            self.assertNotIn("private-response",str(e.exception))
            self.assertNotIn("dummy",str(e.exception))
        self.assertEqual(len(self.fixture.events)-before,2)

    def test_session_storage(self):
        with tempfile.TemporaryDirectory() as tmp:
            state=Store(tmp)
            p=state.save_provider(dict(id="gateway",name="test",protocol="openai",url=self.url,models=["demo/model"]),
                                  "example-volatile")
            self.assertEqual(state.secret(p),"example-volatile")
            self.assertNotIn("example-volatile",state.path.read_text())
            fresh=Store(tmp)
            self.assertEqual(fresh.secret(fresh.provider("gateway")),"")
            with self.assertRaises(ValueError):
                state.save_provider(p)
            state.delete_provider("gateway")
            self.assertFalse(state.keys)

    @unittest.skipUnless(os.name=="nt","DPAPI is Windows-only")
    def test_windows_vault(self):
        raw=b"test-value-for-round-trip"
        encoded=protect(raw,"provider-a")
        self.assertNotIn(raw,encoded)
        self.assertEqual(protect(encoded,"provider-a",True),raw)
        with self.assertRaises(ValueError):
            protect(encoded,"different-endpoint",True)

    def test_local_bridge(self):
        with tempfile.TemporaryDirectory() as tmp:
            state=Store(tmp)
            state.save_provider(dict(id="demo",name="Demo",url=self.url,protocol="openai",models=["demo/model"]),"test-private")
            timeline=observer.Timeline()
            timeline.add({"sample":dict(cpu_pct=20)})
            app=bridge.Bridge(state,timeline,lambda:dict(files=[dict(name="file",kind="GGUF",bytes=5,complete=True,path="/secret")]))
            app.start(0)
            self.addCleanup(app.stop)
            def call(path,body=None,token=None,extra=None):
                c=http.client.HTTPConnection("127.0.0.1",app.port,timeout=4)
                try:
                    c.request("POST" if body else "GET",path,json.dumps(body).encode() if body else None,
                              {"Authorization":"Bearer "+(token or app.token),"Content-Type":"application/json",**(extra or {})})
                    r=c.getresponse()
                    text=r.read().decode()
                    self.assertNotIn("test-private",text)
                    return r.status,json.loads(text)
                finally:
                    c.close()
            self.assertEqual(call("/health",token="bad")[0],401)
            self.assertEqual(call("/health",extra={"Origin":"http://example.invalid"})[0],403)
            self.assertEqual(call("/health",extra={"Host":"elsewhere.invalid"})[0],403)
            self.assertEqual(call("/v1/models")[1]["data"][0]["id"],"demo/demo/model")
            self.assertEqual(call("/api/v1/metrics")[1]["samples"][0]["cpu_pct"],20)
            self.assertNotIn("path",call("/api/v1/models")[1]["files"][0])
            self.assertEqual(call("/api/v1/servers")[0],200)
            self.assertEqual(call("/api/v1/history")[0],200)
            body={"messages":[{"role":"user","content":"test"}],"model":"demo/demo/model"}
            self.assertEqual(call("/v1/chat/completions",body)[0],403)
            old=app.token
            app.stop()
            app.start(0,True)
            self.assertEqual(call("/health",token=old)[0],401)
            self.assertEqual(call("/v1/chat/completions",dict(body,stream="invalid"))[0],400)
            self.assertEqual(call("/v1/chat/completions",dict(body,model="unknown/model"))[0],400)
            self.assertEqual(call("/v1/chat/completions",body)[1]["choices"][0]["message"]["content"],"ok")

            c=http.client.HTTPConnection("127.0.0.1",app.port,timeout=4)
            c.request("POST","/v1/chat/completions",json.dumps(dict(body,stream=True)),
                      {"Authorization":"Bearer "+app.token,"Content-Type":"application/json"})
            reply=c.getresponse()
            self.assertEqual(reply.status,200)
            self.assertIn("text/event-stream",reply.getheader("Content-Type"))
            raw=reply.read()
            c.close()
            self.assertTrue(raw.endswith(b"data: [DONE]\n\n"))
            chunks=[json.loads(line[6:])["choices"][0]["delta"].get("content","")
                    for line in raw.splitlines() if line.startswith(b"data: {")]
            self.assertEqual("".join(chunks),"hello world")


class Catalog(unittest.TestCase):
    def test_files_no_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in ("weights-00001-of-00002.gguf","weights-00002-of-00002.gguf","partial-00002-of-00003.gguf",
                         "demo.gguf","other.onnx","ignored.txt"):
                (root/name).write_bytes(b"example")
            model=root/"Language"
            model.mkdir()
            for file in ("config.json","a.safetensors","b.safetensors"):
                (model/file).write_bytes(b"test")
            tag=root/"manifests"/"registry"/"library"/"llm"/"latest"
            tag.parent.mkdir(parents=True)
            tag.write_text(json.dumps(dict(layers=[dict(digest="sha256:"+"a"*64)])))
            result=catalog.inventory([root,root,model])
            files={r["name"]:r for r in result["files"]}
            self.assertEqual(len(files),6)
            self.assertTrue(files["weights"]["complete"])
            self.assertEqual(files["weights"]["files"],2)
            self.assertFalse(files["partial"]["complete"])
            self.assertFalse(files["llm:latest"]["complete"])
            self.assertEqual(files["Language"]["bytes"],8)
            self.assertTrue(catalog.inventory([root],limit=2)["truncated"])

    def test_loopback_only(self):
        with patch.object(providers,"fetch_models",return_value=["test"]) as listing:
            result=providers.local_services(9876)
            self.assertEqual(len(result),4)
            for call in listing.call_args_list:
                self.assertTrue(call.args[1].startswith("http://127.0.0.1:"))
                self.assertNotIn("key",call.kwargs)

    def test_servers_link_separation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            state=Store(root/"app")
            original=dict(ssh=dict(user="tester",host="example.org"),target=dict(hostname="example"))
            path=root/"sample.json"
            path.write_text(json.dumps(original))
            uid=state.link(path)
            self.assertEqual(state.link(path),uid)
            self.assertEqual(len(state.doc["servers"]),1)
            other=state.save_server("Secondary",dict(ssh=dict(user="other",host="other.example.org"),target=dict(hostname="other")))
            state.save_server("Edited",dict(ssh=original["ssh"],target=dict(hostname="changed")),uid)
            self.assertEqual(json.loads(path.read_text()),original)
            state.unlink(uid)
            self.assertTrue(path.is_file())
            self.assertEqual(Store(root/"app").server(other)["name"],"Secondary")


class ObserverTests(unittest.TestCase):
    def test_ring_isolation(self):
        t=observer.Timeline(2)
        for i in range(4):
            t.add(dict(sample={"i":i}))
        self.assertEqual([s["i"] for s in t.snapshot()["samples"]],[2,3])
        t.reset("other")
        self.assertEqual(t.snapshot()["samples"],[])

    def test_history_removes_outlier(self):
        from inferfit.studio.history import read_points
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"history.jsonl"
            point=dict(at="2026-01-01T01:02:03+00:00",cpu_pct=33,rx_mb_s=27000,pcie_gen=3,pcie_width=16)
            log.write_text(json.dumps(dict(sample=point)))
            data=read_points(log)
            self.assertNotIn("rx_mb_s",data[0])
            self.assertEqual(data[0]["rx_mb_s_invalid"],1)
            self.assertIn("27000",log.read_text())

    def test_ssh_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg=Path(tmp)/"profile.local.json"
            cfg.write_text(json.dumps(dict(ssh=dict(user="example",host="example.org"),target=dict(hostname="test-node"))))
            args,body=remote.command(cfg,"watch",interval=5)
            self.assertIn("watch --interval 5 --send",args[-1])
            self.assertNotIn("ssh",json.loads(body))
            with self.assertRaises(ValueError):
                remote.command(cfg,"watch",interval=42)

    def test_stream_cleanup(self):
        with patch.object(observer,"Sampler") as sampler,patch.object(observer,"host",return_value={}):
            m=sampler.return_value
            m.card=None
            m.sample.return_value={"cpu_pct":14}
            frames=[]
            observer.stream(threading.Event(),0,frames.append,limit=2)
            self.assertEqual(len(frames),3)
            self.assertEqual(frames[-1]["sample"]["cpu_pct"],14)
            m.close.assert_called_once()
