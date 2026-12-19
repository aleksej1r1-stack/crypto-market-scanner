import json
import tempfile
import unittest
from pathlib import Path

from signal_history import update_signal_history
from strategy_statistics import build_strategy_statistics


class SignalHistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "signal-history.json"

    def tearDown(self):
        self.temp.cleanup()

    def test_completed_and_active_positions_are_rendered_from_statistics_replay(self):
        rows, base = [], 1_800_000_000_000
        for index, price in enumerate((100.0, 100.0, 110.0, 105.0, 120.0)):
            opened = base + index * 1_000
            rows.append({"open_time": opened, "close_time": opened + 999,
                         "open": price, "high": price + 1, "low": price - 1, "close": price})
        completed = build_strategy_statistics(
            "medium_term", {"BTC": rows},
            {"BTC": {"available": True, "signal_history": [
                {"time": rows[0]["close_time"], "price": 100.0, "side": "LONG"},
                {"time": rows[2]["close_time"], "price": 110.0, "side": "EXIT"}]}},
            as_of_ms=base + 10_000, strategy_version="test-v1", interval="4h")
        active = build_strategy_statistics(
            "swing", {"ETH": rows},
            {"ETH": {"available": True, "signal_history": [
                {"time": rows[0]["close_time"], "price": 100.0, "side": "LONG"}]}},
            as_of_ms=base + 10_000, strategy_version="test-v1", interval="1d")
        history = update_signal_history({
            "strategyA": {"statistics": completed},
            "swing": {"statistics": active},
        }, self.path)
        medium = [x for x in history if x["strategy_id"] == "medium_term"]
        self.assertEqual(len(completed["trade_history"]), completed["windows"]["365"]["trade_count"])
        self.assertEqual({x["side"] for x in medium}, {"LONG", "EXIT"})
        self.assertTrue(all(x["status"] == "completed" for x in medium))
        self.assertEqual(next(x for x in medium if x["side"] == "LONG")["signal_price"], 100.0)
        self.assertEqual(next(x for x in medium if x["side"] == "EXIT")["signal_price"], 110.0)
        self.assertEqual(active["windows"]["365"]["trade_count"], 0)
        self.assertEqual(active["open_position_count"], 1)
        active_rows = [x for x in history if x["strategy_id"] == "swing"]
        self.assertEqual({x["side"] for x in active_rows}, {"LONG", "HOLD"})
        self.assertTrue(all(x["status"] == "active" for x in active_rows))

    def test_repeated_refreshes_update_hold_without_duplicates(self):
        rows, base = [], 1_800_000_000_000
        for index, price in enumerate((100.0, 100.0, 101.0, 102.0)):
            opened = base + index * 1_000
            rows.append({"open_time": opened, "close_time": opened + 999,
                         "open": price, "high": price + 1, "low": price - 1, "close": price})
        stats = build_strategy_statistics(
            "medium_term", {"BTC": rows},
            {"BTC": {"available": True, "signal_history": [
                {"time": rows[0]["close_time"], "price": 100.0, "side": "LONG"}]}},
            as_of_ms=base + 10_000, strategy_version="test-v1", interval="4h")
        payload = {"strategyA": {"statistics": stats}}
        first = update_signal_history(payload, self.path)
        second = update_signal_history(payload, self.path)
        self.assertEqual(len(first), len(second))
        self.assertEqual(len({x["id"] for x in second}), len(second))
        self.assertEqual(len([x for x in second if x["side"] == "HOLD"]), 1)

    def test_old_records_survive_when_current_strategy_is_unavailable(self):
        payload = {"strategyA": {"statistics": {
            "trade_history": [{
                "symbol": "BTC", "signal_timestamp": 1_800_000_000_000,
                "signal_price": 100, "exit_signal_timestamp": 1_800_000_100_000,
                "exit_signal_price": 105}], "open_positions": []}}}
        first = update_signal_history(payload, self.path)
        second = update_signal_history({}, self.path)
        self.assertEqual(first, second)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), second)

    def test_strategies_keep_independent_timeframes(self):
        position = {"symbol": "BTC", "signal_timestamp": 1_800_000_000_000,
                    "signal_price": 100, "mark_timestamp": 1_800_000_100_000,
                    "mark_price": 101}
        history = update_signal_history({
            "strategyA": {"statistics": {"trade_history": [], "open_positions": [position]}},
            "swing": {"statistics": {"trade_history": [], "open_positions": [position]}},
            "scalping": {"statistics": {"trade_history": [], "open_positions": [position]}},
        }, self.path)
        self.assertEqual({(x["strategy_id"], x["timeframe"]) for x in history},
                         {("medium_term", "4h"), ("swing", "1d"), ("scalping", "30m")})


if __name__ == "__main__":
    unittest.main()
