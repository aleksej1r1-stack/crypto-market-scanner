import unittest
from datetime import datetime, timezone

from strategy_statistics import _summarize, build_strategy_statistics


def stamp(value):
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000)


class StrategyStatisticsTests(unittest.TestCase):
    def setUp(self):
        self.as_of = stamp("2026-12-19T12:00:00+00:00")
        self.base = stamp("2026-12-18T00:00:00+00:00")

    def candles(self):
        rows = []
        for index, price in enumerate((100.0, 100.0, 110.0, 105.0, 120.0)):
            open_time = self.base + index * 1_000
            rows.append({
                "open_time": open_time, "close_time": open_time + 999,
                "open": price, "high": price + 1, "low": price - 1,
                "close": price,
            })
        return rows

    def build(self, events, rows=None):
        return build_strategy_statistics(
            "medium_term", {"BTC": rows or self.candles()},
            {"BTC": {"available": True, "signal_history": events}},
            as_of_ms=self.as_of, strategy_version="test-v1", interval="4h",
        )

    def test_next_bar_open_and_two_sided_fees(self):
        rows = self.candles()
        result = self.build([
            {"time": rows[0]["close_time"], "side": "LONG"},
            {"time": rows[2]["close_time"], "side": "EXIT"},
        ], rows)
        window = result["windows"]["365"]
        self.assertEqual(window["trade_count"], 1)
        self.assertEqual(window["gross_pnl_usdt"], 50.0)
        self.assertAlmostEqual(window["fees_usdt"], 2.05)
        self.assertAlmostEqual(window["net_pnl_usdt"], 47.95)
        self.assertAlmostEqual(window["win_rate_pct"], 100.0)

    def test_open_position_is_separate_from_completed_metrics(self):
        rows = self.candles()
        result = self.build([{"time": rows[0]["close_time"], "side": "LONG"}], rows)
        window = result["windows"]["365"]
        self.assertEqual(window["trade_count"], 0)
        self.assertIsNone(window["win_rate_pct"])
        self.assertEqual(window["open_position_count"], 1)
        self.assertNotEqual(window["open_unrealized_net_pnl_usdt_est"], 0)

    def test_signal_without_contiguous_next_bar_is_not_filled(self):
        rows = self.candles()
        rows[1]["open_time"] += 10
        rows[1]["close_time"] += 10
        result = self.build([{"time": rows[0]["close_time"], "side": "LONG"}], rows)
        self.assertEqual(result["open_position_count"], 0)
        self.assertEqual(result["windows"]["365"]["trade_count"], 0)

    def test_future_candles_are_excluded(self):
        rows = self.candles()
        future = dict(rows[-1])
        future["open_time"] = self.as_of + 1
        future["close_time"] = self.as_of + 1000
        rows.append(future)
        result = self.build([], rows)
        self.assertEqual(result["history_end"], datetime.fromtimestamp(
            self.as_of / 1000, timezone.utc).isoformat())
        self.assertEqual(result["open_position_count"], 0)

    def test_profit_factor_is_not_infinite_when_no_losses(self):
        rows = self.candles()
        result = self.build([
            {"time": rows[0]["close_time"], "side": "LONG"},
            {"time": rows[2]["close_time"], "side": "EXIT"},
        ], rows)
        self.assertEqual(result["windows"]["365"]["profit_factor"], "∞")

    def test_profit_factor_is_unavailable_for_only_zero_net_trades(self):
        trade = {
            "symbol": "BTC",
            "exit_timestamp": self.base + 4_000,
            "gross_pnl_usdt": 2.0,
            "fees_usdt": 2.0,
            "net_pnl_usdt": 0.0,
            "notional_usdt": 1_000.0,
        }
        summary = _summarize(
            [trade], [], start_ms=self.base, end_ms=self.as_of, skipped=0,
        )
        self.assertEqual(summary["win_rate_pct"], 0.0)
        self.assertIsNone(summary["profit_factor"])

    def test_empty_window_is_not_reported_as_zero_performance(self):
        result = self.build([])
        window = result["windows"]["30"]
        self.assertEqual(window["trade_count"], 0)
        self.assertIsNone(window["net_pnl_usdt"])
        self.assertIsNone(window["max_drawdown_pct"])


    def test_per_coin_windows_are_independent_and_do_not_mix_results(self):
        winning_rows = self.candles()
        losing_rows = []
        for index, price in enumerate((100.0, 100.0, 90.0, 85.0, 80.0)):
            open_time = self.base + index * 1_000
            losing_rows.append({
                "open_time": open_time, "close_time": open_time + 999,
                "open": price, "high": price + 1, "low": price - 1,
                "close": price,
            })
        result = build_strategy_statistics(
            "swing",
            {"BTC": winning_rows, "ETH": losing_rows},
            {
                "BTC": {"available": True, "signal_history": [
                    {"time": winning_rows[0]["close_time"], "side": "LONG"},
                    {"time": winning_rows[2]["close_time"], "side": "EXIT"},
                ]},
                "ETH": {"available": True, "signal_history": [
                    {"time": losing_rows[0]["close_time"], "side": "LONG"},
                    {"time": losing_rows[2]["close_time"], "side": "EXIT"},
                ]},
            },
            as_of_ms=self.as_of, strategy_version="test-v1", interval="1d",
        )
        self.assertEqual(set(result["by_symbol"]), {"BTC", "ETH"})
        for symbol in ("BTC", "ETH"):
            self.assertEqual(set(result["by_symbol"][symbol]["windows"]), {"30", "90", "365"})
        btc = result["by_symbol"]["BTC"]["windows"]["365"]
        eth = result["by_symbol"]["ETH"]["windows"]["365"]
        self.assertEqual(btc["trade_count"], 1)
        self.assertEqual(btc["win_rate_pct"], 100.0)
        self.assertEqual(btc["profit_factor"], "∞")
        self.assertEqual(eth["trade_count"], 1)
        self.assertEqual(eth["win_rate_pct"], 0.0)
        self.assertEqual(eth["profit_factor"], 0.0)
        self.assertNotEqual(btc["net_pnl_usdt"], eth["net_pnl_usdt"])

    def test_open_positions_are_listed_only_under_their_coin(self):
        rows = self.candles()
        result = build_strategy_statistics(
            "medium_term",
            {"BTC": rows, "ETH": rows},
            {
                "BTC": {"available": True, "signal_history": [
                    {"time": rows[0]["close_time"], "side": "LONG"},
                ]},
                "ETH": {"available": True, "signal_history": []},
            },
            as_of_ms=self.as_of, strategy_version="test-v1", interval="4h",
        )
        btc = result["by_symbol"]["BTC"]["windows"]["90"]
        eth = result["by_symbol"]["ETH"]["windows"]["90"]
        self.assertEqual(btc["open_position_count"], 1)
        self.assertEqual([p["symbol"] for p in btc["open_positions"]], ["BTC"])
        self.assertEqual(eth["open_position_count"], 0)
        self.assertEqual(eth["open_positions"], [])

    def test_insufficient_coin_history_is_not_renderable_as_zero_performance(self):
        result = build_strategy_statistics(
            "scalping",
            {"BTC": self.candles(), "SOL": []},
            {
                "BTC": {"available": True, "signal_history": []},
                "SOL": {"available": False, "signal_history": []},
            },
            as_of_ms=self.as_of, strategy_version="test-v1", interval="30m",
        )
        self.assertFalse(result["by_symbol"]["SOL"]["available"])
        self.assertEqual(result["by_symbol"]["SOL"]["windows"], {})
        self.assertTrue(result["by_symbol"]["BTC"]["available"])
        self.assertEqual(result["by_symbol"]["BTC"]["windows"]["30"]["trade_count"], 0)


if __name__ == "__main__":
    unittest.main()
