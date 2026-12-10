import unittest

from scanner import atr, normalize_timestamp, pct, rsi, sma


class ScannerIndicatorTests(unittest.TestCase):
    def test_sma_returns_average_for_full_window(self):
        self.assertEqual(sma(list(range(1, 21)), 20), 10.5)

    def test_sma_returns_none_when_history_is_short(self):
        self.assertIsNone(sma([1, 2, 3], 4))

    def test_rsi_handles_monotonic_rise_and_fall(self):
        rising = list(range(1, 20))
        falling = list(range(20, 1, -1))
        self.assertEqual(rsi(rising, 14), 100.0)
        self.assertEqual(rsi(falling, 14), 0.0)

    def test_rsi_flat_market_is_neutral(self):
        self.assertEqual(rsi([10.0] * 20, 14), 50.0)

    def test_atr_uses_true_ranges(self):
        self.assertEqual(atr([11, 12, 13], [9, 10, 11], [10, 11, 12], 2), 2.0)

    def test_percent_change(self):
        self.assertAlmostEqual(pct(100, 110), 10.0)
        self.assertIsNone(pct(0, 110))

    def test_timestamp_normalization_supports_seconds_and_milliseconds(self):
        self.assertEqual(normalize_timestamp("1700000000"), 1700000000000)
        self.assertEqual(normalize_timestamp(1700000000000), 1700000000000)
        self.assertIsNone(normalize_timestamp("invalid"))


if __name__ == "__main__":
    unittest.main()
