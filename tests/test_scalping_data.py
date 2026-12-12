import json
import unittest

from backtest_core import Candle
from scalping_data import ONE_MINUTE_MS, fetch_binance_1m


def kline(open_time, close_time, open_price="100", high="102", low="99", close="101", volume="12"):
    return [open_time, open_price, high, low, close, volume, close_time]


class BinanceScalpingDataTests(unittest.TestCase):
    def response(self, payload):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return json.dumps(payload).encode("utf-8")
        return Response()

    def test_fetches_closed_1m_candles_and_normalizes_them(self):
        payload = [
            kline(0, ONE_MINUTE_MS - 1),
            kline(ONE_MINUTE_MS, 2 * ONE_MINUTE_MS - 1, close="102"),
        ]
        calls = []

        def opener(request, timeout):
            calls.append(request.full_url)
            return self.response(payload)

        rows = fetch_binance_1m(
            "BTCUSDT", 0, 2 * ONE_MINUTE_MS - 1, opener=opener
        )
        self.assertEqual(len(rows), 2)
        self.assertIsInstance(rows[0], Candle)
        self.assertEqual(rows[1].timestamp, ONE_MINUTE_MS)
        self.assertEqual(rows[1].close, 102.0)
        self.assertIn("interval=1m", calls[0])
        self.assertIn("limit=1000", calls[0])

    def test_excludes_unclosed_candle(self):
        payload = [
            kline(0, ONE_MINUTE_MS - 1),
            kline(ONE_MINUTE_MS, 2 * ONE_MINUTE_MS - 1),
        ]
        rows = fetch_binance_1m(
            "ETHUSDT", 0, ONE_MINUTE_MS - 1,
            opener=lambda request, timeout: self.response(payload),
        )
        self.assertEqual([row.timestamp for row in rows], [0])

    def test_rejects_1m_history_gap_with_symbol_and_boundaries(self):
        payload = [
            kline(0, ONE_MINUTE_MS - 1),
            kline(2 * ONE_MINUTE_MS, 3 * ONE_MINUTE_MS - 1),
        ]
        with self.assertRaisesRegex(ValueError, "missing_1m_candles=1") as caught:
            fetch_binance_1m(
                "SOLUSDT", 0, 3 * ONE_MINUTE_MS - 1,
                opener=lambda request, timeout: self.response(payload),
            )
        self.assertIn("symbol=SOLUSDT", str(caught.exception))
        self.assertIn("previous_open_ms=0", str(caught.exception))
        self.assertIn(f"next_open_ms={2 * ONE_MINUTE_MS}", str(caught.exception))

    def test_rejects_non_explicit_or_non_usdt_symbol(self):
        for symbol in ("BTC", "BTC-USDT", "../BTCUSDT", ""):
            with self.subTest(symbol=symbol):
                with self.assertRaisesRegex(ValueError, "explicit USDT"):
                    fetch_binance_1m(symbol, 0, ONE_MINUTE_MS)

    def test_rejects_invalid_time_range(self):
        with self.assertRaisesRegex(ValueError, "time range"):
            fetch_binance_1m("BTCUSDT", ONE_MINUTE_MS, 0)


if __name__ == "__main__":
    unittest.main()
