import unittest
from inferfit import memory as mem


def fixture():
    slots=[dict(controller=f"mc{i//2}",channel=i%2) for i in range(4)]
    fw=[dict(configured_speed_mts=1600,speed_mts=1867) for _ in slots]
    trials={str(n):{k:[min(47,n*6)]*7 for k in mem.OPS} for n in mem.THREADS}
    return dict(firmware=fw,edac=slots,runs=[dict(trials=trials,latency_ns=[100]*5) for _ in range(2)])


class Memory(unittest.TestCase):
    def test_same_channel_across_controllers(self):
        d=fixture()
        s=mem.summarize(d)
        self.assertEqual((s["channels"],s["theoretical"],s["near_threads"]),(4,51.2,8))
        self.assertTrue(s["above_three"])
        d["edac"][3]["channel"]=0
        self.assertEqual(mem.summarize(d)["channels"],3)

    def test_ambiguous_config(self):
        d=fixture()
        d["firmware"][0]["configured_speed_mts"]=1867
        s=mem.summarize(d)
        self.assertIsNone(s["achieved"])
        self.assertFalse(s["above_three"])

    def test_unsupported_firmware(self):
        d=fixture()
        d["firmware"]=[]
        self.assertIsNone(mem.summarize(d)["speed"])

    def test_only_relevant_fields(self):
        records=mem.firmware("MEMORY_DEVICE_0_SIZE=34359738368\nMEMORY_DEVICE_0_SERIAL_NUMBER=ignored\n"
            "MEMORY_DEVICE_0_TYPE=DDR3\nMEMORY_DEVICE_0_SPEED_MTS=1867\nMEMORY_DEVICE_0_CONFIGURED_SPEED_MTS=1600\n"
            "MEMORY_DEVICE_1_SIZE=0\n")
        self.assertEqual(records,[dict(size=34359738368,type="DDR3",speed_mts=1867,configured_speed_mts=1600)])

    def test_truncated_or_invalid(self):
        for raw in ("read 1 23.0","read 1 nan","latency 1 -1"):
            with self.assertRaises(ValueError):
                mem.parse(raw)

    def test_low_read_does_not_confirm(self):
        d=fixture()
        d["runs"][0]["trials"]={str(n):{k:[32]*7 for k in mem.OPS} for n in mem.THREADS}
        self.assertFalse(mem.summarize(d)["above_three"])
