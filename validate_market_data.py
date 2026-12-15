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




def _parse_iso_timestamp(value, path):
    if not isinstance(value, str) or not value:
        raise ValueError(f"{path} is missing")
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{path} is not a valid ISO-8601 timestamp") from None
    if stamp.tzinfo is None:
        raise ValueError(f"{path} must include a timezone")
    return stamp.astimezone(timezone.utc)


def _validate_candle_history(spot, prefix, now, *, max_age_seconds):
    timestamps = spot.get("timestamps")
    closes = spot.get("closes")
    if not isinstance(timestamps, list) or len(timestamps) < 2:
        raise ValueError(f"{prefix}.timestamps must contain at least two closed 4H candles")
    if not isinstance(closes, list) or len(closes) != len(timestamps):
        raise ValueError(f"{prefix}.closes and timestamps must have equal lengths")
    parsed = [_parse_iso_timestamp(value, f"{prefix}.timestamps[{index}]") for index, value in enumerate(timestamps)]
    step_ms = 4 * 60 * 60 * 1000
    for index in range(1, len(parsed)):
        delta_ms = (parsed[index] - parsed[index - 1]).total_seconds() * 1000
        if delta_ms <= 0:
            raise ValueError(f"{prefix}.timestamps contains duplicate or out-of-order candles")
        if abs(delta_ms - step_ms) > 1000:
            raise ValueError(f"{prefix}.timestamps contains a 4H gap or irregular step")
    for index, value in enumerate(closes):
        _finite_number(value, f"{prefix}.closes[{index}]", minimum=0)
        if float(value) <= 0:
            raise ValueError(f"{prefix}.closes[{index}] must be positive")
    candle_close = _parse_iso_timestamp(spot.get("candle_close"), f"{prefix}.candle_close")
    if abs((candle_close - parsed[-1]).total_seconds()) > 1:
        raise ValueError(f"{prefix}.candle_close must match the latest closed candle timestamp")
    age = (now - candle_close).total_seconds()
    if age < -300 or age > max_age_seconds:
        raise ValueError(f"{prefix}.candle_close is stale or in the future (age={age:.0f}s)")
    signal_close = _finite_number(spot.get("signal_close"), f"{prefix}.signal_close", minimum=0)
    if signal_close is None or signal_close <= 0:
        raise ValueError(f"{prefix}.signal_close must be positive")
    if abs(signal_close - float(closes[-1])) > max(1e-10, abs(signal_close) * 1e-8):
        raise ValueError(f"{prefix}.signal_close does not match the latest closed candle")
    return age


def _validate_signals(signals):
    if not isinstance(signals, list):
        raise ValueError("signals must be an array")
    seen = set()
    counts = {"LONG": 0, "SHORT": 0}
    for index, signal in enumerate(signals):
        path = f"signals[{index}]"
        if not isinstance(signal, dict):
            raise ValueError(f"{path} must be an object")
        symbol, side = signal.get("symbol"), signal.get("side")
        if symbol not in COINS or symbol == "BTC":
            raise ValueError(f"{path}.symbol is not an eligible tracked altcoin")
        if side not in counts:
            raise ValueError(f"{path}.side must be LONG or SHORT")
        key = (symbol, side)
        if key in seen:
            raise ValueError(f"{path} duplicates a symbol/side signal")
        seen.add(key)
        counts[side] += 1
        score = _finite_number(signal.get("score"), f"{path}.score", minimum=0)
        if score is None or score > 100:
            raise ValueError(f"{path}.score must be between 0 and 100")
        entry = _finite_number(signal.get("entry"), f"{path}.entry", minimum=0)
        stop = _finite_number(signal.get("stop"), f"{path}.stop", minimum=0)
        target = _finite_number(signal.get("target"), f"{path}.target", minimum=0)
        rr = _finite_number(signal.get("rr"), f"{path}.rr", minimum=0)
        if None in (entry, stop, target, rr) or min(entry, stop, target, rr) <= 0:
            raise ValueError(f"{path} has invalid entry/stop/target/reward-risk values")
        if side == "LONG" and not stop < entry < target:
            raise ValueError(f"{path} LONG price geometry is invalid")
        if side == "SHORT" and not target < entry < stop:
            raise ValueError(f"{path} SHORT price geometry is invalid")
    if any(count > 5 for count in counts.values()):
        raise ValueError("signals exceed the five-candidate limit per side")


