#!/usr/bin/env python3
"""Resume frozen Variant A OOS test using cached 4H data; fetch only missing daily klines."""
import argparse, csv, json, shutil
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.daily_sma200_exit_test_14_assets import ASSETS, digest, iso, write_csv
from research.variant_a_oos_2019_2021 import (
    WARMUP, PAUSE_SECONDS, fetch_klines, daily_filter, make_pullback,
    stats, run, coin_contributions, DAY, BAR,
)
from research.portfolio_backtest import load_candles

START = int(datetime(2019, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
# End-exclusive: include completed 4H signals through 2021-12-13 UTC only.
END = int(datetime(2021, 12, 14, tzinfo=timezone.utc).timestamp() * 1000)
SYMBOLS = {a: a + "USDT" for a in ASSETS}


def save_daily(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "open", "high", "low", "close", "volume"])
        for x in rows:
            w.writerow([int(x[0]), x[1], x[2], x[3], x[4], x[5]])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cached-dir", required=True, help="raw/ directory from the failed run artifact")
    p.add_argument("--output-dir", default="variant-a-oos-output")
    a = p.parse_args()
    cached = Path(a.cached_dir)
    out = Path(a.output_dir)
    raw_out = out / "raw"
    raw_out.mkdir(parents=True, exist_ok=True)

    datasets, filters, signals = {}, {}, {}
    daily_meta, listing, request_log = {}, [], []

    # The failed run completed every 4H request. Reuse its eight non-empty files;
    # assets absent from this cache had no 4H candles in the requested 2018-2021 range.
    for coin in ASSETS:
        src = cached / (coin.lower() + "_4h.csv")
        if not src.is_file():
            listing.append({
                "asset": coin, "binance_symbol": SYMBOLS[coin], "included": False,
                "first_4h_open_utc": None, "last_4h_open_utc": None,
                "four_hour_rows": 0, "daily_rows": 0,
                "reason": "No 4H candles returned in the completed 2018-2021 Binance request; first listing date is not available in the cached kline data."
            })
            continue

        dst = raw_out / src.name
        shutil.copy2(src, dst)
        bars = load_candles(dst)
        first = bars[0].timestamp
        last = bars[-1].timestamp
        if first > END or last < START:
            raise RuntimeError(f"{coin}: cached 4H file does not cover the OOS interval.")
        datasets[coin] = bars
        signals[coin] = make_pullback(bars)

        # Daily klines were held only in memory in the failed run, not uploaded.
        # Fetch only this missing input; do not re-download any 4H history.
        d1 = fetch_klines(SYMBOLS[coin], "1d", WARMUP, END)
        request_log.append({"symbol": SYMBOLS[coin], "interval": "1d", "rows": len(d1)})
        if not d1:
            raise RuntimeError(f"{coin}: cached 4H candles exist but Binance daily klines are missing.")
        save_daily(raw_out / (coin.lower() + "_1d.csv"), d1)
        filters[coin], daily_meta[coin] = daily_filter(d1, bars)
        listing.append({
            "asset": coin, "binance_symbol": SYMBOLS[coin], "included": True,
            "first_4h_open_utc": iso(first), "last_4h_open_utc": iso(last),
            "four_hour_rows": len(bars), "daily_rows": len(d1),
            "reason": "Included: cached Binance Spot 4H history is available."
        })

    if not datasets:
        raise RuntimeError("No cached assets with 4H history were found.")
    if set(datasets) != set(filters) or set(datasets) != set(signals):
        raise RuntimeError("Included asset sets for prices, daily filters and signals do not match.")

    write_csv(out / "asset_listing_dates.csv", listing)
    write_csv(out / "binance_request_log.csv", request_log)

    base = run(datasets, filters, signals, 0, START, END)
    slip5 = run(datasets, filters, signals, 5, START, END)
    years = []
    for year in (2019, 2020, 2021):
        st = int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
        en = min(int(datetime(year + 1, 1, 1, tzinfo=timezone.utc).timestamp() * 1000), END)
        years.append({"year": year, **stats(run(datasets, filters, signals, 0, st, en))})

    no_zec = {k:v for k,v in datasets.items() if k != "ZEC"}
    no_zec_f = {k:v for k,v in filters.items() if k != "ZEC"}
    no_zec_s = {k:v for k,v in signals.items() if k != "ZEC"}
    without_zec = run(no_zec, no_zec_f, no_zec_s, 0, START, END)

    coin_rows = coin_contributions(base)
    top3 = sorted(coin_rows, key=lambda x:x["net_pnl_usdt"], reverse=True)[:3]
    top3_names = {x["asset"] for x in top3}
    without_top3 = run(
        {k:v for k,v in datasets.items() if k not in top3_names},
        {k:v for k,v in filters.items() if k not in top3_names},
        {k:v for k,v in signals.items() if k not in top3_names},
        0, START, END
    )

    report = {
      "status": "COMPLETED",
      "period_utc": "2019-01-01 00:00 through 2021-12-13 23:59:59 inclusive; end-exclusive 2021-12-14 00:00 UTC",
      "warmup_utc": "2018-01-01",
      "universe_requested": ASSETS,
      "excluded_ACE": True,
      "included_assets": list(datasets),
      "excluded_assets": [x["asset"] for x in listing if not x["included"]],
      "asset_listing_dates": listing,
      "daily_alignment": daily_meta,
      "frozen_rules": {
        "entry": "4H MA20 > MA50; previous completed 4H close < previous MA20; signal completed 4H close > signal MA20; Wilder RSI(14) 45-65 inclusive.",
        "daily_filter": "Latest completed Binance UTC daily close aligned to the completed 4H signal close; daily close > SMA200 and SMA200 > its value 30 completed daily candles earlier.",
        "exit": "MA20 cross below MA50 only. No RSI>80, fixed stop, trailing stop, BTC filter or volume filter.",
        "execution": "Signal on completed 4H close; fill at next 4H open; one open position per asset; shared initial capital 10,000 USDT; 5% current-equity target allocation per new position; pro-rata scaling for simultaneous entries; 10 bps fee per side.",
        "slippage_sensitivity": "Separate scenario with 5 bps slippage per side in addition to the 10 bps fee per side."
      },
      "out_of_sample": {
        "zero_slippage": stats(base),
        "yearly_independent_10000_usdt": years,
        "per_coin_contribution": coin_rows,
        "without_ZEC": stats(without_zec),
        "top_three_by_net_pnl": top3,
        "without_top_three": stats(without_top3),
        "slippage_5bps_per_side": stats(slip5)
      },
      "data_source": "Cached Binance Spot 4H klines from the completed prior run; daily klines fetched sequentially only because the prior run did not persist them. Official market-data-only endpoint; 1.25-second pauses; no retries on HTTP 429.",
      "limitations": [
        "Six assets had no 4H candles in the completed 2018-2021 request and are excluded by data availability only, never by performance.",
        "For excluded assets, the first listing date is not present in the cached kline data and is reported as unknown rather than guessed.",
        "The 2018 history is indicator warm-up only; portfolio accounting and counted entries begin 2019-01-01.",
        "2021 evaluation ends after 2021-12-13 UTC; any position remaining at the final completed candle is liquidated at that candle close.",
        "Research only; production scanner unchanged."
      ]
    }
    (out / "oos_results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
      "# Variant A — out-of-sample Binance Spot test (2019-01-01 to 2021-12-13)", "",
      "## Frozen strategy and execution", "",
      "- Rules were not changed or optimized for this period.",
      "- The already-confirmed 2022-2026 baseline was not re-run.",
      "- Entry: 4H MA20 > MA50, previous close below previous MA20, signal close above signal MA20, RSI(14) 45-65 inclusive.",
      "- Daily filter: latest completed UTC daily close > SMA200 and SMA200 > its value 30 completed daily candles earlier.",
      "- Exit: reverse MA20/MA50 cross down only. No RSI>80, stop, trailing stop, BTC filter or volume.",
      "- Entry fill: next 4H open; 10 bps fee per side; shared 10,000 USDT; 5% current-equity target position; pro-rata scaling for simultaneous entries.", "",
      "## Binance history coverage", "",
      "| Coin | Included | First available 4H candle UTC | 4H rows | 1D rows | Reason |",
      "|---|---|---|---:|---:|---|"
    ]
    for x in listing:
        lines.append(f"| {x['asset']} | {'Yes' if x['included'] else 'No'} | {x['first_4h_open_utc'] or 'Unknown'} | {x['four_hour_rows']} | {x['daily_rows']} | {x['reason']} |")
    lines += [
      "", f"Included assets: {', '.join(datasets)}.",
      f"Excluded for unavailable 4H history: {', '.join(x['asset'] for x in listing if not x['included']) or 'None'}.",
      "For excluded assets the exact first exchange listing date was not available in the cached kline data; no date is guessed.", "",
      "## Aggregate results", "",
      "| Scenario | Trades | Win rate | Ending USDT | Return | Max DD | Fees USDT |",
      "|---|---:|---:|---:|---:|---:|---:|"
    ]
    for label, r in [("2019-01-01 to 2021-12-13, 0 bps slippage", stats(base)),
                     ("Same period, 5 bps slippage per side", stats(slip5))]:
        lines.append(f"| {label} | {r['trades']} | {r['win_rate_pct']:.2f}% | {r['ending_equity_usdt']:.2f} | {r['return_pct']:.2f}% | {r['max_drawdown_pct']:.2f}% | {r['fees_usdt']:.2f} |")
    lines += ["", "## Independent calendar-year results (each starts with 10,000 USDT)", "",
      "| Year | Trades | Win rate | Ending USDT | Return | Max DD | Fees USDT |",
      "|---|---:|---:|---:|---:|---:|---:|"]
    for r in years:
        lines.append(f"| {r['year']} | {r['trades']} | {r['win_rate_pct']:.2f}% | {r['ending_equity_usdt']:.2f} | {r['return_pct']:.2f}% | {r['max_drawdown_pct']:.2f}% | {r['fees_usdt']:.2f} |")
    lines += ["", "## Per-coin contribution (shared portfolio)", "",
      "| Coin | Trades | Net contribution USDT |", "|---|---:|---:|"]
    for x in coin_rows:
        lines.append(f"| {x['asset']} | {x['trades']} | {x['net_pnl_usdt']:.2f} |")
    lines += ["", "## Concentration checks", "",
      f"- Without ZEC: {stats(without_zec)['trades']} trades; return {stats(without_zec)['return_pct']:.2f}%.",
      "- Top three by realized net PnL: " + ", ".join(x["asset"] for x in top3) + ".",
      f"- Without those three: {stats(without_top3)['trades']} trades; return {stats(without_top3)['return_pct']:.2f}%.",
      "", "## Data handling and limitations", "",
      "- Cached 4H candles from the previous completed download were reused. No 4H data was downloaded again.",
      "- Daily candles were fetched only because the failed run had not persisted its daily data.",
      "- All requests were sequential with pauses; HTTP 429 would stop the run immediately without retry.",
      "- No parameters were fitted to 2019-2021. Production scanner was not modified.", ""]
    (out / "VARIANT_A_OOS_2019_2021_REPORT.md").write_text("\n".join(lines), encoding="utf-8")

    hashes = [{"file": str(f.relative_to(out)), "size_bytes": f.stat().st_size, "sha256": digest(f)}
              for f in sorted(out.rglob("*")) if f.is_file() and f.name != "sha256_manifest.csv"]
    write_csv(out / "sha256_manifest.csv", hashes)
    print(json.dumps({"included_assets": list(datasets), "excluded_assets": report["excluded_assets"],
                      "out_of_sample": report["out_of_sample"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
