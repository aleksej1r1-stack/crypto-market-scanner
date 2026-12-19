"""Server-side, point-in-time trade statistics for the three read-only Spot strategies.

Signals are supplied by the existing strategy calculators. This module does not
reimplement or alter entry/exit formulas; it only models next-bar-open fills,
two-sided fees, completed trades, and separately marked open positions.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math

FEE_RATE = 0.001
TRADE_NOTIONAL_USDT = 1_000.0
INITIAL_EQUITY_USDT = 10_000.0
WINDOW_DAYS = (30, 90, 365)


def _timestamp_ms(value):
    if isinstance(value, (int, float)):
        return int(value)
    if not isinstance(value, str) or not value:
        raise ValueError("signal timestamp is missing")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("signal timestamp must include a timezone")
    return int(parsed.timestamp() * 1000)


def _iso(timestamp_ms):
    return datetime.fromtimestamp(timestamp_ms / 1000, timezone.utc).isoformat()


def _clean_candles(rows, as_of_ms):
    clean = []
    for row in rows or []:
        try:
            item = {
                "open_time": int(row["open_time"]),
                "close_time": int(row["close_time"]),
                "open": float(row["open"]),
                "high": float(row["high"]),
                "low": float(row["low"]),
                "close": float(row["close"]),
            }
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        prices = (item["open"], item["high"], item["low"], item["close"])
        if item["close_time"] <= as_of_ms and all(math.isfinite(x) and x > 0 for x in prices):
            if item["high"] < max(item["open"], item["close"], item["low"]):
                continue
            if item["low"] > min(item["open"], item["close"], item["high"]):
                continue
            clean.append(item)
    clean.sort(key=lambda x: x["open_time"])
    dedup = {row["open_time"]: row for row in clean}
    return list(dedup.values())


def _trade(position, exit_candle, exit_reason, exit_event):
    exit_price = exit_candle["open"]
    quantity = position["quantity"]
    gross = (exit_price - position["entry_price"]) * quantity
    entry_fee = position["entry_price"] * quantity * FEE_RATE
    exit_fee = exit_price * quantity * FEE_RATE
    net = gross - entry_fee - exit_fee
    return {
        "symbol": position["symbol"],
        "signal_timestamp": position["signal_timestamp"],
        "signal_price": position["signal_price"],
        "entry_timestamp": position["entry_timestamp"],
        "exit_signal_timestamp": _timestamp_ms(exit_event.get("time")),
        "exit_signal_price": exit_event.get("price"),
        "exit_timestamp": exit_candle["open_time"],
        "entry_price": position["entry_price"],
        "exit_price": exit_price,
        "notional_usdt": TRADE_NOTIONAL_USDT,
        "gross_pnl_usdt": gross,
        "entry_fee_usdt": entry_fee,
        "exit_fee_usdt": exit_fee,
        "fees_usdt": entry_fee + exit_fee,
        "net_pnl_usdt": net,
        "net_return_pct": net / TRADE_NOTIONAL_USDT * 100.0,
        "exit_reason": exit_reason,
    }


def _replay_symbol(symbol, rows, events, as_of_ms):
    candles = _clean_candles(rows, as_of_ms)
    if not candles:
        return [], None, 0
    by_close = {row["close_time"]: index for index, row in enumerate(candles)}
    ordered_events = sorted(
        (event for event in (events or []) if event.get("side") in {"LONG", "EXIT"}),
        key=lambda event: _timestamp_ms(event.get("time")),
    )
    position = None
    trades = []
    skipped = 0
    for event in ordered_events:
        signal_time = _timestamp_ms(event.get("time"))
        if signal_time > as_of_ms:
            continue
        index = by_close.get(signal_time)
        if index is None or index + 1 >= len(candles):
            skipped += 1
            continue
        signal_candle, fill_candle = candles[index], candles[index + 1]
        if fill_candle["open_time"] != signal_candle["close_time"] + 1:
            skipped += 1
            continue
        if fill_candle["open_time"] > as_of_ms:
            skipped += 1
            continue
        if event["side"] == "LONG" and position is None:
            entry_price = fill_candle["open"]
            quantity = TRADE_NOTIONAL_USDT / entry_price
            position = {
                "symbol": symbol,
                "entry_timestamp": fill_candle["open_time"],
                "entry_price": entry_price,
                "quantity": quantity,
                "signal_timestamp": signal_time,
                "signal_price": event.get("price"),
            }
        elif event["side"] == "EXIT" and position is not None:
            trades.append(_trade(position, fill_candle, "Стратегічний EXIT", event))
            position = None

    open_position = None
    if position is not None:
        mark = candles[-1]["close"]
        entry_fee = position["entry_price"] * position["quantity"] * FEE_RATE
        estimated_exit_fee = mark * position["quantity"] * FEE_RATE
        unrealized = (mark - position["entry_price"]) * position["quantity"] - entry_fee - estimated_exit_fee
        open_position = {
            "symbol": symbol,
            "signal_timestamp": position["signal_timestamp"],
            "signal_price": position["signal_price"],
            "entry_timestamp": position["entry_timestamp"],
            "entry_price": position["entry_price"],
            "mark_timestamp": candles[-1]["close_time"],
            "mark_price": mark,
            "notional_usdt": TRADE_NOTIONAL_USDT,
            "unrealized_net_pnl_usdt_est": unrealized,
            "estimated_exit_fee_usdt": estimated_exit_fee,
        }
    return trades, open_position, skipped


def _summarize(trades, open_positions, *, start_ms, end_ms, skipped):
    winners = [trade["net_pnl_usdt"] for trade in trades if trade["net_pnl_usdt"] > 0]
    losers = [trade["net_pnl_usdt"] for trade in trades if trade["net_pnl_usdt"] < 0]
    count = len(trades)
    total = sum(trade["net_pnl_usdt"] for trade in trades)
    gross = sum(trade["gross_pnl_usdt"] for trade in trades)
    fees = sum(trade["fees_usdt"] for trade in trades)
    loss_total = abs(sum(losers))
    equity = peak = INITIAL_EQUITY_USDT
    max_drawdown = 0.0
    for trade in sorted(trades, key=lambda item: (item["exit_timestamp"], item["symbol"])):
        equity += trade["net_pnl_usdt"]
        peak = max(peak, equity)
        if peak > 0:
            max_drawdown = max(max_drawdown, (peak - equity) / peak)
    total_notional = sum(trade["notional_usdt"] for trade in trades)
    return {
        "start_at": _iso(start_ms),
        "end_at": _iso(end_ms),
        "trade_count": count,
        "win_rate_pct": len(winners) / count * 100.0 if count else None,
        "profit_factor": sum(winners) / loss_total if loss_total else ("∞" if sum(winners) > 0 else None),
        "max_drawdown_pct": max_drawdown * 100.0 if count else None,
        "gross_pnl_usdt": gross if count else None,
        "fees_usdt": fees if count else None,
        "net_pnl_usdt": total if count else None,
        "net_return_pct_of_traded_notional": total / total_notional * 100.0 if total_notional else None,
        "average_net_pnl_usdt": total / count if count else None,
        "average_net_return_pct": total / total_notional * 100.0 if total_notional else None,
        "drawdown_basis": "Послідовна крива завершених угод від 10 000 USDT; не портфельна просадка.",
        "open_positions": open_positions,
        "open_position_count": len(open_positions),
        "open_unrealized_net_pnl_usdt_est": sum(x["unrealized_net_pnl_usdt_est"] for x in open_positions),
        "incomplete_or_gap_signals": skipped,
        "slippage": "Не оцінювалось; окремо від комісії.",
    }


def build_strategy_statistics(
    strategy_id,
    histories,
    states,
    *,
    as_of_ms,
    strategy_version,
    interval,
    windows_days=WINDOW_DAYS,
):
    """Build 30/90/365-day pooled trade-level stats for one strategy only."""
    if not isinstance(as_of_ms, int) or as_of_ms <= 0:
        raise ValueError("as_of_ms must be a positive UTC millisecond timestamp")
    if not strategy_id or not strategy_version or not interval:
        raise ValueError("strategy identity, version and interval are required")
    if not math.isclose(FEE_RATE, 0.001):
        raise ValueError("the published baseline fee must remain 0.1% per side")

    all_trades = []
    open_positions = []
    trades_by_symbol = {}
    open_by_symbol = {}
    skipped_by_symbol = {}
    skipped = 0
    digest_payload = []
    history_starts = []
    eligible_symbols = []
    insufficient_symbols = []
    for symbol in sorted(histories):
        rows = histories[symbol] or []
        state = (states or {}).get(symbol) or {}
        usable = _clean_candles(rows, as_of_ms)
        if state.get("available") is not True or not usable:
            trades_by_symbol[symbol] = []
            open_by_symbol[symbol] = None
            skipped_by_symbol[symbol] = 0
            insufficient_symbols.append(symbol)
        else:
            eligible_symbols.append(symbol)
            events = state.get("signal_history") or []
            trades, opened, omitted = _replay_symbol(symbol, rows, events, as_of_ms)
            all_trades.extend(trades)
            trades_by_symbol[symbol] = trades
            open_by_symbol[symbol] = opened
            skipped_by_symbol[symbol] = omitted
            if opened:
                open_positions.append(opened)
            skipped += omitted
            history_starts.append(usable[0]["open_time"])
        digest_payload.append({
            "symbol": symbol,
            "candles": [[int(row.get("open_time", 0)), int(row.get("close_time", 0)),
                         float(row.get("open", 0)), float(row.get("high", 0)),
                         float(row.get("low", 0)), float(row.get("close", 0))]
                        for row in rows if int(row.get("close_time", 0)) <= as_of_ms],
        })

    windows = {}
    for days in windows_days:
        if not isinstance(days, int) or days <= 0:
            raise ValueError("window lengths must be positive calendar days")
        start_ms = as_of_ms - days * 86_400_000
        closed = [trade for trade in all_trades if start_ms <= trade["exit_timestamp"] <= as_of_ms]
        windows[str(days)] = _summarize(
            closed, open_positions, start_ms=start_ms, end_ms=as_of_ms, skipped=skipped,
        )

    by_symbol = {}
    for symbol in sorted(histories):
        if symbol not in eligible_symbols:
            by_symbol[symbol] = {
                "available": False,
                "reason": "Недостатньо синхронної закритої історії для цієї стратегії.",
                "windows": {},
            }
            continue
        symbol_windows = {}
        symbol_open = [open_by_symbol[symbol]] if open_by_symbol.get(symbol) else []
        for days in windows_days:
            start_ms = as_of_ms - days * 86_400_000
            symbol_closed = [
                trade for trade in trades_by_symbol.get(symbol, [])
                if start_ms <= trade["exit_timestamp"] <= as_of_ms
            ]
            symbol_windows[str(days)] = _summarize(
                symbol_closed, symbol_open, start_ms=start_ms, end_ms=as_of_ms,
                skipped=skipped_by_symbol.get(symbol, 0),
            )
        by_symbol[symbol] = {"available": True, "windows": symbol_windows}

    encoded = json.dumps(digest_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {
        "strategy_id": strategy_id,
        "strategy_version": strategy_version,
        "provider": "Binance Spot",
        "timeframe": interval,
        "as_of": _iso(as_of_ms),
        "history_start": _iso(min(history_starts)) if history_starts else None,
        "history_end": _iso(as_of_ms),
        "data_sha256": hashlib.sha256(encoded).hexdigest(),
        "fee_rate_per_side_pct": 0.1,
        "trade_notional_usdt": TRADE_NOTIONAL_USDT,
        "initial_equity_for_trade_curve_usdt": INITIAL_EQUITY_USDT,
        "slippage_status": "Не оцінювалось",
        "available": bool(eligible_symbols),
        "eligible_symbols": eligible_symbols,
        "insufficient_symbols": insufficient_symbols,
        "windows": windows,
        "trade_history": sorted(all_trades, key=lambda item: (item["exit_timestamp"], item["symbol"])),
        "by_symbol": by_symbol,
        "open_positions": open_positions,
        "open_position_count": len(open_positions),
        "disclaimer": "Історичний бектест, не реальна прибутковість і не гарантія майбутнього результату.",
        "experimental": strategy_id == "scalping",
    }
