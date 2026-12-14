import unittest
from datetime import datetime, timezone

import numpy as np

from research.binance_top30_top50_daily_backtest import (
    BAR, TOP_NS, rolling_mean, prepare_assets, build_events, rank_daily_universe
)


def prepared_asset(volume, baseline=False, n=6):
    return {
        "seed_eligible": True, "seed_volume24": float(volume),
        "valid": np.ones(n, dtype=bool), "eligible": np.ones(n, dtype=bool),
        "volume24": np.full(n, float(volume)), "entry": np.zeros(n, dtype=bool),
        "exit": np.zeros(n, dtype=bool), "spread": np.ones(n),
        "slope": np.ones(n), "rsi": np.full(n, 55.0),
    }


class BinanceTop30Top50Tests(unittest.TestCase):
    def test_only_top30_and_top50_are_configured(self):
        self.assertEqual(TOP_NS, (30, 50))

    def test_daily_rank_caps_and_deterministic_ties(self):
        prepared = {
            f"A{i:03d}USDT": prepared_asset(100.0 if i < 2 else 100.0-i)
            for i in range(60)
        }
        top30, eligible = rank_daily_universe(prepared, initial=True, top_n=30)
        top50, _ = rank_daily_universe(prepared, initial=True, top_n=50)
        self.assertEqual(len(top30), 30)
        self.assertEqual(len(top50), 50)
        self.assertEqual(eligible, 60)
        self.assertEqual(top30[:2], ["A000USDT", "A001USDT"])
        self.assertEqual(top30, top50[:30])

    def test_daily_refresh_and_fixed14_intersection_metrics(self):
        timeline = [i*BAR for i in range(6)]
        prepared = {"BTCUSDT": prepared_asset(10.0)}
        _, _, stats = build_events(timeline, prepared, dynamic=True, top_n=30)
        self.assertEqual(stats["daily_universe_refreshes"], 1)
        self.assertEqual(stats["retained_mean"], 1.0)
        self.assertEqual(stats["retained_median"], 1.0)
        self.assertEqual(stats["fixed14_intersection_mean"], 1.0)
        self.assertEqual(stats["fixed14_intersection_median"], 1.0)

    def test_initial_universe_seed_uses_last_closed_bar_before_start(self):
        warmup = int(datetime(2021, 4, 1, tzinfo=timezone.utc).timestamp() * 1000)
        start = int(datetime(2022, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
        rows = []
        for i in range(285 * 6):
            ts = warmup + i * BAR
            close = 100.0 + i * 0.01
            rows.append((ts, close, close + 1, close - 1, close, 1000.0, 1_000_000.0, 10))
        _, assets = prepare_assets({"BTCUSDT": rows}, start)
        self.assertTrue(assets["BTCUSDT"]["seed_eligible"])
        self.assertGreaterEqual(assets["BTCUSDT"]["seed_volume24"], 5_000_000.0)

    def test_rolling_mean_values_and_warmup(self):
        self.assertEqual(rolling_mean([1, 2, 3, 4], 3), [None, None, 2.0, 3.0])


if __name__ == "__main__":
    unittest.main()
