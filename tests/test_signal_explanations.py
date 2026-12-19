import unittest

from strategy_a import calculate_strategy_a_state
from swing_donchian import calculate_swing_state
from scalping_donchian import calculate_scalping_state

DAY = 86_400_000
HOUR = 60 * 60 * 1000
HALF_HOUR = HOUR // 2

def medium_daily():
    return [{"close_time": (i + 1) * DAY - 1, "close": 100.0 if i < 239 else 120.0} for i in range(240)]

def medium_entry_pattern():
    values = [100.0 + i * 0.01 + (0.2 if i % 2 else -0.2) for i in range(70)]
    values[-2] -= 0.3
    values[-1] += 0.3
    return values

def medium_four_hour(closes):
    end = medium_daily()[-1]["close_time"]
    start = end - (len(closes) - 1) * 4 * HOUR
    return [{"close_time": start + i * 4 * HOUR, "close": value} for i, value in enumerate(closes)]

def daily_bar(i, close=100.0, high=101.0, low=99.0):
    return {"close_time": (i + 1) * DAY - 1, "close": close, "high": high, "low": low}

def scalping_bar(stamp, close=100.0, high=101.0, low=99.0):
    return {"open_time": stamp - HALF_HOUR + 1, "close_time": stamp, "open": close, "close": close,
            "high": high, "low": low, "volume": 10.0}

class SignalExplanationTests(unittest.TestCase):
    def test_medium_term_explanation_uses_latest_closed_4h_candle_and_rule_values(self):
        closes = medium_entry_pattern()
        result = calculate_strategy_a_state(medium_four_hour(closes), medium_daily())
        explanation = result["explanation"]
        self.assertEqual(result["status"], "LONG")
        self.assertEqual(explanation["timeframe"], "4h")
        self.assertEqual(explanation["candle_close"], closes[-1])
        self.assertEqual(explanation["candle_close_time"], result["last_closed_at"])
        self.assertEqual(len(explanation["conditions"]), 7)
        self.assertTrue(all(item["passed"] for item in explanation["conditions"][:6]))

    def test_swing_explanation_contains_donchian_and_sma200_values(self):
        rows = [daily_bar(i) for i in range(200)]
        rows.append(daily_bar(200, close=102.0, high=103.0, low=101.0))
        result = calculate_swing_state(rows)
        explanation = result["explanation"]
        self.assertEqual(result["status"], "LONG")
        self.assertEqual(explanation["timeframe"], "1d")
        self.assertEqual(explanation["candle_close"], 102.0)
        self.assertTrue(explanation["conditions"][0]["passed"])
        self.assertTrue(explanation["conditions"][1]["passed"])
        self.assertFalse(explanation["conditions"][2]["passed"])

    def test_scalping_explanation_separates_closed_candle_from_live_price(self):
        candles = [scalping_bar(200 * 4 * HOUR + (i + 1) * HALF_HOUR - 1) for i in range(56)]
        candles[-1] = scalping_bar(candles[-1]["close_time"], 102.0, 103.0, 101.0)
        four_hour = [{"close_time": (i + 1) * 4 * HOUR - 1, "close": 100.0,
                      "high": 101.0, "low": 99.0} for i in range(200)]
        result = calculate_scalping_state(candles, four_hour, current_price=102.5, now_ms=10_000_000_000)
        self.assertTrue(result["available"], f"Scalping history unavailable: {result}")
        self.assertEqual(result["history_30m"], 56)
        self.assertEqual(result["history_4h"], 200)
        explanation = result["explanation"]
        self.assertEqual(result["status"], "LONG")
        self.assertEqual(explanation["timeframe"], "30m")
        self.assertEqual(explanation["candle_close"], 102.0)
        self.assertEqual(result["current_price"], 102.5)
        self.assertNotEqual(explanation["candle_close"], result["current_price"])
        self.assertTrue(explanation["conditions"][0]["passed"])
        self.assertTrue(explanation["conditions"][1]["passed"])

    def test_unclosed_candle_is_not_used_in_explanation(self):
        candles = [scalping_bar(200 * 4 * HOUR + (i + 1) * HALF_HOUR - 1) for i in range(56)]
        candles[-1] = scalping_bar(candles[-1]["close_time"], 102.0, 103.0, 101.0)
        unclosed = scalping_bar(candles[-1]["close_time"] + HALF_HOUR, 150.0, 151.0, 149.0)
        four_hour = [{"close_time": (i + 1) * 4 * HOUR - 1, "close": 100.0,
                      "high": 101.0, "low": 99.0} for i in range(200)]
        result = calculate_scalping_state(candles + [unclosed], four_hour,
                                          now_ms=candles[-1]["close_time"])
        self.assertEqual(result["explanation"]["candle_close_time"], candles[-1]["close_time"])
        self.assertEqual(result["explanation"]["candle_close"], 102.0)

if __name__ == "__main__":
    unittest.main()
