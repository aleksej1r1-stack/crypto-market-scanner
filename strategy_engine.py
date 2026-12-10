"""Small, dependency-free contract and registry for independent scanner strategies.

This module is intentionally not wired into the production scanner yet. The existing
4H signal path remains unchanged until a strategy is ported and tested independently.
"""
from dataclasses import dataclass, field
from math import isfinite
from typing import Mapping, Protocol, Sequence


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
    score: float | None = None
    reasons: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


class Strategy(Protocol):
    id: str
    version: str
    enabled: bool
    supported_timeframes: tuple[str, ...]

    def evaluate(self, context: MarketContext) -> Sequence[SignalCandidate]:
        """Return candidates for one symbol and timeframe."""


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
        self._strategies[strategy_id] = strategy

    def get(self, strategy_id: str) -> Strategy | None:
        return self._strategies.get(strategy_id)

    def available(self) -> tuple[str, ...]:
        return tuple(sorted(self._strategies))

    def evaluate(self, context: MarketContext) -> list[SignalCandidate]:
        results: list[SignalCandidate] = []
        for strategy in self._strategies.values():
            if not strategy.enabled or context.timeframe not in strategy.supported_timeframes:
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
