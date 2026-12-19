"""Server-side Donchian 55/20 Scalping state from closed 30m candles."""
from __future__ import annotations
import bisect
import math
import time

SCALPING_SYMBOLS = ("BTC", "ETH", "SOL")
TIMEFRAME_MS = 30 * 60 * 1000


def _clean_candles(rows, now_ms, timeframe_ms=TIMEFRAME_MS):
    clean = []
    for row in rows or []:
        try:
            close_time = int(row["close_time"])
            close = float(row["close"])
            high = float(row["high"])
            low = float(row["low"])
            open_price = float(row.get("open", close))
            open_time = int(row.get("open_time", close_time - timeframe_ms + 1))
            volume = float(row.get("volume", 0.0))
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        vals = (open_price, close, high, low, volume)
        if close_time <= now_ms and all(math.isfinite(v) for v in vals):
            if min(open_price, close, high, low) > 0 and volume >= 0 and high >= max(open_price, close, low):
                clean.append({"open_time": open_time, "close_time": close_time,
                    "open": open_price, "high": high, "low": low,
                    "close": close, "volume": volume})
    clean.sort(key=lambda x: x["close_time"])
    return list({x["close_time"]: x for x in clean}.values())


def _positive(value):
    try:
        number = float(value)
        return number if math.isfinite(number) and number > 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def calculate_scalping_state(candles_30m, candles_4h, *, current_price=None,
                              now_ms=None, chart_limit=500):
    """Entry: close > prior 55 highs and closed 4h SMA200; exit: close < prior 20 lows."""
    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    thirty = _clean_candles(candles_30m, now_ms, TIMEFRAME_MS)
    four = _clean_candles(candles_4h, now_ms, 4 * 60 * 60 * 1000)
    four_stamps = [x["close_time"] for x in four]
    four_sma, running = [], 0.0
    for i, row in enumerate(four):
        running += row["close"]
        if i >= 200:
            running -= four[i - 200]["close"]
        four_sma.append(running / 200 if i >= 199 else None)

    if len(thirty) < 56 or len(four) < 200:
        return {"status": "NEUTRAL", "available": False,
            "reason": "Недостатньо закритих 30m/4H свічок для Donchian 55/20 та MA200.",
            "last_closed_at": thirty[-1]["close_time"] if thirty else None,
            "history_30m": len(thirty), "history_4h": len(four),
            "signal_price": None, "signal_time": None, "signal_type": None,
            "current_price": _positive(current_price), "breakout_level": None,
            "exit_level": None, "ma200_4h": None, "chart_candles": [],
            "signal_marker": None}

    in_position = False
    entry_price = entry_time = None
    signal_price = signal_time = signal_type = None
    status, breakout, exit_level, latest_ma = "NEUTRAL", None, None, None
    chart_rows = []
    signal_history = []
    for i, candle in enumerate(thirty):
        four_i = bisect.bisect_right(four_stamps, candle["close_time"]) - 1
        ma200 = four_sma[four_i] if four_i >= 0 else None
        breakout = max(x["high"] for x in thirty[i - 55:i]) if i >= 55 else None
        exit_level = min(x["low"] for x in thirty[i - 20:i]) if i >= 20 else None
        enter = (not in_position and breakout is not None and ma200 is not None
                 and candle["close"] > breakout and candle["close"] > ma200)
        leave = in_position and exit_level is not None and candle["close"] < exit_level
        if enter:
            in_position, entry_price, entry_time = True, candle["close"], candle["close_time"]
            signal_price, signal_time, signal_type = entry_price, entry_time, "LONG"
            signal_history.append({"time": signal_time, "price": signal_price, "side": "LONG"})
            status = "LONG" if i == len(thirty) - 1 else "HOLD"
        elif leave:
            in_position = False
            signal_price, signal_time, signal_type = candle["close"], candle["close_time"], "EXIT"
            signal_history.append({"time": signal_time, "price": signal_price, "side": "EXIT"})
            status, entry_price, entry_time = ("EXIT" if i == len(thirty) - 1 else "NEUTRAL"), None, None
        else:
            status = "HOLD" if in_position else "NEUTRAL"
        latest_ma = ma200
        chart_rows.append({"time": candle["open_time"] // 1000,
            "open": candle["open"], "high": candle["high"], "low": candle["low"],
            "close": candle["close"], "volume": candle["volume"],
            "donchian55_high": breakout, "donchian20_low": exit_level})

    if status == "HOLD" and entry_price is not None:
        signal_price, signal_time, signal_type = entry_price, entry_time, "LONG"
    elif status == "NEUTRAL":
        signal_price = signal_time = signal_type = None

    chart = chart_rows[-max(1, int(chart_limit)):]
    marker = None
    if signal_time is not None and signal_type in ("LONG", "EXIT"):
        marker_time = next((x["time"] for x in chart
            if x["time"] * 1000 + TIMEFRAME_MS - 1 == signal_time), None)
        marker = {"time": marker_time, "price": signal_price, "side": signal_type}
    last_candle = thirty[-1]
    entry_close_above_high = breakout is not None and last_candle["close"] > breakout
    entry_close_above_ma = latest_ma is not None and last_candle["close"] > latest_ma
    exit_below_low = exit_level is not None and last_candle["close"] < exit_level
    explanation = {
        "timeframe": "30m",
        "candle_close_time": last_candle["close_time"],
        "candle_close": last_candle["close"],
        "position_open": in_position,
        "conditions": [
            {"label": "Закриття вище максимуму попередніх 55 свічок", "passed": bool(entry_close_above_high),
             "value": last_candle["close"], "expected": f"> Donchian High 55 {breakout:.8g}" if breakout is not None else "рівень недоступний"},
            {"label": "Закриття вище SMA200 на 4H", "passed": bool(entry_close_above_ma),
             "value": last_candle["close"], "expected": f"> SMA200 4H {latest_ma:.8g}" if latest_ma is not None else "SMA200 4H недоступна"},
            {"label": "Закриття нижче мінімуму попередніх 20 свічок (вихід)", "passed": bool(exit_below_low),
             "value": last_candle["close"], "expected": f"< Donchian Low 20 {exit_level:.8g}" if exit_level is not None else "рівень недоступний"},
        ],
    }
    reasons = {
        "LONG": "Закриття 30m вище максимуму попередніх 55 свічок і вище MA200 4H.",
        "HOLD": "Позиція відкрита; закриття 30m нижче мінімуму попередніх 20 свічок не було.",
        "EXIT": "Закриття 30m нижче мінімуму попередніх 20 свічок; позицію закрито.",
        "NEUTRAL": "На останній закритій 30m свічці немає активного сигналу."}
    return {"status": status, "available": True, "reason": reasons[status],
        "explanation": explanation,
        "last_closed_at": thirty[-1]["close_time"], "history_30m": len(thirty),
        "history_4h": len(four), "signal_price": signal_price,
        "signal_time": signal_time, "signal_type": signal_type,
        "signal_history": signal_history,
        "current_price": _positive(current_price), "breakout_level": breakout,
        "exit_level": exit_level, "ma200_4h": latest_ma,
        "chart_candles": chart, "signal_marker": marker}
