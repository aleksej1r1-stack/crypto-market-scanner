import unittest

import scanner


class DataHealthSummaryTests(unittest.TestCase):
    def test_reports_partial_top100_failures_and_aggregates_errors(self):
        assets = [
            {"symbol": "BTC", "spot": {"close": 100}, "futures": {"funding": 0.001}},
            {"symbol": "ETH", "spot": {"close": None}, "futures": None},
        ]
        flow_assets = [{"symbol": f"C{i}", "error": "provider timeout"} for i in range(23)]
        flow_assets.extend({"symbol": f"OK{i}"} for i in range(65))
        health = scanner.build_data_health(
            assets, {"assets": flow_assets}, {"BTC": {"market_cap": 1}}, []
        )
        self.assertEqual(health["blocks"]["top100"]["status"], "partial")
        self.assertEqual(health["blocks"]["top100"]["errors"], 23)
        self.assertIn("TOP-100: 23/88 assets returned errors", health["errors"])
        self.assertEqual(health["blocks"]["spot"]["available"], 1)
        self.assertEqual(health["blocks"]["cmc"]["status"], "partial")
        self.assertEqual(health["blocks"]["ai_news"]["status"], "unknown")

    def test_reports_healthy_available_feeds_without_emptying_error_contract(self):
        assets = [
            {"symbol": f"S{i}", "spot": {"close": 1},
             "futures": {"funding": 0.0, "oi": 1}}
            for i in range(15)
        ]
        flow = {"assets": [{"symbol": "A"}], "updatedAt": "2026-12-15T12:00:00+00:00"}
        market = {f"S{i}": {"market_cap": 1, "volume_24h": 2} for i in range(15)}
        health = scanner.build_data_health(assets, flow, market, [])
        self.assertEqual(health["blocks"]["spot"]["status"], "healthy")
        self.assertEqual(health["blocks"]["futures"]["status"], "healthy")
        self.assertEqual(health["blocks"]["top100"]["status"], "healthy")
        self.assertEqual(health["blocks"]["cmc"]["status"], "healthy")
        self.assertEqual(health["errors"], [])


if __name__ == "__main__":
    unittest.main()
