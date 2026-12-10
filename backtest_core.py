"""Isolated, dependency-free primitives for historical backtesting.

This module is intentionally not imported by the production scanner.
It validates timestamped OHLCV candles and simulates a single trade with
next-bar-open execution, adverse slippage, fees, and conservative OHLC exits.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import math
from typing import Iterable, Literal

Side = Literal["LONG", "SHORT"]
FOUR_HOURS_MS = 4 * 60 * 60 * 1000


@dataclass(frozen=True)
class Candle:
    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: float

    @classmethod
    def from_mapping(cls, row: dict) -> "Candle":
        values = {key: float(row[key]) for key in ("open", "high", "low", "close", "volume")}
        timestamp = int(row["timestamp"])
        candle = cls(timestamp=timestamp, **values)
        validate_candle(candle)
        return candle


@dataclass(frozen=True)
class TradeResult:
    side: Side
    entry_timestamp: int
    exit_timestamp: int
    entry_price: float
    exit_price: float
    quantity: float
    exit_reason: str
    gross_pnl: float
    fees: float
    net_pnl: float
    return_pct: float

    def to_dict(self) -> dict:
        return asdict(self)


def validate_candle(candle: Candle) -> None:
    numbers = (candle.open, candle.high, candle.low, candle.close, candle.volume)
    if not all(math.isfinite(value) for value in numbers):
        raise ValueError("OHLCV values must be finite")
    if candle.timestamp < 0 or candle.timestamp % 1000 != 0:
        raise ValueError("timestamp must be a non-negative Unix timestamp in milliseconds")
    if min(candle.open, candle.high, candle.low, candle.close) <= 0:
        raise ValueError("OHLC prices must be positive")
    if candle.volume < 0:
        raise ValueError("volume cannot be negative")
    if candle.high < max(candle.open, candle.close, candle.low):
        raise ValueError("high is inconsistent with OHLC")
    if candle.low > min(candle.open, candle.close, candle.high):
        raise ValueError("low is inconsistent with OHLC")


def validate_candles(rows: Iterable[dict], interval_ms: int = FOUR_HOURS_MS) -> list[Candle]:
    """Validate ordered, unique, contiguous candles; never silently repair gaps."""
    candles = [row if isinstance(row, Candle) else Candle.from_mapping(row) for row in rows]
    if interval_ms <= 0:
        raise ValueError("interval_ms must be positive")
    if candles and candles[0].timestamp % interval_ms != 0:
        raise ValueError("first candle timestamp is not aligned to the requested interval")
    for previous, current in zip(candles, candles[1:]):
        delta = current.timestamp - previous.timestamp
        if delta <= 0:
            raise ValueError("candles must be strictly chronological and unique")
        if delta != interval_ms:
            raise ValueError(f"candle gap or interval mismatch: expected {interval_ms}ms, got {delta}ms")
    return candles


def _adverse_fill(reference: float, side: Side, action: Literal["ENTRY", "EXIT"], slippage_bps: float) -> float:
    if slippage_bps < 0 or not math.isfinite(slippage_bps):
        raise ValueError("slippage_bps must be finite and non-negative")
    rate = slippage_bps / 10_000
    # Long entry buys higher / exit sells lower; short entry sells lower / exit buys higher.
    adverse = (side == "LONG" and action == "ENTRY") or (side == "SHORT" and action == "EXIT")
    return reference * (1 + rate if adverse else 1 - rate)


def simulate_trade(
    candles: list[Candle],
    *,
    signal_index: int,
    side: Side,
    stop: float,
    target: float,
    quantity: float,
    fee_bps: float = 6.0,
    slippage_bps: float = 2.0,
) -> TradeResult:
    """Signal at candle N close; enter at N+1 open; exit at first stop/target/time end.

    For OHLC ambiguity when both levels are touched in one candle, stop wins.
    Gaps through stops fill at the worse open. Favorable target gaps fill at open.
    Fees are charged on entry and exit notional. No funding is modeled here.
    """
    if side not in ("LONG", "SHORT"):
        raise ValueError("side must be LONG or SHORT")
    if signal_index < 0 or signal_index + 1 >= len(candles):
        raise ValueError("a next candle is required after the signal")
    if quantity <= 0 or not math.isfinite(quantity):
        raise ValueError("quantity must be finite and positive")
    if fee_bps < 0 or not math.isfinite(fee_bps):
        raise ValueError("fee_bps must be finite and non-negative")
    if not all(math.isfinite(x) and x > 0 for x in (stop, target)):
        raise ValueError("stop and target must be finite and positive")

    entry_candle = candles[signal_index + 1]
    raw_entry = entry_candle.open
    if side == "LONG":
        entry_is_bracketed = stop < raw_entry and raw_entry < target
    else:
        entry_is_bracketed = target < raw_entry and raw_entry < stop
    if not entry_is_bracketed:
        raise ValueError("stop/target must bracket the next-bar entry price")

    entry = _adverse_fill(raw_entry, side, "ENTRY", slippage_bps)
    exit_reference = candles[-1].close
    exit_time = candles[-1].timestamp
    reason = "DATA_END"

    for candle in candles[signal_index + 1:]:
        if side == "LONG":
            stop_hit, target_hit = candle.low <= stop, candle.high >= target
            if candle.open <= stop:
                exit_reference, exit_time, reason = candle.open, candle.timestamp, "STOP_GAP"
                break
            if candle.open >= target:
                exit_reference, exit_time, reason = candle.open, candle.timestamp, "TARGET_GAP"
                break
        else:
            stop_hit, target_hit = candle.high >= stop, candle.low <= target
            if candle.open >= stop:
                exit_reference, exit_time, reason = candle.open, candle.timestamp, "STOP_GAP"
                break
            if candle.open <= target:
                exit_reference, exit_time, reason = candle.open, candle.timestamp, "TARGET_GAP"
                break
        if stop_hit and target_hit:
            exit_reference, exit_time, reason = stop, candle.timestamp, "STOP_AMBIGUOUS"
            break
        if stop_hit:
            exit_reference, exit_time, reason = stop, candle.timestamp, "STOP"
            break
        if target_hit:
            exit_reference, exit_time, reason = target, candle.timestamp, "TARGET"
            break

    exit_action_side: Side = side
    exit_price = _adverse_fill(exit_reference, exit_action_side, "EXIT", slippage_bps)
    direction = 1 if side == "LONG" else -1
    gross = (exit_price - entry) * quantity * direction
    fees = (entry * quantity + exit_price * quantity) * fee_bps / 10_000
    net = gross - fees
    entry_notional = entry * quantity
    return TradeResult(
        side=side,
        entry_timestamp=entry_candle.timestamp,
        exit_timestamp=exit_time,
        entry_price=entry,
        exit_price=exit_price,
        quantity=quantity,
        exit_reason=reason,
        gross_pnl=gross,
        fees=fees,
        net_pnl=net,
        return_pct=(net / entry_notional) * 100,
    )


def summarize_trades(trades: Iterable[TradeResult], *, initial_equity: float = 10_000.0) -> dict:
    """Summarize net trade results against an explicit starting account equity."""
    items = list(trades)
    if not math.isfinite(initial_equity) or initial_equity <= 0:
        raise ValueError("initial_equity must be finite and positive")
    wins = [trade.net_pnl for trade in items if trade.net_pnl > 0]
    losses = [trade.net_pnl for trade in items if trade.net_pnl < 0]
    net_profit, net_loss = sum(wins), abs(sum(losses))
    equity = peak = initial_equity
    max_drawdown = 0.0
    for trade in items:
        equity += trade.net_pnl
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, (peak - equity) / peak)
    count = len(items)
    return {
        "trade_count": count,
        "win_rate_pct": (len(wins) / count * 100) if count else 0.0,
        "net_profit_from_winners": net_profit,
        "net_loss_from_losers": net_loss,
        "profit_factor": net_profit / net_loss if net_loss else None,
        "net_pnl": sum(trade.net_pnl for trade in items),
        "expectancy": sum(trade.net_pnl for trade in items) / count if count else 0.0,
        "max_drawdown_pct": max_drawdown * 100,
        "ending_equity": equity,
        "initial_equity": initial_equity,
    }
