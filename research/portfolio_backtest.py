#!/usr/bin/env python3
"""Capital-constrained multi-asset portfolio replay for the 4H v1 strategy.

Uses the exact indicator and signal implementation from backtest_v1.py.
Signals are generated at completed 4H closes and filled at the next candle open.
Spot long-only; shared cash account; no leverage; pro-rata allocation for
simultaneous entries; no stop-loss exists in v1, so risk-per-trade is undefined.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backtest_core import Candle
from research.backtest_v1 import _entry_signal, _exit_signal, rsi_wilder, sma_series

UNIVERSE = [
    "BTC", "TAO", "FET", "RENDER", "VIRTUAL", "GRT", "ETH", "SOL",
    "INJ", "NEAR", "APT", "SEI", "ACE", "ZEC", "APE",
]
INITIAL_EQUITY = 10_000.0
FEE_BPS = 10.0
SLIPPAGE_BPS = (0.0, 2.0, 5.0)
TARGET_ALLOCATION_PCTS = (5.0, 10.0, 20.0)
BAR_MS = 14_400_000


def pro_rata_allocation(cash: float, equity: float, target_pct: float, signal_count: int):
    """Equal allocation per simultaneous signal, never spending more than cash."""
    if signal_count <= 0 or cash <= 0 or equity <= 0 or target_pct <= 0:
        return 0.0
    desired = equity * target_pct / 100.0
    return min(desired, cash / signal_count)


def load_candles(path: Path):
    rows = []
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            rows.append(Candle(
                int(row["timestamp"]), float(row["open"]), float(row["high"]),
                float(row["low"]), float(row["close"]), float(row["volume"]),
            ))
    if len(rows) < 60:
        raise ValueError(f"{path}: insufficient history ({len(rows)} candles)")
    return rows


def prepare_asset(candles, *, exit_rsi_gt_80=True):
    closes = [c.close for c in candles]
    ma20 = sma_series(closes, 20)
    ma50 = sma_series(closes, 50)
    rsi = rsi_wilder(closes, 14)
    entries = [False] * len(candles)
    exits = [False] * len(candles)
    for i in range(1, len(candles)):
        entries[i] = _entry_signal(i, closes, ma20, ma50, rsi)
        if exit_rsi_gt_80:
            exits[i] = _exit_signal(i, ma20, ma50, rsi)
        else:
            exits[i] = (
                ma20[i - 1] is not None and ma50[i - 1] is not None
                and ma20[i] is not None and ma50[i] is not None
                and ma20[i - 1] >= ma50[i - 1] and ma20[i] < ma50[i]
            )
    return entries, exits


def run_portfolio(datasets, *, target_pct, fee_bps=FEE_BPS, slippage_bps=0.0, entry_filter_flags=None, entry_signal_overrides=None, exit_rsi_gt_80=True, start_timestamp=None, end_timestamp=None, stop_loss_pct=None, trailing_stop_pct=None, trailing_activation_pct=10.0):
    fee = fee_bps / 10_000.0
    slip = slippage_bps / 10_000.0
    bars = {}
    signals = {}
    by_time = defaultdict(dict)
    for asset, candles in datasets.items():
        bars[asset] = candles
        signals[asset] = prepare_asset(candles, exit_rsi_gt_80=exit_rsi_gt_80)
        if entry_signal_overrides is not None:
            override = entry_signal_overrides.get(asset)
            if override is None or len(override) != len(candles):
                raise ValueError(f"missing or misaligned entry signal override for {asset}")
            _, exits = signals[asset]
            signals[asset] = ([bool(x) for x in override], exits)
        if entry_filter_flags is not None:
            flags = entry_filter_flags.get(asset)
            if flags is None or len(flags) != len(candles):
                raise ValueError(f"missing or misaligned entry filter flags for {asset}")
            entries, exits = signals[asset]
            signals[asset] = ([entry and bool(allowed) for entry, allowed in zip(entries, flags)], exits)
        for index, candle in enumerate(candles):
            by_time[candle.timestamp][asset] = (index, candle)

    timeline = sorted(by_time)
    # Optional independent evaluation window. Keep one preceding candle so a signal
    # confirmed immediately before the window can fill at the first in-window open.
    if start_timestamp is not None:
        timeline = [t for t in timeline if t >= start_timestamp - BAR_MS]
    if end_timestamp is not None:
        timeline = [t for t in timeline if t < end_timestamp]
    if not timeline:
        raise ValueError("No candles in requested portfolio window")
    pending = defaultdict(list)
    positions = {}
    cash = INITIAL_EQUITY
    peak_equity = INITIAL_EQUITY
    max_drawdown = 0.0
    max_positions = 0
    max_exposure = 0.0
    trades = []
    equity_curve = []
    entry_fees_total = 0.0
    exit_fees_total = 0.0
    entry_signals_seen = 0
    skipped_zero_cash = 0
    partially_scaled_batches = 0

    for timestamp in timeline:
        current = by_time[timestamp]
        orders = pending.pop(timestamp, [])

        # Close existing positions first, using next-candle OPEN fills.
        for asset, action in orders:
            if action != "EXIT" or asset not in positions:
                continue
            _, candle = current[asset]
            position = positions.pop(asset)
            exit_fill = candle.open * (1.0 - slip)
            exit_fee = position["quantity"] * exit_fill * fee
            proceeds = position["quantity"] * exit_fill - exit_fee
            cash += proceeds
            exit_fees_total += exit_fee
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
                "bars_held": (timestamp - position["entry_timestamp"]) // BAR_MS,
                "exit_reason": "SIGNAL",
                "entry_fee": position["entry_fee"],
                "exit_fee": exit_fee,
            })

        # All entries triggered at the same close share available cash equally.
        entries = [
            asset for asset, action in orders
            if action == "ENTRY" and asset not in positions and asset in current
        ]
        if entries:
            entry_signals_seen += len(entries)
            equity_at_open = cash
            for asset, position in positions.items():
                if asset in current:
                    _, candle = current[asset]
                    equity_at_open += position["quantity"] * candle.open * (1.0 - fee)
            allocation = pro_rata_allocation(
                cash, equity_at_open, target_pct, len(entries)
            )
            desired = equity_at_open * target_pct / 100.0
            if allocation <= 0:
                skipped_zero_cash += len(entries)
            else:
                if allocation + 1e-9 < desired:
                    partially_scaled_batches += 1
                for asset in sorted(entries):
                    _, candle = current[asset]
                    entry_fill = candle.open * (1.0 + slip)
                    quantity = allocation / (entry_fill * (1.0 + fee))
                    entry_fee = quantity * entry_fill * fee
                    positions[asset] = {
                        "quantity": quantity,
                        "allocated_cash": allocation,
                        "entry_timestamp": timestamp,
                        "entry_fill": entry_fill,
                        "entry_fee": entry_fee,
                        "highest_high": entry_fill,
                    }
                    cash -= allocation
                    entry_fees_total += entry_fee

        # Intrabar stop-loss: gap-through fills at candle OPEN; otherwise at stop price.
        # Apply after scheduled open fills/entries and before marking this candle.
        if stop_loss_pct is not None:
            if not (0 < stop_loss_pct < 100):
                raise ValueError("stop_loss_pct must be between 0 and 100")
            for asset, position in list(positions.items()):
                if asset not in current:
                    continue
                _, candle = current[asset]
                stop_price = position["entry_fill"] * (1.0 - stop_loss_pct / 100.0)
                if candle.open <= stop_price:
                    stop_fill = candle.open * (1.0 - slip)
                elif candle.low <= stop_price:
                    stop_fill = stop_price * (1.0 - slip)
                else:
                    continue
                position = positions.pop(asset)
                exit_fee = position["quantity"] * stop_fill * fee
                proceeds = position["quantity"] * stop_fill - exit_fee
                cash += proceeds
                exit_fees_total += exit_fee
                net_pnl = proceeds - position["allocated_cash"]
                trades.append({
                    "asset": asset,
                    "entry_timestamp": position["entry_timestamp"],
                    "exit_timestamp": timestamp,
                    "entry_price": position["entry_fill"],
                    "exit_price": stop_fill,
                    "allocated_cash": position["allocated_cash"],
                    "net_pnl": net_pnl,
                    "return_pct": net_pnl / position["allocated_cash"] * 100.0,
                    "bars_held": (timestamp - position["entry_timestamp"]) // BAR_MS,
                    "exit_reason": "STOP_LOSS",
                    "stop_loss_pct": stop_loss_pct,
                    "entry_fee": position["entry_fee"],
                    "exit_fee": exit_fee,
                })

        # Trailing stop: activation and level use highs from PREVIOUS candles only.
        # The current candle's high is incorporated only after its stop check, avoiding look-ahead.
        if trailing_stop_pct is not None:
            if not (0 < trailing_stop_pct < 100) or not (0 < trailing_activation_pct < 1000):
                raise ValueError("invalid trailing stop or activation percentage")
            for asset, position in list(positions.items()):
                if asset not in current:
                    continue
                _, candle = current[asset]
                prior_peak = position["highest_high"]
                activation_price = position["entry_fill"] * (1.0 + trailing_activation_pct / 100.0)
                if prior_peak >= activation_price:
                    trail_price = prior_peak * (1.0 - trailing_stop_pct / 100.0)
                    if candle.open <= trail_price:
                        trail_fill = candle.open * (1.0 - slip)
                    elif candle.low <= trail_price:
                        trail_fill = trail_price * (1.0 - slip)
                    else:
                        trail_fill = None
                    if trail_fill is not None:
                        position = positions.pop(asset)
                        exit_fee = position["quantity"] * trail_fill * fee
                        proceeds = position["quantity"] * trail_fill - exit_fee
                        cash += proceeds
                        exit_fees_total += exit_fee
                        net_pnl = proceeds - position["allocated_cash"]
                        trades.append({
                            "asset": asset,
                            "entry_timestamp": position["entry_timestamp"],
                            "exit_timestamp": timestamp,
                            "entry_price": position["entry_fill"],
                            "exit_price": trail_fill,
                            "allocated_cash": position["allocated_cash"],
                            "net_pnl": net_pnl,
                            "return_pct": net_pnl / position["allocated_cash"] * 100.0,
                            "bars_held": (timestamp - position["entry_timestamp"]) // BAR_MS,
                            "exit_reason": "TRAILING_STOP",
                            "trailing_stop_pct": trailing_stop_pct,
                            "trailing_activation_pct": trailing_activation_pct,
                            "trailing_peak_high": prior_peak,
                            "trailing_level": trail_price,
                            "entry_fee": position["entry_fee"],
                            "exit_fee": exit_fee,
                        })
                        continue
                # Update peak only after this candle's stop test.
                position["highest_high"] = max(prior_peak, candle.high)

        # Portfolio equity and conservative adverse mark for this 4H candle.
        mark_equity = cash

        adverse_equity = cash
        gross_exposure = 0.0
        for asset, position in positions.items():
            if asset not in current:
                continue
            _, candle = current[asset]
            mark_equity += position["quantity"] * candle.close * (1.0 - slip) * (1.0 - fee)
            adverse_equity += position["quantity"] * candle.low * (1.0 - slip) * (1.0 - fee)
            gross_exposure += position["quantity"] * candle.close

        peak_equity = max(peak_equity, mark_equity)
        if peak_equity > 0:
            max_drawdown = max(
                max_drawdown, (peak_equity - adverse_equity) / peak_equity
            )
        gross_denominator = cash + gross_exposure
        exposure_pct = (
            gross_exposure / gross_denominator * 100.0
            if gross_denominator > 0 else 0.0
        )
        max_exposure = max(max_exposure, exposure_pct)
        max_positions = max(max_positions, len(positions))
        equity_curve.append({
            "timestamp": timestamp,
            "equity": mark_equity,
            "cash": cash,
            "open_positions": len(positions),
            "gross_exposure_pct": exposure_pct,
        })

        # Signals from this completed close can only fill at the next 4H open.
        next_timestamp = timestamp + BAR_MS
        for asset, (index, candle) in current.items():
            if index >= len(bars[asset]) - 1:
                continue
            entry_flags, exit_flags = signals[asset]
            if asset not in positions and entry_flags[index]:
                pending[next_timestamp].append((asset, "ENTRY"))
            elif asset in positions and exit_flags[index]:
                pending[next_timestamp].append((asset, "EXIT"))

    # Liquidate any remaining positions at the final completed candle CLOSE.
    final_timestamp = timeline[-1]
    for asset, position in list(positions.items()):
        if asset in by_time[final_timestamp]:
            final_candle = by_time[final_timestamp][asset][1]
        else:
            # Some assets may have no candle on the portfolio's final timestamp.
            # Liquidate at that asset's latest available close within this window.
            eligible = [c for c in bars[asset] if c.timestamp <= final_timestamp]
            if not eligible:
                continue
            final_candle = eligible[-1]
        exit_fill = final_candle.close * (1.0 - slip)
        exit_fee = position["quantity"] * exit_fill * fee
        proceeds = position["quantity"] * exit_fill - exit_fee
        cash += proceeds
        exit_fees_total += exit_fee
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
            "bars_held": (final_timestamp - position["entry_timestamp"]) // BAR_MS,
            "exit_reason": "DATA_END",
            "entry_fee": position["entry_fee"],
            "exit_fee": exit_fee,
        })
    # Include the final slippage-adjusted liquidation value in drawdown.
    peak_equity = max(peak_equity, cash)
    if peak_equity > 0:
        max_drawdown = max(max_drawdown, (peak_equity - cash) / peak_equity)
    if equity_curve:
        equity_curve[-1]["equity"] = cash
        equity_curve[-1]["cash"] = cash
        equity_curve[-1]["open_positions"] = 0
        equity_curve[-1]["gross_exposure_pct"] = 0.0

    wins = [trade for trade in trades if trade["net_pnl"] > 0]
    losses = [trade for trade in trades if trade["net_pnl"] < 0]
    gross_wins = sum(trade["net_pnl"] for trade in wins)
    gross_losses = abs(sum(trade["net_pnl"] for trade in losses))
    by_asset = {}
    for asset in datasets:
        asset_trades = [trade for trade in trades if trade["asset"] == asset]
        by_asset[asset] = {
            "trades": len(asset_trades),
            "net_pnl": sum(trade["net_pnl"] for trade in asset_trades),
            "wins": sum(trade["net_pnl"] > 0 for trade in asset_trades),
            "losses": sum(trade["net_pnl"] < 0 for trade in asset_trades),
        }

    return {
        "target_allocation_pct_of_equity_per_new_position": target_pct,
        "initial_equity": INITIAL_EQUITY,
        "ending_equity": cash,
        "total_return_pct": (cash / INITIAL_EQUITY - 1.0) * 100.0,
        "trade_count": len(trades),
        "entry_signals_seen": entry_signals_seen,
        "entries_skipped_zero_cash": skipped_zero_cash,
        "partially_scaled_entry_batches": partially_scaled_batches,
        "win_rate_pct": len(wins) / len(trades) * 100.0 if trades else 0.0,
        "profit_factor": gross_wins / gross_losses if gross_losses else None,
        "max_drawdown_pct": max_drawdown * 100.0,
        "total_fees": entry_fees_total + exit_fees_total,
        "entry_fees": entry_fees_total,
        "exit_fees": exit_fees_total,
        "max_open_positions": max_positions,
        "max_gross_exposure_pct": max_exposure,
        "asset_results": by_asset,
        "trades": trades,
        "equity_curve": equity_curve,
    }


def portfolio_buy_and_hold(datasets, *, fee_bps=FEE_BPS, slippage_bps=0.0):
    """Equal initial capital per asset; later listings keep their allocation in cash until listed."""
    fee = fee_bps / 10_000.0
    slip = slippage_bps / 10_000.0
    allocation = INITIAL_EQUITY / len(datasets)
    ending_equity = 0.0
    for candles in datasets.values():
        entry_fill = candles[0].open * (1.0 + slip)
        quantity = allocation / (entry_fill * (1.0 + fee))
        exit_fill = candles[-1].close * (1.0 - slip)
        ending_equity += quantity * exit_fill * (1.0 - fee)
    return {
        "ending_equity": ending_equity,
        "total_return_pct": (ending_equity / INITIAL_EQUITY - 1.0) * 100.0,
        "allocation_per_asset": allocation,
        "method": "Equal initial allocation per asset; buy first available candle open; hold to final close; no rebalancing; same fees/slippage",
    }


def run(datasets_dir: Path, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    datasets = {
        asset: load_candles(datasets_dir / f"{asset.lower()}_4h.csv")
        for asset in UNIVERSE
    }
    scenarios = []
    for target_pct in TARGET_ALLOCATION_PCTS:
        for slippage_bps in SLIPPAGE_BPS:
            result = run_portfolio(
                datasets, target_pct=target_pct, fee_bps=FEE_BPS,
                slippage_bps=slippage_bps,
            )
            result.pop("trades")
            result.pop("equity_curve")
            scenarios.append({
                "target_allocation_pct": target_pct,
                "slippage_bps_per_side": slippage_bps,
                **result,
            })
    report = {
        "title": "4H v1 shared-capital portfolio replay",
        "period_utc": "2023-12-14 through 2026-12-12",
        "source": "Binance Spot 4H OHLCV from the audited v1 artifact",
        "universe": UNIVERSE,
        "strategy": "Same v1 entry/exit signals; LONG only; SMA20/SMA50 crossover; Wilder RSI14",
        "execution": "Signal on completed candle close; fill at next 4H candle open; DATA_END at final close",
        "capital_model": {
            "initial_equity_usdt": INITIAL_EQUITY,
            "shared_cash_account": True,
            "target_allocation_pct_per_new_position": list(TARGET_ALLOCATION_PCTS),
            "simultaneous_entry_allocation": "Equal pro-rata allocation across all same-timestamp entry signals, scaled down if cash is insufficient",
            "leverage": "None; Spot only",
            "fee_bps_per_side": FEE_BPS,
            "slippage_bps_per_side": list(SLIPPAGE_BPS),
            "risk_per_trade": "Not defined: v1 has no stop-loss; allocation percentage is position size, not maximum loss",
        },
        "drawdown": "Portfolio mark-to-market at candle close; adverse excursion uses each open position's candle low; estimated exit fee included",
        "limitations": [
            "The 460-trade historical result remains unreproducible; this replay uses the audited 727-trade signal implementation.",
            "No stop-loss exists in v1, so risk-per-trade cannot be capped or calculated from a stop distance.",
            "No leverage, funding, taxes, minimum order sizes, exchange filters, or liquidity/market-impact model.",
            "No ranking is applied to simultaneous signals; capital is allocated equally and pro-rata to avoid arbitrary coin preference.",
            "Target allocation is a notional position-size rule, not a risk budget.",
            "No strategy optimization or production scanner changes are included.",
        ],
        "buy_and_hold_benchmark": [
            {
                "slippage_bps_per_side": slip_bps,
                **portfolio_buy_and_hold(
                    datasets, fee_bps=FEE_BPS, slippage_bps=slip_bps
                ),
            }
            for slip_bps in SLIPPAGE_BPS
        ],
        "scenarios": scenarios,
    }
    (output_dir / "portfolio-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for target_pct in TARGET_ALLOCATION_PCTS:
        for slippage_bps in SLIPPAGE_BPS:
            result = run_portfolio(
                datasets, target_pct=target_pct, fee_bps=FEE_BPS,
                slippage_bps=slippage_bps,
            )
            label = f"allocation_{target_pct:g}pct_slippage_{slippage_bps:g}bps"
            with (output_dir / f"{label}_trades.csv").open("w", newline="", encoding="utf-8") as handle:
                trades = result["trades"]
                if trades:
                    writer = csv.DictWriter(handle, fieldnames=list(trades[0]))
                    writer.writeheader()
                    writer.writerows(trades)
            with (output_dir / f"{label}_equity.csv").open("w", newline="", encoding="utf-8") as handle:
                curve = result["equity_curve"]
                writer = csv.DictWriter(handle, fieldnames=list(curve[0]))
                writer.writeheader()
                writer.writerows(curve)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datasets-dir", default="research-output/datasets")
    parser.add_argument("--output-dir", default="portfolio-output")
    args = parser.parse_args()
    return run(Path(args.datasets_dir), Path(args.output_dir))


if __name__ == "__main__":
    raise SystemExit(main())
