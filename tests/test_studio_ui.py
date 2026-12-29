"""Optional Qt checks. Only synthetic telemetry and loopback providers are used."""
from importlib.util import find_spec
from pathlib import Path
import os
import sys
import json
import tempfile
import time
import unittest
from unittest.mock import patch

if find_spec("PySide6"):
    os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    from PySide6.QtCore import Qt
    from inferfit.studio import app,dialogs,pages,dashboard
    from inferfit.studio.store import Store
    from tests.test_studio import Fixture,ThreadingHTTPServer,threading


@unittest.skipUnless(find_spec("PySide6"),"Optional Qt studio")
class StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=app.application()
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

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store=Store(self.tmp.name)
        self.window=app.Studio(self.store,"zh-CN")
        self.window.setAttribute(Qt.WA_DontShowOnScreen)
        self.window.show()
        self.addCleanup(self.window.close)
        self.app.processEvents()

    def wait(self,predicate):
        deadline=time.monotonic()+6
        while time.monotonic()<deadline:
            self.app.processEvents()
            self.window.tick()
            if predicate():
                return
            time.sleep(.01)
        self.fail("Expected UI action did not finish")

    def test_profiles_and_chart(self):
        win=self.window
        server=dialogs.ServerEditor(win)
        server.key_tab.click()
        server.name.setText("Node A")
        server.hostname.setText("machine")
        server.address.setText("example.org")
        server.login.setText("tester")
        server.persist()
        win.select_host(server.uid)
        self.assertEqual(win.target.currentData(),server.uid)
        win.timeline.add({"sample":{"time":"00:00:00","ram_pct":46,"cores":{"cpu0":15}}})
        win.page.refresh()
        dlg=dashboard.SensorView(win)
        dlg.tab.setCurrentIndex(1)
        self.assertEqual(dlg.table.rowCount(),1)
        win.language.setCurrentIndex(1)
        self.assertEqual(win.lang,"en")
        win.select_host("local")
        self.assertFalse(win.timeline.snapshot()["samples"])
        win.go("api")
        self.assertEqual(win.page.port.text(),"18765")
        win.go("test")
        win.page.begin(True)
        self.wait(lambda:win.job is None)
        self.assertIn("Preview only",win.output)

    def test_scan_to_local_benchmark(self):
        win=self.window
        win.go("models")
        value=dict(services=[dict(url=self.url+"/v1",name="Demo",protocol="openai",models=["test"],status="ok")],
                   files=[],skipped=0,truncated=False)
        with patch.object(pages.catalog,"discover",return_value=value):
            win.page.discover()
            self.wait(lambda:not win.scanning)
        win.page.use.click()
        self.assertEqual(win.page.port.value(),self.fixture.server_port)
        self.assertEqual(win.page.model.currentText(),"test")
        self.assertIsNone(win.job)

    def test_provider_end_to_end(self):
        win=self.window
        dlg=dialogs.ProviderEditor(win)
        dlg.setAttribute(Qt.WA_DontShowOnScreen)
        dlg.show()
        dlg.address.setText(self.url+"/v1")
        dlg.name.setText("Example")
        dlg.pid.setText("demo")
        dlg.key.setText("dummy")
        dlg.fetch.click()
        self.wait(lambda:dlg.fetch.isEnabled())
        self.assertEqual(dlg.models.toPlainText(),"demo/model")
        dlg.persist()
        dlg.close()
        win.go("providers")
        view=win.page
        view.question.setText("test")
        view.stream.setChecked(True)
        with patch.object(view,"confirm",return_value=True):
            view.send.click()
        self.wait(lambda:view.send.isEnabled())
        self.assertEqual(view.answer.toPlainText(),"hello world")
        self.assertNotIn("dummy",self.store.path.read_text())
        edit=dialogs.ProviderEditor(win,self.store.provider("demo"))
        self.assertEqual(edit.key.text(),"dummy")
        edit.address.setText("https://example.org/v1")
        self.assertEqual(edit.key.text(),"")
        self.assertEqual(edit.models.toPlainText(),"")
        edit.close()

    def test_telemetry_stale_event(self):
        win=self.window
        old=win.tag
        win.stop_monitor()
        win.events.put(("point",old,{"sample":{"at":"2026-01-01T00:00:01+00:00","cpu_pct":33}}))
        win.tick()
        self.assertFalse(win.timeline.snapshot()["samples"])
        points=[dict(cpu_pct=20,ram_pct=60,rx_mb_s=i,time=f"00:00:{i:02}") for i in range(50)]
        d=dashboard.HistoryView(win,Path("example.jsonl"),points)
        d.span.setCurrentIndex(3)
        d.slider.setValue(12)
        self.assertEqual(len(d.plots[0].samples),30)
        self.assertEqual(d.plots[0].samples[0]["rx_mb_s"],12)
        d.close()


    def test_password_form(self):
        from inferfit import password_ssh as auth,remote
        from PySide6.QtWidgets import QLineEdit
        d=dialogs.ServerEditor(self.window)
        d.setAttribute(Qt.WA_DontShowOnScreen)
        d.show()
        self.assertTrue(d.password_tab.isChecked())
        self.assertTrue(d.password.isVisible())
        self.assertFalse(d.hostname.isVisible())
        self.assertFalse(d.identity.isVisible())
        self.assertEqual(d.password.echoMode(),QLineEdit.Password)
        d.address.setText("example.org")
        d.login.setText("demo")
        d.password.setText("dummy-value")
        pin="SHA256:"+"A"*43
        details=dict(hostname="unit-node",cpu="Example CPU",logical_cpus=8,physical_cores=4,work_dir="InferFit")
        with patch.object(auth,"identify",side_effect=[auth.UnknownHost(pin),(pin,details)]) as run, patch.object(dialogs,"notice",return_value=True):
            d.save.click()
            self.wait(lambda:not d.isVisible())
            self.assertEqual(run.call_count,2)
        entry=self.store.server(d.uid)
        self.assertEqual(entry["hostname"],"unit-node")
        self.assertEqual(self.store.session(entry).password,"dummy-value")
        _,payload,node=remote.prepare(entry["path"],"cpu")
        self.assertEqual(node.fingerprint,pin)
        self.assertEqual(json.loads(payload)["target"]["logical_cpus"],8)
        self.assertNotIn("dummy-value",Path(entry["path"]).read_text())

    def test_cancel_host_trust(self):
        from inferfit import password_ssh as auth
        d=dialogs.ServerEditor(self.window)
        d.setAttribute(Qt.WA_DontShowOnScreen)
        d.show()
        d.address.setText("example.org")
        d.login.setText("demo")
        d.password.setText("dummy-value")
        with patch.object(auth,"identify",side_effect=auth.UnknownHost("SHA256:"+"A"*43)) as run, patch.object(dialogs,"notice",return_value=False):
            d.save.click()
            self.wait(lambda:not d.busy)
            self.assertEqual(run.call_count,1)
            self.assertTrue(d.isVisible())
            self.assertFalse(self.store.doc["servers"])
        d.reject()

    def test_account_shortcut_preserves_key(self):
        key=dict(ssh=dict(host="example.org",user="user"),target=dict(hostname="demo-node"))
        uid=self.store.save_server("existing",key)
        path=Path(self.store.server(uid)["path"])
        def pretend(editor):
            self.assertTrue(editor.password_tab.isChecked())
            self.assertEqual(editor.address.text(),"example.org")
            self.assertEqual(editor.login.text(),"user")
            self.assertIsNone(editor.entry)
            return 0
        with patch.object(dialogs.ServerEditor,"exec",pretend):
            self.window.sign_in(path)
        self.assertEqual(json.loads(path.read_text()),key)
        self.assertEqual(len(self.store.doc["servers"]),1)

    def test_custom_bench_preview_and_run(self):
        from inferfit import auto,profile
        from tests.test_custom import Demo,HTTPServer
        server=HTTPServer(("127.0.0.1",0),Demo)
        server.calls=[]
        th=threading.Thread(target=server.serve_forever,args=(.02,),daemon=True)
        th.start()
        try:
            w=self.window
            w.go("test")
            page=w.page
            page.mode.setCurrentIndex(page.mode.findData("custom"))
            page.settings.kind.setCurrentIndex(1)
            page.settings.prompt.setPlainText("only-in-memory")
            page.settings.repeats.setValue(2)
            page.port.setValue(server.server_port)
            page.settings.warm.setChecked(False)
            page.begin(True)
            self.assertIn("共 2 次",w.output)
            self.assertNotIn("only-in-memory",w.output)
            self.assertEqual(server.calls,[])
            w.language.setCurrentIndex(1)
            page=w.page
            self.assertEqual(page.mode.currentData(),"custom")
            self.assertEqual(page.settings.prompt.toPlainText(),"only-in-memory")
            with patch.object(Path,"home",return_value=Path(self.tmp.name)),patch.object(page,"confirm",return_value=True), \
                    patch.object(profile,"TARGET",profile.DEFAULTS.copy()),patch.object(auto.probes,"host_sample",return_value={}), \
                    patch.object(auto.core,"hardware",return_value=dict(cpu="Test",ram_gib=8,gpus=[],board={})):
                page.begin(False)
                self.wait(lambda:w.job is None)
            self.assertEqual(len(server.calls),2)
            self.assertIn("Exit code 0",w.output)
            self.assertNotIn("only-in-memory",w.output)
            self.assertNotIn("only-in-memory",self.store.path.read_text(encoding="utf-8"))
            self.assertTrue(list(Path(self.tmp.name).glob("results/*/report.html")))
        finally:
            server.shutdown()
            server.server_close()
            th.join(1)

    def test_custom_ssh_preview(self):
        w=self.window
        uid=self.store.save_server("example",dict(ssh=dict(user="user",host="example.org"),
                target=dict(hostname="testing",port=8181,model="example-model")))
        w.select_host(uid)
        w.go("test")
        page=w.page
        page.mode.setCurrentIndex(page.mode.findData("custom"))
        page.settings.inputs.setText("2K,4K")
        self.assertEqual(page.port.value(),8181)
        self.assertEqual(page.model.currentText(),"example-model")
        with patch.object(w,"credentials",side_effect=AssertionError("login on preview")),patch("subprocess.run") as run:
            page.begin(True)
            run.assert_not_called()
        self.assertIn("共 6 次",w.output)
        self.assertIn("127.0.0.1:8181",w.output)
