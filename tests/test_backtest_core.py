import unittest

from backtest_core import Candle, FOUR_HOURS_MS, TradeResult, simulate_trade, summarize_trades, validate_candles


def candles(rows):
    return [
        Candle(i * FOUR_HOURS_MS, *row)
        for i, row in enumerate(rows)
    ]


class HistoricalDataValidationTests(unittest.TestCase):
    def test_accepts_contiguous_4h_candles(self):
        result = validate_candles(candles([
            (100, 105, 95, 102, 10),
            (102, 106, 101, 104, 11),
        ]))
        self.assertEqual(len(result), 2)


    def test_rejects_candles_shifted_off_utc_interval_boundary(self):
        shifted = [
            Candle(60_000, 100, 105, 95, 102, 10),
            Candle(FOUR_HOURS_MS + 60_000, 102, 106, 101, 104, 11),
        ]
        with self.assertRaisesRegex(ValueError, "not aligned"):
            validate_candles(shifted)

    def test_rejects_duplicate_or_out_of_order_timestamps(self):
        rows = candles([(100, 105, 95, 102, 10), (102, 106, 101, 104, 11)])
        with self.assertRaisesRegex(ValueError, "chronological"):
            validate_candles([rows[1], rows[0]])

    def test_rejects_missing_candle_instead_of_silently_filling(self):
        rows = candles([(100, 105, 95, 102, 10), (102, 106, 101, 104, 11)])
        with self.assertRaisesRegex(ValueError, "gap"):
            validate_candles([rows[0], Candle(2 * FOUR_HOURS_MS, 104, 107, 103, 105, 12)])

    def test_rejects_invalid_ohlc(self):
        with self.assertRaisesRegex(ValueError, "high"):
            Candle(0, 100, 99, 95, 101, 1)
            # Explicit construction is checked by validate_candles.
            validate_candles([{"timestamp": 0, "open": 100, "high": 99, "low": 95, "close": 101, "volume": 1}])


class ExecutionSimulationTests(unittest.TestCase):
    def test_enters_on_next_bar_open_not_signal_bar_close(self):
        rows = candles([
            (100, 102, 99, 101, 10),
            (105, 108, 104, 107, 10),
            (107, 109, 106, 108, 10),
        ])
        result = simulate_trade(rows, signal_index=0, side="LONG", stop=95, target=115, quantity=1, fee_bps=0, slippage_bps=0)
        self.assertEqual(result.entry_price, 105)
        self.assertEqual(result.entry_timestamp, FOUR_HOURS_MS)

    def test_stop_wins_when_both_stop_and_target_touch_same_ohlc_bar(self):
        rows = candles([
            (100, 102, 99, 101, 10),
            (100, 116, 94, 105, 10),
        ])
        result = simulate_trade(rows, signal_index=0, side="LONG", stop=95, target=115, quantity=1, fee_bps=0, slippage_bps=0)
        self.assertEqual(result.exit_reason, "STOP_AMBIGUOUS")
        self.assertEqual(result.exit_price, 95)

    def test_gap_through_long_stop_fills_at_worse_open(self):
        rows = candles([
            (100, 102, 99, 101, 10),
            (100, 103, 98, 101, 10),
            (90, 94, 88, 92, 10),
        ])
        result = simulate_trade(rows, signal_index=0, side="LONG", stop=95, target=115, quantity=1, fee_bps=0, slippage_bps=0)
        self.assertEqual(result.exit_reason, "STOP_GAP")
        self.assertEqual(result.exit_price, 90)

    def test_fees_and_slippage_reduce_long_result(self):
        rows = candles([
            (100, 102, 99, 101, 10),
            (100, 116, 99, 114, 10),
        ])
        free = simulate_trade(rows, signal_index=0, side="LONG", stop=95, target=115, quantity=1, fee_bps=0, slippage_bps=0)
        costly = simulate_trade(rows, signal_index=0, side="LONG", stop=95, target=115, quantity=1, fee_bps=10, slippage_bps=5)
        self.assertLess(costly.net_pnl, free.net_pnl)
        self.assertGreater(costly.fees, 0)

    def test_short_trade_uses_directionally_correct_stop(self):
        rows = candles([
            (100, 102, 99, 101, 10),
            (100, 103, 94, 96, 10),
        ])
        result = simulate_trade(rows, signal_index=0, side="SHORT", stop=105, target=95, quantity=1, fee_bps=0, slippage_bps=0)
        self.assertEqual(result.exit_reason, "TARGET")
        self.assertEqual(result.exit_price, 95)


    def test_drawdown_uses_explicit_starting_equity(self):
        trades = [
            TradeResult("LONG", 1, 2, 100, 110, 1, "TARGET", 10, 0, 100, 1),
            TradeResult("SHORT", 3, 4, 100, 110, 1, "STOP", -10, 0, -200, -2),
        ]
        summary = summarize_trades(trades, initial_equity=1000)
        self.assertAlmostEqual(summary["max_drawdown_pct"], (200 / 1100) * 100)
        self.assertEqual(summary["ending_equity"], 900)
        self.assertEqual(summary["profit_factor"], 0.5)

    def test_summary_rejects_invalid_starting_equity(self):
        with self.assertRaisesRegex(ValueError, "initial_equity"):
            summarize_trades([], initial_equity=0)

    def test_summary_reports_empty_and_nonempty_samples(self):
        self.assertEqual(summarize_trades([])["trade_count"], 0)
        rows = candles([
            (100, 102, 99, 101, 10),
            (100, 116, 99, 114, 10),
        ])
        trade = simulate_trade(rows, signal_index=0, side="LONG", stop=95, target=115, quantity=1, fee_bps=0, slippage_bps=0)
        summary = summarize_trades([trade])
        self.assertEqual(summary["trade_count"], 1)
        self.assertEqual(summary["win_rate_pct"], 100)


if __name__ == "__main__":
    unittest.main()
