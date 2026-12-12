"""Point-in-time indicators for isolated Scalping research.

All functions return one value per input candle. Warm-up values are None.
The functions are causal: a value at index N uses candles only through N.
"""
from __future__ import annotations

from collections.abc import Sequence
import math

from backtest_core import Candle


def _validate_period(period: int) -> None:
    if isinstance(period, bool) or not isinstance(period, int) or period < 1:
        raise ValueError("period must be a positive integer")


def ema(values: Sequence[float], period: int) -> list[float | None]:
    """EMA seeded with the first full-period SMA; no future values are used."""
    _validate_period(period)
    output: list[float | None] = [None] * len(values)
    if len(values) < period:
        return output
    window = [float(v) for v in values[:period]]
    if not all(math.isfinite(v) for v in window):
        raise ValueError("indicator input must be finite")
    current = sum(window) / period
    output[period - 1] = current
    alpha = 2.0 / (period + 1)
    for index in range(period, len(values)):
        value = float(values[index])
        if not math.isfinite(value):
            raise ValueError("indicator input must be finite")
        current = alpha * value + (1 - alpha) * current
        output[index] = current
    return output


def true_range(candles: Sequence[Candle]) -> list[float]:
    """True range; first value is high-low because no prior close exists."""
    result: list[float] = []
    for i, candle in enumerate(candles):
        previous_close = candles[i - 1].close if i else candle.close
        result.append(max(
            candle.high - candle.low,
            abs(candle.high - previous_close),
            abs(candle.low - previous_close),
        ))
    return result


def wilder_smoothing(values: Sequence[float], period: int) -> list[float | None]:
    """Wilder's RMA seeded by an arithmetic mean of the first period values."""
    _validate_period(period)
    output: list[float | None] = [None] * len(values)
    if len(values) < period:
        return output
    seed = [float(v) for v in values[:period]]
    if not all(math.isfinite(v) for v in seed):
        raise ValueError("indicator input must be finite")
    current = sum(seed) / period
    output[period - 1] = current
    for i in range(period, len(values)):
        value = float(values[i])
        if not math.isfinite(value):
            raise ValueError("indicator input must be finite")
        current = ((period - 1) * current + value) / period
        output[i] = current
    return output


def atr(candles: Sequence[Candle], period: int = 14) -> list[float | None]:
    _validate_period(period)
    return wilder_smoothing(true_range(candles), period)


def adx(candles: Sequence[Candle], period: int = 14) -> list[float | None]:
    """Wilder ADX with first valid value after two full smoothing windows."""
    _validate_period(period)
    size = len(candles)
    if size == 0:
        return []
    plus_dm = [0.0] * size
    minus_dm = [0.0] * size
    for i in range(1, size):
        up = candles[i].high - candles[i - 1].high
        down = candles[i - 1].low - candles[i].low
        plus_dm[i] = up if up > down and up > 0 else 0.0
        minus_dm[i] = down if down > up and down > 0 else 0.0

    tr_s = wilder_smoothing(true_range(candles), period)
    plus_s = wilder_smoothing(plus_dm, period)
    minus_s = wilder_smoothing(minus_dm, period)
    dx: list[float | None] = [None] * size
    for i in range(size):
        if tr_s[i] is None or plus_s[i] is None or minus_s[i] is None:
            continue
        if tr_s[i] == 0:
            dx[i] = 0.0
            continue
        plus_di = 100.0 * plus_s[i] / tr_s[i]
        minus_di = 100.0 * minus_s[i] / tr_s[i]
        denominator = plus_di + minus_di
        dx[i] = 0.0 if denominator == 0 else 100.0 * abs(plus_di - minus_di) / denominator

    output: list[float | None] = [None] * size
    first_dx = period - 1
    seed_end = first_dx + period
    if size < seed_end:
        return output
    seed = [float(v) for v in dx[first_dx:seed_end] if v is not None]
    if len(seed) != period:
        return output
    current = sum(seed) / period
    output[seed_end - 1] = current
    for i in range(seed_end, size):
        assert dx[i] is not None
        current = ((period - 1) * current + dx[i]) / period
        output[i] = current
    return output


def volume_sma(candles: Sequence[Candle], period: int = 20) -> list[float | None]:
    _validate_period(period)
    output: list[float | None] = [None] * len(candles)
    rolling = 0.0
    for i, candle in enumerate(candles):
        rolling += candle.volume
        if i >= period:
            rolling -= candles[i - period].volume
        if i >= period - 1:
            output[i] = rolling / period
    return output


def indicator_snapshot(candles: Sequence[Candle], *, ema_fast: int = 20,
                       ema_slow: int = 50, adx_period: int = 14,
                       atr_period: int = 14, volume_period: int = 20) -> dict:
    """Return the latest closed-candle indicator values, or None during warm-up."""
    if not candles:
        raise ValueError("at least one closed candle is required")
    close = [c.close for c in candles]
    fast = ema(close, ema_fast)[-1]
    slow = ema(close, ema_slow)[-1]
    adx_value = adx(candles, adx_period)[-1]
    atr_value = atr(candles, atr_period)[-1]
    volume_average = volume_sma(candles, volume_period)[-1]
    return {
        "timestamp": candles[-1].timestamp,
        "ema_fast": fast,
        "ema_slow": slow,
        "adx": adx_value,
        "atr": atr_value,
        "volume_sma": volume_average,
    }
