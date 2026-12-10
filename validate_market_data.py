"""Validate the generated scanner-data.json contract without requiring every venue to be available."""
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

from scanner import COINS


def _finite_number(value, path, *, minimum=None):
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(f"{path} must be numeric, not boolean")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{path} must be numeric") from None
    if not math.isfinite(number):
        raise ValueError(f"{path} must be finite")
    if minimum is not None and number < minimum:
        raise ValueError(f"{path} must be >= {minimum}")
    return number


def validate_market_data(data, *, now=None, max_age_seconds=600):
    if not isinstance(data, dict):
        raise ValueError("root must be an object")

    stamp = data.get("generatedAt")
    if not isinstance(stamp, str) or not stamp:
        raise ValueError("generatedAt is missing")
    try:
        generated = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("generatedAt is not a valid ISO-8601 timestamp") from None
    if generated.tzinfo is None:
        raise ValueError("generatedAt must include a timezone")
    now = now or datetime.now(timezone.utc)
    age = (now - generated.astimezone(timezone.utc)).total_seconds()
    if age < -300 or age > max_age_seconds:
        raise ValueError(f"generatedAt is stale or in the future (age={age:.0f}s)")

    assets = data.get("assets")
    if not isinstance(assets, list):
        raise ValueError("assets must be an array")
    symbols = [item.get("symbol") if isinstance(item, dict) else None for item in assets]
    if symbols != COINS:
        raise ValueError("assets must contain the exact ordered 16-coin watchlist")
    if len(set(symbols)) != len(COINS):
        raise ValueError("assets contains duplicate symbols")

    for item in assets:
        symbol = item["symbol"]
        prefix = f"assets[{symbol}]"
        spot = item.get("spot")
        if not isinstance(spot, dict):
            raise ValueError(f"{prefix}.spot must be an object")
        close = _finite_number(spot.get("close"), f"{prefix}.spot.close", minimum=0)
        if close is not None and close <= 0:
            raise ValueError(f"{prefix}.spot.close must be positive")
        if close is not None:
            provider = spot.get("provider")
            if provider not in ("Binance Spot", "OKX Spot"):
                raise ValueError(f"{prefix}.spot.provider is unknown")

            required_spot_fields = (
                "signal_close", "ma20", "ma50", "ma100", "ma200",
                "rsi", "vol_ratio", "atr14", "support", "resistance",
                "change24", "volume", "quote_volume24",
            )
            spot_values = {}
            for key in required_spot_fields:
                minimum = None if key == "change24" else 0
                value = _finite_number(
                    spot.get(key), f"{prefix}.spot.{key}", minimum=minimum
                )
                if value is None:
                    raise ValueError(f"{prefix}.spot.{key} is missing for a valid Spot price")
                spot_values[key] = value

            for key in ("signal_close", "ma20", "ma50", "ma100", "ma200", "atr14", "support", "resistance"):
                if spot_values[key] <= 0:
                    raise ValueError(f"{prefix}.spot.{key} must be positive")
            if not 0 <= spot_values["rsi"] <= 100:
                raise ValueError(f"{prefix}.spot.rsi must be between 0 and 100")
            if spot_values["support"] > spot_values["resistance"]:
                raise ValueError(f"{prefix}.spot support must not exceed resistance")

            for key in ("change20", "candle_volume"):
                if key in spot:
                    _finite_number(spot.get(key), f"{prefix}.spot.{key}", minimum=0 if key == "candle_volume" else None)

        futures = item.get("futures")
        if futures is None:
            if close is not None:
                raise ValueError(f"{prefix}.futures is missing despite a valid Spot price")
            continue
        if not isinstance(futures, dict):
            raise ValueError(f"{prefix}.futures must be an object or null")

        funding = _finite_number(futures.get("funding"), f"{prefix}.futures.funding")
        status = futures.get("funding_status")
        if status not in ("live", "fallback_live", "unavailable", "no_contract", "api_error"):
            raise ValueError(f"{prefix}.futures.funding_status is invalid")
        if funding is not None:
            if abs(funding) >= 1:
                raise ValueError(f"{prefix}.futures.funding is outside the valid rate range")
            if status not in ("live", "fallback_live") or not futures.get("funding_source"):
                raise ValueError(f"{prefix}.futures.funding source/status is inconsistent")

        interval = _finite_number(
            futures.get("funding_interval_hours"),
            f"{prefix}.futures.funding_interval_hours",
            minimum=0,
        )
        if interval is not None and interval <= 0:
            raise ValueError(f"{prefix}.futures.funding_interval_hours must be positive")
        for key in ("funding_time", "next_funding_time"):
            _finite_number(futures.get(key), f"{prefix}.futures.{key}", minimum=0)

        oi = _finite_number(futures.get("oi"), f"{prefix}.futures.oi", minimum=0)
        if oi is not None:
            if oi <= 0:
                raise ValueError(f"{prefix}.futures.oi must be positive")
            if futures.get("oi_unit") != "base_coin" or not futures.get("oi_source"):
                raise ValueError(f"{prefix}.futures.oi unit/source is inconsistent")

        oi_usd = _finite_number(
            futures.get("oi_usd_approx"), f"{prefix}.futures.oi_usd_approx", minimum=0
        )
        if oi_usd is not None and oi_usd <= 0:
            raise ValueError(f"{prefix}.futures.oi_usd_approx must be positive")

        changes = futures.get("oi_change")
        if changes is not None and not isinstance(changes, dict):
            raise ValueError(f"{prefix}.futures.oi_change must be an object")
        if isinstance(changes, dict):
            for key in ("1h", "4h", "24h"):
                _finite_number(changes.get(key), f"{prefix}.futures.oi_change.{key}")
            if any(changes.get(key) is not None for key in ("1h", "4h", "24h")):
                if changes.get("unit") != "base_coin" or not changes.get("source"):
                    raise ValueError(f"{prefix}.futures.oi_change unit/source is inconsistent")

    btc = next(item for item in assets if item["symbol"] == "BTC")
    btc_close = _finite_number(btc["spot"].get("close"), "BTC spot close", minimum=0)
    if btc_close is None or btc_close <= 0:
        raise ValueError("BTC spot price is missing")
    if not isinstance(data.get("signals"), list):
        raise ValueError("signals must be an array")
    return {"assets": len(assets), "age_seconds": age, "btc_price": btc_close}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("scanner-data.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    result = validate_market_data(data)
    print(
        f"Validated {result['assets']} assets; data age "
        f"{result['age_seconds']:.0f}s; BTC price {result['btc_price']}."
    )


if __name__ == "__main__":
    main()
