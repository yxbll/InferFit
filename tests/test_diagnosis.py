import unittest
from inferfit.diagnosis import analyze, panel


def sample(first=8, total=10):
    plan = [(2048,512,5),(32768,512,5)]
    rows = [dict(target=t, repeat=i, completion_tokens=512, prompt_tokens=t,
                 first_text_ms=1000*(first if t==32768 else 1),
                 elapsed_to_last_s=total if t==32768 else 3, status="ok", cached_tokens=0)
            for t,_,_ in plan for i in range(3)]
    return dict(plan=plan,rows=rows)


class Analysis(unittest.TestCase):
    def test_first(self):
        self.assertEqual(analyze(sample())["comparison"]["stage"],"first")

    def test_after(self):
        self.assertEqual(analyze(sample(1))["comparison"]["stage"],"after")

    def test_mixed(self):
        self.assertEqual(analyze(sample(4.5))["comparison"]["stage"],"mixed")

    def test_noise(self):
        self.assertEqual(analyze(sample(1,3.1))["comparison"]["stage"],"unclear")

    def test_invalid(self):
        for change in (dict(status="failed"),dict(completion_tokens=511),dict(prompt_tokens=12),
                       dict(first_text_ms=20000),dict(repeat=1)):
            d = sample()
            d["rows"][0].update(change)
            self.assertIsNone(analyze(d)["comparison"])

    def test_cache(self):
        d = sample()
        d["rows"][0]["cached_tokens"] = 100
        self.assertTrue(analyze(d)["warnings"])

    def test_missing(self):
        self.assertIn("可比数据不足",panel(analyze(dict(plan=[],rows=[]))))
