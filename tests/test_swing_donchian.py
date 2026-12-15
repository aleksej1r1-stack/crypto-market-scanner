import unittest

from swing_donchian import calculate_swing_state

DAY = 86_400_000


def candle(index, close=100.0, high=101.0, low=99.0):
    return {"close_time": (index + 1) * DAY - 1, "close": close, "high": high, "low": low}


def flat_history(count=200):
    return [candle(i) for i in range(count)]


class DonchianSwingTests(unittest.TestCase):
    def test_requires_200_closed_daily_candles(self):
        result = calculate_swing_state(flat_history(199))
        self.assertFalse(result["available"])
        self.assertEqual(result["status"], "NEUTRAL")

    def test_long_requires_close_above_prior_55_high_and_sma200(self):
        rows = flat_history(200)
        rows.append(candle(200, close=102.0, high=103.0, low=101.0))
        result = calculate_swing_state(rows)
        self.assertTrue(result["available"])
        self.assertEqual(result["status"], "LONG")
        self.assertAlmostEqual(result["sma200"], 100.01)
        self.assertEqual(result["donchian55_high"], 101.0)

    def test_open_position_becomes_hold_on_following_daily_candle(self):
        rows = flat_history(200)
        rows.append(candle(200, close=102.0, high=103.0, low=101.0))
        rows.append(candle(201, close=102.0, high=103.0, low=101.5))
        result = calculate_swing_state(rows)
        self.assertEqual(result["status"], "HOLD")

    def test_exit_uses_lowest_low_of_previous_20_bars(self):
        rows = flat_history(200)
        rows.append(candle(200, close=102.0, high=103.0, low=100.5))
        for index in range(201, 221):
            rows.append(candle(index, close=101.0, high=102.0, low=100.5))
        rows.append(candle(221, close=100.0, high=101.0, low=90.0))
        result = calculate_swing_state(rows)
        self.assertEqual(result["status"], "EXIT")
        self.assertEqual(result["donchian20_low"], 100.5)

    def test_current_candle_is_excluded_from_both_donchian_bands(self):
        rows = flat_history(200)
        rows.append(candle(200, close=102.0, high=103.0, low=101.0))
        rows.append(candle(201, close=102.0, high=150.0, low=1.0))
        result = calculate_swing_state(rows)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["donchian55_high"], 103.0)
        self.assertEqual(result["donchian20_low"], 99.0)

    def test_unclosed_future_candle_is_ignored(self):
        rows = flat_history(200)
        latest = candle(200, close=102.0, high=103.0, low=101.0)
        latest["close_time"] += DAY
        rows.append(latest)
        result = calculate_swing_state(rows, now_ms=200 * DAY - 1)
        self.assertEqual(result["status"], "NEUTRAL")
        self.assertEqual(result["history_1d"], 200)

    def test_duplicate_timestamps_are_deduplicated(self):
        rows = flat_history(200)
        rows.append(dict(rows[-1]))
        result = calculate_swing_state(rows)
        self.assertEqual(result["history_1d"], 200)

    def test_entry_not_triggered_below_sma200(self):
        rows = flat_history(199)
        rows.append(candle(199, close=99.0, high=102.0, low=98.0))
        result = calculate_swing_state(rows)
        self.assertEqual(result["status"], "NEUTRAL")

    def test_neutral_without_breakout(self):
        self.assertEqual(calculate_swing_state(flat_history(220))["status"], "NEUTRAL")


if __name__ == "__main__":
    unittest.main()
