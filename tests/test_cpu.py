"""Offline regression coverage for the CPU-only protocol."""
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from inferfit import profile
from inferfit.cpu_bench import PROTOCOL, checked
from inferfit.cpu_report import load, paired, compare


def docs():
    base=dict(n_threads=6, n_batch=512,n_ubatch=512,n_gpu_layers=0,backends="CPU",
              gpu_info="",n_depth=0,avg_ts=11.0,samples_ts=[10,11,12],type_k="f16")
    records=[dict(base,n_prompt=512,n_gen=0),dict(base,n_prompt=0,n_gen=128)]
    return dict(protocol=PROTOCOL,host="host<1>",cpu="Example",model="a&b.gguf",
                logical=6,physical=6,version="0.8.2",model_sha256="a"*64,
                engine_sha256="b"*64,started="test",finished="test",
                results=[dict(threads=6,records=records)])


class Cpu(unittest.TestCase):
    def test_result_shape(self):
        records=docs()["results"][0]["records"]
        r=checked(json.dumps(records),6)
        self.assertEqual(r["metrics"]["tg"]["median"],11)
        self.assertEqual(r["metrics"]["pp"]["median"],11)

    def test_validation(self):
        for patch in [dict(backends="CUDA"),dict(gpu_info="GPU"),dict(n_gpu_layers=1),
                      dict(samples_ts=None),dict(samples_ts=[1,2]),dict(n_batch=128),
                      dict(n_threads=12),dict(n_depth=128),dict(n_prompt=0,n_gen=128)]:
            with self.subTest(patch=patch):
                records=docs()["results"][0]["records"]
                records[0].update(patch)
                with self.assertRaises(ValueError):
                    checked(json.dumps(records),6)

    def test_different_hash(self):
        for key in ("engine_sha256","model_sha256"):
            with self.assertRaises(ValueError):
                paired(docs(),dict(docs(),**{key:"c"*64}))

    def test_different_settings(self):
        b=docs()
        b["results"][0]["records"][0]["type_k"]="q8_0"
        with self.assertRaises(ValueError):
            paired(docs(),b)

    def test_no_partial_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/"cpu.json"
            src.write_text(json.dumps(dict(docs(),finished=None)))
            with self.assertRaises(ValueError):
                load(src)

    def test_missing_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/"cpu.json"
            src.write_text(json.dumps(dict(docs(),logical=12)))
            with self.assertRaisesRegex(ValueError,"Incomplete"):
                load(src)

    def test_zip_pair_and_escaping(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/"cpu.zip"
            with ZipFile(src,"w") as z:
                z.writestr("cpu.json",json.dumps(docs()))
            out=Path(tmp)/"test"
            compare([src,src],out)
            html=(out/"report.html").read_text(encoding="utf8")
            self.assertIn("a&amp;b.gguf",html)
            self.assertIn("host&lt;1&gt;",html)
            self.assertEqual(len((out/"samples.csv").read_text(encoding="utf8").splitlines()),5)
            with self.assertRaises(FileExistsError):
                compare([src,src],out)

    def test_needs_profile(self):
        with self.assertRaises(ValueError):
            profile.for_run(dict(profile.DEFAULTS,hostname="stub"),"cpu")
