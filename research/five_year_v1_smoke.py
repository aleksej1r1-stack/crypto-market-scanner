#!/usr/bin/env python3
"""BTC-only smoke test for the frozen 4H v1 over a five-year UTC window.

This is a data-pipeline validation run, not the full 15-asset portfolio test.
It downloads Binance Spot klines through the public market-data REST endpoint,
validates contiguous 4H candles, preserves the dataset and SHA-256, then runs
the frozen v1 logic at 0/2/5 bps slippage (10 bps fee per side).
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

# Running a file from research/ puts that directory first on sys.path.
# Add the repository root before importing shared root-level research modules.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from historical_data import fetch_binance_4h
from research.backtest_v1 import backtest_v1, parse_utc_date

ASSET = "BTC"
SYMBOL = "BTCUSDT"
FEE_BPS = 10.0
SLIPPAGE_BPS = (0.0, 2.0, 5.0)


def utc_iso(timestamp_ms: int) -> str:
    return datetime.fromtimestamp(timestamp_ms / 1000, timezone.utc).isoformat()


def write_candles(path: Path, candles) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["timestamp", "open", "high", "low", "close", "volume"],
        )
        writer.writeheader()
        for candle in candles:
            writer.writerow({
                "timestamp": candle.timestamp,
                "open": candle.open,
                "high": candle.high,
                "low": candle.low,
                "close": candle.close,
                "volume": candle.volume,
            })


def write_rows(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(start_date: str, end_date: str, output_dir: Path) -> dict:
    start_ms = parse_utc_date(start_date)
    end_ms = parse_utc_date(end_date, end_of_day=True)
    candles = fetch_binance_4h(SYMBOL, start_ms, end_ms)
    if len(candles) < 60:
        raise RuntimeError(f"BTC history too short for indicator warm-up: {len(candles)} candles")

    dataset_path = output_dir / "datasets" / "btc_usdt_4h.csv"
    write_candles(dataset_path, candles)
    dataset_sha256 = hashlib.sha256(dataset_path.read_bytes()).hexdigest()

    scenarios = []
    for slippage in SLIPPAGE_BPS:
        result = backtest_v1(candles, fee_bps=FEE_BPS, slippage_bps=slippage)
        trades = result.pop("trades")
        label = f"slippage_{slippage:g}_bps"
        write_rows(output_dir / "trades" / f"{label}.csv", trades)
        scenarios.append({"scenario": label, **result})

    report = {
        "status": "BTC_SMOKE_TEST_COMPLETED",
        "scope": "BTCUSDT only; not a full-universe or portfolio result",
        "market": "Binance Spot",
        "symbol": SYMBOL,
        "interval": "4h",
        "requested_start_utc": start_date,
        "requested_end_utc": end_date,
        "first_candle_open_utc": utc_iso(candles[0].timestamp),
        "last_candle_open_utc": utc_iso(candles[-1].timestamp),
        "candle_count": len(candles),
        "contiguous_4h_validation": "passed by fetch_binance_4h strict validator",
        "dataset_file": "datasets/btc_usdt_4h.csv",
        "dataset_sha256": dataset_sha256,
        "strategy": {
            "version": "frozen_v1",
            "entry": "SMA20 crosses above SMA50; close > SMA50; Wilder RSI14 in [50,70]",
            "exit": "SMA20 crosses below SMA50 or Wilder RSI14 > 80",
            "signal_timing": "completed 4H close; fill at next 4H open",
            "direction": "long-only spot",
            "leverage": "none",
            "fee_bps_per_side": FEE_BPS,
            "slippage_bps_per_side": list(SLIPPAGE_BPS),
        },
        "scenarios": scenarios,
        "limitations": [
            "BTC-only smoke test; not evidence for the 15-asset portfolio.",
            "No strategy parameters were changed.",
            "The supplied five-year trade ledger is not used to tune or alter this run.",
        ],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "btc_five_year_smoke_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    lines = [
        "# BTC five-year v1 smoke test",
        "",
        f"- Requested UTC window: {start_date} through {end_date}",
        f"- Actual candle coverage: {report['first_candle_open_utc']} through {report['last_candle_open_utc']}",
        f"- Candles: {len(candles)}",
        "- Contiguous 4H validation: passed",
        f"- Dataset SHA-256: `{dataset_sha256}`",
        "- Scope: BTCUSDT only; not a 15-asset portfolio result",
        "",
        "| Slippage per side | Trades | Win rate | Total return | Max drawdown | Profit factor |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for item in scenarios:
        lines.append(
            f"| {item['scenario']} | {item['trade_count']} | "
            f"{item['win_rate_pct']:.2f}% | {item['total_return_pct']:.2f}% | "
            f"{item['max_drawdown_pct']:.2f}% | "
            f"{item['profit_factor'] if item['profit_factor'] is not None else 'n/a'} |"
        )
    (output_dir / "btc_five_year_smoke_report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="2021-12-13")
    parser.add_argument("--end", default="2026-12-12")
    parser.add_argument("--output-dir", default="five-year-btc-smoke-output")
    args = parser.parse_args()
    report = run(args.start, args.end, Path(args.output_dir))
    print(json.dumps({
        "status": report["status"],
        "candle_count": report["candle_count"],
        "first_candle_open_utc": report["first_candle_open_utc"],
        "last_candle_open_utc": report["last_candle_open_utc"],
        "dataset_sha256": report["dataset_sha256"],
        "scenarios": report["scenarios"],
    }, indent=2))


if __name__ == "__main__":
    main()
