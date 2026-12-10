"""CSV historical OHLCV adapter with reproducible dataset metadata.

Expected columns: timestamp,open,high,low,close,volume.
Timestamp is Unix milliseconds. This adapter performs no network calls and
never fills missing candles or substitutes another exchange/symbol.
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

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
