import time
import unittest

from scanner import _oi_history_changes, build_signals


def btc_asset(close, signal_close, ma20, ma50):
    return {
        "symbol": "BTC",
        "spot": {
            "close": close,
            "signal_close": signal_close,
            "ma20": ma20,
            "ma50": ma50,
        },
    }


def alt_asset(symbol, close, signal_close, ma20, ma50, rsi_value, relative):
    return {
        "symbol": symbol,
        "spot": {
            "close": close,
            "signal_close": signal_close,
            "ma20": ma20,
            "ma50": ma50,
            "rsi": rsi_value,
            "vol_ratio": 1.3,
            "atr14": 2.0,
            "relative_btc_20": relative,
            "support": 105.0 if relative > 0 else 85.0,
            "resistance": 115.0 if relative > 0 else 95.0,
        },
    }


class FourHourSignalTests(unittest.TestCase):
    def test_long_candidate_has_valid_stop_target_and_reward_risk(self):
        assets = [
            btc_asset(110.0, 110.0, 100.0, 95.0),
            alt_asset("TEST", 108.5, 108.0, 106.5, 104.0, 60.0, 2.0),
        ]

        signals = build_signals(assets, 5.0)

        self.assertEqual(len(signals), 1)
        signal = signals[0]
        self.assertEqual(signal["side"], "LONG")
        self.assertEqual(signal["score"], 100)
        self.assertLess(signal["stop"], signal["entry"])
        self.assertGreater(signal["target"], signal["entry"])
        self.assertGreaterEqual(signal["rr"], 1.5)

    def test_short_candidate_has_valid_stop_target_and_reward_risk(self):
        assets = [
            btc_asset(90.0, 90.0, 100.0, 105.0),
            alt_asset("TEST", 91.5, 92.0, 94.0, 96.0, 40.0, -2.0),
        ]

        signals = build_signals(assets, -5.0)

        self.assertEqual(len(signals), 1)
        signal = signals[0]
        self.assertEqual(signal["side"], "SHORT")
        self.assertEqual(signal["score"], 100)
        self.assertGreater(signal["stop"], signal["entry"])
        self.assertLess(signal["target"], signal["entry"])
        self.assertGreaterEqual(signal["rr"], 1.5)

    def test_rejects_candidate_when_live_price_drift_is_too_large(self):
        assets = [
            btc_asset(110.0, 110.0, 100.0, 95.0),
            alt_asset("TEST", 110.5, 108.0, 106.5, 104.0, 60.0, 2.0),
        ]

        self.assertEqual(build_signals(assets, 5.0), [])

    def test_requires_bitcoin_context(self):
        self.assertEqual(build_signals([], 0.0), [])


class OpenInterestHistoryTests(unittest.TestCase):
    def test_calculates_timestamp_aligned_changes(self):
        latest = int(time.time() * 1000) - 5 * 60 * 1000
        rows = [
            {"timestamp": latest - 24 * 60 * 60 * 1000, "sumOpenInterest": "90"},
            {"timestamp": latest - 4 * 60 * 60 * 1000, "sumOpenInterest": "98"},
            {"timestamp": latest - 60 * 60 * 1000, "sumOpenInterest": "100"},
            {"timestamp": latest, "sumOpenInterest": "102"},
        ]

        result = _oi_history_changes(
            rows, "Test Futures", ("sumOpenInterest",), ("timestamp",)
        )

        self.assertIsNotNone(result)
        self.assertAlmostEqual(result["1h"], 2.0)
        self.assertAlmostEqual(result["4h"], (102 / 98 - 1) * 100)
        self.assertAlmostEqual(result["24h"], (102 / 90 - 1) * 100)
        self.assertEqual(result["unit"], "base_coin")

    def test_rejects_stale_open_interest_history(self):
        stale = int(time.time() * 1000) - 3 * 60 * 60 * 1000
        rows = [
            {"timestamp": stale - 60 * 60 * 1000, "sumOpenInterest": "100"},
            {"timestamp": stale, "sumOpenInterest": "101"},
        ]

        result = _oi_history_changes(
            rows, "Test Futures", ("sumOpenInterest",), ("timestamp",)
        )

        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
