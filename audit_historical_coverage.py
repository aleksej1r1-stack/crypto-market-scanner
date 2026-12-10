"""One-off historical coverage audit for the scanner's 16-asset universe.

This is a research utility only. It does not run in the production market workflow.
It writes per-symbol CSVs and a JSON manifest; missing/unsupported markets are
reported explicitly and make the command exit non-zero.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from backtest_core import FOUR_HOURS_MS
from historical_data import dataset_metadata, fetch_binance_4h, fetch_okx_4h

UNIVERSE = [
    "BTC", "TAO", "FET", "RENDER", "VIRTUAL", "GRT", "ETH", "SOL",
    "INJ", "NEAR", "APT", "SEI", "ACE", "ZEC", "IRYS", "APE",
]


def audit_universe(start_ms: int, end_ms: int, output_dir: str | Path, fetcher=fetch_binance_4h, source_overrides=None) -> dict:
    if start_ms < 0 or end_ms <= start_ms:
        raise ValueError("invalid historical time range")
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    results = []
    for asset in UNIVERSE:
        market = asset + "USDT"
        source, asset_fetcher = (source_overrides or {}).get(asset, ("Binance Spot", fetcher))
        try:
            candles = asset_fetcher(market, start_ms, end_ms)
            if not candles:
                raise RuntimeError("no completed candles returned for requested period")
            path = destination / f"{asset.lower()}_4h.csv"
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(("timestamp", "open", "high", "low", "close", "volume"))
                writer.writerows((c.timestamp, c.open, c.high, c.low, c.close, c.volume) for c in candles)
            metadata = dataset_metadata(path, candles, symbol=market, source=source)
            results.append({"asset": asset, "status": "available", **metadata})
        except Exception as exc:  # record one market failure; continue auditing the remaining universe
            results.append({"asset": asset, "status": "unavailable", "source": source, "error": str(exc)[:300]})
    report = {
        "interval": "4h",
        "requested_start_ms": start_ms,
        "requested_end_ms": end_ms,
        "assets_requested": len(UNIVERSE),
        "assets_available": sum(item["status"] == "available" for item in results),
        "assets_unavailable": sum(item["status"] != "available" for item in results),
        "results": results,
    }
    (destination / "coverage-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-ms", type=int, required=True, help="UTC candle-open start timestamp in milliseconds")
    parser.add_argument("--end-ms", type=int, required=True, help="UTC end timestamp in milliseconds")
    parser.add_argument("--output-dir", default="historical-data")
    args = parser.parse_args()
    report = audit_universe(args.start_ms, args.end_ms, args.output_dir, source_overrides={
        # Binance Spot has a confirmed shared 4H gap on 2020-02-19 for BTC, ETH and FET.
        # Use explicit OKX Spot markets for these assets; never fabricate candles.
        "BTC": ("OKX Spot", lambda market, start, end: fetch_okx_4h("BTC-USDT", start, end)),
        "ETH": ("OKX Spot", lambda market, start, end: fetch_okx_4h("ETH-USDT", start, end)),
        "FET": ("OKX Spot", lambda market, start, end: fetch_okx_4h("FET-USDT", start, end)),
        "IRYS": ("OKX Spot", lambda market, start, end: fetch_okx_4h("IRYS-USDT", start, end)),
        # Binance Spot has a confirmed missing 4H candle in ZECUSDT history.
        "ZEC": ("OKX Spot", lambda market, start, end: fetch_okx_4h("ZEC-USDT", start, end)),
    })
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["assets_unavailable"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
