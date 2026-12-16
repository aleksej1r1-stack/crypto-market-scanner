"""Pure Donchian 55/20 Swing state calculation from closed daily candles."""
from __future__ import annotations

import math
import time


def calculate_swing_state(daily_candles, *, now_ms=None):
    """Reconstruct LONG/HOLD/EXIT/NEUTRAL chronologically from closed OHLC bars.

    Entry: close > highest high of the preceding 55 daily bars and close > SMA200.
    Exit: close < lowest low of the preceding 20 daily bars.
    The current candle is excluded from both Donchian bands.
    """
    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    clean = []
    for row in daily_candles or []:
        try:
            stamp = int(row["close_time"])
            close = float(row["close"])
            high = float(row["high"])
            low = float(row["low"])
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if stamp <= now_ms and all(math.isfinite(x) and x > 0 for x in (close, high, low)) and high >= low:
            clean.append({"close_time": stamp, "close": close, "high": high, "low": low})
    clean.sort(key=lambda row: row["close_time"])
    dedup = {row["close_time"]: row for row in clean}
    candles = list(dedup.values())
    if len(candles) < 200:
        return {
            "status": "NEUTRAL", "available": False,
            "reason": "Недостатньо закритих денних свічок для SMA200.",
            "last_closed_at": candles[-1]["close_time"] if candles else None,
            "history_1d": len(candles),
            "sma200": None, "donchian55_high": None, "donchian20_low": None,
        }

    closes = [row["close"] for row in candles]
    highs = [row["high"] for row in candles]
    lows = [row["low"] for row in candles]
    sma200 = [None] * len(candles)
    running = 0.0
    for index, value in enumerate(closes):
        running += value
        if index >= 200:
            running -= closes[index - 200]
        if index >= 199:
            sma200[index] = running / 200

    in_position = False
    signal_history = []
    final_status = "NEUTRAL"
    final_entry_band = None
    final_exit_band = None
    final_sma = None
    for index, candle in enumerate(candles):
        entry_band = max(highs[index - 55:index]) if index >= 55 else None
        exit_band = min(lows[index - 20:index]) if index >= 20 else None
        trend = sma200[index]
        entry = trend is not None and entry_band is not None and candle["close"] > entry_band and candle["close"] > trend
        exit_signal = exit_band is not None and candle["close"] < exit_band

        if in_position:
            if exit_signal:
                signal_history.append({"time": candle["close_time"], "price": candle["close"], "side": "EXIT"})
                in_position = False
                final_status = "EXIT" if index == len(candles) - 1 else "NEUTRAL"
            else:
                final_status = "HOLD" if index == len(candles) - 1 else "NEUTRAL"
        elif entry:
            signal_history.append({"time": candle["close_time"], "price": candle["close"], "side": "LONG"})
            in_position = True
            final_status = "LONG" if index == len(candles) - 1 else "NEUTRAL"
        else:
            final_status = "NEUTRAL"

        if index == len(candles) - 1:
            final_entry_band, final_exit_band, final_sma = entry_band, exit_band, trend

    reasons = {
        "LONG": "Денне закриття вище максимуму попередніх 55 свічок і вище SMA200.",
        "HOLD": "Позиція Swing залишається відкритою; закриття нижче мінімуму попередніх 20 свічок не було.",
        "EXIT": "Денне закриття нижче мінімуму попередніх 20 свічок; позицію закрито за правилом Donchian 20.",
        "NEUTRAL": "На останній закритій денній свічці немає нового входу або відкритої позиції.",
    }
    return {
        "status": final_status, "available": True, "reason": reasons[final_status],
        "last_closed_at": candles[-1]["close_time"], "history_1d": len(candles),
        "sma200": final_sma, "donchian55_high": final_entry_band,
        "donchian20_low": final_exit_band,
        "signal_history": signal_history,
    }
