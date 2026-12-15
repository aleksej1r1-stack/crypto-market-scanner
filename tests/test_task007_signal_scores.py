import unittest
from pathlib import Path


class ClassicScoreContractTests(unittest.TestCase):
    def test_browser_reads_classic_scores_from_scanner_json(self):
        html = Path("index.html").read_text(encoding="utf-8")
        self.assertIn("classicLongScore:s.classic_long_score", html)
        self.assertIn("classicShortScore:s.classic_short_score", html)
        self.assertIn("const score=isBtc?checks.reduce", html)
        self.assertIn(":d.classicLongScore", html)
        self.assertIn("const score=isBtc?checks.reduce", html)
        self.assertIn(":d.classicShortScore", html)

    def test_browser_volume_breakdown_uses_python_threshold(self):
        html = Path("index.html").read_text(encoding="utf-8")
        self.assertIn("const volumePoints=d.volRatio>=1.2?20:0", html)
        self.assertNotIn("d.volRatio>=.8?10", html)


if __name__ == "__main__":
    unittest.main()
