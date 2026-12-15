import copy
import unittest
from datetime import datetime, timedelta, timezone

from tests.test_futures_fallbacks import valid_market_payload
from validate_market_data import validate_market_data


class Task007MarketValidationTests(unittest.TestCase):
    def setUp(self):
        self.data = valid_market_payload()
        self.now = datetime.fromisoformat(self.data["generatedAt"])

    def test_accepts_closed_4h_history_and_fresh_ai_brief(self):
        ai = {"generatedAt": self.now.isoformat(), "commentary": "Market summary"}
        result = validate_market_data(self.data, now=self.now, ai_market=ai)
        self.assertEqual(result["assets"], 15)
        self.assertLessEqual(result["ai_brief_age_seconds"], 0.1)

    def test_rejects_4h_gap_and_duplicate_candle_timestamps(self):
        data = copy.deepcopy(self.data)
        previous = datetime.fromisoformat(data["assets"][0]["spot"]["timestamps"][-2])
        latest = previous + timedelta(hours=5)
        data["assets"][0]["spot"]["timestamps"][-1] = latest.isoformat()
        data["assets"][0]["spot"]["candle_close"] = latest.isoformat()
        with self.assertRaisesRegex(ValueError, "4H gap"):
            validate_market_data(data, now=self.now)

        data = copy.deepcopy(self.data)
        duplicate = data["assets"][0]["spot"]["timestamps"][-2]
        data["assets"][0]["spot"]["timestamps"][-1] = duplicate
        data["assets"][0]["spot"]["candle_close"] = duplicate
        with self.assertRaisesRegex(ValueError, "duplicate or out-of-order"):
            validate_market_data(data, now=self.now)

    def test_rejects_stale_candle_close_and_mismatched_candle_close(self):
        data = copy.deepcopy(self.data)
        old = datetime.fromisoformat(data["assets"][0]["spot"]["candle_close"]) - timedelta(hours=5)
        data["assets"][0]["spot"]["timestamps"] = [
            (old - timedelta(hours=4)).isoformat(), old.isoformat()
        ]
        data["assets"][0]["spot"]["candle_close"] = old.isoformat()
        with self.assertRaisesRegex(ValueError, "candle_close is stale"):
            validate_market_data(data, now=self.now)

        data = copy.deepcopy(self.data)
        data["assets"][0]["spot"]["candle_close"] = (
            datetime.fromisoformat(data["assets"][0]["spot"]["candle_close"]) - timedelta(minutes=1)
        ).isoformat()
        with self.assertRaisesRegex(ValueError, "must match"):
            validate_market_data(data, now=self.now)

    def test_validates_signal_schema_and_price_geometry(self):
        data = copy.deepcopy(self.data)
        data["signals"] = [{
            "symbol": "TAO", "side": "LONG", "score": 80,
            "entry": 100, "stop": 95, "target": 110, "rr": 2,
        }]
        self.assertEqual(len(validate_market_data(data, now=self.now)["assets"]), 15)
        data["signals"][0]["stop"] = 105
        with self.assertRaisesRegex(ValueError, "LONG price geometry"):
            validate_market_data(data, now=self.now)

    def test_validates_top100_flow_market_data_and_ai_freshness(self):
        data = copy.deepcopy(self.data)
        data["top100Flow"]["updatedAt"] = (self.now - timedelta(hours=3)).isoformat()
        with self.assertRaisesRegex(ValueError, "top100Flow.updatedAt is stale"):
            validate_market_data(data, now=self.now)

        data = copy.deepcopy(self.data)
        data["marketData"] = {"UNKNOWN": {"market_cap": 100}}
        with self.assertRaisesRegex(ValueError, "marketData"):
            validate_market_data(data, now=self.now)

        ai = {"generatedAt": (self.now - timedelta(hours=7)).isoformat()}
        with self.assertRaisesRegex(ValueError, "AI brief is stale"):
            validate_market_data(self.data, now=self.now, ai_market=ai)


if __name__ == "__main__":
    unittest.main()
