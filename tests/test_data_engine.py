import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import data_collector
import data_updater
import data_watchdog
from scanner import COINS


def sample_snapshot():
    return {
        "generatedAt": "2026-12-12T12:00:00+00:00",
        "provider": "test",
        "assets": [
            {"symbol": symbol, "spot": {"close": 100.0}}
            for symbol in COINS
        ],
        "signals": [],
        "errors": [],
    }


class DataCollectorTests(unittest.TestCase):
    def test_inspect_output_accepts_complete_fresh_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scanner-data.json"
            path.write_text(json.dumps(sample_snapshot()), encoding="utf-8")
            with patch.object(data_collector, "OUTPUT", path), patch.object(
                data_collector, "validate_market_data",
                return_value={"assets": 15, "age_seconds": 30, "btc_price": 100.0},
            ):
                result = data_collector.inspect_output()
        self.assertEqual(result["valid_spot_assets"], 15)
        self.assertEqual(result["missing_spot_symbols"], [])

    def test_inspect_output_rejects_too_few_valid_prices(self):
        snapshot = sample_snapshot()
        for item in snapshot["assets"][5:]:
            item["spot"]["close"] = None
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scanner-data.json"
            path.write_text(json.dumps(snapshot), encoding="utf-8")
            with patch.object(data_collector, "OUTPUT", path), patch.object(
                data_collector, "validate_market_data",
                return_value={"assets": 15, "age_seconds": 30, "btc_price": 100.0},
            ):
                with self.assertRaisesRegex(RuntimeError, "Only 5/15"):
                    data_collector.inspect_output()


class DataUpdaterTests(unittest.TestCase):
    def test_writes_health_report_for_complete_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "scanner-data.json"
            target = Path(directory) / "data-health.json"
            source.write_text(json.dumps(sample_snapshot()), encoding="utf-8")
            with patch.object(data_updater, "SOURCE", source), patch.object(
                data_updater, "TARGET", target
            ), patch.object(
                data_updater, "validate_market_data",
                return_value={"assets": 15, "age_seconds": 12, "btc_price": 100.0},
            ):
                self.assertEqual(data_updater.main(), 0)
            health = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(health["status"], "healthy")
        self.assertEqual(health["validSpotAssets"], 15)
        self.assertEqual(health["missingSpotSymbols"], [])


class DataWatchdogTests(unittest.TestCase):
    def test_fresh_data_does_not_dispatch_refresh(self):
        with patch.object(data_watchdog, "deployed_age_seconds", return_value=(60, "now")), patch.object(
            data_watchdog, "request_json"
        ) as request:
            self.assertEqual(data_watchdog.main(), 0)
        request.assert_not_called()

    def test_stale_data_dispatches_when_no_refresh_is_active(self):
        runs = {"workflow_runs": []}
        with patch.object(data_watchdog, "deployed_age_seconds", return_value=(1800, "old")), patch.object(
            data_watchdog, "request_json", side_effect=[runs, {}]
        ) as request:
            self.assertEqual(data_watchdog.main(), 0)
        self.assertEqual(request.call_count, 2)
        self.assertIn("/dispatches", request.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
