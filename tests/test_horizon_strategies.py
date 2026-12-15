import unittest

from research.horizon_strategies_backtest import (
    C, DAY, HOUR, aligned, ema, extreme, pass_rule, portfolio, rsi, sma,
)

class HorizonResearchTests(unittest.TestCase):
    def test_exactly_eight_frozen_candidates(self):
        self.assertEqual(len(C), 8)
        self.assertEqual(len({x[0] for x in C}), 8)

    def test_sma_and_ema_seed(self):
        self.assertEqual(sma([1.0, 2.0, 3.0], 2), [None, 1.5, 2.5])
        self.assertEqual(ema([1.0, 2.0, 3.0], 2), [None, 1.5, 2.5])

    def test_donchian_excludes_signal_candle(self):
        values = [10.0, 11.0, 12.0, 100.0]
        self.assertEqual(extreme(values, 3, "max"), [None, None, None, 12.0])

    def test_rsi2_is_bounded_and_wilder_smoothed(self):
        result = rsi([1, 2, 1, 2, 1, 2], 2)
        self.assertIsNone(result[0])
        self.assertTrue(all(x is None or 0 <= x <= 100 for x in result))

    def test_higher_timeframe_filter_uses_only_completed_bar(self):
        daily = [(0, 1, 1, 1, 1, 1), (DAY, 2, 2, 2, 2, 1)]
        hourly = [(23 * HOUR, 1, 1, 1, 1, 1), (47 * HOUR, 1, 1, 1, 1, 1)]
        self.assertEqual(aligned(daily, [100.0, 200.0], hourly, HOUR), [100.0, 200.0])

    def test_signal_fills_next_open_and_exit_next_open(self):
        rows = [
            (0, 100, 101, 99, 100, 1),
            (HOUR, 100, 105, 99, 104, 1),
            (2 * HOUR, 110, 112, 108, 111, 1),
        ]
        metrics = portfolio(
            {"BTC": rows},
            {"BTC": ([True, False, False], [False, True, False])},
            0, 3 * HOUR, HOUR,
        )
        self.assertEqual(metrics["trades"], 1)
        self.assertGreater(metrics["return_pct"], 0)
        self.assertGreater(metrics["fees_usdt"], 0)
        self.assertGreater(metrics["slippage_usdt"], 0)

    def test_selection_rule_is_strict_and_frozen(self):
        good = {
            "return_pct": 1.0, "first_half_return_pct": 0.1,
            "second_half_return_pct": 0.2, "max_drawdown_pct": 34.99,
            "trades": 30, "profit_factor": 1.11,
        }
        self.assertTrue(pass_rule(good, 30))
        bad = dict(good, max_drawdown_pct=35.0)
        self.assertFalse(pass_rule(bad, 30))
        bad = dict(good, first_half_return_pct=0.0)
        self.assertFalse(pass_rule(bad, 30))
        bad = dict(good, profit_factor=1.1)
        self.assertFalse(pass_rule(bad, 30))

if __name__ == "__main__":
    unittest.main()
