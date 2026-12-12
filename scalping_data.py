"""Strict Binance Spot 1m history adapter for the isolated Scalping research path.

This module does not feed production signals. It fetches only explicitly named
USDT Spot markets and rejects gaps rather than silently repairing the series.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request

from backtest_core import Candle, validate_candles

ONE_MINUTE_MS = 60_000
BINANCE_DATA_API = "https://data-api.binance.vision"


def fetch_binance_1m(
    symbol: str,
    start_ms: int,
    end_ms: int,
    *,
    opener=urllib.request.urlopen,
    base_url: str = BINANCE_DATA_API,
) -> list[Candle]:
    """Fetch closed Binance Spot 1m candles in pages of 1000.

    Timestamps are candle-open Unix milliseconds. A candle is included only
    when its exchange-reported close time is <= end_ms. No fallback exchange,
    symbol substitution, gap filling, or inclusion of an unfinished candle.
    """
    if not symbol or not symbol.isalnum() or not symbol.endswith("USDT"):
        raise ValueError("symbol must be an explicit USDT market such as BTCUSDT")
    if start_ms < 0 or end_ms <= start_ms:
        raise ValueError("invalid historical time range")

    cursor = start_ms
    output: list[dict] = []
    while cursor <= end_ms:
        query = urllib.parse.urlencode({
            "symbol": symbol,
            "interval": "1m",
            "startTime": cursor,
            "endTime": end_ms,
            "limit": 1000,
        })
        request = urllib.request.Request(
            f"{base_url}/api/v3/klines?{query}",
            headers={
                "Accept": "application/json",
                "User-Agent": "CryptoScannerScalpingResearch/1.0",
            },
        )
        with opener(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))

        if not isinstance(payload, list):
            raise RuntimeError(
                f"Binance returned an unexpected 1m response for {symbol}: {str(payload)[:200]}"
            )
        if not payload:
            break

        for row in payload:
            if len(row) < 7:
                raise RuntimeError(f"Binance returned a malformed 1m kline for {symbol}")
            open_time = int(row[0])
            close_time = int(row[6])
            if start_ms <= open_time <= end_ms and close_time <= end_ms:
                output.append({
                    "timestamp": open_time,
                    "open": float(row[1]),
                    "high": float(row[2]),
                    "low": float(row[3]),
                    "close": float(row[4]),
                    "volume": float(row[5]),
                })

        next_cursor = int(payload[-1][0]) + ONE_MINUTE_MS
        if next_cursor <= cursor:
            raise RuntimeError(f"Binance 1m pagination did not advance for {symbol}")
        cursor = next_cursor
        if len(payload) < 1000:
            break

    try:
        return validate_candles(output, interval_ms=ONE_MINUTE_MS)
    except ValueError as exc:
        for previous, current in zip(output, output[1:]):
            delta = int(current["timestamp"]) - int(previous["timestamp"])
            if delta != ONE_MINUTE_MS:
                missing = (
                    delta // ONE_MINUTE_MS - 1
                    if delta > ONE_MINUTE_MS and delta % ONE_MINUTE_MS == 0
                    else None
                )
                raise ValueError(
                    f"{exc}; symbol={symbol}; previous_open_ms={previous['timestamp']}; "
                    f"next_open_ms={current['timestamp']}; delta_ms={delta}; "
                    f"missing_1m_candles={missing if missing is not None else 'unknown'}"
                ) from exc
        raise