def _validate_top100_flow(flow, now):
    if not isinstance(flow, dict):
        raise ValueError("top100Flow must be an object")
    assets = flow.get("assets", [])
    if not isinstance(assets, list):
        raise ValueError("top100Flow.assets must be an array")
    for key in ("top10_buy", "top10_sell"):
        if key in flow and not isinstance(flow[key], list):
            raise ValueError(f"top100Flow.{key} must be an array")
    if not flow.get("error") and not flow.get("loading"):
        stamp = _parse_iso_timestamp(flow.get("updatedAt"), "top100Flow.updatedAt")
        age = (now - stamp).total_seconds()
        if age < -300 or age > 2 * 60 * 60:
            raise ValueError(f"top100Flow.updatedAt is stale or in the future (age={age:.0f}s)")
    for index, asset in enumerate(assets):
        if not isinstance(asset, dict) or not asset.get("symbol"):
            raise ValueError(f"top100Flow.assets[{index}] must contain a symbol")


def _validate_market_data(market_data):
    if not isinstance(market_data, dict):
        raise ValueError("marketData must be an object")
    for symbol, metrics in market_data.items():
        if symbol not in COINS or not isinstance(metrics, dict):
            raise ValueError(f"marketData[{symbol}] is invalid")
        for key in ("market_cap", "volume_24h", "cmc_rank"):
            if key in metrics and metrics[key] is not None:
                _finite_number(metrics[key], f"marketData[{symbol}].{key}", minimum=0)


def _validate_ai_brief(ai_market, now, *, max_age_seconds=6 * 60 * 60):
    if ai_market is None:
        return None
    if not isinstance(ai_market, dict):
        raise ValueError("AI brief must be an object")
    stamp = _parse_iso_timestamp(ai_market.get("generatedAt"), "ai-market.generatedAt")
    age = (now - stamp).total_seconds()
    if age < -300 or age > max_age_seconds:
        raise ValueError(f"AI brief is stale or in the future (age={age:.0f}s)")
    return age


def validate_market_data(data, *, now=None, max_age_seconds=600, max_candle_age_seconds=4 * 60 * 60 + 15 * 60, ai_market=None, max_ai_age_seconds=6 * 60 * 60):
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
        raise ValueError("assets must contain the exact ordered 15-coin watchlist")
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
            _validate_candle_history(spot, prefix + ".spot", now, max_age_seconds=max_candle_age_seconds)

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
    _validate_signals(data.get("signals"))
    _validate_top100_flow(data.get("top100Flow"), now)
    _validate_market_data(data.get("marketData", {}))
    ai_age = _validate_ai_brief(ai_market, now, max_age_seconds=max_ai_age_seconds)
    return {"assets": len(assets), "age_seconds": age, "btc_price": btc_close,
            "ai_brief_age_seconds": ai_age}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("scanner-data.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    ai_path = Path("ai-market.json")
    ai_market = json.loads(ai_path.read_text(encoding="utf-8")) if ai_path.exists() else None
    result = validate_market_data(data, ai_market=ai_market)
    print(
        f"Validated {result['assets']} assets; data age "
        f"{result['age_seconds']:.0f}s; BTC price {result['btc_price']}."
    )
    if result["ai_brief_age_seconds"] is None:
        print("AI brief not present; freshness check skipped.")
    else:
        print(f"AI brief age {result['ai_brief_age_seconds']:.0f}s.")


if __name__ == "__main__":
    main()
