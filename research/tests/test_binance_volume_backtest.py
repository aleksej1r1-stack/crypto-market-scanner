import unittest
from datetime import datetime, timezone

from research.binance_volume_universe_backtest import BAR, rolling_mean, prepare_assets


class BinanceVolumeBacktestTests(unittest.TestCase):
    def test_rolling_mean_values_and_warmup(self):
        self.assertEqual(rolling_mean([1, 2, 3, 4], 3), [None, None, 2.0, 3.0])

    def test_prepare_assets_has_no_external_backtest_module_dependency(self):
        warmup = int(datetime(2021, 4, 1, tzinfo=timezone.utc).timestamp() * 1000)
        start = int(datetime(2022, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
        rows = []
        # Full 4H candles over enough completed days to warm up daily SMA200.
        for i in range(285 * 6):
            ts = warmup + i * BAR
            close = 100.0 + i * 0.01
            rows.append((ts, close, close + 1, close - 1, close,
                         1000.0, 1_000_000.0, 10))
        timeline, prepared = prepare_assets({"BTCUSDT": rows}, start)
        self.assertTrue(timeline)
        self.assertIn("BTCUSDT", prepared)
        self.assertTrue(prepared["BTCUSDT"]["valid"].any())
        self.assertTrue(prepared["BTCUSDT"]["eligible"].any())


if __name__ == "__main__":
    unittest.main()
