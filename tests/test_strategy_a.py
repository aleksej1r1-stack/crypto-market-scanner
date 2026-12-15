import unittest
from strategy_a import calculate_strategy_a_state


DAY = 86_400_000
FOUR_HOURS = 4 * 60 * 60 * 1000


def daily_history():
    return [
        {"close_time": (index + 1) * DAY - 1, "close": 100.0 if index < 239 else 120.0}
        for index in range(240)
    ]


def four_hour_history(closes, *, end_time=None):
    end_time = end_time or daily_history()[-1]["close_time"]
    start = end_time - (len(closes) - 1) * FOUR_HOURS
    return [
        {"close_time": start + index * FOUR_HOURS, "close": close}
        for index, close in enumerate(closes)
    ]


def entry_pattern():
    values = [100.0 + index * 0.01 + (0.2 if index % 2 else -0.2) for index in range(70)]
    values[-2] -= 0.3
    values[-1] += 0.3
    return values


class StrategyAStateTests(unittest.TestCase):
    def test_long_entry_on_latest_closed_candle(self):
        result = calculate_strategy_a_state(
            four_hour_history(entry_pattern()), daily_history()
        )
        self.assertEqual(result["status"], "LONG")
        self.assertTrue(result["available"])

    def test_hold_when_prior_entry_remains_open(self):
        candles = four_hour_history(entry_pattern())
        candles.append({
            "close_time": candles[-1]["close_time"] + FOUR_HOURS,
            "close": candles[-1]["close"] + 0.1,
        })
        result = calculate_strategy_a_state(candles, daily_history())
        self.assertEqual(result["status"], "HOLD")

    def test_exit_on_downward_ma20_ma50_cross(self):
        candles = four_hour_history(entry_pattern())
        for step in range(1, 14):
            candles.append({
                "close_time": candles[-1]["close_time"] + FOUR_HOURS,
                "close": candles[-1]["close"] - 0.12,
            })
        result = calculate_strategy_a_state(candles, daily_history())
        self.assertEqual(result["status"], "EXIT")

    def test_neutral_when_no_entry_or_open_position(self):
        closes = [100.0 + (0.1 if index % 2 else -0.1) for index in range(70)]
        result = calculate_strategy_a_state(
            four_hour_history(closes), daily_history()
        )
        self.assertEqual(result["status"], "NEUTRAL")

    def test_unclosed_four_hour_candle_is_ignored(self):
        closes = entry_pattern()
        candles = four_hour_history(closes)
        candles[-1]["close_time"] += 1
        result = calculate_strategy_a_state(
            candles, daily_history(), now_ms=candles[-2]["close_time"]
        )
        self.assertEqual(result["status"], "NEUTRAL")
        self.assertEqual(result["last_closed_at"], candles[-2]["close_time"])

    def test_insufficient_history_is_neutral_and_unavailable(self):
        result = calculate_strategy_a_state(
            four_hour_history([100.0] * 50), daily_history()[:229]
        )
        self.assertEqual(result["status"], "NEUTRAL")
        self.assertFalse(result["available"])


if __name__ == "__main__":
    unittest.main()
