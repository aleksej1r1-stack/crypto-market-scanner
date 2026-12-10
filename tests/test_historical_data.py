import csv
import tempfile
import unittest
from pathlib import Path

from historical_data import dataset_metadata, load_ohlcv_csv
from backtest_core import FOUR_HOURS_MS


class HistoricalCsvAdapterTests(unittest.TestCase):
    def write_csv(self, rows, header="timestamp,open,high,low,close,volume"):
        tmp = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", delete=False)
        tmp.write(header + "\n")
        tmp.writelines(row + "\n" for row in rows)
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink, missing_ok=True)
        return Path(tmp.name)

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
