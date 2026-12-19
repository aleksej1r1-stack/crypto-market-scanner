"""Read-only market status derived from the existing Binance snapshot and signal history."""
from __future__ import annotations
import math

def _number(value):
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None

def build_market_overview(assets, signal_history, generated_at):
    """Summarize BTC trend/ATR and deduplicated server history without changing signals."""
    btc = next((item for item in (assets or []) if item.get("symbol") == "BTC"), None)
    spot = (btc or {}).get("spot") or {}
    price, ma20, ma50, atr14 = (_number(spot.get(key)) for key in ("close", "ma20", "ma50", "atr14"))
    trend = None
    if price is not None and ma20 is not None and ma50 is not None:
        if price > ma20 and ma20 > ma50:
            trend = "up"
        elif price < ma20 and ma20 < ma50:
            trend = "down"
        else:
            trend = "sideways"
    volatility = atr14 / price * 100.0 if atr14 is not None and price is not None and price > 0 else None
    counts = {"LONG": 0, "HOLD": 0, "EXIT": 0}
    for record in signal_history or []:
        side = str((record or {}).get("side") or "").upper()
        if side in counts:
            counts[side] += 1
    return {"btc_trend": trend, "atr14_pct": volatility, "volatility_timeframe": "4h",
            "signal_counts": counts, "updated_at": generated_at}
