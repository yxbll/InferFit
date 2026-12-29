import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from inferfit import profile, remote

ROOT=Path(__file__).resolve().parents[1]


class Profiles(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"profile.local.json"
        self.doc=dict(ssh=dict(host="benchmark.example.org",user="tester",
                               identities=["~/.ssh/example_private"]),target=dict(hostname="node1"))

    def write(self):
        self.path.write_text(json.dumps(self.doc),encoding="utf-8")
        return self.path

    def test_disabled_template(self):
        with self.assertRaises(ValueError):
            remote.command(ROOT/"config/profile.example.json","auto")

    def test_no_ssh_fields_in_upload(self):
        args,wire=remote.command(self.write(),"auto")
        self.assertEqual(set(json.loads(wire)),{"target"})
        self.assertNotIn(b"example_private",wire)
        self.assertNotIn(b"benchmark.example.org",wire)
        self.assertIn("StrictHostKeyChecking=yes",args)

    def test_dry_run_never_connects(self):
        with patch("inferfit.remote.subprocess.run") as call, patch("builtins.print"):
            self.assertEqual(remote.main(["memory","--profile",str(self.write()),"--dry-run"]),0)
            call.assert_not_called()

    def test_restart_requires_explicit_profile(self):
        for mode in ["tune","experts"]:
            with self.assertRaises(ValueError):
                remote.command(self.write(),mode)

    def test_forbidden_values(self):
        for field,value in [("hostname","two words"),("port",99999),("allow_restart","false"),
                            ("work_dir","../bad"),("password","not-a-real-value")]:
            self.doc["target"]=dict(hostname="node1")
            self.doc["target"][field]=value
            with self.assertRaises(ValueError):
                profile.load(self.write())

    def test_custom_profile(self):
        self.doc["target"].update(cpu="example",gpu="device",terminal="/opt/terminal",model="model",
            unit="inference.service",config_name="model.json",allow_restart=True,
            physical_cores=8,logical_cpus=16,thread_order=[8,4,12],port=9000)
        _,payload=remote.command(self.write(),"tune")
        self.assertEqual(json.loads(payload)["target"]["thread_order"],[8,4,12])
        with self.assertRaises(ValueError):
            remote.command(self.write(),"experts")

    def test_manifest(self):
        from build import public_files
        names=public_files()
        self.assertTrue("config/profile.example.json" in names)
        self.assertFalse(any(n.endswith((".bin",".zip",".pyz",".local.json")) for n in names))
        self.assertFalse(any(n.endswith(".json") and not n.endswith(".example.json") for n in names))
