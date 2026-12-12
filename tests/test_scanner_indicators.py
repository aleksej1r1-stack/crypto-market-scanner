import json
import os
import unittest
from unittest.mock import MagicMock, patch

import scanner
from scanner import atr, normalize_timestamp, pct, rsi, sma


class ScannerIndicatorTests(unittest.TestCase):
    def test_sma_returns_average_for_full_window(self):
        self.assertEqual(sma(list(range(1, 21)), 20), 10.5)

    def test_sma_returns_none_when_history_is_short(self):
        self.assertIsNone(sma([1, 2, 3], 4))

    def test_rsi_handles_monotonic_rise_and_fall(self):
        rising = list(range(1, 20))
        falling = list(range(20, 1, -1))
        self.assertEqual(rsi(rising, 14), 100.0)
        self.assertEqual(rsi(falling, 14), 0.0)

    def test_rsi_flat_market_is_neutral(self):
        self.assertEqual(rsi([10.0] * 20, 14), 50.0)

    def test_atr_uses_true_ranges(self):
        self.assertEqual(atr([11, 12, 13], [9, 10, 11], [10, 11, 12], 2), 2.0)


    def test_rsi_uses_wilder_smoothing_after_initial_window(self):
        prices = [100, 102, 101, 104, 103, 106, 105]
        self.assertAlmostEqual(rsi(prices, 3), 66.66666666666667)

    def test_rsi_returns_none_when_history_is_too_short(self):
        self.assertIsNone(rsi([10, 11, 12], 3))

    def test_atr_uses_wilder_smoothing_after_initial_window(self):
        highs = [11, 13, 14, 16]
        lows = [9, 10, 12, 13]
        closes = [10, 12, 13, 15]
        self.assertAlmostEqual(atr(highs, lows, closes, 2), 2.625)

    def test_percent_change(self):
        self.assertAlmostEqual(pct(100, 110), 10.0)
        self.assertIsNone(pct(0, 110))

    def test_binance_4h_klines_exclude_unclosed_candle(self):
        now_ms = 1_800_000_000_000
        opened = now_ms - 6 * 60 * 60 * 1000
        completed = [
            opened, "100", "105", "95", "102", "10",
            opened + 4 * 60 * 60 * 1000 - 1, "1000", "10"
        ]
        live = [
            opened + 4 * 60 * 60 * 1000, "102", "106", "101", "104", "11",
            opened + 8 * 60 * 60 * 1000 - 1, "1100", "11"
        ]
        with patch("scanner.time.time", return_value=now_ms / 1000), patch(
            "scanner.request_json", return_value=[live, completed]
        ):
            closes, highs, lows, volumes, timestamps = scanner.fetch_klines("BTCUSDT")
        self.assertEqual(closes, [102.0])
        self.assertEqual(highs, [105.0])
        self.assertEqual(lows, [95.0])
        self.assertEqual(volumes, [1000.0])
        expected_close_ms = opened + 4 * 60 * 60 * 1000 - 1
        self.assertEqual(
            timestamps,
            [scanner.datetime.fromtimestamp(expected_close_ms / 1000, scanner.timezone.utc).isoformat()],
        )

    def test_okx_4h_timestamps_represent_candle_close_not_open(self):
        now_ms = 1_800_000_000_000
        opened = now_ms - 8 * 60 * 60 * 1000
        confirmed = [
            str(opened), "100", "105", "95", "102", "10", "10", "1000", "1"
        ]
        unconfirmed = [
            str(opened + 4 * 60 * 60 * 1000), "102", "106", "101", "104",
            "11", "11", "1100", "0"
        ]
        with patch("scanner.time.time", return_value=now_ms / 1000), patch(
            "scanner.request_json", return_value={"code": "0", "data": [unconfirmed, confirmed]}
        ):
            closes, highs, lows, volumes, timestamps = scanner.fetch_okx_klines("IRYS-USDT")
        self.assertEqual(closes, [102.0])
        self.assertEqual(highs, [105.0])
        self.assertEqual(lows, [95.0])
        self.assertEqual(volumes, [1000.0])
        expected_close_ms = opened + 4 * 60 * 60 * 1000 - 1
        self.assertEqual(
            timestamps,
            [scanner.datetime.fromtimestamp(expected_close_ms / 1000, scanner.timezone.utc).isoformat()],
        )

    def test_okx_4h_klines_sort_confirmed_candles_and_ignore_unconfirmed(self):
        now_ms = 1_800_000_000_000
        older = now_ms - 12 * 60 * 60 * 1000
        newer = now_ms - 8 * 60 * 60 * 1000
        older_closed = [
            str(older), "90", "95", "88", "93", "8", "8", "800", "1"
        ]
        newer_closed = [
            str(newer), "93", "100", "92", "98", "9", "9", "900", "1"
        ]
        unconfirmed = [
            str(now_ms - 4 * 60 * 60 * 1000), "98", "105", "97", "103",
            "10", "10", "1000", "0"
        ]
        with patch("scanner.time.time", return_value=now_ms / 1000), patch(
            "scanner.request_json",
            return_value={"code": "0", "data": [unconfirmed, newer_closed, older_closed]},
        ):
            closes, highs, lows, volumes, timestamps = scanner.fetch_okx_klines("IRYS-USDT")

        self.assertEqual(closes, [93.0, 98.0])
        self.assertEqual(highs, [95.0, 100.0])
        self.assertEqual(lows, [88.0, 92.0])
        self.assertEqual(volumes, [800.0, 900.0])
        expected = [
            scanner.datetime.fromtimestamp((stamp + 4 * 60 * 60 * 1000 - 1) / 1000,
                                           scanner.timezone.utc).isoformat()
            for stamp in (older, newer)
        ]
        self.assertEqual(timestamps, expected)

    def test_oi_history_rejects_stale_latest_observation(self):
        now_ms = 1_800_000_000_000
        rows = [
            {"timestamp": now_ms - 4 * 60 * 60 * 1000, "sumOpenInterest": "100"},
            {"timestamp": now_ms - 3 * 60 * 60 * 1000, "sumOpenInterest": "105"},
        ]
        with patch("scanner.time.time", return_value=now_ms / 1000):
            self.assertIsNone(scanner._oi_history_changes(
                rows, "test", ("sumOpenInterest",), ("timestamp",)
            ))

    def test_oi_history_rejects_future_latest_observation(self):
        now_ms = 1_800_000_000_000
        rows = [
            {"timestamp": now_ms - 60 * 60 * 1000, "sumOpenInterest": "100"},
            {"timestamp": now_ms + 6 * 60 * 1000, "sumOpenInterest": "105"},
        ]
        with patch("scanner.time.time", return_value=now_ms / 1000):
            self.assertIsNone(scanner._oi_history_changes(
                rows, "test", ("sumOpenInterest",), ("timestamp",)
            ))

    def test_oi_history_requires_timestamp_aligned_comparison(self):
        now_ms = 1_800_000_000_000
        latest = now_ms - 5 * 60 * 1000
        rows = [
            {"timestamp": latest - 90 * 60 * 1000, "sumOpenInterest": "100"},
            {"timestamp": latest, "sumOpenInterest": "105"},
        ]
        with patch("scanner.time.time", return_value=now_ms / 1000):
            self.assertIsNone(scanner._oi_history_changes(
                rows, "test", ("sumOpenInterest",), ("timestamp",)
            ))

    def test_timestamp_normalization_supports_seconds_and_milliseconds(self):
        self.assertEqual(normalize_timestamp("1700000000"), 1700000000000)
        self.assertEqual(normalize_timestamp(1700000000000), 1700000000000)
        self.assertIsNone(normalize_timestamp("invalid"))



    def test_cmc_symbol_resolution_uses_verified_canonical_ids_for_collisions(self):
        rows = [
            {"id": 1, "symbol": "BTC", "is_active": 1},
            {"id": 38692, "symbol": "BTC", "is_active": 1},
            {"id": 1027, "symbol": "ETH", "is_active": 1},
            {"id": 39555, "symbol": "ETH", "is_active": 1},
            {"id": 10, "symbol": "XYZ", "is_active": 1},
            {"id": 11, "symbol": "XYZ", "is_active": 1},
            {"id": 12, "symbol": "OLD", "is_active": 0},
        ]
        self.assertEqual(
            scanner._cmc_unique_active_ids(rows, ["BTC", "ETH", "XYZ", "OLD"],
                                           {"BTC": 1, "ETH": 1027}),
            {"BTC": 1, "ETH": 1027},
        )

    def test_cmc_canonical_id_must_exist_in_active_symbol_map(self):
        rows = [
            {"id": 38692, "symbol": "BTC", "is_active": 1},
            {"id": 1027, "symbol": "ETH", "is_active": 1},
        ]
        self.assertEqual(
            scanner._cmc_unique_active_ids(rows, ["BTC", "ETH"],
                                           {"BTC": 1, "ETH": 1027}),
            {"ETH": 1027},
        )

    def test_cmc_market_data_fetches_quotes_by_resolved_id(self):
        map_response = MagicMock()
        map_response.__enter__.return_value.read.return_value = json.dumps({
            "data": [
                {"id": 1, "symbol": "BTC", "is_active": 1},
                {"id": 10, "symbol": "XYZ", "is_active": 1},
                {"id": 11, "symbol": "XYZ", "is_active": 1},
            ]
        }).encode()
        quote_response = MagicMock()
        quote_response.__enter__.return_value.read.return_value = json.dumps({
            "data": {"1": {"id": 1, "symbol": "BTC", "cmc_rank": 1,
                "quote": {"USD": {"market_cap": 100, "volume_24h": 5}}},
                "10": {"id": 10, "symbol": "XYZ", "cmc_rank": 10,
                "quote": {"USD": {"market_cap": 999, "volume_24h": 9}}}}
        }).encode()
        with patch.dict(os.environ, {"CMC_API_KEY": "test-key"}), patch(
            "scanner.urllib.request.urlopen", side_effect=[map_response, quote_response]
        ) as urlopen:
            result = scanner.fetch_cmc_market_data(["BTC", "XYZ"])
        self.assertEqual(result, {"BTC": {"market_cap": 100, "volume_24h": 5, "cmc_rank": 1}})
        quote_url = urlopen.call_args_list[1].args[0].full_url
        self.assertIn("id=1", quote_url)
        self.assertNotIn("symbol=", quote_url)

if __name__ == "__main__":
    unittest.main()
