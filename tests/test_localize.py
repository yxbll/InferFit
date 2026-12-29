import unittest
from unittest.mock import patch
from types import SimpleNamespace
from inferfit import auto, localize, telemetry
from inferfit.diagnosis import analyze
from tests.test_diagnosis import sample


def simulated():
    data = sample()
    for row in data["rows"]:
        row["first_text_ms"] = 1000
        row["timeline"] = [
            dict(start_s=i/4, end_s=(i+1)/4, gpu_pct=95 if i<4 else 20,
                 pcie_gen=3, pcie_width=16, rx_mb_s=13000, tx_mb_s=200,
                 power_cap=int(i==0), thermal=0, sm_mhz=1300)
            for i in range(8)]
    return data


class Sampling(unittest.TestCase):
    def test_guest_not_counted_twice(self):
        old = telemetry.cpu_ticks("cpu 0 0 0 0 0 0 0 0 0 0\ncpu0 0 0 0 0 0 0 0 0 0 0")
        new = telemetry.cpu_ticks("cpu 50 0 10 30 10 0 0 0 12 4\ncpu0 40 0 0 10 0 0 0 0 0 0")
        result = telemetry.cpu_load(old,new)
        self.assertEqual(result["cpu_pct"],60)
        self.assertEqual(result["cores"],{"cpu0":80})
        self.assertEqual(result["busy_core_pct"],80)
        self.assertFalse(telemetry.cpu_load(new,old))

    def test_unsupported_counters(self):
        d = telemetry.Nvidia.__new__(telemetry.Nvidia)
        with patch.object(d,"get",return_value=None):
            self.assertEqual(d.sample(),{})
        self.assertNotIn("pcie_pct",localize.metrics(dict(pcie_gen=3,pcie_width=16,rx_mb_s=0)))

    def test_impossible_pcie_sample(self):
        d=simulated()
        shot=d["rows"][0]["timeline"][1]
        shot["rx_mb_s"]=27923
        self.assertNotIn("pcie_pct",localize.metrics(shot))
        self.assertEqual(localize.metrics(shot)["tx_mb_s"],200)
        a=analyze(d)
        self.assertEqual(a["peaks"]["rx_mb_s"],13000)
        self.assertTrue(a["warnings"])
        self.assertEqual(shot["rx_mb_s"],27923)

    def test_event_masks(self):
        d = telemetry.Nvidia.__new__(telemetry.Nvidia)
        with patch.object(d,"get",side_effect=lambda name,*a,**k: {
                    "CurrentClocksEventReasons":36,"SupportedClocksEventReasons":100}.get(name)):
            self.assertEqual(d.sample(),dict(power_cap=1,thermal=1))

    def test_split_and_signals(self):
        data=simulated()
        for row in data["rows"]:
            row["timeline"].extend([dict(start_s=.98,end_s=1.05,gpu_pct=0),
                                    dict(start_s=11,end_s=12,gpu_pct=0)])
        before,after=analyze(data)["hardware"]["groups"][:2]
        self.assertEqual((before["phase"],before["samples"]),("before",12))
        self.assertEqual(after["samples"],12)
        self.assertEqual(before["stats"]["power_cap"]["value"],25)
        self.assertEqual({s["metric"] for s in before["signals"]},{"pcie_pct","power_cap","gpu_pct"})
        self.assertEqual({s["metric"] for s in after["signals"]},{"pcie_pct"})

    def test_insufficient_runs(self):
        d=simulated()
        d["rows"][0]["timeline"]=d["rows"][0]["timeline"][:2]
        g=analyze(d)["hardware"]["groups"][0]
        self.assertEqual(g["stats"]["gpu_pct"]["n"],2)
        self.assertFalse(g["signals"])

    def test_one_spike(self):
        d=simulated()
        for row in d["rows"]:
            for s in row["timeline"][1:]:
                s["gpu_pct"]=0
        self.assertFalse(any(s["metric"]=="gpu_pct" for g in analyze(d)["hardware"]["groups"]
                             for s in g["signals"]))

    def test_legacy_report(self):
        self.assertIn("旧版",localize.render(analyze(sample())))

    def test_baseline_guard(self):
        d=sample()
        d.update(started="test",model="a",analysis=analyze(d))
        for other in (dict(d,model="b"),dict(d,plan=auto.QUICK)):
            with self.assertRaises(ValueError):
                localize.compare(d,other)
        self.assertEqual(localize.compare(d,d)["changes"][0]["first_s"],0)

    def test_mismatched_host_never_runs(self):
        with patch.object(auto.core,"hardware",return_value=dict(gpus=[],cpu="unknown")), \
                patch.object(telemetry,"copy_benchmark") as copy, patch.object(auto,"discover") as discover:
            with self.assertRaisesRegex(auto.Failed,"hardware_mismatch"):
                auto.run({"plan":auto.QUICK},SimpleNamespace(),None)
            copy.assert_not_called()
            discover.assert_not_called()


if __name__ == "__main__":
    unittest.main()
