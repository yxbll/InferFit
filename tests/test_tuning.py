import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import json
import zipfile
from inferfit import tune, tune_host as host, tune_report as report
from inferfit.trial import SEEDS,actual
MODEL="example-model"
ORDER=(18,12,8,16,24,36)
from inferfit import trial


def fixture():
    d={"protocol":report.PROTOCOL,"records":{}}
    for n in (*ORDER,"recheck"):
        count=18 if n=="recheck" else n
        rows=[dict(seed=k,prompt_tokens=2057,completion_tokens=128,server_decode_tps=14.4,
                   cached_tokens=0,first_text_ms=8500,end_to_end_tps=7.1,elapsed_to_last_s=18) for k in SEEDS]
        d["records"][str(n)]=dict(threads=count,actual=count,model=MODEL,rows=rows,started="test")
    return d


def speed(d,n,values):
    for r,v in zip(d["records"][str(n)]["rows"],values):
        r["server_decode_tps"]=v


class Tuning(unittest.TestCase):
    def test_last_log(self):
        self.assertEqual(actual("routed experts on the CPU lane (108 GB); 18 threads\n"
                                "routed experts on the CPU lane (108 GB); 12 threads"),12)
        self.assertIsNone(actual("14 threads"))

    def test_scan_order_and_override(self):
        self.assertEqual(set(ORDER),{8,12,16,18,24,36})
        cfg=dict(args=["--model","x"],args_written=["--model","x"])
        updated=host.config_for(cfg,24)
        self.assertEqual(updated["args"][-2:],["--cpu-threads","24"])
        self.assertEqual(cfg["args"],["--model","x"])
        with self.assertRaises(RuntimeError):
            host.config_for(updated,12)

    def test_invalid_trial(self):
        for attr,value in (("prompt_tokens",2059),("cached_tokens",1),("completion_tokens",100),
                           ("server_decode_tps",None),("seed",999)):
            d=fixture()
            d["records"]["8"]["rows"][0][attr]=value
            with self.assertRaises(ValueError):
                report.summarize(d)

    def test_invalid_count(self):
        d=fixture()
        d["records"]["36"]["actual"]=18
        with self.assertRaises(ValueError):
            report.summarize(d)

    def test_paired(self):
        d=fixture()
        speed(d,12,[15.1,15.2,15.5])
        s=report.summarize(d)
        self.assertEqual((s["fastest"],s["recommend"]),(12,12))
        speed(d,12,[15.1,14.3,15.5])
        self.assertTrue(report.summarize(d)["recommend_auto"])

    def test_no_switch_on_noise(self):
        d=fixture()
        speed(d,8,[14.5,14.5,14.6])
        s=report.summarize(d)
        self.assertEqual((s["fastest"],s["recommend"]),(8,18))
        speed(d,8,[16,16,16])
        speed(d,"recheck",[13.5]*3)
        self.assertTrue(report.summarize(d)["recommend_auto"])

    def test_rank_by_reloaded_control(self):
        d=fixture()
        speed(d,18,[16]*3)
        speed(d,12,[14.8]*3)
        speed(d,"recheck",[13.9]*3)
        s=report.summarize(d)
        self.assertEqual(s["fastest"],12)
        self.assertTrue(s["recommend_auto"])
        self.assertEqual(s["rows"][-1]["pct_vs_restart"],0)
        speed(d,24,[14.8]*3)
        self.assertEqual(set(report.summarize(d)["tied_threads"]),{12,24})

    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=tune.export(fixture(),Path(tmp)/"out")
            with zipfile.ZipFile(path) as z:
                self.assertEqual(json.loads(z.read("tuning.json"))["summary"]["fastest"],18)
                self.assertIn("恢复后",z.read("report.html").decode())

    def test_foreign_file_not_modified(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            wd=Path.cwd()
            try:
                os.chdir(tmp)
                Path("restore.pending").touch()
                other=Path("other.conf")
                other.write_text("different")
                with patch.object(host,"override",return_value=other),patch.object(host,"ctl") as ctl:
                    with self.assertRaises(RuntimeError):
                        host.restore()
                    self.assertEqual(other.read_text(),"different")
                    ctl.assert_not_called()
            finally:
                os.chdir(wd)
