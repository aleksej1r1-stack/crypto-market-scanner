"""CSV historical OHLCV adapter with reproducible dataset metadata.

Expected columns: timestamp,open,high,low,close,volume.
Timestamp is Unix milliseconds. This adapter performs no network calls and
never fills missing candles or substitutes another exchange/symbol.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
import urllib.parse
import urllib.request

from backtest_core import FOUR_HOURS_MS, Candle, validate_candles

REQUIRED_COLUMNS = ("timestamp", "open", "high", "low", "close", "volume")


def load_ohlcv_csv(path: str | Path, *, interval_ms: int = FOUR_HOURS_MS) -> list[Candle]:
    file_path = Path(path)
    with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV is empty or has no header")
        missing = [column for column in REQUIRED_COLUMNS if column not in reader.fieldnames]
        if missing:
            raise ValueError("CSV missing required columns: " + ", ".join(missing))
        rows = []
        for line_number, row in enumerate(reader, start=2):
            try:
                rows.append({
                    "timestamp": int(row["timestamp"]),
                    "open": float(row["open"]),
                    "high": float(row["high"]),
                    "low": float(row["low"]),
                    "close": float(row["close"]),
                    "volume": float(row["volume"]),
                })
            except (TypeError, ValueError) as exc:
                raise ValueError(f"invalid OHLCV value on CSV line {line_number}") from exc
    if not rows:
        raise ValueError("CSV contains no candle rows")
    return validate_candles(rows, interval_ms=interval_ms)


def dataset_metadata(path: str | Path, candles: list[Candle], *, symbol: str, source: str, interval: str = "4h") -> dict:
    if not candles:
        raise ValueError("cannot describe an empty dataset")
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return {
        "symbol": symbol,
        "source": source,
        "interval": interval,
        "row_count": len(candles),
        "first_timestamp": candles[0].timestamp,
        "last_timestamp": candles[-1].timestamp,
        "sha256": digest,
    }


def fetch_binance_4h(
    symbol: str,
    start_ms: int,
    end_ms: int,
    *,
    opener=urllib.request.urlopen,
    base_url: str = "https://data-api.binance.vision",
) -> list[dict]:
    """Fetch complete Binance Spot 4H candles in pages of 1000.

    Returns normalized OHLCV rows with candle-open timestamps. The caller must
    persist the symbol/source identity and validate the returned series. An
    unsupported symbol or API failure raises; no cross-exchange fallback occurs.
    """
    if not symbol or not symbol.isalnum() or not symbol.endswith("USDT"):
        raise ValueError("symbol must be an explicit USDT market such as BTCUSDT")
    if start_ms < 0 or end_ms <= start_ms:
        raise ValueError("invalid historical time range")
    interval_ms = FOUR_HOURS_MS
    cursor = start_ms
    output: list[dict] = []
    while cursor <= end_ms:
        query = urllib.parse.urlencode({
            "symbol": symbol,
            "interval": "4h",
            "startTime": cursor,
            "endTime": end_ms,
            "limit": 1000,
        })
        request = urllib.request.Request(
            f"{base_url}/api/v3/klines?{query}",
            headers={"Accept": "application/json", "User-Agent": "CryptoScannerBacktest/1.0"},
        )
        with opener(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, list):
            raise RuntimeError(f"Binance returned an unexpected response for {symbol}: {str(payload)[:200]}")
        if not payload:
            break
        for row in payload:
            if len(row) < 7:
                raise RuntimeError(f"Binance returned a malformed kline for {symbol}")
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
        next_cursor = int(payload[-1][0]) + interval_ms
        if next_cursor <= cursor:
            raise RuntimeError(f"Binance pagination did not advance for {symbol}")
        cursor = next_cursor
        if len(payload) < 1000:
            break
    return validate_candles(output, interval_ms=interval_ms)
