import json
import tempfile
import unittest
from pathlib import Path

from backtest_core import Candle, FOUR_HOURS_MS
from audit_historical_coverage import UNIVERSE, audit_universe


class HistoricalCoverageAuditTests(unittest.TestCase):

    def test_uses_explicit_okx_source_overrides(self):
        rows = [
            Candle(0, 100, 105, 95, 102, 10),
            Candle(FOUR_HOURS_MS, 102, 106, 101, 104, 11),
        ]
        def binance_fetcher(symbol, start_ms, end_ms):
            return rows
        expected = {
            "BTC": "BTCUSDT",
            "ETH": "ETHUSDT",
            "FET": "FETUSDT",
            "IRYS": "IRYSUSDT",
            "ZEC": "ZECUSDT",
        }
        overrides = {}
        for asset, expected_symbol in expected.items():
            def okx_fetcher(symbol, start_ms, end_ms, expected_symbol=expected_symbol):
                self.assertEqual(symbol, expected_symbol)
                return rows
            overrides[asset] = ("OKX Spot", okx_fetcher)
        with tempfile.TemporaryDirectory() as tmp:
            report = audit_universe(
                0, 2 * FOUR_HOURS_MS, tmp,
                fetcher=binance_fetcher,
                source_overrides=overrides,
            )
            for asset in expected:
                item = next(row for row in report["results"] if row["asset"] == asset)
                self.assertEqual(item["status"], "available")
                self.assertEqual(item["source"], "OKX Spot")

    def test_reports_each_asset_and_does_not_hide_unsupported_markets(self):
        def fake_fetcher(symbol, start_ms, end_ms):
            if symbol == "IRYSUSDT":
                raise RuntimeError("market not listed on Binance")
            return [
                Candle(0, 100, 105, 95, 102, 10),
                Candle(FOUR_HOURS_MS, 102, 106, 101, 104, 11),
            ]
        with tempfile.TemporaryDirectory() as tmp:
            report = audit_universe(0, 2 * FOUR_HOURS_MS, tmp, fetcher=fake_fetcher)
            self.assertEqual(report["assets_requested"], len(UNIVERSE))
            self.assertEqual(report["assets_available"], len(UNIVERSE) - 1)
            irys = next(item for item in report["results"] if item["asset"] == "IRYS")
            self.assertEqual(irys["status"], "unavailable")
            self.assertIn("not listed", irys["error"])
            saved = json.loads((Path(tmp) / "coverage-report.json").read_text())
            self.assertEqual(saved["assets_unavailable"], 1)
            self.assertTrue((Path(tmp) / "btc_4h.csv").exists())


if __name__ == "__main__":
    unittest.main()
