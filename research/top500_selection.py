"""Pre-registered Top-500 eligibility and Top-15 signal ranking rules.

This module is a deterministic research helper, not a historical backtest.
It refuses to infer missing historical market-cap ranks or exchange status.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

MIN_MARKET_CAP_RANK = 500
MIN_24H_QUOTE_VOLUME_USDT = 5_000_000.0
MIN_CLOSED_DAILY_CANDLES = 230  # SMA200 plus 30-day slope lookback
MAX_PORTFOLIO_POSITIONS = 15
MAX_NEW_ENTRIES_PER_TIMESTAMP = 15
POSITION_SIZE_PCT = 5.0
RSI_TARGET = 55.0


@dataclass(frozen=True)
class AssetSnapshot:
    symbol: str
    market_cap_rank: int | None
    rank_snapshot_age_hours: float | None
    is_binance_spot_usdt_trading: bool | None
    is_stablecoin: bool
    is_wrapped_or_bridged: bool
    quote_volume_24h_usdt: float | None
    closed_daily_candles: int
    incident_start_ms: int | None = None
    incident_clear_ms: int | None = None


def eligibility_reason(asset: AssetSnapshot, signal_timestamp_ms: int) -> str | None:
    """Return a rejection reason, or None when all frozen filters pass."""
    if asset.market_cap_rank is None:
        return "missing_historical_market_cap_rank"
    if not 1 <= asset.market_cap_rank <= MIN_MARKET_CAP_RANK:
        return "outside_historical_top500"
    if asset.rank_snapshot_age_hours is None or asset.rank_snapshot_age_hours > 24:
        return "missing_or_stale_market_cap_snapshot"
    if asset.is_binance_spot_usdt_trading is not True:
        return "binance_spot_usdt_not_confirmed_trading"
    if asset.is_stablecoin:
        return "stablecoin"
    if asset.is_wrapped_or_bridged:
        return "wrapped_or_bridged_token"
    if asset.quote_volume_24h_usdt is None:
        return "missing_24h_quote_volume"
    if asset.quote_volume_24h_usdt < MIN_24H_QUOTE_VOLUME_USDT:
        return "24h_quote_volume_below_5m_usdt"
    if asset.closed_daily_candles < MIN_CLOSED_DAILY_CANDLES:
        return "insufficient_closed_daily_history"
    if asset.incident_start_ms is not None and signal_timestamp_ms >= asset.incident_start_ms:
        if asset.incident_clear_ms is None or signal_timestamp_ms < asset.incident_clear_ms:
            return "active_incident_exclusion"
    return None


def signal_sort_key(signal: dict) -> tuple:
    """Frozen lexicographic strength order; no fitted composite score."""
    spread = float(signal["ma20_ma50_spread_pct"])
    slope = float(signal["daily_sma200_slope_30d_pct"])
    rsi_distance = abs(float(signal["rsi14"]) - RSI_TARGET)
    quote_volume = float(signal["quote_volume_24h_usdt"])
    symbol = str(signal["symbol"]).upper()
    return (-spread, -slope, rsi_distance, -quote_volume, symbol)


def select_top_signals(
    signals: Iterable[dict],
    *,
    open_positions: int,
    max_positions: int = MAX_PORTFOLIO_POSITIONS,
) -> list[dict]:
    """Select only available slots; no queue and no displacement of open positions."""
    slots = max(0, max_positions - open_positions)
    if slots == 0:
        return []
    ordered = sorted(signals, key=signal_sort_key)
    return ordered[: min(slots, MAX_NEW_ENTRIES_PER_TIMESTAMP)]
