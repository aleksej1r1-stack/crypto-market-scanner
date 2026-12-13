#!/usr/bin/env python3
"""Final corrected Variant A OOS replay; reuse cached 4H/1D and add historical RNDR alias."""
import argparse, csv, json, shutil, sys, time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.daily_sma200_exit_test_14_assets import ASSETS, digest, iso, write_csv
from research.variant_a_oos_2019_2021 import (
    WARMUP, PAUSE_SECONDS, fetch_klines, daily_filter, make_pullback,
    stats, run, coin_contributions, DAY, BAR,
)
from research.portfolio_backtest import load_candles

START = int(datetime(2019, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
END = int(datetime(2021, 12, 14, tzinfo=timezone.utc).timestamp() * 1000)
SYMBOLS = {a: a + "USDT" for a in ASSETS}
SYMBOLS["RENDER"] = "RNDRUSDT"  # Binance's historical ticker before the 1:1 2024 rebrand.

# Binance Spot trading commencement dates for assets with no OOS klines.
SPOT_LISTING = {
    "APE": "2022-03-17",
    "APT": "2022-10-19",
    "SEI": "2023-08-15",
    "TAO": "2024-04-11",
    "VIRTUAL": "2025-04-11",
}
LISTING_SOURCES = {
    "APE": "https://www.binance.com/en/support/announcement/detail/089704e00ad1473dac72bf7bb9a5ce89",
    "APT": "https://www.binance.com/en/support/announcement/detail/1139c7e87dd84664abb62f73c5e1dea2",
    "SEI": "https://www.binance.com/en/support/announcement/detail/fe281e1fa6e7493788969242995ba04a",
    "TAO": "https://www.binance.com/en/support/announcement/detail/dd856efc9c1a4a209eb48992e190e4d6",
    "VIRTUAL": "https://www.binance.com/en-AU/support/announcement/detail/2216f0665d9542f69b2957933ad551d4",
    "RENDER_RNDR": "https://www.binance.com/en/support/announcement/detail/75041025aefd416596f12fbdb90b3521",
    "RENDER_SWAP": "https://www.binance.com/en/support/announcement/detail/7aa2bb48ab194bb9aebbc3f72b5819ed",
}


def read_daily_csv(path):
    with path.open(newline="", encoding="utf-8") as f:
        return [[int(r["timestamp"]), r["open"], r["high"], r["low"], r["close"], r["volume"]]
                for r in csv.DictReader(f)]


def save_4h(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "open", "high", "low", "close", "volume"])
        for x in rows:
            w.writerow([int(x[0]), x[1], x[2], x[3], x[4], x[5]])


def save_daily(path, rows):
    save_4h(path, rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cached-dir", required=True, help="raw/ directory from successful previous artifact")
    p.add_argument("--output-dir", default="variant-a-oos-output")
    a = p.parse_args()
    cached, out = Path(a.cached_dir), Path(a.output_dir)
    raw_out = out / "raw"
    raw_out.mkdir(parents=True, exist_ok=True)

    datasets, filters, signals = {}, {}, {}
    daily_meta, listing, request_log = {}, [], []

    for coin in ASSETS:
        cached_4h = cached / (coin.lower() + "_4h.csv")
        cached_1d = cached / (coin.lower() + "_1d.csv")

        if coin == "RENDER":
            # The prior request used the post-2024 ticker RENDERUSDT, which has no
            # 2021 candles. Fetch only the missing historical RNDRUSDT series.
            h4 = fetch_klines("RNDRUSDT", "4h", WARMUP, END)
            request_log.append({"symbol": "RNDRUSDT", "interval": "4h", "rows": len(h4)})
            time.sleep(PAUSE_SECONDS)
            d1 = fetch_klines("RNDRUSDT", "1d", WARMUP, END)
            request_log.append({"symbol": "RNDRUSDT", "interval": "1d", "rows": len(d1)})
            time.sleep(PAUSE_SECONDS)
            if not h4 or not d1:
                raise RuntimeError("Historical RNDRUSDT was announced on Binance but klines were not returned.")
            save_4h(raw_out / "render_4h.csv", h4)
            save_daily(raw_out / "render_1d.csv", d1)
            bars = load_candles(raw_out / "render_4h.csv")
            daily_rows = d1
            first_trade = "2021-11-27"
            reason = "Included as historical RNDRUSDT (same asset, 1:1 swap/rebrand to RENDER in 2024). Daily history is too short for the frozen SMA200+30d-slope filter, so it generates no eligible entries."
        elif cached_4h.is_file() and cached_1d.is_file():
            shutil.copy2(cached_4h, raw_out / cached_4h.name)
            shutil.copy2(cached_1d, raw_out / cached_1d.name)
            bars = load_candles(raw_out / cached_4h.name)
            daily_rows = read_daily_csv(raw_out / cached_1d.name)
            first_trade = None
            reason = "Included: cached Binance Spot 4H and daily history available."
        else:
            listing.append({
                "asset": coin, "binance_symbol": SYMBOLS[coin], "historical_symbol": SYMBOLS[coin],
                "included": False, "first_4h_open_utc": None, "last_4h_open_utc": None,
                "first_binance_spot_trading_date": SPOT_LISTING.get(coin),
                "four_hour_rows": 0, "daily_rows": 0,
                "reason": f"No trading during the OOS period; Binance Spot listing began {SPOT_LISTING.get(coin, 'date unavailable')}."
            })
            continue

        datasets[coin] = bars
        signals[coin] = make_pullback(bars)
        filters[coin], daily_meta[coin] = daily_filter(daily_rows, bars)
        first = bars[0].timestamp
        last = bars[-1].timestamp
        if coin != "RENDER":
            listing.append({
                "asset": coin, "binance_symbol": SYMBOLS[coin], "historical_symbol": SYMBOLS[coin],
                "included": True, "first_4h_open_utc": iso(first), "last_4h_open_utc": iso(last),
                "first_binance_spot_trading_date": first_trade,
                "four_hour_rows": len(bars), "daily_rows": len(daily_rows),
                "reason": reason
            })
        else:
            listing.append({
                "asset": coin, "binance_symbol": "RENDERUSDT (historical alias RNDRUSDT)",
                "historical_symbol": "RNDRUSDT", "included": True,
                "first_4h_open_utc": iso(first), "last_4h_open_utc": iso(last),
                "first_binance_spot_trading_date": first_trade,
                "four_hour_rows": len(bars), "daily_rows": len(daily_rows),
                "reason": reason
            })

    if not datasets:
        raise RuntimeError("No assets with verified cached or historical Binance data.")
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
      "listing_sources": LISTING_SOURCES,
      "frozen_rules": {
        "entry": "4H MA20 > MA50; previous completed 4H close < previous MA20; signal completed 4H close > signal MA20; Wilder RSI(14) 45-65 inclusive.",
        "daily_filter": "Latest completed Binance UTC daily close aligned to completed 4H signal close; daily close > SMA200 and SMA200 > its value 30 completed daily candles earlier.",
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
      "data_source": "Cached Binance Spot 4H and daily klines reused for eight assets; only historical RNDRUSDT 4H and daily klines fetched as missing ticker-alias data. Official market-data-only endpoint; sequential requests with pauses; no retries on HTTP 429.",
      "limitations": [
        "TAO, APT, APE, SEI and VIRTUAL were not yet listed for Binance Spot during the OOS period and are excluded by listing date, not performance.",
        "RENDER is represented by its historical RNDR ticker; its 2021 listing provides fewer than 229 completed daily candles by the OOS end, so the frozen daily filter prevents any RENDER entries.",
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
      "| Coin | Included | Historical symbol | First 4H candle UTC | Binance Spot first trading date | 4H rows | 1D rows | Reason |",
      "|---|---|---|---|---|---:|---:|---|"
    ]
    for x in listing:
        lines.append(f"| {x['asset']} | {'Yes' if x['included'] else 'No'} | {x.get('historical_symbol') or '—'} | {x['first_4h_open_utc'] or '—'} | {x.get('first_binance_spot_trading_date') or 'Not established here'} | {x['four_hour_rows']} | {x['daily_rows']} | {x['reason']} |")
    lines += [
      "", f"Included assets: {', '.join(datasets)}.",
      f"Excluded because Binance Spot trading had not begun by the OOS period: {', '.join(x['asset'] for x in listing if not x['included']) or 'None'}.",
      "- RENDER history is correctly mapped from RNDRUSDT (Binance Spot RNDR listing: 2021-11-27; 1 RNDR = 1 RENDER on 2024-07-26). It is included but has insufficient daily history for the SMA200 plus 30-day slope entry filter, so it has no eligible trades.",
      "- Official Binance listing references: " + "; ".join(f"{k}: {v}" for k,v in LISTING_SOURCES.items()), "",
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
      "- Cached 4H and daily candles for BTC, FET, GRT, ETH, SOL, INJ, NEAR and ZEC were reused without re-downloading.",
      "- Only missing historical RNDRUSDT candles were fetched to correct the ticker migration.",
      "- Requests were sequential with pauses; HTTP 429 stops the run immediately without retry.",
      "- No parameters were fitted to 2019-2021. Production scanner was not modified.", ""]
    (out / "VARIANT_A_OOS_2019_2021_REPORT.md").write_text("\n".join(lines), encoding="utf-8")

    hashes = [{"file": str(f.relative_to(out)), "size_bytes": f.stat().st_size, "sha256": digest(f)}
              for f in sorted(out.rglob("*")) if f.is_file() and f.name != "sha256_manifest.csv"]
    write_csv(out / "sha256_manifest.csv", hashes)
    print(json.dumps({"included_assets": list(datasets), "excluded_assets": report["excluded_assets"],
                      "out_of_sample": report["out_of_sample"], "render_daily_filter": daily_meta.get("RENDER")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
