#!/usr/bin/env python3
"""Experiment A: point-in-time per-asset daily SMA200 entry filter on 4H v1.

Binance Spot only. Daily candles are fetched directly from Binance and only
fully closed daily candles can be joined to a 4H signal close. The v1 exits,
fees, fills, and shared-capital portfolio simulator remain unchanged.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import urllib.parse
import urllib.request
from bisect import bisect_right

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT))

from backtest_core import Candle, validate_candles, FOUR_HOURS_MS
from historical_data import fetch_binance_4h
from research.portfolio_backtest import (
    UNIVERSE, INITIAL_EQUITY, FEE_BPS, SLIPPAGE_BPS,
    run_portfolio,
)

DAY_MS = 86_400_000
SMA_PERIOD = 200
TARGET_ALLOCATION_PCT = 5.0
BINANCE_BASE = "https://data-api.binance.vision"


def fetch_binance_1d(symbol: str, start_ms: int, end_ms: int) -> list[Candle]:
    if not symbol or not symbol.isalnum() or not symbol.endswith("USDT"):
        raise ValueError("symbol must be an explicit USDT market")
    cursor = start_ms
    rows = []
    while cursor <= end_ms:
        query = urllib.parse.urlencode({
            "symbol": symbol, "interval": "1d",
            "startTime": cursor, "endTime": end_ms, "limit": 1000,
        })
        request = urllib.request.Request(
            f"{BINANCE_BASE}/api/v3/klines?{query}",
            headers={"Accept": "application/json", "User-Agent": "CryptoScannerResearch/1.0"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, list):
            raise RuntimeError(f"Binance returned an unexpected response for {symbol}: {str(payload)[:200]}")
        if not payload:
            break
        for item in payload:
            if len(item) < 7:
                raise RuntimeError(f"Malformed Binance daily candle for {symbol}")
            opened, closed = int(item[0]), int(item[6])
            if start_ms <= opened <= end_ms and closed <= end_ms:
                rows.append({
                    "timestamp": opened, "open": float(item[1]),
                    "high": float(item[2]), "low": float(item[3]),
                    "close": float(item[4]), "volume": float(item[5]),
                })
        next_cursor = int(payload[-1][0]) + DAY_MS
        if next_cursor <= cursor:
            raise RuntimeError(f"Binance daily pagination did not advance for {symbol}")
        cursor = next_cursor
        if len(payload) < 1000:
            break
        time.sleep(0.05)
    return validate_candles(rows, interval_ms=DAY_MS)


def sma(values: list[float], period: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    running = 0.0
    for i, value in enumerate(values):
        running += value
        if i >= period:
            running -= values[i - period]
        if i >= period - 1:
            out[i] = running / period
    return out


def daily_filter_flags(four_hour: list[Candle], daily: list[Candle], period: int = SMA_PERIOD):
    """For each 4H close, use only the latest daily candle already fully closed."""
    daily_closes = [c.close for c in daily]
    daily_sma = sma(daily_closes, period)
    daily_close_times = [c.timestamp + DAY_MS for c in daily]
    flags = []
    for candle in four_hour:
        signal_close_time = candle.timestamp + FOUR_HOURS_MS
        idx = bisect_right(daily_close_times, signal_close_time) - 1
        if idx < 0 or daily_sma[idx] is None:
            flags.append(False)
        else:
            flags.append(daily[idx].close > daily_sma[idx])
    return flags


def write_candles(path: Path, candles: list[Candle]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["timestamp", "open", "high", "low", "close", "volume"])
        writer.writeheader()
        for c in candles:
            writer.writerow({
                "timestamp": c.timestamp, "open": c.open, "high": c.high,
                "low": c.low, "close": c.close, "volume": c.volume,
            })


def run(start_date: str, end_date: str, output_dir: Path):
    start = datetime.strptime(start_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    end = datetime.strptime(end_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    start_ms = int(start.timestamp() * 1000)
    end_ms = int((end.replace(hour=23, minute=59, second=59)).timestamp() * 1000) + 999
    warmup_start_ms = start_ms - (SMA_PERIOD + 10) * DAY_MS
    datasets, filters, asset_audit = {}, {}, {}

    for asset in UNIVERSE:
        symbol = asset + "USDT"
        try:
            four_hour = fetch_binance_4h(symbol, start_ms, end_ms)
            daily = fetch_binance_1d(symbol, warmup_start_ms, end_ms)
            if len(four_hour) < 60:
                raise ValueError(f"insufficient 4H history: {len(four_hour)} candles")
            if len(daily) < SMA_PERIOD:
                raise ValueError(f"insufficient daily history for SMA200: {len(daily)} candles")
            flags = daily_filter_flags(four_hour, daily)
            datasets[asset] = four_hour
            filters[asset] = flags
            removed = 0
            raw_signals = 0
            from research.backtest_v1 import _entry_signal, sma_series, rsi_wilder
            closes = [c.close for c in four_hour]
            ma20, ma50, rsi = sma_series(closes, 20), sma_series(closes, 50), rsi_wilder(closes, 14)
            from research.backtest_v1 import _entry_signal
            for i in range(1, len(four_hour) - 1):
                if _entry_signal(i, closes, ma20, ma50, rsi):
                    raw_signals += 1
                    if not flags[i]:
                        removed += 1
            asset_audit[asset] = {
                "status": "available", "four_hour_candles": len(four_hour),
                "daily_candles_including_warmup": len(daily),
                "first_4h_utc": datetime.fromtimestamp(four_hour[0].timestamp / 1000, timezone.utc).isoformat(),
                "last_4h_utc": datetime.fromtimestamp(four_hour[-1].timestamp / 1000, timezone.utc).isoformat(),
                "raw_v1_entry_signals": raw_signals,
                "signals_removed_by_daily_sma200": removed,
                "signals_passed_filter": raw_signals - removed,
            }
            write_candles(output_dir / "datasets" / f"{asset.lower()}_4h.csv", four_hour)
            write_candles(output_dir / "datasets" / f"{asset.lower()}_1d.csv", daily)
            asset_audit[asset]["4h_sha256"] = hashlib.sha256(
                (output_dir / "datasets" / f"{asset.lower()}_4h.csv").read_bytes()
            ).hexdigest()
            asset_audit[asset]["1d_sha256"] = hashlib.sha256(
                (output_dir / "datasets" / f"{asset.lower()}_1d.csv").read_bytes()
            ).hexdigest()
            print(f"{asset}: available; raw entries={raw_signals}; filtered={removed}")
        except Exception as exc:
            asset_audit[asset] = {"status": "unavailable", "error": str(exc)[:500]}
            print(f"{asset}: unavailable: {exc}")

    if len(datasets) != len(UNIVERSE):
        raise RuntimeError(
            f"Strict Binance-only run incomplete: {len(datasets)}/{len(UNIVERSE)} assets available. "
            "No partial-universe result is reported as comparable."
        )

    scenarios = []
    control_scenarios = []
    for slip in SLIPPAGE_BPS:
        control = run_portfolio(
            datasets, target_pct=TARGET_ALLOCATION_PCT,
            fee_bps=FEE_BPS, slippage_bps=slip,
        )
        control_trades = control.pop("trades")
        control_curve = control.pop("equity_curve")
        control_label = f"slippage_{slip:g}_bps"
        control_scenarios.append({"scenario": control_label, **control})
        for folder, rows in (("control_trades", control_trades), ("control_equity", control_curve)):
            if rows:
                path = output_dir / folder / f"{control_label}.csv"
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("w", newline="", encoding="utf-8") as handle:
                    writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)
        result = run_portfolio(
            datasets, target_pct=TARGET_ALLOCATION_PCT,
            fee_bps=FEE_BPS, slippage_bps=slip, entry_filter_flags=filters,
        )
        trades = result.pop("trades")
        curve = result.pop("equity_curve")
        label = f"slippage_{slip:g}_bps"
        scenarios.append({"scenario": label, **result})
        trade_path = output_dir / "trades" / f"{label}.csv"
        trade_path.parent.mkdir(parents=True, exist_ok=True)
        if trades:
            with trade_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(trades[0]))
                writer.writeheader()
                writer.writerows(trades)
        curve_path = output_dir / "equity" / f"{label}.csv"
        curve_path.parent.mkdir(parents=True, exist_ok=True)
        if curve:
            with curve_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(curve[0]))
                writer.writeheader()
                writer.writerows(curve)

    for asset in UNIVERSE:
        asset_audit[asset]["portfolio_v1_0bps"] = control_scenarios[0]["asset_results"][asset]
        asset_audit[asset]["portfolio_ma200_0bps"] = scenarios[0]["asset_results"][asset]

    report = {
        "experiment": "A_daily_sma200_filter_only",
        "market": "Binance Spot",
        "timeframe_signal": "4H",
        "filter": "latest fully closed daily close > SMA200 of daily closes; per asset",
        "daily_join": "daily candle close timestamp <= completed 4H signal candle close timestamp",
        "exit_rules": "unchanged audited v1 exits",
        "initial_equity_usdt": INITIAL_EQUITY,
        "position_target_pct": TARGET_ALLOCATION_PCT,
        "fee_bps_per_side": FEE_BPS,
        "slippage_bps_per_side": list(SLIPPAGE_BPS),
        "requested_start_utc": start_date, "requested_end_utc": end_date,
        "assets": asset_audit, "control_v1_portfolio_scenarios": control_scenarios,
        "experiment_a_portfolio_scenarios": scenarios,
        "limitations": [
            "Experiment A changes entries only; all v1 exits remain unchanged.",
            "Daily SMA200 requires 200 completed daily closes; earlier 4H signals are rejected until warm-up is complete.",
            "No production scanner, website, or Telegram logic is modified.",
        ],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "experiment_a_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = [
        "# Experiment A — daily SMA200 filter only", "",
        f"- Period: {start_date} through {end_date} UTC",
        "- Market: Binance Spot; 4H signals; per-asset daily SMA200 filter",
        "- Entry condition: most recent fully closed daily close strictly above its SMA200",
        "- v1 exits unchanged; long-only; next-4H-open fills",
        "- Shared capital: 10,000 USDT; 5% target notional per new position (research comparison only)",
        "- Fees: 10 bps per side; slippage: 0/2/5 bps per side", "",
        "## Per-asset signal filtering", "",
        "| Asset | Raw v1 entries | Removed by MA200 | Passed |",
        "|---|---:|---:|---:|",
    ]
    for asset in UNIVERSE:
        a = asset_audit[asset]
        lines.append(f"| {asset} | {a['raw_v1_entry_signals']} | {a['signals_removed_by_daily_sma200']} | {a['signals_passed_filter']} |")
    lines += ["", "## Shared-capital portfolio results", "",
              "| Slippage/side | Trades | Ending equity | Return | Max DD | Win rate | Profit factor | Fees |",
              "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for s in scenarios:
        lines.append(
            f"| {s['scenario'].replace('slippage_', '').replace('_bps', ' bps')} "
            f"| {s['trade_count']} | {s['ending_equity']:.2f} USDT "
            f"| {s['total_return_pct']:.2f}% | {s['max_drawdown_pct']:.2f}% "
            f"| {s['win_rate_pct']:.2f}% | {s['profit_factor']:.4f} | {s['total_fees']:.2f} USDT |"
        )
    lines += ["", "## Comparison with frozen v1 control", "",
              "| Slippage/side | v1 return | MA200 return | Difference | v1 max DD | MA200 max DD |",
              "|---:|---:|---:|---:|---:|---:|"]
    for base, exp in zip(control_scenarios, scenarios):
        lines.append(
            f"| {base['scenario'].replace('slippage_', '').replace('_bps', ' bps')} "
            f"| {base['total_return_pct']:.2f}% | {exp['total_return_pct']:.2f}% "
            f"| {exp['total_return_pct'] - base['total_return_pct']:+.2f} pp "
            f"| {base['max_drawdown_pct']:.2f}% | {exp['max_drawdown_pct']:.2f}% |"
        )
    lines += ["", "## Scope", "", "Research only. This experiment is not a production strategy and does not change the live scanner."]
    (output_dir / "EXPERIMENT_A_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="2023-12-14")
    parser.add_argument("--end", default="2026-12-12")
    parser.add_argument("--output-dir", type=Path, default=Path("experiment-a-output"))
    args = parser.parse_args()
    run(args.start, args.end, args.output_dir)


if __name__ == "__main__":
    main()
