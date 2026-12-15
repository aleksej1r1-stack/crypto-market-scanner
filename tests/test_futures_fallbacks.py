import copy
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import scanner
from validate_market_data import validate_market_data


def valid_market_payload():
    now = datetime.now(timezone.utc)
    latest_candle = now.replace(hour=(now.hour // 4) * 4, minute=0, second=0, microsecond=0) - timedelta(milliseconds=1)
    candle_times = [(latest_candle - timedelta(hours=4)).isoformat(), latest_candle.isoformat()]
    assets = []
    for symbol in scanner.COINS:
        assets.append({
            "symbol": symbol,
            "spot": {
                "provider": "Binance Spot",
                "close": 100.0,
                "signal_close": 99.0,
                "ma20": 98.0,
                "ma50": 97.0,
                "ma100": 96.0,
                "ma200": 95.0,
                "rsi": 55.0,
                "vol_ratio": 1.3,
                "atr14": 2.0,
                "support": 90.0,
                "resistance": 110.0,
                "change24": 1.2,
                "volume": 100000.0,
                "quote_volume24": 100000.0,
                "change20": 3.0,
                "candle_volume": 2500.0,
                "closes": [98.0, 99.0],
                "timestamps": candle_times,
                "candle_close": candle_times[-1],
            },
            "flow": {},
            "futures": {
                "funding": 0.0001,
                "funding_status": "fallback_live",
                "funding_source": "OKX USDT Swap",
                "funding_interval_hours": 8,
                "next_funding_time": int(now.timestamp() * 1000) + 3600000,
                "oi": 10.0,
                "oi_unit": "base_coin",
                "oi_source": "Bitget USDT Futures",
                "oi_usd_approx": 1000.0,
                "oi_change": {
                    "1h": 0.2, "4h": -0.1, "24h": 1.2,
                    "source": "Bitget USDT Futures", "unit": "base_coin",
                },
            },
        })
    return {
        "generatedAt": now.isoformat(),
        "assets": assets,
        "signals": [],
        "top100Flow": {"assets": [], "top10_buy": [], "top10_sell": [], "updatedAt": now.isoformat()},
        "marketData": {},
    }


class MarketDataSchemaTests(unittest.TestCase):
    def test_accepts_complete_15_asset_payload(self):
        result = validate_market_data(valid_market_payload())
        self.assertEqual(result["assets"], 15)
        self.assertEqual(result["btc_price"], 100.0)

    def test_rejects_missing_or_reordered_asset(self):
        data = valid_market_payload()
        data["assets"][1], data["assets"][2] = data["assets"][2], data["assets"][1]
        with self.assertRaisesRegex(ValueError, "exact ordered 15-coin"):
            validate_market_data(data)

    def test_allows_temporary_alt_spot_failure_but_requires_btc(self):
        data = valid_market_payload()
        data["assets"][1]["spot"]["close"] = None
        data["assets"][1]["futures"] = None
        self.assertEqual(validate_market_data(data)["assets"], 15)
        data["assets"][0]["spot"]["close"] = None
        with self.assertRaisesRegex(ValueError, "BTC spot price is missing"):
            validate_market_data(data)

    def test_rejects_oi_without_explicit_base_coin_unit_and_source(self):
        data = valid_market_payload()
        data["assets"][1]["futures"]["oi_unit"] = "unknown"
        with self.assertRaisesRegex(ValueError, "oi unit/source"):
            validate_market_data(data)

    def test_rejects_non_finite_funding(self):
        data = valid_market_payload()
        data["assets"][1]["futures"]["funding"] = float("nan")
        with self.assertRaisesRegex(ValueError, "must be finite"):
            validate_market_data(data)

    def test_rejects_missing_spot_indicator_for_valid_price(self):
        data = valid_market_payload()
        del data["assets"][1]["spot"]["ma20"]
        with self.assertRaisesRegex(ValueError, "spot.ma20 is missing"):
            validate_market_data(data)

    def test_accepts_negative_market_change_percentages(self):
        data = valid_market_payload()
        data["assets"][1]["spot"]["change24"] = -6.11
        data["assets"][1]["spot"]["change20"] = -8.25
        self.assertEqual(validate_market_data(data)["assets"], 15)

    def test_rejects_non_finite_spot_indicator(self):
        data = valid_market_payload()
        data["assets"][1]["spot"]["rsi"] = float("nan")
        with self.assertRaisesRegex(ValueError, "spot.rsi must be finite"):
            validate_market_data(data)

    def test_rejects_out_of_range_rsi_and_inverted_levels(self):
        data = valid_market_payload()
        data["assets"][1]["spot"]["rsi"] = 101
        with self.assertRaisesRegex(ValueError, "rsi must be between"):
            validate_market_data(data)
        data = valid_market_payload()
        data["assets"][1]["spot"]["support"] = 120
        with self.assertRaisesRegex(ValueError, "support must not exceed resistance"):
            validate_market_data(data)

    def test_rejects_negative_atr_or_volume(self):
        data = valid_market_payload()
        data["assets"][1]["spot"]["atr14"] = -1
        with self.assertRaisesRegex(ValueError, "must be >= 0"):
            validate_market_data(data)
        data = valid_market_payload()
        data["assets"][1]["spot"]["volume"] = -1
        with self.assertRaisesRegex(ValueError, "must be >= 0"):
            validate_market_data(data)


class FuturesFallbackTests(unittest.TestCase):
    def test_bybit_fallback_parses_funding_interval_and_quote_oi(self):
        def fake_request(url, timeout=20):
            if "premiumIndex" in url:
                return {"code": -1000, "msg": "temporarily unavailable"}
            if "api.bybit.com/v5/market/tickers" in url:
                return {"result": {"list": [{
                    "fundingRate": "0.0002",
                    "fundingIntervalHour": "4",
                    "nextFundingTime": "1790000000000",
                    "openInterest": "120",
                    "openInterestValue": "12345.67",
                }]}}
            if "/fapi/v1/openInterest?" in url:
                raise RuntimeError("Binance OI unavailable")
            raise AssertionError("Unexpected request: " + url)

        with patch("scanner.request_json", side_effect=fake_request), patch(
            "scanner.fetch_oi_history", return_value={}
        ):
            result = scanner.fetch_futures("TESTUSDT")

        self.assertEqual(result["funding_source"], "Bybit Linear Perpetual")
        self.assertAlmostEqual(result["funding"], 0.0002)
        self.assertEqual(result["funding_interval_hours"], 4.0)
        self.assertEqual(result["oi_source"], "Bybit Linear Perpetual")
        self.assertEqual(result["oi_unit"], "base_coin")
        self.assertEqual(result["oi"], 120.0)
        self.assertEqual(result["oi_usd"], 12345.67)

    def test_okx_funding_uses_immediate_upcoming_settlement_and_interval(self):
        upcoming = 1790000000000
        following = upcoming + 4 * 60 * 60 * 1000

        def fake_request(url, timeout=20):
            if "premiumIndex" in url:
                return {"code": -1000, "msg": "temporarily unavailable"}
            if "api.bybit.com/v5/market/tickers" in url:
                return {"result": {"list": []}}
            if "www.okx.com/api/v5/public/funding-rate" in url:
                return {"code": "0", "data": [{
                    "fundingRate": "0.0003",
                    "fundingTime": str(upcoming),
                    "nextFundingTime": str(following),
                }]}
            if "/fapi/v1/openInterest?" in url:
                return {"openInterest": "2"}
            raise AssertionError("Unexpected request: " + url)

        with patch("scanner.request_json", side_effect=fake_request), patch(
            "scanner.fetch_oi_history", return_value={}
        ):
            result = scanner.fetch_futures("TESTUSDT")

        self.assertEqual(result["funding_source"], "OKX USDT Swap")
        self.assertAlmostEqual(result["funding"], 0.0003)
        self.assertEqual(result["next_funding_time"], upcoming)
        self.assertEqual(result["funding_interval_hours"], 4.0)

    def test_bitget_funding_fallback_parses_interval_and_next_update(self):
        next_update = 1790000000000

        def fake_request(url, timeout=20):
            if "premiumIndex" in url:
                return {"code": -1000, "msg": "temporarily unavailable"}
            if "api.bybit.com/v5/market/tickers" in url:
                return {"result": {"list": []}}
            if "www.okx.com/api/v5/public/funding-rate" in url:
                return {"code": "50000", "data": []}
            if "api.bitget.com/api/v2/mix/market/current-fund-rate" in url:
                return {"code": "00000", "data": [{
                    "fundingRate": "-0.0004",
                    "fundingRateInterval": "4",
                    "nextUpdate": str(next_update),
                }]}
            if "/fapi/v1/openInterest?" in url:
                return {"openInterest": "5"}
            raise AssertionError("Unexpected request: " + url)

        with patch("scanner.request_json", side_effect=fake_request), patch(
            "scanner.fetch_oi_history", return_value={}
        ):
            result = scanner.fetch_futures("TESTUSDT")

        self.assertEqual(result["funding_source"], "Bitget USDT Futures")
        self.assertAlmostEqual(result["funding"], -0.0004)
        self.assertEqual(result["funding_interval_hours"], 4.0)
        self.assertEqual(result["next_funding_time"], next_update)

    def test_okx_open_interest_uses_base_coin_and_quote_value(self):
        def fake_request(url, timeout=20):
            if "premiumIndex" in url:
                return {
                    "lastFundingRate": "0.0001",
                    "time": "1790000000000",
                    "nextFundingTime": "1790028800000",
                }
            if "fundingInfo" in url:
                return []
            if "/fapi/v1/openInterest?" in url:
                raise RuntimeError("Binance OI unavailable")
            if "api.bybit.com/v5/market/tickers" in url:
                return {"result": {"list": []}}
            if "api.bitget.com/api/v3/market/open-interest" in url:
                return {"code": "00000", "data": {"list": []}}
            if "api.bitget.com/api/v2/mix/market/open-interest" in url:
                return {"code": "00000", "data": {"openInterestList": []}}
            if "www.okx.com/api/v5/public/open-interest" in url:
                return {"code": "0", "data": [{
                    "oiCcy": "25.5", "oiUsd": "765.25",
                }]}
            raise AssertionError("Unexpected request: " + url)

        with patch("scanner.request_json", side_effect=fake_request), patch(
            "scanner.fetch_oi_history", return_value={}
        ):
            result = scanner.fetch_futures("TESTUSDT")

        self.assertEqual(result["oi_source"], "OKX USDT Swap")
        self.assertEqual(result["oi_unit"], "base_coin")
        self.assertEqual(result["oi"], 25.5)
        self.assertEqual(result["oi_usd"], 765.25)

    def test_bitget_open_interest_fallback_is_base_coin_value(self):
        def fake_request(url, timeout=20):
            if "premiumIndex" in url:
                return {
                    "lastFundingRate": "0.0001",
                    "time": "1790000000000",
                    "nextFundingTime": "1790028800000",
                }
            if "fundingInfo" in url:
                return []
            if "/fapi/v1/openInterest?" in url:
                raise RuntimeError("Binance OI unavailable")
            if "api.bybit.com/v5/market/tickers" in url:
                return {"result": {"list": []}}
            if "api.bitget.com/api/v3/market/open-interest" in url:
                return {"code": "00000", "data": {"list": [{
                    "openInterest": "987.65",
                }]}}
            raise AssertionError("Unexpected request: " + url)

        with patch("scanner.request_json", side_effect=fake_request), patch(
            "scanner.fetch_oi_history", return_value={}
        ):
            result = scanner.fetch_futures("TESTUSDT")

        self.assertEqual(result["oi_source"], "Bitget USDT Futures")
        self.assertEqual(result["oi_unit"], "base_coin")
        self.assertEqual(result["oi"], 987.65)
        self.assertIsNone(result["oi_usd"])


class MultiExchangeOIHistoryTests(unittest.TestCase):
    def test_bybit_open_interest_history_uses_base_coin_units(self):
        latest = int(datetime.now(timezone.utc).timestamp() * 1000) - 5 * 60 * 1000
        rows = [
            {"timestamp": latest - 24 * 3600000, "openInterest": "90"},
            {"timestamp": latest - 4 * 3600000, "openInterest": "98"},
            {"timestamp": latest - 3600000, "openInterest": "100"},
            {"timestamp": latest, "openInterest": "102"},
        ]
        result = scanner._oi_history_changes(
            rows, "Bybit Linear Perpetual", ("openInterest",), ("timestamp",)
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["unit"], "base_coin")
        self.assertEqual(result["source"], "Bybit Linear Perpetual")
        self.assertAlmostEqual(result["1h"], 2.0)

    def test_bitget_and_okx_history_field_names_are_supported(self):
        latest = int(datetime.now(timezone.utc).timestamp() * 1000) - 5 * 60 * 1000
        cases = [
            ("Bitget USDT Futures", ("openInterest",), ("ts",), "openInterest"),
            ("OKX USDT Swap", ("oiCcy", "oi"), ("ts",), "oiCcy"),
        ]
        for source, value_fields, timestamp_fields, field in cases:
            with self.subTest(source=source):
                rows = [
                    {"ts": latest - 3600000, field: "100"},
                    {"ts": latest, field: "105"},
                ]
                result = scanner._oi_history_changes(
                    rows, source, value_fields, timestamp_fields
                )
                self.assertIsNotNone(result)
                self.assertEqual(result["unit"], "base_coin")
                self.assertEqual(result["source"], source)
                self.assertAlmostEqual(result["1h"], 5.0)


if __name__ == "__main__":
    unittest.main()
