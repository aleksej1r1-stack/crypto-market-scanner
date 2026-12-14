import unittest
from datetime import datetime, timezone

import numpy as np

from research.binance_top100_daily_backtest import (
    BAR, TOP_N, rolling_mean, prepare_assets, build_events, rank_daily_universe
)


class BinanceTop100DailyTests(unittest.TestCase):
    def test_top100_constant_and_deterministic_ties(self):
        prepared = {}
        for symbol, volume in [("BBB", 10.0), ("AAA", 10.0), ("CCC", 9.0)]:
            prepared[symbol+"USDT"] = {
                "seed_eligible": True, "seed_volume24": volume,
                "valid": np.array([True]), "eligible": np.array([True]),
                "volume24": np.array([volume]),
            }
        selected, eligible = rank_daily_universe(prepared, initial=True)
        self.assertEqual(selected, ["AAAUSDT", "BBBUSDT", "CCCUSDT"])
        self.assertEqual(eligible, 3)
        self.assertEqual(TOP_N, 100)

    def test_daily_refresh_occurs_only_at_utc_midnight_close(self):
        timeline = [i*BAR for i in range(6)]
        prepared = {
            "AAAUSDT": {
                "seed_eligible": True, "seed_volume24": 10.0,
                "valid": np.ones(6, dtype=bool),
                "eligible": np.ones(6, dtype=bool),
                "volume24": np.full(6, 10.0),
                "entry": np.zeros(6, dtype=bool), "exit": np.zeros(6, dtype=bool),
                "spread": np.ones(6), "slope": np.ones(6), "rsi": np.full(6,55.0),
            }
        }
        _, _, stats = build_events(timeline, prepared, dynamic=True)
        self.assertEqual(stats["daily_universe_refreshes"], 1)

    def test_rolling_mean_values_and_warmup(self):
        self.assertEqual(rolling_mean([1, 2, 3, 4], 3), [None, None, 2.0, 3.0])

    def test_initial_universe_seed_uses_last_closed_bar_before_start(self):
        warmup = int(datetime(2021, 4, 1, tzinfo=timezone.utc).timestamp() * 1000)
        start = int(datetime(2022, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
        rows = []
        for i in range(285 * 6):
            ts = warmup + i * BAR
            close = 100.0 + i * 0.01
            rows.append((ts, close, close + 1, close - 1, close, 1000.0, 1_000_000.0, 10))
        _, prepared = prepare_assets({"BTCUSDT": rows}, start)
        self.assertTrue(prepared["BTCUSDT"]["seed_eligible"])
        self.assertGreaterEqual(prepared["BTCUSDT"]["seed_volume24"], 5_000_000.0)


if __name__ == "__main__":
    unittest.main()
