"""Loopback-only SSH interoperability with a disposable test account and synthetic data."""
import io
import json
import os
from pathlib import Path
import secrets
import socket
import tempfile
import threading
import unittest
from unittest.mock import patch, Mock
import zipfile

from inferfit import password_ssh as auth, remote, observer
from inferfit.studio.store import Store
try:
    import paramiko
except ImportError:
    paramiko=None


class Credentials(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.node=auth.Endpoint("demo.example.org",22,"demo","SHA256:"+"A"*43)
        self.login=auth.Login(self.node,secrets.token_urlsafe(20))
        self.store=Store(self.root)
        self.doc={"ssh":self.node.settings(),"target":{"hostname":"node1"}}

    def test_scoping_and_session_only(self):
        uid=self.store.save_server("test",self.doc,login=self.login)
        ref=self.store.server(uid)
        self.assertEqual(self.store.session(ref),self.login)
        self.assertNotIn(self.login.password,repr(self.login))
        for file in self.root.rglob("*.json"):
            self.assertNotIn(self.login.password,file.read_text(encoding="utf-8"))
        args,wire,node=remote.prepare(ref["path"],"auto")
        self.assertEqual(node,self.node)
        self.assertNotIn(self.login.password,repr(args))
        self.assertEqual(list(json.loads(wire)),["target"])
        self.assertIsNone(Store(self.root).session(ref))
        self.store.unlink(uid)
        self.assertFalse(self.store.sessions)

    def test_reject_secret_in_profile_and_wrong_endpoint(self):
        for wrong in (dict(self.node.settings(),password="invalid"),
                      dict(self.node.settings(),identities=["~/.ssh/example"]),
                      dict(self.node.settings(),fingerprint="")):
            with self.assertRaises(ValueError):
                self.store.save_server("bad",dict(self.doc,ssh=wrong))
        with self.assertRaises(ValueError):
            remote.login_for(self.node.pinned("SHA256:"+"B"*43),self.login)
        with self.assertRaises(ValueError):
            remote.login_for(None,self.login)

    def test_key_profile_unchanged(self):
        orig=dict(ssh=dict(user="unittest",host="mock.example.org",identities=["~/identity"]),
                  target=dict(hostname="expected"))
        src=self.root/"existing.json"
        src.write_text(json.dumps(orig),encoding="utf-8")
        uid=self.store.link(src)
        self.assertIsNone(self.store.session(self.store.server(uid)))
        self.store.save_server("new",self.doc,uid,self.login)
        self.assertEqual(json.loads(src.read_text(encoding="utf-8")),orig)
        self.store.save_server("new",orig,uid)
        self.assertFalse(self.store.sessions)

    def test_unknown_key_requires_trust(self):
        key=Mock()
        key.asbytes.return_value=b"synthetic-host"
        key.get_name.return_value="test-key"
        node=auth.Endpoint("example.org",22,"demo")
        with self.assertRaises(auth.UnknownHost) as pending:
            auth.verify_key(node,key,None)
        pin=pending.exception.fingerprint
        self.assertEqual(auth.verify_key(node.pinned(pin),key,None),pin)
        self.assertEqual(auth.verify_key(node,key,{"test-key":key}),pin)
        with self.assertRaisesRegex(auth.LoginError,"changed"):
            auth.verify_key(node.pinned(pin),key,{"test-key":Mock()})
        with self.assertRaisesRegex(auth.LoginError,"changed"):
            auth.verify_key(self.node,key,None)

    @unittest.skipUnless(os.name=="nt","Windows DPAPI")
    def test_remember_then_forget(self):
        uid=self.store.save_server("test",self.doc,login=self.login,remember=True)
        reloaded=Store(self.root)
        ref=reloaded.server(uid)
        self.assertEqual(reloaded.session(ref),self.login)
        self.assertNotIn(self.login.password,self.store.path.read_text(encoding="utf-8"))
        self.assertNotIn("password_box",json.loads(Path(ref["path"]).read_text()))
        reloaded.save_server("test",self.doc,uid,self.login,False)
        self.assertNotIn("password_box",reloaded.server(uid))
        self.assertIsNone(Store(self.root).session(reloaded.server(uid)))

    def test_no_display_in_preview(self):
        uid=self.store.save_server("test",self.doc,login=self.login)
        path=self.store.server(uid)["path"]
        with patch.object(auth,"connection") as conn,patch("builtins.print"):
            self.assertEqual(remote.main(["auto","--profile",path,"--dry-run"]),0)
            conn.assert_not_called()


@unittest.skipUnless(paramiko,"Optional password dependency")
class PasswordSSH(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hostkey=paramiko.RSAKey.generate(2048)

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        patcher=patch.object(Path,"home",return_value=self.root)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.key=secrets.token_urlsafe(20)+"中文"
        self.archive=io.BytesIO()
        with zipfile.ZipFile(self.archive,"w") as z:
            z.writestr("results.json","{}")

    def fixture(self,mode,allow=True):
        # This server never runs received commands. It only emits fixture bytes.
        key=self.key
        signed=self.hostkey
        reply=self.archive.getvalue()
        ready=threading.Event()
        calls=[]
        sock=socket.socket()
        sock.bind(("127.0.0.1",0))
        sock.listen(1)
        sock.settimeout(5)
        node=auth.Endpoint("127.0.0.1",sock.getsockname()[1],"tester",signed.fingerprint)
        class MockService(paramiko.ServerInterface):
            def get_allowed_auths(self,username):
                return "password"
            def check_auth_password(self,username,password):
                calls.append("auth")
                if allow and username=="tester" and password==key:
                    return paramiko.AUTH_SUCCESSFUL
                return paramiko.AUTH_FAILED
            def check_channel_request(self,kind,chanid):
                return paramiko.OPEN_SUCCEEDED if kind=="session" else paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED
            def check_channel_exec_request(self,channel,command):
                calls.append(command)
                ready.set()
                return True
        def serve():
            server=None
            try:
                stream,_=sock.accept()
                server=paramiko.Transport(stream)
                server.add_server_key(signed)
                server.start_server(server=MockService())
                channel=server.accept(4)
                if not channel or not ready.wait(3):
                    return
                channel.settimeout(4)
                data=channel.makefile("rb").read()
                calls.append(data)
                if mode=="discovery":
                    data=json.dumps(dict(hostname="node-test",cpu="Synthetic CPU",logical_cpus=8,
                                    physical_cores=4,work_dir="InferFit",version=[3,11,1])).encode()
                    channel.sendall(data)
                if mode=="archive":
                    channel.send_stderr(b"progress\n")
                    channel.sendall(reply)
                if mode=="watch":
                    channel.sendall(b'{"hardware":{"cpu":"demo"}}\n{"sample":{"cpu_pct":12}}\n')
                channel.send_exit_status(0)
                channel.shutdown_write()
                channel.close()
            except (OSError,EOFError,paramiko.SSHException):
                pass
            finally:
                if server:
                    server.close()
                sock.close()
        thread=threading.Thread(target=serve,daemon=True)
        thread.start()
        self.addCleanup(thread.join,6)
        path=self.root/"fixture.json"
        path.write_text(json.dumps(dict(ssh=node.settings(),target=dict(hostname="node-test"))))
        return auth.Login(node,key),path,calls

    def test_real_login_and_discovery(self):
        user,path,calls=self.fixture("discovery")
        self.assertEqual(remote.verify(path,user),"node-test · Python 3.11.1")
        self.assertEqual(calls.count("auth"),1)
        self.assertNotIn(user.password,repr(calls))

    def test_real_known_hosts(self):
        user,path,calls=self.fixture("discovery")
        keys=paramiko.HostKeys()
        keys.add(auth.host_id(user.endpoint),self.hostkey.get_name(),self.hostkey)
        (self.root/".ssh").mkdir()
        keys.save(str(self.root/".ssh"/"known_hosts"))
        pin,data=auth.identify(auth.Login(user.endpoint.pinned(""),self.key))
        self.assertEqual(pin,user.endpoint.fingerprint)
        self.assertEqual(data["physical_cores"],4)

    def test_reject_before_password(self):
        user,_,calls=self.fixture("discovery")
        with self.assertRaisesRegex(auth.LoginError,"ssh_changed"):
            auth.identify(auth.Login(user.endpoint.pinned("SHA256:"+"A"*43),self.key))
        self.assertEqual(calls,[])

    def test_rejected_no_retry(self):
        user,_,calls=self.fixture("discovery",allow=False)
        with self.assertRaisesRegex(auth.LoginError,"ssh_rejected"):
            auth.identify(user)
        self.assertEqual(calls,["auth"])

    def test_real_archive_transfer(self):
        user,path,calls=self.fixture("archive")
        logs=[]
        prepared=remote.prepare(path,"auto")
        with patch.object(remote,"program_bytes",return_value=b"fake-program"):
            code,result=remote.password_task(prepared,user,"auto",self.root,logs.append)
        self.assertEqual(code,0)
        self.assertEqual(result.read_bytes(),self.archive.getvalue())
        self.assertEqual(logs,[b"progress\n"])
        self.assertNotIn(self.key,repr(calls))
        self.assertEqual(list(json.loads(calls[-1].split(b"\n")[0])),["target"])

    def test_real_monitor_stream(self):
        user,path,calls=self.fixture("watch")
        stop=threading.Event()
        points=[]
        def emit(frame):
            points.append(frame)
            if "sample" in frame:
                stop.set()
        with patch.object(remote,"program_bytes",return_value=b"fake-program"):
            observer.watch_remote(path,stop,1,emit,user)
        self.assertEqual(points[-1]["sample"]["cpu_pct"],12)
        self.assertNotIn(user.password,repr(calls))
