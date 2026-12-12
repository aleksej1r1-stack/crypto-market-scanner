#!/usr/bin/env python3
"""Reproducible Binance-only 4H MA20/MA50 + RSI v1 research backtest.

Signals are evaluated on completed candle closes and filled at the next candle
open. Spot long-only, one position per symbol, all available cash per trade.
Primary run uses 10 bps fee per side and zero slippage; 2/5 bps slippage
sensitivities are also reported. This script never touches production signals.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from historical_data import dataset_metadata, fetch_binance_4h

UNIVERSE = [
    "BTC", "TAO", "FET", "RENDER", "VIRTUAL", "GRT", "ETH", "SOL",
    "INJ", "NEAR", "APT", "SEI", "ACE", "ZEC", "APE",
]
FEE_BPS = 10.0
SLIPPAGE_SCENARIOS_BPS = (0.0, 2.0, 5.0)
INITIAL_EQUITY = 10_000.0


def parse_utc_date(value: str, end_of_day: bool = False) -> int:
    date = datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    if end_of_day:
        date = date.replace(hour=23, minute=59, second=59, microsecond=999000)
    return int(date.timestamp() * 1000)


def sma_series(values: list[float], period: int) -> list[float | None]:
    result: list[float | None] = [None] * len(values)
    running = 0.0
    for i, value in enumerate(values):
        running += value
        if i >= period:
            running -= values[i - period]
        if i >= period - 1:
            result[i] = running / period
    return result


def rsi_wilder(values: list[float], period: int = 14) -> list[float | None]:
    result: list[float | None] = [None] * len(values)
    if len(values) <= period:
        return result
    changes = [values[i] - values[i - 1] for i in range(1, len(values))]
    avg_gain = sum(max(change, 0.0) for change in changes[:period]) / period
    avg_loss = sum(max(-change, 0.0) for change in changes[:period]) / period

    def value(gain: float, loss: float) -> float:
        if loss == 0:
            return 100.0 if gain else 50.0
        return 100.0 - 100.0 / (1.0 + gain / loss)

    result[period] = value(avg_gain, avg_loss)
    for i in range(period + 1, len(values)):
        change = changes[i - 1]
        avg_gain = (avg_gain * (period - 1) + max(change, 0.0)) / period
        avg_loss = (avg_loss * (period - 1) + max(-change, 0.0)) / period
        result[i] = value(avg_gain, avg_loss)
    return result


def _entry_signal(i, closes, ma20, ma50, rsi):
    return (
        i > 0
        and ma20[i - 1] is not None and ma50[i - 1] is not None
        and ma20[i] is not None and ma50[i] is not None and rsi[i] is not None
        and ma20[i - 1] <= ma50[i - 1]
        and ma20[i] > ma50[i]
        and closes[i] > ma50[i]
        and 50.0 <= rsi[i] <= 70.0
    )


def _exit_signal(i, ma20, ma50, rsi):
    return (
        i > 0
        and ma20[i - 1] is not None and ma50[i - 1] is not None
        and ma20[i] is not None and ma50[i] is not None and rsi[i] is not None
        and (
            (ma20[i - 1] >= ma50[i - 1] and ma20[i] < ma50[i])
            or rsi[i] > 80.0
        )
    )


def _drawdown_update(peak: float, max_dd: float, mark: float, adverse: float):
    peak = max(peak, mark)
    if peak > 0:
        max_dd = max(max_dd, (peak - adverse) / peak)
    return peak, max_dd


def backtest_v1(candles, *, fee_bps=FEE_BPS, slippage_bps=0.0):
    """Single-symbol spot long-only backtest with next-open fills and mark-to-market DD."""
    if len(candles) < 60:
        raise ValueError(f"not enough candles for MA50/RSI warm-up: {len(candles)}")
    if fee_bps < 0 or slippage_bps < 0:
        raise ValueError("fee and slippage must be non-negative")

    opens = [c.open for c in candles]
    highs = [c.high for c in candles]
    lows = [c.low for c in candles]
    closes = [c.close for c in candles]
    ma20 = sma_series(closes, 20)
    ma50 = sma_series(closes, 50)
    rsi = rsi_wilder(closes, 14)

    fee = fee_bps / 10_000.0
    slip = slippage_bps / 10_000.0
    cash = INITIAL_EQUITY
    position = None
    pending = None
    trades = []
    peak = INITIAL_EQUITY
    max_dd = 0.0

    def close_position(raw_exit, timestamp, reason):
        nonlocal cash, position
        fill = raw_exit * (1.0 - slip)
        exit_fee = position["quantity"] * fill * fee
        cash = position["quantity"] * fill - exit_fee
        gross_pnl = position["quantity"] * (raw_exit - position["raw_entry"])
        net_pnl = cash - position["equity_before"]
        total_fees = position["entry_fee"] + exit_fee
        trade = {
            "entry_timestamp": position["entry_timestamp"],
            "exit_timestamp": timestamp,
            "entry_price": position["entry_fill"],
            "exit_price": fill,
            "raw_entry_price": position["raw_entry"],
            "raw_exit_price": raw_exit,
            "quantity": position["quantity"],
            "exit_reason": reason,
            "gross_pnl": gross_pnl,
            "fees": total_fees,
            "net_pnl": net_pnl,
            "return_pct": net_pnl / position["equity_before"] * 100.0,
            "bars_held": max(1, (timestamp - position["entry_timestamp"]) // 14_400_000),
        }
        trades.append(trade)
        position = None

    for i, candle in enumerate(candles):
        # Execute orders generated only after the previous candle had closed.
        if pending == "ENTRY" and position is None:
            raw_entry = candle.open
            entry_fill = raw_entry * (1.0 + slip)
            entry_fee = cash * fee / (1.0 + fee)
            quantity = cash / (entry_fill * (1.0 + fee))
            equity_before = cash
            entry_fee = quantity * entry_fill * fee
            position = {
                "raw_entry": raw_entry,
                "entry_fill": entry_fill,
                "entry_timestamp": candle.timestamp,
                "quantity": quantity,
                "entry_fee": entry_fee,
                "equity_before": equity_before,
            }
            cash = 0.0
        elif pending == "EXIT" and position is not None:
            close_position(candle.open, candle.timestamp, "MA20_MA50_DOWN_OR_RSI_GT_80")
        pending = None

        # Mark-to-market at candle close; adverse intrabar low contributes to DD.
        if position is None:
            mark = adverse = cash
        else:
            mark = position["quantity"] * candle.close * (1.0 - fee)
            adverse = position["quantity"] * candle.low * (1.0 - fee)
        peak, max_dd = _drawdown_update(peak, max_dd, mark, adverse)

        # Signals become actionable only at this close; execute at next bar open.
        if i < len(candles) - 1:
            if position is None and _entry_signal(i, closes, ma20, ma50, rsi):
                pending = "ENTRY"
            elif position is not None and _exit_signal(i, ma20, ma50, rsi):
                pending = "EXIT"

    # Liquidate an open position at the final completed candle close.
    if position is not None:
        final = candles[-1]
        close_position(final.close, final.timestamp, "DATA_END")
        peak, max_dd = _drawdown_update(peak, max_dd, cash, cash)

    wins = [t for t in trades if t["net_pnl"] > 0]
    losses = [t for t in trades if t["net_pnl"] < 0]
    gross_wins = sum(t["net_pnl"] for t in wins)
    gross_losses = abs(sum(t["net_pnl"] for t in losses))
    return {
        "trade_count": len(trades),
        "win_rate_pct": len(wins) / len(trades) * 100.0 if trades else 0.0,
        "total_return_pct": (cash / INITIAL_EQUITY - 1.0) * 100.0,
        "ending_equity": cash,
        "initial_equity": INITIAL_EQUITY,
        "max_drawdown_pct": max_dd * 100.0,
        "profit_factor": gross_wins / gross_losses if gross_losses else None,
        "average_trade_return_pct": sum(t["return_pct"] for t in trades) / len(trades) if trades else 0.0,
        "average_win_pct": sum(t["return_pct"] for t in wins) / len(wins) if wins else 0.0,
        "average_loss_pct": sum(t["return_pct"] for t in losses) / len(losses) if losses else 0.0,
        "total_fees": sum(t["fees"] for t in trades),
        "trades": trades,
    }


def buy_and_hold(candles, *, fee_bps=FEE_BPS, slippage_bps=0.0):
    fee = fee_bps / 10_000.0
    slip = slippage_bps / 10_000.0
    entry = candles[0].open * (1.0 + slip)
    quantity = INITIAL_EQUITY / (entry * (1.0 + fee))
    exit_price = candles[-1].close * (1.0 - slip)
    ending = quantity * exit_price * (1.0 - fee)
    return (ending / INITIAL_EQUITY - 1.0) * 100.0


def write_csv(path: Path, rows: list[dict]):
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(start_date: str, end_date: str, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    data_dir = output_dir / "datasets"
    trades_dir = output_dir / "trades"
    data_dir.mkdir(exist_ok=True)
    trades_dir.mkdir(exist_ok=True)

    start_ms = parse_utc_date(start_date)
    end_ms = parse_utc_date(end_date, end_of_day=True)
    assets = []

    for asset in UNIVERSE:
        symbol = asset + "USDT"
        item = {"asset": asset, "symbol": symbol, "source": "Binance Spot"}
        try:
            candles = fetch_binance_4h(symbol, start_ms, end_ms)
            if len(candles) < 60:
                raise RuntimeError(f"insufficient history: {len(candles)} candles")
            csv_path = data_dir / f"{asset.lower()}_4h.csv"
            write_csv(csv_path, [
                {"timestamp": c.timestamp, "open": c.open, "high": c.high,
                 "low": c.low, "close": c.close, "volume": c.volume}
                for c in candles
            ])
            meta = dataset_metadata(csv_path, candles, symbol=symbol, source="Binance Spot")
            item.update({
                "status": "available",
                "row_count": meta["row_count"],
                "first_utc": datetime.fromtimestamp(meta["first_timestamp"] / 1000, timezone.utc).isoformat(),
                "last_utc": datetime.fromtimestamp(meta["last_timestamp"] / 1000, timezone.utc).isoformat(),
                "sha256": meta["sha256"],
            })
            item["results"] = {}
            for slip_bps in SLIPPAGE_SCENARIOS_BPS:
                result = backtest_v1(candles, fee_bps=FEE_BPS, slippage_bps=slip_bps)
                trades = result.pop("trades")
                label = f"slippage_{slip_bps:g}_bps"
                item["results"][label] = {
                    **result,
                    "buy_and_hold_return_pct": buy_and_hold(candles, fee_bps=FEE_BPS, slippage_bps=slip_bps),
                }
                if slip_bps == 0:
                    write_csv(trades_dir / f"{asset.lower()}_trades.csv", trades)
            item["status_note"] = "Binance-only; no cross-exchange substitution; all-in single-symbol compounding."
        except Exception as exc:
            item.update({"status": "unavailable", "error": str(exc)[:500]})
        assets.append(item)
        print(f"{asset}: {item['status']} {item.get('row_count', '')} {item.get('error', '')}")

    available = [a for a in assets if a["status"] == "available"]
    report = {
        "strategy": "4H MA20/MA50 bullish crossover + close above MA50 + RSI14 50-70; exit on bearish crossover or RSI14 > 80",
        "strategy_version": "v1-reproduction-1.0",
        "market_type": "Binance Spot",
        "side": "LONG only",
        "execution": "signal on completed candle close; entry/exit at next candle open; forced liquidation at final close",
        "fee_bps_per_side": FEE_BPS,
        "slippage_scenarios_bps_per_side": list(SLIPPAGE_SCENARIOS_BPS),
        "capital_model": "independent per-symbol account; initial 10000 USDT; all available cash per trade; compounding; one position per symbol",
        "drawdown_method": "mark-to-market at candle close with intrabar candle low as adverse excursion; estimated exit fee included",
        "requested_start_utc": start_date,
        "requested_end_utc": end_date,
        "assets_requested": len(UNIVERSE),
        "assets_available": len(available),
        "assets_unavailable": len(assets) - len(available),
        "results": assets,
        "limitations": [
            "This is an independent reproducible interpretation of the supplied v1 rules, not proof of how the earlier 460-trade report was calculated.",
            "No funding is modeled because this is Spot long-only.",
            "No additional slippage is assumed in the primary 0 bps scenario; 2 and 5 bps per side are sensitivity cases.",
            "Each symbol is simulated as an independent fully invested account; results are not a combined 15-coin portfolio.",
            "Historical listing start differs by asset; no pre-listing candles are invented.",
        ],
    }
    (output_dir / "backtest-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = []
    for asset in available:
        base = asset["results"]["slippage_0_bps"]
        summary.append({
            "asset": asset["asset"],
            "candles": asset["row_count"],
            "first_utc": asset["first_utc"],
            "trades": base["trade_count"],
            "win_rate_pct": round(base["win_rate_pct"], 3),
            "total_return_pct": round(base["total_return_pct"], 3),
            "max_drawdown_pct": round(base["max_drawdown_pct"], 3),
            "profit_factor": round(base["profit_factor"], 4) if base["profit_factor"] is not None else "",
            "buy_hold_return_pct": round(base["buy_and_hold_return_pct"], 3),
        })
    write_csv(output_dir / "summary.csv", summary)
    print(json.dumps({
        "assets_requested": len(UNIVERSE),
        "assets_available": len(available),
        "assets_unavailable": len(assets) - len(available),
        "report": str(output_dir / "backtest-report.json"),
    }, ensure_ascii=False))
    return 0 if len(available) == len(UNIVERSE) else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default="2023-12-14")
    parser.add_argument("--end", default="2026-12-12")
    parser.add_argument("--output-dir", default="research-output")
    args = parser.parse_args()
    return run(args.start, args.end, Path(args.output_dir))


if __name__ == "__main__":
    raise SystemExit(main())
