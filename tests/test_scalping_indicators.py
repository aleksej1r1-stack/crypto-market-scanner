import unittest

from backtest_core import Candle
from scalping_indicators import adx, atr, ema, indicator_snapshot, volume_sma, wilder_smoothing


def series(rows):
    return [Candle(i * 60_000, *row) for i, row in enumerate(rows)]


class ScalpingIndicatorTests(unittest.TestCase):
    def test_ema_uses_sma_seed_and_causal_updates(self):
        values = [1, 2, 3, 4, 5]
        result = ema(values, 3)
        self.assertEqual(result[:2], [None, None])
        self.assertAlmostEqual(result[2], 2.0)
        self.assertAlmostEqual(result[3], 3.0)
        self.assertAlmostEqual(result[4], 4.0)

    def test_wilder_smoothing_seed_and_recurrence(self):
        result = wilder_smoothing([1, 2, 3, 4, 5], 3)
        self.assertEqual(result[:2], [None, None])
        self.assertAlmostEqual(result[2], 2.0)
        self.assertAlmostEqual(result[3], 8 / 3)

    def test_atr_uses_true_range_and_wilder_smoothing(self):
        candles = series([
            (10, 12, 9, 11, 10),
            (11, 14, 10, 13, 12),
            (13, 15, 12, 14, 13),
        ])
        result = atr(candles, 2)
        self.assertIsNone(result[0])
        self.assertAlmostEqual(result[1], 3.5)
        self.assertAlmostEqual(result[2], 3.25)

    def test_adx_has_warmup_and_stays_in_zero_to_100(self):
        candles = series([(100+i, 102+i, 99+i, 101+i, 10) for i in range(40)])
        result = adx(candles, 5)
        self.assertTrue(all(value is None for value in result[:9]))
        self.assertTrue(all(0 <= value <= 100 for value in result[9:] if value is not None))

    def test_volume_sma_is_rolling(self):
        candles = series([(10, 11, 9, 10, v) for v in (2, 4, 6, 8)])
        result = volume_sma(candles, 2)
        self.assertEqual(result[:1], [None])
        self.assertEqual(result[1:], [3, 5, 7])

    def test_snapshot_uses_only_latest_closed_input_prefix(self):
        candles = series([(100+i, 102+i, 99+i, 101+i, 10+i) for i in range(60)])
        prefix = candles[:40]
        full = indicator_snapshot(candles, ema_fast=5, ema_slow=10, adx_period=5, atr_period=5, volume_period=5)
        earlier = indicator_snapshot(prefix, ema_fast=5, ema_slow=10, adx_period=5, atr_period=5, volume_period=5)
        self.assertNotEqual(full["timestamp"], earlier["timestamp"])
        self.assertAlmostEqual(earlier["ema_fast"], ema([c.close for c in prefix], 5)[-1])
        self.assertIsNotNone(earlier["adx"])

    def test_rejects_invalid_period(self):
        with self.assertRaisesRegex(ValueError, "positive integer"):
            ema([1, 2], 0)


if __name__ == "__main__":
    unittest.main()
