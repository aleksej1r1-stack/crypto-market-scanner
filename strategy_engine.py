"""Small, dependency-free contract and registry for independent scanner strategies.

This module is intentionally not wired into the production scanner yet. The existing
4H signal path remains unchanged until a strategy is ported and tested independently.
"""
from dataclasses import dataclass, field
from math import isfinite
from typing import Literal, Mapping, Protocol, Sequence


MarketMode = Literal["SPOT", "FUTURES"]
VALID_MARKET_MODES = ("SPOT", "FUTURES")


@dataclass(frozen=True)
class Candle:
    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class MarketContext:
    symbol: str
    timeframe: str
    candles: tuple[Candle, ...]
    market_mode: MarketMode = "SPOT"
    latest_price: float | None = None
    data_as_of: str | None = None
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class SignalCandidate:
    strategy_id: str
    strategy_version: str
    symbol: str
    timeframe: str
    side: str
    entry: float
    stop_loss: float
    take_profit: float
    market_mode: MarketMode = "SPOT"
    score: float | None = None
    reasons: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


class Strategy(Protocol):
    id: str
    version: str
    enabled: bool
    supported_timeframes: tuple[str, ...]
    supported_market_modes: tuple[MarketMode, ...]

    def evaluate(self, context: MarketContext) -> Sequence[SignalCandidate]:
        """Return candidates for one symbol, timeframe and market mode."""


class StrategyRegistry:
    """Register independent strategies and validate their candidate output."""

    def __init__(self) -> None:
        self._strategies: dict[str, Strategy] = {}

    def register(self, strategy: Strategy) -> None:
        strategy_id = str(getattr(strategy, "id", "")).strip()
        version = str(getattr(strategy, "version", "")).strip()
        if not strategy_id or not version:
            raise ValueError("Strategy must define non-empty id and version")
        if strategy_id in self._strategies:
            raise ValueError(f"Strategy already registered: {strategy_id}")
        modes = tuple(getattr(strategy, "supported_market_modes", ()))
        if not modes or any(mode not in VALID_MARKET_MODES for mode in modes):
            raise ValueError("Strategy must declare supported_market_modes using SPOT and/or FUTURES")
        if len(set(modes)) != len(modes):
            raise ValueError("Strategy supported_market_modes must not contain duplicates")
        self._strategies[strategy_id] = strategy

    def get(self, strategy_id: str) -> Strategy | None:
        return self._strategies.get(strategy_id)

    def available(self) -> tuple[str, ...]:
        return tuple(sorted(self._strategies))

    def evaluate(self, context: MarketContext) -> list[SignalCandidate]:
        if context.market_mode not in VALID_MARKET_MODES:
            raise ValueError(f"Unsupported market mode: {context.market_mode}")
        results: list[SignalCandidate] = []
        for strategy in self._strategies.values():
            if not strategy.enabled:
                continue
            if context.timeframe not in strategy.supported_timeframes:
                continue
            if context.market_mode not in strategy.supported_market_modes:
                continue
            for candidate in strategy.evaluate(context):
                self._validate_candidate(strategy, context, candidate)
                results.append(candidate)
        return results

    @staticmethod
    def _validate_candidate(strategy: Strategy, context: MarketContext, candidate: SignalCandidate) -> None:
        if candidate.strategy_id != strategy.id or candidate.strategy_version != strategy.version:
            raise ValueError("Candidate strategy identity/version does not match its registered strategy")
        if candidate.symbol != context.symbol or candidate.timeframe != context.timeframe:
            raise ValueError("Candidate symbol/timeframe does not match its market context")
        if candidate.market_mode != context.market_mode:
            raise ValueError("Candidate market mode does not match its market context")
        if candidate.side not in {"LONG", "SHORT"}:
            raise ValueError("Candidate side must be LONG or SHORT")
        prices = (candidate.entry, candidate.stop_loss, candidate.take_profit)
        if not all(isfinite(value) and value > 0 for value in prices):
            raise ValueError("Candidate entry, stop_loss and take_profit must be finite positive numbers")
        if candidate.side == "LONG" and not candidate.stop_loss < candidate.entry < candidate.take_profit:
            raise ValueError("LONG candidate must satisfy stop_loss < entry < take_profit")
        if candidate.side == "SHORT" and not candidate.take_profit < candidate.entry < candidate.stop_loss:
            raise ValueError("SHORT candidate must satisfy take_profit < entry < stop_loss")
        if candidate.score is not None and (not isfinite(candidate.score) or not 0 <= candidate.score <= 100):
            raise ValueError("Candidate score must be between 0 and 100")
