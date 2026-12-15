import unittest
from datetime import datetime, timezone

import numpy as np

from research import top20_strategy_backtest as task
from research import binance_top100_daily_backtest as base


class Top20IndicatorTests(unittest.TestCase):
    def test_exactly_twenty_preregistered_strategies(self):
        self.assertEqual(len(task.RULES), 20)
        self.assertIn("donchian20_sma200_4h", task.RULES)
        self.assertIn("bollinger_reversal_20_2", task.RULES)

    def test_sma_warmup_and_values(self):
        self.assertEqual(task.sma([1, 2, 3, 4], 3), [None, None, 2.0, 3.0])

    def test_ema_standard_seed(self):
        values = task.ema([1, 2, 3, 4, 5], 3)
        self.assertIsNone(values[1])
        self.assertEqual(values[2], 2.0)
        self.assertAlmostEqual(values[3], 3.0)
        self.assertAlmostEqual(values[4], 4.0)

    def test_crosses_use_only_current_and_previous_closed_values(self):
        self.assertTrue(task.cross_up([1.0, 3.0], [2.0, 2.0], 1))
        self.assertTrue(task.cross_down([3.0, 1.0], [2.0, 2.0], 1))
        self.assertFalse(task.cross_up([1.0, 2.0], [2.0, 2.0], 1))

    def test_donchian_window_excludes_current_bar(self):
        values = list(range(1, 22))
        prior = task.roll_extreme(values, 20, "max")
        self.assertEqual(prior[20], 20)
        values[20] = 10000
        self.assertEqual(task.roll_extreme(values, 20, "max")[20], 20)

    def test_bollinger_uses_population_standard_deviation(self):
        mid, upper, lower = task.bollinger([1.0] * 20, 20, 2)
        self.assertEqual(mid[-1], 1.0)
        self.assertEqual(upper[-1], 1.0)
        self.assertEqual(lower[-1], 1.0)

    def test_daily_and_weekly_bars_require_complete_utc_periods(self):
        monday = int(datetime(2026, 1, 5, tzinfo=timezone.utc).timestamp() * 1000)
        rows = []
        for i in range(7 * 6):
            ts = monday + i * task.BAR
            px = 100 + i
            rows.append((ts, px, px + 1, px - 1, px + 0.5, 10.0, 1000.0, 5))
        days = task.aggregate(rows, task.DAY)
        weeks = task.aggregate(rows, task.WEEK)
        self.assertEqual(len(days), 7)
        self.assertEqual(len(weeks), 1)
        self.assertEqual(weeks[0]["start"], monday)
        self.assertEqual(weeks[0]["end"], monday + task.WEEK)

    def test_weekly_aggregation_uses_monday_utc_boundary(self):
        monday = int(datetime(2026, 1, 5, tzinfo=timezone.utc).timestamp() * 1000)
        rows = [(monday + i * task.BAR, 1, 2, 0.5, 1.5, 1, 10, 1) for i in range(42)]
        week = task.aggregate(rows, task.WEEK)[0]
        self.assertEqual(datetime.fromtimestamp(week["start"] / 1000, timezone.utc).weekday(), 0)


class Top20PortfolioTests(unittest.TestCase):
    def make_prepared(self, symbols, n=5):
        prepared = {}
        for symbol in symbols:
            prepared[symbol] = {
                "seed_eligible": True, "seed_volume24": 10_000_000.0,
                "valid": np.ones(n, dtype=bool),
                "eligible": np.ones(n, dtype=bool),
                "volume24": np.full(n, 10_000_000.0),
                "open": np.full(n, 100.0), "high": np.full(n, 101.0),
                "low": np.full(n, 99.0), "close": np.full(n, 100.0),
            }
        return prepared

    def test_strategy_signal_view_selects_named_arrays_for_shared_engine(self):
        timeline = [int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000) + i * task.BAR for i in range(5)]
        prepared = self.make_prepared(["AAAUSDT"])
        entry = np.zeros(5, dtype=bool); entry[0] = True
        exit_ = np.zeros(5, dtype=bool)
        nested = {"AAAUSDT": ({"strategy_x": entry, "strategy_y": np.zeros(5, dtype=bool)},
                              {"strategy_x": exit_, "strategy_y": np.zeros(5, dtype=bool)})}
        selected = task.strategy_signal_view(nested, "strategy_x")
        self.assertIs(selected["AAAUSDT"][0], entry)
        self.assertIs(selected["AAAUSDT"][1], exit_)
        entries, _, _ = task.build_events(timeline, prepared, selected)
        self.assertIn("AAAUSDT", entries[1])

    def test_signal_at_close_fills_next_bar_open(self):
        timeline = [int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000) + i * task.BAR for i in range(5)]
        prepared = self.make_prepared(["AAAUSDT"])
        entry = np.zeros(5, dtype=bool); entry[0] = True
        exit_ = np.zeros(5, dtype=bool)
        entries, exits, _ = task.build_events(timeline, prepared, {"AAAUSDT": (entry, exit_)})
        self.assertNotIn("AAAUSDT", entries.get(0, []))
        self.assertIn("AAAUSDT", entries.get(1, []))

    def test_maximum_fifteen_positions_and_deterministic_tie_break(self):
        timeline = [int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000) + i * task.BAR for i in range(4)]
        symbols = [f"A{i:02d}USDT" for i in range(17)]
        prepared = self.make_prepared(symbols, 4)
        signals = {}
        for sym in symbols:
            entry = np.zeros(4, dtype=bool); entry[0] = True
            signals[sym] = (entry, np.zeros(4, dtype=bool))
        entries, _, _ = task.build_events(timeline, prepared, signals)
        self.assertEqual(len(entries[1]), base.MAX_POSITIONS)
        self.assertEqual(entries[1], sorted(symbols)[:15])

    def test_one_open_position_per_symbol(self):
        timeline = [int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000) + i * task.BAR for i in range(6)]
        prepared = self.make_prepared(["AAAUSDT"], 6)
        entry = np.ones(6, dtype=bool)
        exit_ = np.zeros(6, dtype=bool); exit_[2] = True
        entries, exits, _ = task.build_events(timeline, prepared, {"AAAUSDT": (entry, exit_)})
        self.assertEqual(entries[1], ["AAAUSDT"])
        self.assertNotIn("AAAUSDT", entries.get(2, []))
        self.assertIn("AAAUSDT", exits.get(3, []))
        self.assertIn("AAAUSDT", entries.get(4, []))

    def test_no_future_bar_is_used_for_universe_or_signal_arrays(self):
        timeline = [int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000) + i * task.BAR for i in range(5)]
        prepared = self.make_prepared(["AAAUSDT"], 5)
        entry = np.zeros(5, dtype=bool); entry[2] = True
        entries, _, _ = task.build_events(timeline, prepared, {"AAAUSDT": (entry, np.zeros(5, dtype=bool))})
        self.assertNotIn("AAAUSDT", entries.get(2, []))
        self.assertIn("AAAUSDT", entries.get(3, []))


if __name__ == "__main__":
    unittest.main()
