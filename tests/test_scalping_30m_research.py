import unittest

from research.scalping_30m import backtest, close_trade, ema, ext, roll, signals, STRATS


class ScalpingResearchTests(unittest.TestCase):
    def test_rolling_mean_requires_full_window(self):
        self.assertEqual(roll([1.0, 2.0, 3.0, 4.0], 3), [None, None, 2.0, 3.0])

    def test_donchian_extreme_excludes_current_candle(self):
        self.assertEqual(ext([1.0, 4.0, 2.0, 5.0], 2, True), [None, None, 4.0, 4.0])
        self.assertEqual(ext([4.0, 1.0, 3.0, 2.0], 2, False), [None, None, 1.0, 1.0])

    def test_ema_warmup_and_recursive_values(self):
        values = ema([1.0, 2.0, 3.0, 4.0], 2)
        self.assertIsNone(values[0])
        self.assertAlmostEqual(values[1], 1.5)
        self.assertAlmostEqual(values[2], 2.5)
        self.assertAlmostEqual(values[3], 3.5)

    def test_trade_costs_include_both_fees_and_both_slippage_sides(self):
        raw_entry = 100.0
        fill_entry = raw_entry * 1.0005
        qty = 500.0 / fill_entry
        position = {
            "entry_timestamp": 1,
            "raw_entry": raw_entry,
            "fill_entry": fill_entry,
            "qty": qty,
            "fee_in": fill_entry * qty * 0.001,
            "notional": 500.0,
        }
        trade = close_trade(position, "BTCUSDT", "ema_9_21", 2, 101.0, "SIGNAL")
        expected = (trade["fill_exit"] - fill_entry) * qty - trade["fees"]
        self.assertAlmostEqual(trade["net_pnl"], expected, places=10)
        self.assertGreater(trade["slippage_cost"], 0)
        self.assertGreater(trade["fees"], 0)

    def test_signal_arrays_are_aligned_and_boolean(self):
        bars = []
        start = 0
        for i in range(500):
            price = 100.0 + i * 0.01
            bars.append({
                "timestamp": start + i * 1_800_000,
                "open": price, "high": price + 0.2, "low": price - 0.2,
                "close": price + 0.05, "volume": 1000.0 + (i % 7) * 10,
            })
        h4 = []
        for i in range(70):
            price = 100.0 + i * 0.1
            h4.append({
                "timestamp": start + i * 14_400_000,
                "open": price, "high": price + 0.5, "low": price - 0.5,
                "close": price + 0.1, "volume": 10000.0,
            })
        result = signals(bars, h4)
        self.assertEqual(set(result), set(STRATS))
        for strategy in STRATS:
            self.assertEqual(len(result[strategy]["entry"]), len(bars))
            self.assertEqual(len(result[strategy]["exit"]), len(bars))
            self.assertTrue(all(type(x) is bool for x in result[strategy]["entry"]))
            self.assertTrue(all(type(x) is bool for x in result[strategy]["exit"]))

    def test_portfolio_enters_and_exits_on_next_bar_open(self):
        step = 1_800_000
        bars = []
        for i, price in enumerate([100.0, 100.0, 102.0, 101.0]):
            bars.append({
                "timestamp": i * step, "open": price, "high": price + 0.5,
                "low": price - 0.5, "close": price, "volume": 1000.0,
            })
        signals_by_strategy = {
            name: {"entry": [True, False, False, False], "exit": [False, True, False, False]}
            for name in STRATS
        }
        results = backtest({"BTCUSDT": bars}, {"BTCUSDT": signals_by_strategy}, 0, 3 * step)
        for strategy in STRATS:
            trade = results[strategy]["trades"][0]
            self.assertEqual(trade["entry_timestamp"], step)
            self.assertEqual(trade["exit_timestamp"], 2 * step)
            self.assertEqual(trade["exit_type"], "SIGNAL")


if __name__ == "__main__":
    unittest.main()
