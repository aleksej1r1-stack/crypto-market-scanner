"""Deterministic, closed-candle Scalping signal rules.

This module is deliberately isolated from the production scanner. It evaluates
already-fetched 1m, 5m and 15m candles; it does not open orders or fetch data.
The caller must explicitly certify that every supplied candle is closed.
"""
from __future__ import annotations

from math import isfinite
from typing import Sequence

from strategy_engine import Candle, MarketContext, SignalCandidate


def _valid_candles(values: object, minimum: int = 30) -> tuple[Candle, ...] | None:
    if not isinstance(values, (list, tuple)) or len(values) < minimum:
        return None
    result: list[Candle] = []
    previous_timestamp = -1
    for candle in values:
        if not isinstance(candle, Candle):
            return None
        numbers = (candle.open, candle.high, candle.low, candle.close, candle.volume)
        if (not all(isfinite(value) for value in numbers)
                or min(candle.open, candle.high, candle.low, candle.close) <= 0
                or candle.volume < 0
                or candle.high < max(candle.open, candle.close, candle.low)
                or candle.low > min(candle.open, candle.close, candle.high)
                or candle.timestamp <= previous_timestamp):
            return None
        previous_timestamp = candle.timestamp
        result.append(candle)
    return tuple(result)


def ema(values: Sequence[float], period: int) -> float | None:
    if period <= 0 or len(values) < period:
        return None
    value = sum(values[:period]) / period
    multiplier = 2.0 / (period + 1)
    for current in values[period:]:
        value = (current - value) * multiplier + value
    return value


def rsi(values: Sequence[float], period: int = 14) -> float | None:
    if period <= 0 or len(values) < period + 1:
        return None
    changes = [values[i] - values[i - 1] for i in range(1, len(values))]
    gains = [max(change, 0.0) for change in changes]
    losses = [max(-change, 0.0) for change in changes]
    average_gain = sum(gains[:period]) / period
    average_loss = sum(losses[:period]) / period
    for gain, loss in zip(gains[period:], losses[period:]):
        average_gain = (average_gain * (period - 1) + gain) / period
        average_loss = (average_loss * (period - 1) + loss) / period
    if average_loss == 0:
        return 100.0 if average_gain else 50.0
    return 100.0 - 100.0 / (1.0 + average_gain / average_loss)


def vwap(candles: Sequence[Candle], period: int = 20) -> float | None:
    if period <= 0 or len(candles) < period:
        return None
    sample = candles[-period:]
    total_volume = sum(item.volume for item in sample)
    if total_volume <= 0:
        return None
    return sum(((item.high + item.low + item.close) / 3.0) * item.volume
               for item in sample) / total_volume


