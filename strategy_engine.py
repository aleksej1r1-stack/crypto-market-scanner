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


@dataclass(frozen=True)
class RiskAssessment:
    """Transparent pre-trade geometry and cost estimate; not an execution guarantee."""

    gross_reward_risk: float
    estimated_net_reward_risk: float
    stop_distance_pct: float
    estimated_round_trip_cost_bps: float
    risk_per_unit: float
    reward_per_unit: float
    passed: bool
    reasons: tuple[str, ...]


def assess_candidate_risk(
    candidate: SignalCandidate,
    *,
    max_stop_distance_pct: float,
    min_reward_risk: float,
    estimated_round_trip_cost_bps: float = 0.0,
) -> RiskAssessment:
    """Check candidate geometry against explicit limits and conservative cost estimate.

    Costs are modeled as a percentage of entry price and deducted once from
    both per-unit risk and reward. Funding, spread dynamics, market impact,
    leverage and liquidation are not modeled by this generic helper.
    """
    limits = (max_stop_distance_pct, min_reward_risk, estimated_round_trip_cost_bps)
    if not all(isfinite(value) for value in limits):
        raise ValueError("risk limits and estimated costs must be finite")
    if max_stop_distance_pct <= 0:
        raise ValueError("max_stop_distance_pct must be positive")
    if min_reward_risk <= 0:
        raise ValueError("min_reward_risk must be positive")
    if estimated_round_trip_cost_bps < 0:
        raise ValueError("estimated_round_trip_cost_bps cannot be negative")

    if candidate.side not in {"LONG", "SHORT"}:
        raise ValueError("candidate side must be LONG or SHORT")
    entry, stop, target = candidate.entry, candidate.stop_loss, candidate.take_profit
    if not all(isfinite(value) and value > 0 for value in (entry, stop, target)):
        raise ValueError("candidate prices must be finite and positive")
    if candidate.side == "LONG":
        if not stop < entry < target:
            raise ValueError("invalid LONG stop/entry/target geometry")
        gross_risk = entry - stop
        gross_reward = target - entry
    else:
        if not target < entry < stop:
            raise ValueError("invalid SHORT stop/entry/target geometry")
        gross_risk = stop - entry
        gross_reward = entry - target

    cost_per_unit = entry * estimated_round_trip_cost_bps / 10_000
    risk_per_unit = gross_risk + cost_per_unit
    reward_per_unit = gross_reward - cost_per_unit
    gross_rr = gross_reward / gross_risk
    net_rr = reward_per_unit / risk_per_unit if risk_per_unit > 0 else 0.0
    stop_pct = gross_risk / entry * 100

    reasons: list[str] = []
    if stop_pct > max_stop_distance_pct:
        reasons.append("stop_distance_exceeds_limit")
    if reward_per_unit <= 0:
        reasons.append("estimated_costs_exceed_gross_reward")
    if net_rr < min_reward_risk:
        reasons.append("net_reward_risk_below_minimum")

    return RiskAssessment(
        gross_reward_risk=gross_rr,
        estimated_net_reward_risk=net_rr,
        stop_distance_pct=stop_pct,
        estimated_round_trip_cost_bps=estimated_round_trip_cost_bps,
        risk_per_unit=risk_per_unit,
        reward_per_unit=reward_per_unit,
        passed=not reasons,
        reasons=tuple(reasons),
    )


def calculate_position_size(
    *,
    risk_budget: float,
    risk_per_unit: float,
    max_quantity: float | None = None,
) -> float:
    """Return quantity sized to a quote-currency risk budget, before venue constraints."""
    if not isfinite(risk_budget) or risk_budget <= 0:
        raise ValueError("risk_budget must be finite and positive")
    if not isfinite(risk_per_unit) or risk_per_unit <= 0:
        raise ValueError("risk_per_unit must be finite and positive")
    quantity = risk_budget / risk_per_unit
    if max_quantity is not None:
        if not isfinite(max_quantity) or max_quantity <= 0:
            raise ValueError("max_quantity must be finite and positive")
        quantity = min(quantity, max_quantity)
    return quantity
