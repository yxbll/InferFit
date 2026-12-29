import json
from pathlib import Path
import struct
import tempfile
import unittest
from zipfile import ZipFile

from inferfit import expert_report as report
from inferfit import experts
from inferfit.expert_trial import LONG, FRESH, info
MODEL="example-model"


def fixture():
    d=dict(protocol=experts.PROTOCOL,profile=dict(top20_per_layer_pct=20),plans=experts.PLANS,records={})
    for k in (*report.LABELS,"fresh"):
        n,chunk,*_=experts.PLANS.get(k,(18,4096))
        rows=[dict(seed=seed,prompt_tokens=2057,completion_tokens=512,cached_tokens=0,
                   first_text_ms=9000,end_to_end_tps=12,server_decode_tps=15,elapsed_to_last_s=42)
              for seed in (FRESH if k=="fresh" else LONG)]
        d["records"][k]=dict(started="test",rows=rows,label=k,output=512,model=MODEL,
             engine=dict(threads=n,chunk=chunk,experts=5,total=15360,slots=847),checks=[True,True])
    for row in d["records"]["hot"]["rows"]:
        row.update(server_decode_tps=16.4,first_text_ms=8600,end_to_end_tps=12.8)
    return d


class ExpertSweep(unittest.TestCase):
    def test_log(self):
        hw=info("ds4: experts per word: 5\nprompts in chunks of 4096 tokens\n"
                "CUDA0 layers [0, 39] + head: experts 8.73 GB (847 of 15360 in VRAM), caches 0.24 GB, 555 MiB free\n"
                "14513 routed experts on the CPU lane; 18 threads")
        self.assertEqual(hw,dict(threads=18,chunk=4096,experts=5,slots=847,total=15360,free=555))

    def test_explicit_chunk(self):
        hw=info("ds4: experts per word: 5\n...; prompts in chunks of 2304)\n"
                "CUDA0 layers [0, 39] + head: experts 8.82 GB (1141 of 15360 in VRAM), caches 0.24 GB, 493 MiB free\n"
                "14219 routed experts on the CPU lane; 22 threads")
        self.assertEqual((hw["slots"],hw["chunk"],hw["threads"]),(1141,2304,22))

    def test_capture_and_freeze(self):
        orig="--model deep --max-context 262144 --eos 1 --engram E --dspark-gguf S --dspark auto --mmproj M --vision-mode cpu".split()
        d=dict(args=orig,args_written=list(orig))
        for tag in experts.TAGS:
            n,cfg,env=experts.configure(d,tag,Path("example"))
            self.assertEqual(orig,cfg["args"][:16])
            self.assertEqual("--profile-readonly" in cfg["args"],tag!="capture")
            self.assertNotIn("--experts",cfg["args"])
        with self.assertRaises(ValueError):
            experts.configure(dict(d,user_args=["--experts","4"]),"hot",Path("."))

    def test_profile(self):
        raw=struct.pack("<I",1)*15360
        self.assertEqual(experts.inspect_profile(raw)["active"],15360)
        for data in (b"",raw[:-1],bytes(len(raw))):
            with self.assertRaises(ValueError):
                experts.inspect_profile(data)

    def test_strict(self):
        d=fixture()
        self.assertEqual(report.summarize(d)["recommend"],"hot")
        d["records"]["hot"]["rows"][0]["server_decode_tps"]=16
        self.assertFalse(report.summarize(d)["stable"])
        self.assertEqual(report.summarize(d)["recommend"],"restored")

    def test_model_and_prompt_guard(self):
        for k,v in (("experts",4),("chunk",128),("threads",8)):
            d=fixture()
            d["records"]["hot"]["engine"][k]=v
            with self.assertRaises(ValueError):
                report.summarize(d)
        for k,v in (("prompt_tokens",2058),("completion_tokens",511),("cached_tokens",4),("seed",0)):
            d=fixture()
            d["records"]["hot"]["rows"][0][k]=v
            with self.assertRaises(ValueError):
                report.summarize(d)

    def test_checks_and_latency(self):
        d=fixture()
        d["records"]["hot"]["checks"]=[True,False]
        self.assertFalse(report.summarize(d)["stable"])
        d=fixture()
        for r in d["records"]["online"]["rows"]:
            r["first_text_ms"]=8000
        self.assertFalse(report.summarize(d)["both"])

    def test_fresh_is_held_out(self):
        d=fixture()
        for r in d["records"]["fresh"]["rows"]:
            r["server_decode_tps"]=20.0
        result=report.summarize(d)
        self.assertEqual(result["fresh"]["median"],20)
        self.assertEqual(result["stable"],["hot"])
        self.assertEqual(len(result["rows"]),6)

    def test_archive(self):
        with tempfile.TemporaryDirectory() as root:
            with ZipFile(report.export(fixture(),Path(root)/"out")) as z:
                self.assertIsNone(z.testzip())
                self.assertIn("热点预载",z.read("report.html").decode())
                self.assertFalse(json.loads(z.read("recommendation.json"))["apply"])
