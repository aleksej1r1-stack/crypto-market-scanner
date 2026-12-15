import unittest
from pathlib import Path


class RefreshAndFreshnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = Path("index.html").read_text(encoding="utf-8")

    def test_scanner_data_uses_one_refresh_function_and_one_timer(self):
        self.assertNotIn("function updatePrices()", self.html)
        self.assertEqual(self.html.count("setInterval(()=>refresh(true),240000)"), 1)
        self.assertIn("async function refresh(options=false)", self.html)
        self.assertIn("if(state.busy)return", self.html)

    def test_precision_metadata_is_loaded_once_at_initialization(self):
        self.assertEqual(self.html.count("loadBinancePricePrecision();"), 1)
        self.assertIn("syncSoundToggle();\nloadBinancePricePrecision();\nloadStrategyCatalog();", self.html)

    def test_analysis_freshness_updates_without_network_refresh(self):
        self.assertIn("setInterval(()=>{if(state.analysisUpdated)updateAnalysisFreshness(state.analysisUpdated)},30000)", self.html)
        start = self.html.index("function updateAnalysisFreshness(")
        end = self.html.index("async function refresh(", start)
        block = self.html[start:end]
        self.assertIn("ageMinutes>90", block)
        self.assertIn("ageMinutes>45", block)


if __name__ == "__main__":
    unittest.main()