class ScalpingStrategy:
    """EMA/VWAP/RSI/volume setup with a 15m trend filter and 1m/5m confirmation."""

    id = "scalping"
    version = "0.1.0"
    enabled = True
    supported_timeframes = ("1m", "5m")
    supported_market_modes = ("SPOT", "FUTURES")

    def __init__(
        self,
        *,
        volume_spike_multiple: float = 1.5,
        min_stop_distance_pct: float = 0.15,
        max_stop_distance_pct: float = 1.2,
        reward_risk: float = 1.5,
    ) -> None:
        limits = (volume_spike_multiple, min_stop_distance_pct,
                  max_stop_distance_pct, reward_risk)
        if not all(isfinite(value) and value > 0 for value in limits):
            raise ValueError("Scalping parameters must be finite and positive")
        if min_stop_distance_pct >= max_stop_distance_pct:
            raise ValueError("min_stop_distance_pct must be below max_stop_distance_pct")
        if reward_risk < 1.0:
            raise ValueError("reward_risk must be at least 1.0")
        self.volume_spike_multiple = volume_spike_multiple
        self.min_stop_distance_pct = min_stop_distance_pct
        self.max_stop_distance_pct = max_stop_distance_pct
        self.reward_risk = reward_risk

    def evaluate(self, context: MarketContext) -> tuple[SignalCandidate, ...]:
        if context.timeframe not in self.supported_timeframes:
            return ()
        if context.market_mode not in self.supported_market_modes:
            return ()
        # Prevent accidental use of an in-progress candle or ambiguous feed data.
        if context.metadata.get("closed_candles_only") is not True:
            return ()

        primary = _valid_candles(context.candles)
        one_minute = _valid_candles(
            context.metadata.get("candles_1m", context.candles if context.timeframe == "1m" else None)
        )
        five_minute = _valid_candles(
            context.metadata.get("candles_5m", context.candles if context.timeframe == "5m" else None)
        )
        fifteen_minute = _valid_candles(context.metadata.get("candles_15m"))
        if not all((primary, one_minute, five_minute, fifteen_minute)):
            return ()

        closes_1m = [item.close for item in one_minute]
        closes_5m = [item.close for item in five_minute]
        closes_15m = [item.close for item in fifteen_minute]
        closes = closes_1m if context.timeframe == "1m" else closes_5m
        signal_candles = one_minute if context.timeframe == "1m" else five_minute
        confirmation_candles = five_minute if context.timeframe == "1m" else one_minute

        fast = ema(closes, 9)
        slow = ema(closes, 21)
        confirm_fast = ema(
            [item.close for item in confirmation_candles], 9
        )
        confirm_slow = ema(
            [item.close for item in confirmation_candles], 21
        )
        trend_fast = ema(closes_15m, 9)
        trend_slow = ema(closes_15m, 21)
        momentum = rsi(closes, 14)
        current_vwap = vwap(signal_candles, 20)
        average_volume = sum(item.volume for item in signal_candles[-21:-1]) / 20
        current_volume = signal_candles[-1].volume
        if None in (fast, slow, confirm_fast, confirm_slow,
                    trend_fast, trend_slow, momentum, current_vwap):
            return ()
        if average_volume <= 0 or current_volume < average_volume * self.volume_spike_multiple:
            return ()

        latest = signal_candles[-1]
        entry = latest.close
        if not isfinite(entry) or entry <= 0:
            return ()

        long_setup = (
            trend_fast > trend_slow
            and fast > slow
            and confirm_fast > confirm_slow
            and entry > current_vwap
            and 52.0 <= momentum <= 70.0
        )
        short_setup = (
            trend_fast < trend_slow
            and fast < slow
            and confirm_fast < confirm_slow
            and entry < current_vwap
            and 30.0 <= momentum <= 48.0
        )
        if not long_setup and not short_setup:
            return ()

        recent = signal_candles[-10:]
        if long_setup:
            swing = min(item.low for item in recent)
            stop = swing * 0.999
            risk = entry - stop
            side = "LONG"
            target = entry + risk * self.reward_risk
            reasons = (
                "15m EMA9 вище EMA21: висхідний тренд",
                f"{context.timeframe}: EMA9 вище EMA21, RSI у зоні 52–70",
                "Ціна вище VWAP",
                f"Обсяг останньої закритої свічки ≥ {self.volume_spike_multiple:g}× середнього",
                f"{'1m' if context.timeframe == '5m' else '5m'} підтверджує напрямок",
            )
        else:
            swing = max(item.high for item in recent)
            stop = swing * 1.001
            risk = stop - entry
            side = "SHORT"
            target = entry - risk * self.reward_risk
            reasons = (
                "15m EMA9 нижче EMA21: низхідний тренд",
                f"{context.timeframe}: EMA9 нижче EMA21, RSI у зоні 30–48",
                "Ціна нижче VWAP",
                f"Обсяг останньої закритої свічки ≥ {self.volume_spike_multiple:g}× середнього",
                f"{'1m' if context.timeframe == '5m' else '5m'} підтверджує напрямок",
            )

        stop_distance_pct = risk / entry * 100 if entry else float("inf")
        if (not isfinite(stop_distance_pct)
                or stop_distance_pct < self.min_stop_distance_pct
                or stop_distance_pct > self.max_stop_distance_pct
                or risk <= 0 or target <= 0):
            return ()

        return (SignalCandidate(
            strategy_id=self.id,
            strategy_version=self.version,
            symbol=context.symbol,
            timeframe=context.timeframe,
            side=side,
            entry=entry,
            stop_loss=stop,
            take_profit=target,
            market_mode=context.market_mode,
            score=80.0,
            reasons=reasons,
            warnings=("Оцінка без комісій, спреду та прослизання; перевірити витрати перед угодою.",),
        ),)
