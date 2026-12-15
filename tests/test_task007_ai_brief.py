import unittest
from datetime import datetime, timedelta, timezone

import ai_market_brief


class AIClosedCandleTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)

    def test_scanner_snapshot_freshness_accepts_recent_and_rejects_stale(self):
        fresh = {"generatedAt": (self.now - timedelta(minutes=10)).isoformat()}
        stale = {"generatedAt": (self.now - timedelta(minutes=16)).isoformat()}
        self.assertEqual(ai_market_brief.scanner_data_age_seconds(fresh, self.now), 600)
        self.assertGreater(ai_market_brief.scanner_data_age_seconds(stale, self.now), 15 * 60)
        source = __import__("pathlib").Path("ai_market_brief.py").read_text(encoding="utf-8")
        self.assertIn("if scan_age > 15 * 60", source)

    def test_scanner_snapshot_requires_timezone_and_rejects_future(self):
        with self.assertRaisesRegex(ValueError, "timezone"):
            ai_market_brief.scanner_data_age_seconds({"generatedAt": "2026-12-15T12:00:00"}, self.now)
        future = {"generatedAt": (self.now + timedelta(minutes=10)).isoformat()}
        with self.assertRaisesRegex(ValueError, "future"):
            ai_market_brief.scanner_data_age_seconds(future, self.now)

    def test_ma_direction_uses_closed_signal_close_not_live_spot(self):
        assets = ai_market_brief.scanner_assets_from_payload({
            "assets": [{
                "symbol": "TAO",
                "spot": {
                    "close": 200, "signal_close": 90, "ma20": 100, "ma50": 95,
                    "ma100": 92, "ma200": 80, "rsi": 55, "vol_ratio": 1.2,
                    "provider": "Binance Spot",
                },
            }]
        })
        self.assertEqual(assets[0]["price"], 200)
        self.assertEqual(assets[0]["signalClose"], 90)
        self.assertFalse(assets[0]["aboveMA20"])
        self.assertFalse(assets[0]["aboveMA50"])

    def test_missing_closed_signal_close_is_not_used_for_commentary(self):
        assets = ai_market_brief.scanner_assets_from_payload({
            "assets": [{"symbol": "TAO", "spot": {"close": 200, "ma20": 100}}]
        })
        self.assertIn("error", assets[0])


if __name__ == "__main__":
    unittest.main()
