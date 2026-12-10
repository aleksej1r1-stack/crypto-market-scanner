import csv
import tempfile
import unittest
from pathlib import Path
import json

from historical_data import dataset_metadata, fetch_binance_4h, fetch_okx_4h, load_ohlcv_csv
from backtest_core import FOUR_HOURS_MS


class HistoricalCsvAdapterTests(unittest.TestCase):
    def write_csv(self, rows, header="timestamp,open,high,low,close,volume"):
        tmp = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", delete=False)
        tmp.write(header + "\n")
        tmp.writelines(row + "\n" for row in rows)
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink, missing_ok=True)
        return Path(tmp.name)


    def test_fetches_and_normalizes_binance_4h_candles(self):
        payload = [[0, "100", "105", "95", "102", "10", 14399999]]
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return json.dumps(payload).encode()
        calls = []
        def opener(request, timeout):
            calls.append(request.full_url)
            return Response()
        rows = fetch_binance_4h("BTCUSDT", 0, FOUR_HOURS_MS - 1, opener=opener)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].timestamp, 0)
        self.assertEqual(rows[0].close, 102.0)
        self.assertIn("limit=1000", calls[0])


    def test_binance_gap_error_reports_exact_utc_boundaries(self):
        payload = [
            [0, "100", "105", "95", "102", "10", 14399999],
            [2 * FOUR_HOURS_MS, "102", "106", "101", "104", "11", 43199999],
        ]
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return json.dumps(payload).encode()
        with self.assertRaisesRegex(ValueError, "missing_4h_candles=1") as caught:
            fetch_binance_4h(
                "BTCUSDT", 0, 2 * FOUR_HOURS_MS - 1,
                opener=lambda request, timeout: Response(),
            )
        self.assertIn("previous_open=1970-01-01T00:00:00+00:00", str(caught.exception))
        self.assertIn("next_open=1970-01-01T08:00:00+00:00", str(caught.exception))

    def test_fetches_only_confirmed_okx_4h_candles(self):
        payload = {"code": "0", "data": [
            ["14400000", "102", "106", "101", "104", "11", "1144", "1144", "1"],
            ["0", "100", "105", "95", "102", "10", "1020", "1020", "0"],
        ]}
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return json.dumps(payload).encode()
        def opener(request, timeout):
            self.assertIn("history-candles", request.full_url)
            self.assertIn("instId=IRYS-USDT", request.full_url)
            return Response()
        rows = fetch_okx_4h("IRYS-USDT", 0, FOUR_HOURS_MS * 2, opener=opener)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].timestamp, FOUR_HOURS_MS)
        self.assertEqual(rows[0].volume, 11.0)

    def test_fetcher_rejects_implicit_or_invalid_market(self):
        with self.assertRaisesRegex(ValueError, "explicit USDT"):
            fetch_binance_4h("IRYS", 0, FOUR_HOURS_MS)

    def test_loads_and_validates_4h_csv(self):
        path = self.write_csv([
            "0,100,105,95,102,10",
            f"{FOUR_HOURS_MS},102,106,101,104,11",
        ])
        candles = load_ohlcv_csv(path)
        self.assertEqual(len(candles), 2)
        meta = dataset_metadata(path, candles, symbol="BTCUSDT", source="Binance Spot")
        self.assertEqual(meta["row_count"], 2)
        self.assertEqual(len(meta["sha256"]), 64)

    def test_rejects_missing_columns(self):
        path = self.write_csv(["0,100,105"], header="timestamp,open,high")
        with self.assertRaisesRegex(ValueError, "missing required columns"):
            load_ohlcv_csv(path)

    def test_rejects_empty_dataset(self):
        path = self.write_csv([])
        with self.assertRaisesRegex(ValueError, "no candle rows"):
            load_ohlcv_csv(path)

    def test_rejects_gap_in_csv(self):
        path = self.write_csv([
            "0,100,105,95,102,10",
            f"{2 * FOUR_HOURS_MS},102,106,101,104,11",
        ])
        with self.assertRaisesRegex(ValueError, "gap"):
            load_ohlcv_csv(path)


if __name__ == "__main__":
    unittest.main()
