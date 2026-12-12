"""Live coverage audit for the isolated Scalping 1m research dataset."""
from __future__ import annotations

import argparse
import sys
import time

from scalping_data import ONE_MINUTE_MS, fetch_binance_1m

SYMBOLS = ("BTCUSDT", "ETHUSDT", "SOLUSDT")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=7)
    args = parser.parse_args()
    if not 1 <= args.days <= 30:
        parser.error("--days must be between 1 and 30")

    # End on the last fully closed minute; timestamps are UTC milliseconds.
    end_ms = (int(time.time() * 1000) // ONE_MINUTE_MS) * ONE_MINUTE_MS - 1
    start_ms = end_ms - args.days * 24 * 60 * ONE_MINUTE_MS + 1
    expected = args.days * 24 * 60
    failures = []

    print(f"Binance Spot 1m audit: last {args.days} UTC day(s)")
    print(f"Expected closed candles per symbol: {expected}")
    for symbol in SYMBOLS:
        try:
            candles = fetch_binance_1m(symbol, start_ms, end_ms)
            first = candles[0].timestamp if candles else None
            last = candles[-1].timestamp if candles else None
            if len(candles) != expected:
                raise RuntimeError(
                    f"coverage mismatch: got {len(candles)}, expected {expected}; "
                    f"first_open_ms={first}, last_open_ms={last}"
                )
            print(
                f"PASS {symbol}: {len(candles)} consecutive closed 1m candles; "
                f"first_open_ms={first}; last_open_ms={last}"
            )
        except Exception as exc:
            failures.append((symbol, str(exc)))
            print(f"FAIL {symbol}: {exc}", file=sys.stderr)

    if failures:
        print(f"Audit failed for {len(failures)} of {len(SYMBOLS)} symbols.", file=sys.stderr)
        return 1
    print("All symbols passed: no missing minutes in the audited interval.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
