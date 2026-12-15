import unittest
from datetime import datetime, timedelta, timezone

from scanner import (
    is_stable_or_wrapped_asset,
    latest_whale_snapshot_is_fresh,
    recent_whale_rows,
)


class WhaleFreshnessTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)

    def test_recent_window_excludes_nine_hour_old_snapshot(self):
        rows = [
            {"time": (self.now - timedelta(hours=9)).isoformat(), "buy_score": 90},
            {"time": (self.now - timedelta(minutes=40)).isoformat(), "buy_score": 75},
        ]
        self.assertEqual([row["buy_score"] for row in recent_whale_rows(rows, self.now)], [75])

    def test_recent_window_excludes_invalid_naive_and_future_timestamps(self):
        rows = [
            {"time": "2026-12-15T11:00:00", "buy_score": 1},
            {"time": (self.now + timedelta(minutes=10)).isoformat(), "buy_score": 2},
            {"time": "not-a-date", "buy_score": 3},
            {"time": (self.now - timedelta(minutes=30)).isoformat(), "buy_score": 4},
        ]
        self.assertEqual([row["buy_score"] for row in recent_whale_rows(rows, self.now)], [4])

    def test_latest_snapshot_must_be_no_older_than_90_minutes(self):
        fresh = [{"time": (self.now - timedelta(minutes=90)).isoformat()}]
        stale = [{"time": (self.now - timedelta(minutes=91)).isoformat()}]
        self.assertTrue(latest_whale_snapshot_is_fresh(fresh, self.now))
        self.assertFalse(latest_whale_snapshot_is_fresh(stale, self.now))
        self.assertFalse(latest_whale_snapshot_is_fresh([], self.now))

    def test_rlusd_and_wrapped_assets_are_excluded(self):
        for symbol in ("RLUSD", "WBTC", "WETH", "STETH", "CBBTC", "USDT"):
            with self.subTest(symbol=symbol):
                self.assertTrue(is_stable_or_wrapped_asset({"symbol": symbol}))

    def test_provider_tags_exclude_stable_and_wrapped_tokens(self):
        self.assertTrue(is_stable_or_wrapped_asset({
            "symbol": "EXAMPLE", "tags": [{"slug": "stablecoin"}]
        }))
        self.assertTrue(is_stable_or_wrapped_asset({
            "symbol": "EXAMPLE", "tags": ["wrapped-tokens"]
        }))
        self.assertFalse(is_stable_or_wrapped_asset({
            "symbol": "TAO", "tags": ["artificial-intelligence"]
        }))


if __name__ == "__main__":
    unittest.main()
