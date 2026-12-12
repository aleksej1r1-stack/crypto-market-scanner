"""Reliable entry point for market data collection.

Runs the existing scanner, retries transient failures, and refuses to publish
an obviously incomplete or stale result. It never fabricates or fills prices.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

from validate_market_data import validate_market_data

OUTPUT = Path("scanner-data.json")
MAX_ATTEMPTS = 2
SCANNER_TIMEOUT_SECONDS = 420
MIN_VALID_SPOT_ASSETS = 10
MAX_DATA_AGE_SECONDS = 900


def inspect_output() -> dict:
    if not OUTPUT.exists():
        raise RuntimeError("scanner.py did not create scanner-data.json")
    data = json.loads(OUTPUT.read_text(encoding="utf-8"))
    summary = validate_market_data(data, max_age_seconds=MAX_DATA_AGE_SECONDS)
    valid = [
        item["symbol"] for item in data["assets"]
        if isinstance(item.get("spot"), dict)
        and isinstance(item["spot"].get("close"), (int, float))
        and item["spot"]["close"] > 0
    ]
    missing = [item["symbol"] for item in data["assets"] if item["symbol"] not in valid]
    if len(valid) < MIN_VALID_SPOT_ASSETS:
        raise RuntimeError(
            f"Only {len(valid)}/15 Spot prices are valid; minimum is {MIN_VALID_SPOT_ASSETS}. "
            f"Missing: {', '.join(missing)}"
        )
    return {
        "assets": summary["assets"],
        "valid_spot_assets": len(valid),
        "missing_spot_symbols": missing,
        "age_seconds": round(summary["age_seconds"]),
        "btc_price": summary["btc_price"],
    }


def main() -> int:
    last_error = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(f"Market data collection attempt {attempt}/{MAX_ATTEMPTS}", flush=True)
        try:
            completed = subprocess.run(
                [sys.executable, "scanner.py"],
                check=False,
                timeout=SCANNER_TIMEOUT_SECONDS,
            )
            if completed.returncode != 0:
                raise RuntimeError(f"scanner.py exited with code {completed.returncode}")
            result = inspect_output()
            print("Market data collection validated:", json.dumps(result, ensure_ascii=False), flush=True)
            return 0
        except (subprocess.TimeoutExpired, OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
            last_error = exc
            print(f"Collection attempt {attempt} failed: {exc}", file=sys.stderr, flush=True)
            if attempt < MAX_ATTEMPTS:
                delay = 20 * attempt
                print(f"Retrying in {delay} seconds.", flush=True)
                time.sleep(delay)
    print(f"Market data collection failed after {MAX_ATTEMPTS} attempts: {last_error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
