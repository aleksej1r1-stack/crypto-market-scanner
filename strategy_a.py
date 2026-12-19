"""Pure Strategy A state calculation from closed Binance candles.

The entry/exit rules are intentionally frozen to TASK-009.
"""
from __future__ import annotations


def _sma_series(values, period):
    out = [None] * len(values)
    running = 0.0
    for index, value in enumerate(values):
        running += value
        if index >= period:
            running -= values[index - period]
        if index >= period - 1:
            out[index] = running / period
    return out


def _rsi_series(values, period=14):
    out = [None] * len(values)
    if len(values) <= period:
        return out
    changes = [values[i] - values[i - 1] for i in range(1, len(values))]
    avg_gain = sum(max(change, 0.0) for change in changes[:period]) / period
    avg_loss = sum(max(-change, 0.0) for change in changes[:period]) / period

    def value(gain, loss):
        if loss == 0:
            return 100.0 if gain else 50.0
        return 100.0 - 100.0 / (1.0 + gain / loss)

    out[period] = value(avg_gain, avg_loss)
    for candle_index in range(period + 1, len(values)):
        change = changes[candle_index - 1]
        avg_gain = (avg_gain * (period - 1) + max(change, 0.0)) / period
        avg_loss = (avg_loss * (period - 1) + max(-change, 0.0)) / period
        out[candle_index] = value(avg_gain, avg_loss)
    return out


