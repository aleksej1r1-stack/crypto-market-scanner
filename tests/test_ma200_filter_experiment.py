import unittest

from backtest_core import Candle, FOUR_HOURS_MS
from research.ma200_filter_experiment import DAY_MS, daily_filter_flags, sma


class DailySmaFilterTests(unittest.TestCase):
    def make_daily(self, closes):
        return [
            Candle(i * DAY_MS, price, price, price, price, 1.0)
            for i, price in enumerate(closes)
        ]

    def test_sma200_requires_full_warmup(self):
        self.assertEqual(sma(list(range(1, 200)), 200), [None] * 199)
        result = sma(list(range(1, 201)), 200)
        self.assertAlmostEqual(result[-1], 100.5)

    def test_uses_only_latest_fully_closed_daily_candle(self):
        closes = [100.0] * 199 + [50.0, 10_000.0]
        daily = self.make_daily(closes)
        # Signal closes four hours into day 200: day 200's daily candle
        # is still forming, so only the 200th completed daily close is usable.
        before_daily_close = [
            Candle(201 * DAY_MS, 100, 100, 100, 100, 1),
        ]
        # The current daily candle is still forming; the last completed close is 50, below its SMA.
        self.assertFalse(daily_filter_flags(before_daily_close, daily)[0])
        # Once day 200 is fully closed, the 10,000 close becomes eligible.
        after_daily_close = [
            Candle(200 * DAY_MS, 100, 100, 100, 100, 1),
        ]
        self.assertTrue(daily_filter_flags(after_daily_close, daily)[0])

    def test_future_daily_candle_does_not_change_past_filter_value(self):
        closes = [100.0] * 200
        daily = self.make_daily(closes)
        four_hour = [Candle(200 * DAY_MS, 100, 100, 100, 100, 1)]
        original = daily_filter_flags(four_hour, daily)[0]
        changed_future = daily + [
            Candle(200 * DAY_MS, 1, 1, 1, 1, 1)
        ]
        changed = daily_filter_flags(four_hour, changed_future)[0]
        self.assertEqual(original, changed)

    def test_strictly_above_not_equal(self):
        daily = self.make_daily([100.0] * 200)
        four_hour = [Candle(200 * DAY_MS, 100, 100, 100, 100, 1)]
        self.assertFalse(daily_filter_flags(four_hour, daily)[0])


if __name__ == "__main__":
    unittest.main()        before_daily_close = [
                    Candle(200 * DAY_MS, 100, 100, 100, 100, 1),
                ]
                # The last completed daily close is 50, below its 200-day SMA.
                self.assertFalse(daily_filter_flags(before_daily_close, daily)[0])
                # Once the next daily candle has closed, its 10,000 close is eligible.
                after_daily_close = [
                    Candle(201 * DAY_MS, 100, 100, 100, 100, 1),
                ]
                self.assertTrue(daily_filter_flags(after_daily_close, daily)[0])
        
            def test_future_daily_candle_does_not_change_past_filter_value(self):
        closes = [100.0] * 200
        daily = self.make_daily(closes)
        four_hour = [Candle(200 * DAY_MS, 100, 100, 100, 100, 1)]
        original = daily_filter_flags(four_hour, daily)[0]
        changed_future = daily + [
            Candle(200 * DAY_MS, 1, 1, 1, 1, 1)
        ]
        changed = daily_filter_flags(four_hour, changed_future)[0]
        self.assertEqual(original, changed)

    def test_strictly_above_not_equal(self):
        daily = self.make_daily([100.0] * 200)
        four_hour = [Candle(200 * DAY_MS, 100, 100, 100, 100, 1)]
        self.assertFalse(daily_filter_flags(four_hour, daily)[0])


if __name__ == "__main__":
    unittest.main()
