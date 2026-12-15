#!/usr/bin/env python3
"""Frozen Binance Spot Intraday (1H) and Swing (1D) research for TASK-024.

No strategy parameters are optimized. Signals use completed candles and fill at
the next exact interval open. This module is research-only and does not import
or modify production signal logic.
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_URL = "https://data-api.binance.vision/api/v3/klines"
UNIVERSE = [
    "BTC", "TAO", "FET", "RENDER", "VIRTUAL", "GRT", "ETH", "SOL",
    "INJ", "NEAR", "APT", "SEI", "ACE", "ZEC", "APE",
]
FEE_BPS = 10.0
SLIPPAGE_BPS = 5.0
POSITION_PCT = 5.0
MAX_POSITIONS = 15
INITIAL_EQUITY = 10_000.0
BAR_MS = {"1d": 86_400_000, "1h": 3_600_000}
REQUEST_PAUSE_SECONDS = 0.25
UTC = timezone.utc


class BinanceSourceStopped(RuntimeError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class AssetUnavailable(RuntimeError):
    pass


def utc_ms(value: datetime) -> int:
    return int(value.timestamp() * 1000)


def iso_ms(value: int) -> str:
    return datetime.fromtimestamp(value / 1000, UTC).isoformat()


def sma(values, period):
    out = [None] * len(values)
    running = 0.0
    for i, value in enumerate(values):
        running += value
        if i >= period:
            running -= values[i - period]
        if i >= period - 1:
            out[i] = running / period
    return out


def rsi_wilder(values, period=14):
    out = [None] * len(values)
    if len(values) <= period:
        return out
    gains = []
    losses = []
    for i in range(1, period + 1):
        delta = values[i] - values[i - 1]
        gains.append(max(delta, 0.0))
        losses.append(max(-delta, 0.0))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period

    def value(gain, loss):
        if loss == 0:
            return 100.0 if gain > 0 else 50.0
        rs = gain / loss
        return 100.0 - 100.0 / (1.0 + rs)

    out[period] = value(avg_gain, avg_loss)
    for i in range(period + 1, len(values)):
        delta = values[i] - values[i - 1]
        gain = max(delta, 0.0)
        loss = max(-delta, 0.0)
        avg_gain = ((period - 1) * avg_gain + gain) / period
        avg_loss = ((period - 1) * avg_loss + loss) / period
        out[i] = value(avg_gain, avg_loss)
    return out


def fetch_klines(symbol, interval, start_ms, end_ms, *, pause=REQUEST_PAUSE_SECONDS):
    """Sequential public Binance REST download; stops immediately on 429/403/451."""
    step = BAR_MS[interval]
    cursor = start_ms
    rows = []
    requests = 0
    while cursor < end_ms:
        query = urllib.parse.urlencode({
            "symbol": symbol, "interval": interval,
            "startTime": cursor, "endTime": end_ms, "limit": 1000,
        })
        request = urllib.request.Request(
            f"{BASE_URL}?{query}",
            headers={"User-Agent": "CryptoScannerPro-Research/1.0"},
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
                requests += 1
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:300]
            if exc.code in (403, 429, 451):
                raise BinanceSourceStopped(exc.code, f"HTTP {exc.code} {symbol} {interval}: {body}") from exc
            if exc.code == 400:
                raise AssetUnavailable(f"HTTP 400 {symbol} {interval}: {body}") from exc
            raise BinanceSourceStopped(exc.code, f"HTTP {exc.code} {symbol} {interval}: {body}") from exc
        except Exception as exc:
            raise BinanceSourceStopped("NETWORK", f"{type(exc).__name__}: {exc}") from exc

        if not isinstance(payload, list):
            raise BinanceSourceStopped("BAD_RESPONSE", f"Unexpected Binance response for {symbol} {interval}: {str(payload)[:300]}")
        if not payload:
            break
        for item in payload:
            open_time = int(item[0])
            close_time = int(item[6])
            if close_time < end_ms:
                rows.append({
                    "timestamp": open_time,
                    "open": float(item[1]),
                    "high": float(item[2]),
                    "low": float(item[3]),
                    "close": float(item[4]),
                    "volume": float(item[5]),
                    "quote_volume": float(item[7]),
                    "close_time": close_time,
                })
        last_open = int(payload[-1][0])
        next_cursor = last_open + step
        if next_cursor <= cursor:
            raise BinanceSourceStopped("PAGINATION", f"Pagination did not advance for {symbol} {interval}")
        cursor = next_cursor
        if len(payload) < 1000:
            break
        time.sleep(pause)

    rows.sort(key=lambda row: row["timestamp"])
    deduped = []
    seen = set()
    for row in rows:
        if row["timestamp"] not in seen:
            deduped.append(row)
            seen.add(row["timestamp"])
    if not deduped:
        raise AssetUnavailable(f"No closed {interval} Binance candles for {symbol}")
    return deduped, requests


def dataset_quality(rows, interval):
    step = BAR_MS[interval]
    timestamps = [row["timestamp"] for row in rows]
    gaps = []
    for left, right in zip(timestamps, timestamps[1:]):
        if right - left != step:
            gaps.append({"after": iso_ms(left), "before": iso_ms(right), "missing_bars": max(0, (right-left)//step-1)})
    invalid = []
    for row in rows:
        if not all(row[key] > 0 for key in ("open", "high", "low", "close")):
            invalid.append(row["timestamp"])
        if row["high"] < max(row["open"], row["close"], row["low"]):
            invalid.append(row["timestamp"])
        if row["low"] > min(row["open"], row["close"], row["high"]):
            invalid.append(row["timestamp"])
    return {
        "rows": len(rows),
        "first_utc": iso_ms(rows[0]["timestamp"]),
        "last_utc": iso_ms(rows[-1]["timestamp"]),
        "gaps": len(gaps),
        "gap_examples": gaps[:10],
        "invalid_ohlc_rows": len(set(invalid)),
        "sha256": hashlib.sha256(
            ("\n".join(
                f'{r["timestamp"]},{r["open"]},{r["high"]},{r["low"]},{r["close"]},{r["volume"]},{r["quote_volume"]}'
                for r in rows
            ) + "\n").encode("utf-8")
        ).hexdigest(),
    }


def prepare_signals(rows, mode, daily_rows=None):
    closes = [row["close"] for row in rows]
    ma20 = sma(closes, 20)
    ma50 = sma(closes, 50)
    ma200 = sma(closes, 200) if mode == "swing" else None
    rsi14 = rsi_wilder(closes, 14)
    daily_filter = None
    if mode == "intraday":
        if not daily_rows:
            raise ValueError("Intraday requires daily candles for the daily SMA200 filter")
        daily_sma200 = sma([row["close"] for row in daily_rows], 200)
        daily_close_times = [row["close_time"] for row in daily_rows]
        daily_filter = []
        for row in rows:
            index = bisect.bisect_right(daily_close_times, row["close_time"]) - 1
            daily_filter.append(
                daily_sma200[index] if index >= 0 else None
            )

    entries = [False] * len(rows)
    exits = [False] * len(rows)
    for i in range(1, len(rows)):
        if any(value is None for value in (ma20[i-1], ma50[i-1], ma20[i], ma50[i], rsi14[i], rsi14[i-1])):
            continue
        cross_up_to_ma20 = closes[i-1] < ma20[i-1] and closes[i] > ma20[i]
        common = (
            ma20[i] > ma50[i]
            and cross_up_to_ma20
            and 45.0 <= rsi14[i] <= 65.0
        )
        if mode == "swing":
            entries[i] = (
                common
                and ma200[i] is not None
                and ma200[i-30] is not None
                and closes[i] > ma200[i]
                and ma200[i] > ma200[i-30]
            )
        elif mode == "intraday":
            entries[i] = (
                common
                and daily_filter[i] is not None
                and closes[i] > daily_filter[i]
            )
        else:
            raise ValueError(f"Unknown mode: {mode}")

        exits[i] = ma20[i-1] >= ma50[i-1] and ma20[i] < ma50[i]
    return entries, exits


def _equity_at_or_before(curve, timestamp, default):
    result = default
    for point in curve:
        if point["timestamp"] > timestamp:
            break
        result = point["equity"]
    return result


def _period_return(curve, start_ms, end_ms, initial_equity):
    if not curve:
        return None
    before = [p for p in curve if p["timestamp"] < start_ms]
    inside = [p for p in curve if start_ms <= p["timestamp"] < end_ms]
    if not inside:
        return None
    start_equity = before[-1]["equity"] if before else initial_equity
    end_equity = inside[-1]["equity"]
    if start_equity <= 0:
        return None
    return (end_equity / start_equity - 1.0) * 100.0


def simulate_portfolio(asset_data, *, interval, start_ms, end_ms):
    """Shared 10k account; 5% equity target per position; max 15; long-only."""
    step = BAR_MS[interval]
    fee = FEE_BPS / 10_000.0
    slip = SLIPPAGE_BPS / 10_000.0
    by_time = defaultdict(dict)
    signals = {}
    last_index = {}
    for asset, item in asset_data.items():
        rows = item["rows"]
        entries, exits = item["signals"]
        signals[asset] = (entries, exits)
        last_index[asset] = {row["timestamp"]: i for i, row in enumerate(rows)}
        for index, row in enumerate(rows):
            if start_ms <= row["timestamp"] < end_ms:
                by_time[row["timestamp"]][asset] = (index, row)

    timeline = sorted(by_time)
    if not timeline:
        return {"status": "NO_CANDLES", "trade_count": 0, "total_return_pct": None}
    pending = defaultdict(list)
    for asset, item in asset_data.items():
        entries, exits = signals[asset]
        for index, row in enumerate(item["rows"]):
            fill_time = row["timestamp"] + step
            if start_ms <= fill_time < end_ms:
                if entries[index]:
                    pending[fill_time].append((asset, "ENTRY"))
                if exits[index]:
                    pending[fill_time].append((asset, "EXIT"))

    cash = INITIAL_EQUITY
    positions = {}
    trades = []
    curve = []
    peak = INITIAL_EQUITY
    max_dd = 0.0
    total_entry_fees = 0.0
    total_exit_fees = 0.0
    total_slippage = 0.0
    max_positions_seen = 0
    entry_signals_seen = 0
    stale_marks = 0
    last_rows = {}

    for timestamp in timeline:
        current = by_time[timestamp]
        for asset, (_, row) in current.items():
            last_rows[asset] = row
        orders = pending.pop(timestamp, [])

        # Scheduled exits execute first at the next exact interval open.
        for asset, action in orders:
            if action != "EXIT" or asset not in positions or asset not in current:
                continue
            row = current[asset][1]
            position = positions.pop(asset)
            exit_fill = row["open"] * (1.0 - slip)
            exit_fee = position["quantity"] * exit_fill * fee
            proceeds = position["quantity"] * exit_fill - exit_fee
            cash += proceeds
            total_exit_fees += exit_fee
            total_slippage += position["quantity"] * (row["open"] - exit_fill)
            net_pnl = proceeds - position["allocated_cash"]
            trades.append({
                "asset": asset,
                "entry_timestamp": position["entry_timestamp"],
                "exit_timestamp": timestamp,
                "entry_price": position["entry_fill"],
                "exit_price": exit_fill,
                "allocated_cash": position["allocated_cash"],
                "net_pnl": net_pnl,
                "return_pct": net_pnl / position["allocated_cash"] * 100.0,
                "bars_held": (timestamp - position["entry_timestamp"]) // step,
                "entry_fee": position["entry_fee"],
                "exit_fee": exit_fee,
                "exit_reason": "MA20_MA50_CROSS_DOWN",
            })

        entries = [
            asset for asset, action in orders
            if action == "ENTRY" and asset not in positions and asset in current
        ]
        if entries:
            entry_signals_seen += len(entries)
            equity_at_open = cash
            for asset, position in positions.items():
                row = current[asset][1] if asset in current else last_rows.get(asset)
                if row is not None:
                    if asset not in current:
                        stale_marks += 1
                    equity_at_open += position["quantity"] * row["open"] * (1.0 - slip) * (1.0 - fee)
            available_slots = max(0, MAX_POSITIONS - len(positions))
            entries = sorted(entries)[:available_slots]
            desired_each = equity_at_open * POSITION_PCT / 100.0
            allocation = min(desired_each, cash / len(entries)) if entries else 0.0
            for asset in entries:
                row = current[asset][1]
                entry_fill = row["open"] * (1.0 + slip)
                quantity = allocation / (entry_fill * (1.0 + fee))
                entry_fee = quantity * entry_fill * fee
                cash -= allocation
                total_entry_fees += entry_fee
                total_slippage += quantity * (entry_fill - row["open"])
                positions[asset] = {
                    "quantity": quantity,
                    "allocated_cash": allocation,
                    "entry_timestamp": timestamp,
                    "entry_fill": entry_fill,
                    "entry_fee": entry_fee,
                }

        mark = cash
        adverse = cash
        for asset, position in positions.items():
            row = current[asset][1] if asset in current else last_rows.get(asset)
            if row is None:
                continue
            if asset not in current:
                stale_marks += 1
            mark += position["quantity"] * row["close"] * (1.0 - slip) * (1.0 - fee)
            adverse += position["quantity"] * row["low"] * (1.0 - slip) * (1.0 - fee)
        peak = max(peak, mark)
        if peak > 0:
            max_dd = max(max_dd, (peak - adverse) / peak)
        max_positions_seen = max(max_positions_seen, len(positions))
        curve.append({
            "timestamp": timestamp,
            "equity": mark,
            "adverse_equity": adverse,
            "cash": cash,
            "open_positions": len(positions),
        })

    # End-of-window liquidation at the final available close.
    final_timestamp = timeline[-1]
    for asset, position in list(positions.items()):
        row = last_rows.get(asset)
        if row is None:
            continue
        exit_fill = row["close"] * (1.0 - slip)
        exit_fee = position["quantity"] * exit_fill * fee
        proceeds = position["quantity"] * exit_fill - exit_fee
        cash += proceeds
        total_exit_fees += exit_fee
        total_slippage += position["quantity"] * (row["close"] - exit_fill)
        net_pnl = proceeds - position["allocated_cash"]
        trades.append({
            "asset": asset,
            "entry_timestamp": position["entry_timestamp"],
            "exit_timestamp": final_timestamp,
            "entry_price": position["entry_fill"],
            "exit_price": exit_fill,
            "allocated_cash": position["allocated_cash"],
            "net_pnl": net_pnl,
            "return_pct": net_pnl / position["allocated_cash"] * 100.0,
            "bars_held": (final_timestamp - position["entry_timestamp"]) // step,
            "entry_fee": position["entry_fee"],
            "exit_fee": exit_fee,
            "exit_reason": "DATA_END",
        })
    peak = max(peak, cash)
    if peak > 0:
        max_dd = max(max_dd, (peak - cash) / peak)
    if curve:
        curve[-1]["equity"] = cash
        curve[-1]["adverse_equity"] = cash
        curve[-1]["cash"] = cash
        curve[-1]["open_positions"] = 0

    wins = [trade for trade in trades if trade["net_pnl"] > 0]
    losses = [trade for trade in trades if trade["net_pnl"] < 0]
    gross_wins = sum(trade["net_pnl"] for trade in wins)
    gross_losses = abs(sum(trade["net_pnl"] for trade in losses))
    ending = cash
    return {
        "status": "COMPLETED",
        "initial_equity_usdt": INITIAL_EQUITY,
        "ending_equity_usdt": ending,
        "total_return_pct": (ending / INITIAL_EQUITY - 1.0) * 100.0,
        "trade_count": len(trades),
        "win_rate_pct": len(wins) / len(trades) * 100.0 if trades else 0.0,
        "profit_factor": gross_wins / gross_losses if gross_losses else None,
        "max_drawdown_pct": max_dd * 100.0,
        "fees_usdt": total_entry_fees + total_exit_fees,
        "entry_fees_usdt": total_entry_fees,
        "exit_fees_usdt": total_exit_fees,
        "estimated_slippage_cost_usdt": total_slippage,
        "max_open_positions": max_positions_seen,
        "entry_signals_seen": entry_signals_seen,
        "stale_mark_observations": stale_marks,
        "first_timestamp": iso_ms(timeline[0]),
        "last_timestamp": iso_ms(final_timestamp),
        "trades": trades,
        "equity_curve": curve,
    }


def benchmark_buy_hold(rows, *, start_ms, end_ms):
    selected = [row for row in rows if start_ms <= row["timestamp"] < end_ms]
    if not selected:
        return {"status": "NO_CANDLES", "return_pct": None, "max_drawdown_pct": None}
    fee = FEE_BPS / 10_000.0
    slip = SLIPPAGE_BPS / 10_000.0
    first = selected[0]
    last = selected[-1]
    entry = first["open"] * (1.0 + slip)
    quantity = INITIAL_EQUITY / (entry * (1.0 + fee))
    ending = quantity * last["close"] * (1.0 - slip) * (1.0 - fee)
    peak = INITIAL_EQUITY
    max_dd = 0.0
    for row in selected:
        mark = quantity * row["close"] * (1.0 - slip) * (1.0 - fee)
        adverse = quantity * row["low"] * (1.0 - slip) * (1.0 - fee)
        peak = max(peak, mark)
        max_dd = max(max_dd, (peak - adverse) / peak)
    return {
        "status": "COMPLETED",
        "return_pct": (ending / INITIAL_EQUITY - 1.0) * 100.0,
        "max_drawdown_pct": max_dd * 100.0,
        "ending_equity_usdt": ending,
        "first_open_utc": iso_ms(first["timestamp"]),
        "last_close_utc": iso_ms(last["close_time"]),
    }


def summarize_period(result, start_ms, end_ms):
    if result.get("status") != "COMPLETED":
        return {}
    curve = result["equity_curve"]
    midpoint = start_ms + (end_ms - start_ms) // 2
    years = {}
    first_year = datetime.fromtimestamp(start_ms / 1000, UTC).year
    last_year = datetime.fromtimestamp((end_ms - 1) / 1000, UTC).year
    for year in range(first_year, last_year + 1):
        year_start = utc_ms(datetime(year, 1, 1, tzinfo=UTC))
        year_end = utc_ms(datetime(year + 1, 1, 1, tzinfo=UTC))
        if year_start < end_ms and year_end > start_ms:
            years[str(year)] = _period_return(curve, max(start_ms, year_start), min(end_ms, year_end), INITIAL_EQUITY)
    trades = result["trades"]
    result["first_half_return_pct"] = _period_return(curve, start_ms, midpoint, INITIAL_EQUITY)
    result["second_half_return_pct"] = _period_return(curve, midpoint, end_ms, INITIAL_EQUITY)
    result["yearly_returns_pct"] = years
    result["asset_trade_counts"] = {
        asset: sum(1 for trade in trades if trade["asset"] == asset)
        for asset in sorted({trade["asset"] for trade in trades})
    }
    result["trades"] = [
        {**trade, "entry_utc": iso_ms(trade["entry_timestamp"]), "exit_utc": iso_ms(trade["exit_timestamp"])}
        for trade in trades
    ]
    result.pop("equity_curve", None)
    return result


def run_research(output_dir: Path, *, now=None):
    now = now or datetime.now(UTC)
    now_ms = utc_ms(now)
    output_dir.mkdir(parents=True, exist_ok=True)
    data_dir = output_dir / "datasets"
    data_dir.mkdir(exist_ok=True)
    eval_start_intraday = now - timedelta(days=730)
    eval_start_intraday = eval_start_intraday.replace(minute=0, second=0, microsecond=0)
    eval_start_intraday_ms = utc_ms(eval_start_intraday)
    eval_start_swing_ms = utc_ms(datetime(2021, 1, 1, tzinfo=UTC))
    eval_start_legacy_ms = utc_ms(datetime(2019, 1, 1, tzinfo=UTC))
    eval_end_ms = now_ms
    legacy_end_ms = utc_ms(datetime(2021, 1, 1, tzinfo=UTC))
    assets = {}
    request_count = 0
    unavailable = {}
    source_status = "OK"
    source_error = None

    for asset in UNIVERSE:
        symbol = asset + "USDT"
        try:
            daily, requests = fetch_klines(
                symbol, "1d", utc_ms(datetime(2018, 1, 1, tzinfo=UTC)), eval_end_ms
            )
            request_count += requests
            hourly, requests = fetch_klines(
                symbol, "1h", eval_start_intraday_ms - 7 * BAR_MS["1d"], eval_end_ms
            )
            request_count += requests
            daily_quality = dataset_quality(daily, "1d")
            hourly_quality = dataset_quality(hourly, "1h")
            for interval, rows in (("1d", daily), ("1h", hourly)):
                path = data_dir / f"{asset.lower()}_{interval}.csv"
                with path.open("w", encoding="utf-8", newline="") as handle:
                    import csv
                    writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)
            daily_by_close = [row["close_time"] for row in daily]
            daily_sma200 = sma([row["close"] for row in daily], 200)
            assets[asset] = {
                "symbol": symbol,
                "daily_rows": daily,
                "hourly_rows": hourly,
                "daily_quality": daily_quality,
                "hourly_quality": hourly_quality,
                "daily_sma200": daily_sma200,
                "daily_close_times": daily_by_close,
            }
            print(f"TASK024_DATA {asset} daily={len(daily)} hourly={len(hourly)} requests={request_count}")
        except AssetUnavailable as exc:
            unavailable[asset] = str(exc)
            print(f"TASK024_UNAVAILABLE {asset}: {exc}")
        except BinanceSourceStopped as exc:
            source_status = str(exc.status)
            source_error = str(exc)
            print(f"TASK024_SOURCE_STOPPED {source_status}: {source_error}")
            break

    expected = len(UNIVERSE)
    downloaded = len(assets)
    report = {
        "task": "TASK-024",
        "generated_utc": now.isoformat(),
        "source": "Binance Spot public REST data-api.binance.vision only",
        "source_status": source_status,
        "source_error": source_error,
        "requests_completed": request_count,
        "universe": UNIVERSE,
        "assets_expected": expected,
        "assets_downloaded": downloaded,
        "assets_unavailable": unavailable,
        "evaluation": {
            "swing_main": {"start_utc": iso_ms(eval_start_swing_ms), "end_exclusive_utc": iso_ms(eval_end_ms), "timeframe": "1d"},
            "swing_legacy": {"start_utc": iso_ms(eval_start_legacy_ms), "end_exclusive_utc": iso_ms(legacy_end_ms), "timeframe": "1d"},
            "intraday": {"start_utc": iso_ms(eval_start_intraday_ms), "end_exclusive_utc": iso_ms(eval_end_ms), "timeframe": "1h", "requested_days": 730},
        },
        "method": {
            "swing_entry": "Daily SMA20>SMA50; previous daily close<SMA20(previous); current daily close>SMA20; RSI14 45..65 inclusive; close>SMA200; SMA200>SMA200 30 completed daily bars earlier.",
            "swing_exit": "Daily SMA20 crosses below SMA50.",
            "intraday_entry": "1H SMA20>SMA50; previous 1H close<SMA20(previous); current 1H close>SMA20; RSI14 45..65 inclusive; 1H close>the latest fully closed daily SMA200 available at that 1H close.",
            "intraday_exit": "1H SMA20 crosses below SMA50.",
            "execution": "Signals use completed bars only; fill at next exact interval candle open; no gap-fill; open positions liquidated at final available close.",
            "portfolio": "10,000 USDT shared cash; 5% of current equity target per entry; max 15 open positions; one position per asset; long-only Binance Spot; no leverage; no stop-loss or trailing stop.",
            "costs": "10 bps fee per side plus 5 bps adverse slippage per side.",
            "rsi": "Wilder RSI(14).",
            "parameters_frozen": True,
        },
        "data": {},
        "results": {},
        "benchmarks": {},
        "limitations": [
            "Current Binance Spot symbol endpoints do not provide a complete historical delisted-symbol catalogue; fixed universe is evaluated only where Binance returns candles.",
            "Missing bars are not fabricated. Internal gaps are counted and shown; signals fill only at the exact next interval open.",
            "Intraday daily SMA200 uses the latest daily candle whose close time is no later than the 1H signal candle close time.",
            "No spread, market impact, minimum order size, tax, or liquidity capacity model beyond fixed 5 bps adverse slippage per side.",
            "A historical Strategy A reference of +37.08% on 14 assets (without ACE) is supplied by the task; it is not recomputed in this experiment and is a 4H strategy, not a same-timeframe control.",
            "The 2019–2020 legacy swing period is separate from the primary 2021–current swing period.",
        ],
    }
    for asset, item in assets.items():
        report["data"][asset] = {
            "symbol": item["symbol"],
            "daily": item["daily_quality"],
            "hourly": item["hourly_quality"],
        }

    if downloaded != expected:
        report["status"] = "INCOMPLETE_DATA"
        report["results_note"] = "No full-universe portfolio performance is reported because the frozen 15-asset universe was not completely downloaded."
    else:
        for mode, interval, start_ms, end_ms in (
            ("swing_main", "1d", eval_start_swing_ms, eval_end_ms),
            ("swing_legacy", "1d", eval_start_legacy_ms, legacy_end_ms),
            ("intraday", "1h", eval_start_intraday_ms, eval_end_ms),
        ):
            mode_assets = {}
            for asset, item in assets.items():
                rows = item["daily_rows"] if interval == "1d" else item["hourly_rows"]
                daily_rows = None if interval == "1d" else item["daily_rows"]
                signals = prepare_signals(rows, "swing" if interval == "1d" else "intraday", daily_rows)
                mode_assets[asset] = {"rows": rows, "signals": signals}
            result = simulate_portfolio(mode_assets, interval=interval, start_ms=start_ms, end_ms=end_ms)
            result = summarize_period(result, start_ms, end_ms)
            report["results"][mode] = result
            report["benchmarks"][mode] = benchmark_buy_hold(
                assets["BTC"]["daily_rows"] if interval == "1d" else assets["BTC"]["hourly_rows"],
                start_ms=start_ms, end_ms=end_ms,
            )
        report["status"] = "COMPLETED"

    path = output_dir / "task024_summary.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log_summary = json.loads(json.dumps(report))
    for mode_result in log_summary.get("results", {}).values():
        mode_result.pop("trades", None)
    print("TASK024_SUMMARY_JSON=" + json.dumps(log_summary, ensure_ascii=False, separators=(",", ":")))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="research-output/task024")
    args = parser.parse_args()
    result = run_research(Path(args.output_dir))
    return 0 if result["status"] == "COMPLETED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
