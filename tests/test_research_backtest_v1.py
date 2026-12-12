import unittest

from backtest_core import Candle, FOUR_HOURS_MS
from research.backtest_v1 import (
    _entry_signal,
    _exit_signal,
    backtest_v1,
    rsi_wilder,
    sma_series,
)


class IndicatorTests(unittest.TestCase):
    def test_sma_is_trailing_and_point_in_time(self):
        values = [1, 2, 3, 4, 5, 1000]
        short = sma_series(values[:5], 3)
        full = sma_series(values, 3)
        self.assertEqual(short, full[:5])
        self.assertEqual(full[2], 2.0)
        self.assertEqual(full[4], 4.0)

    def test_rsi_prefix_does_not_depend_on_future_values(self):
        values = [100 + i * 0.1 + ((i % 3) - 1) * 0.2 for i in range(40)]
        prefix = rsi_wilder(values[:30], 14)
        full = rsi_wilder(values, 14)
        self.assertEqual(prefix, full[:30])

    def test_rsi_is_bounded(self):
        values = [100 + ((i % 5) - 2) for i in range(80)]
        for value in rsi_wilder(values, 14):
            if value is not None:
                self.assertGreaterEqual(value, 0)
                self.assertLessEqual(value, 100)


class SignalRuleTests(unittest.TestCase):
    def test_entry_requires_upward_cross_close_above_ma50_and_rsi_band(self):
        ma20 = [99.0, 101.0]
        ma50 = [100.0, 100.0]
        closes = [100.0, 102.0]
        rsi = [55.0, 60.0]
        self.assertTrue(_entry_signal(1, closes, ma20, ma50, rsi))
        self.assertFalse(_entry_signal(1, closes, [99.0, 101.0], ma50, [55.0, 71.0]))
        self.assertFalse(_entry_signal(1, [100.0, 99.0], ma20, ma50, rsi))

    def test_exit_is_downward_cross_or_rsi_above_80(self):
        self.assertTrue(_exit_signal(1, [101.0, 99.0], [100.0, 100.0], [60.0, 60.0]))
        self.assertTrue(_exit_signal(1, [101.0, 102.0], [100.0, 100.0], [60.0, 81.0]))
        self.assertFalse(_exit_signal(1, [101.0, 102.0], [100.0, 100.0], [60.0, 80.0]))


class ExecutionTests(unittest.TestCase):
    def test_entry_executes_at_next_candle_open_after_signal_close(self):
        closes = [100.0] * 60
        pattern = [0.2, 0.2, 0.2, -0.2, -0.2, -0.2]
        for i in range(80):
            closes.append(closes[-1] + pattern[i % len(pattern)])
        for i in range(80):
            closes.append(closes[-1] - pattern[i % len(pattern)])
        rows = []
        for i, close in enumerate(closes):
            open_price = close + (0.03 if i % 2 == 0 else -0.03)
            rows.append(Candle(
                i * FOUR_HOURS_MS,
                open_price,
                max(open_price, close) + 0.5,
                min(open_price, close) - 0.5,
                close,
                1000,
            ))
        ma20 = sma_series(closes, 20)
        ma50 = sma_series(closes, 50)
        rsi = rsi_wilder(closes, 14)
        signal_index = next(
            i for i in range(1, len(rows) - 1)
            if _entry_signal(i, closes, ma20, ma50, rsi)
        )
        result = backtest_v1(rows, fee_bps=0, slippage_bps=0)
        self.assertGreater(len(result["trades"]), 0)
        self.assertEqual(result["trades"][0]["entry_timestamp"], rows[signal_index + 1].timestamp)
        self.assertAlmostEqual(result["trades"][0]["entry_price"], rows[signal_index + 1].open)

    def test_fee_and_slippage_cannot_improve_long_only_result(self):
        rows = []
        for i in range(100):
            price = 100.0 + i * 0.2 + ((i % 4) - 1.5) * 0.1
            rows.append(Candle(i * FOUR_HOURS_MS, price, price * 1.01, price * 0.99, price, 1000))
        free = backtest_v1(rows, fee_bps=0, slippage_bps=0)
        costly = backtest_v1(rows, fee_bps=10, slippage_bps=5)
        self.assertLessEqual(costly["total_return_pct"], free["total_return_pct"])
        self.assertGreaterEqual(costly["total_fees"], 0)


if __name__ == "__main__":
    unittest.main()