def calculate_strategy_a_state(four_hour_candles, daily_candles, *, now_ms=None):
    """Return LONG/HOLD/EXIT/NEUTRAL using only candles closed by now_ms.

    Candle objects require integer millisecond close_time and numeric close.
    Position state is reconstructed chronologically from the supplied history.
    """
    import math
    import time

    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)

    def clean(rows):
        result = []
        for row in rows or []:
            try:
                stamp = int(row["close_time"])
                close = float(row["close"])
            except (KeyError, TypeError, ValueError, OverflowError):
                continue
            if stamp <= now_ms and math.isfinite(close) and close > 0:
                result.append({"close_time": stamp, "close": close})
        result.sort(key=lambda row: row["close_time"])
        dedup = {}
        for row in result:
            dedup[row["close_time"]] = row
        return list(dedup.values())

    four = clean(four_hour_candles)
    daily = clean(daily_candles)
    if len(four) < 51 or len(daily) < 230:
        return {
            "status": "NEUTRAL",
            "available": False,
            "reason": "Недостатньо закритої історії для MA50 та денної SMA200 із порівнянням за 30 днів.",
            "last_closed_at": four[-1]["close_time"] if four else None,
            "history_4h": len(four),
            "history_1d": len(daily),
        }

    closes = [row["close"] for row in four]
    ma20 = _sma_series(closes, 20)
    ma50 = _sma_series(closes, 50)
    rsi14 = _rsi_series(closes, 14)

    daily_closes = [row["close"] for row in daily]
    daily_times = [row["close_time"] for row in daily]
    daily_sma200 = _sma_series(daily_closes, 200)
    daily_sma200_30d = [daily_sma200[i - 30] if i >= 30 else None for i in range(len(daily))]
    daily_index = -1
    signal_history = []
    in_position = False
    final_status = "NEUTRAL"

    for index, candle in enumerate(four):
        while daily_index + 1 < len(daily_times) and daily_times[daily_index + 1] <= candle["close_time"]:
            daily_index += 1
        if index == 0:
            continue

        current_daily_sma = daily_sma200[daily_index] if daily_index >= 0 else None
        prior_daily_sma = daily_sma200_30d[daily_index] if daily_index >= 0 else None
        daily_filter = (
            current_daily_sma is not None
            and prior_daily_sma is not None
            and candle["close"] > current_daily_sma
            and current_daily_sma > prior_daily_sma
        )
        entry = (
            ma20[index] is not None
            and ma50[index] is not None
            and ma20[index] > ma50[index]
            and closes[index - 1] < ma20[index - 1]
            and closes[index] > ma20[index]
            and rsi14[index] is not None
            and 45.0 <= rsi14[index] <= 65.0
            and daily_filter
        )
        exit_signal = (
            ma20[index - 1] is not None
            and ma50[index - 1] is not None
            and ma20[index] is not None
            and ma50[index] is not None
            and ma20[index - 1] >= ma50[index - 1]
            and ma20[index] < ma50[index]
        )

        if in_position:
            if exit_signal:
                signal_history.append({"time": candle["close_time"], "price": candle["close"], "side": "EXIT"})
                in_position = False
                final_status = "EXIT" if index == len(four) - 1 else "NEUTRAL"
            else:
                final_status = "HOLD" if index == len(four) - 1 else "NEUTRAL"
        elif entry:
            signal_history.append({"time": candle["close_time"], "price": candle["close"], "side": "LONG"})
            in_position = True
            final_status = "LONG" if index == len(four) - 1 else "NEUTRAL"
        else:
            final_status = "NEUTRAL"

    last_index = len(four) - 1
    last_daily = daily[daily_index] if daily_index >= 0 else None
    last_daily_sma = daily_sma200[daily_index] if daily_index >= 0 else None
    last_daily_sma_30d = daily_sma200_30d[daily_index] if daily_index >= 0 else None
    previous_ma20 = ma20[last_index - 1]
    current_ma20 = ma20[last_index]
    previous_ma50 = ma50[last_index - 1]
    current_ma50 = ma50[last_index]
    current_rsi = rsi14[last_index]
    current_close = closes[last_index]
    entry_checks = [
        ("MA20 вище MA50", current_ma20 is not None and current_ma50 is not None and current_ma20 > current_ma50,
         current_ma20, f"> {current_ma50:.8g}" if current_ma50 is not None else "MA50 недоступна"),
        ("Попереднє закриття нижче MA20", previous_ma20 is not None and closes[last_index - 1] < previous_ma20,
         closes[last_index - 1], f"< MA20 {previous_ma20:.8g}" if previous_ma20 is not None else "MA20 недоступна"),
        ("Поточне закриття вище MA20", current_ma20 is not None and current_close > current_ma20,
         current_close, f"> MA20 {current_ma20:.8g}" if current_ma20 is not None else "MA20 недоступна"),
        ("RSI(14) у діапазоні 45–65", current_rsi is not None and 45.0 <= current_rsi <= 65.0,
         current_rsi, "45–65"),
        ("Денне закриття вище SMA200", last_daily is not None and last_daily_sma is not None and last_daily["close"] > last_daily_sma,
         last_daily["close"] if last_daily else None, f"> SMA200 {last_daily_sma:.8g}" if last_daily_sma is not None else "SMA200 недоступна"),
        ("Денна SMA200 зростає за 30 днів", last_daily_sma is not None and last_daily_sma_30d is not None and last_daily_sma > last_daily_sma_30d,
         last_daily_sma, f"> SMA200 30 днів тому {last_daily_sma_30d:.8g}" if last_daily_sma_30d is not None else "порівняння недоступне"),
    ]
    exit_cross = (previous_ma20 is not None and previous_ma50 is not None
                  and current_ma20 is not None and current_ma50 is not None
                  and previous_ma20 >= previous_ma50 and current_ma20 < current_ma50)
    explanation = {
        "timeframe": "4h",
        "candle_close_time": four[last_index]["close_time"],
        "candle_close": current_close,
        "position_open": in_position,
        "conditions": [
            {"label": label, "passed": bool(passed), "value": value, "expected": expected}
            for label, passed, value, expected in entry_checks
        ] + [
            {"label": "MA20 перетнула MA50 вниз (вихід)", "passed": bool(exit_cross),
             "value": current_ma20, "expected": f"< MA50 {current_ma50:.8g}" if current_ma50 is not None else "MA50 недоступна"}
        ],
    }

    return {
        "status": final_status,
        "explanation": explanation,
        "available": True,
        "reason": {
            "LONG": "Умови входу стратегії A виконані на останній закритій 4H-свічці.",
            "HOLD": "Попередній вхід стратегії A залишається відкритим; перетину MA20/MA50 вниз не було.",
            "EXIT": "На останній закритій 4H-свічці MA20 перетнула MA50 вниз.",
            "NEUTRAL": "На останній закритій 4H-свічці немає нового входу, відкритої позиції або виходу.",
        }[final_status],
        "last_closed_at": four[-1]["close_time"],
        "history_4h": len(four),
        "history_1d": len(daily),
        "signal_history": signal_history,
    }
