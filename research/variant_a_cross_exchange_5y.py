#!/usr/bin/env python3
"""Frozen Variant A cross-exchange Spot replay: Binance, OKX, Bybit."""
import argparse, csv, hashlib, json, time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT))
from research.daily_sma200_exit_test_14_assets import ASSETS, BAR, DAY, digest, iso, write_csv
from research.portfolio_backtest import load_candles
from research.variant_a_oos_2019_2021 import daily_filter, make_pullback, run, stats, coin_contributions

START = int(datetime(2021, 12, 13, tzinfo=timezone.utc).timestamp() * 1000)
END = int(datetime(2026, 12, 13, tzinfo=timezone.utc).timestamp() * 1000)
WARMUP = int(datetime(2021, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
BINANCE_API = "https://data-api.binance.vision/api/v3/klines"
OKX_API = "https://www.okx.com/api/v5/market/history-candles"
BYBIT_API = "https://api.bybit.com/v5/market/kline"
PAUSE = {"binance": 1.25, "okx": 0.12, "bybit": 0.15}
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "VariantA-Research/1.0"})


def request_json(url, params, venue):
    r = SESSION.get(url, params=params, timeout=40)
    if r.status_code == 429:
        raise RuntimeError(f"{venue} HTTP 429; stopping without retry")
    r.raise_for_status()
    obj = r.json()
    time.sleep(PAUSE[venue])
    return obj


def fetch_binance(symbol, start, end):
    rows, cursor = [], start
    while cursor < end:
        batch = request_json(BINANCE_API, {
            "symbol": symbol, "interval": "4h", "startTime": cursor,
            "endTime": end - 1, "limit": 1000
        }, "binance")
        if not batch:
            break
        rows.extend(batch)
        nxt = int(batch[-1][0]) + BAR
        if nxt <= cursor:
            raise RuntimeError(f"Binance pagination stalled for {symbol}")
        cursor = nxt
        if len(batch) < 1000:
            break
    return [[int(x[0]), x[1], x[2], x[3], x[4], x[5]] for x in rows]


def fetch_okx(inst_id, start, end):
    rows, cursor = [], end
    while cursor > start:
        obj = request_json(OKX_API, {
            "instId": inst_id, "bar": "4H", "after": str(cursor), "limit": "300"
        }, "okx")
        if str(obj.get("code")) != "0":
            raise RuntimeError(f"OKX {inst_id}: {obj.get('code')} {obj.get('msg')}")
        batch = obj.get("data") or []
        if not batch:
            break
        rows.extend([[int(x[0]), x[1], x[2], x[3], x[4], x[5]] for x in batch])
        oldest = min(int(x[0]) for x in batch)
        if oldest <= start:
            break
        if oldest >= cursor:
            raise RuntimeError(f"OKX pagination stalled for {inst_id}")
        cursor = oldest
        if len(batch) < 300:
            break
    return rows


def fetch_bybit(symbol, start, end):
    rows, cursor = [], end - 1
    while cursor >= start:
        obj = request_json(BYBIT_API, {
            "category": "spot", "symbol": symbol, "interval": "240",
            "start": start, "end": cursor, "limit": 1000
        }, "bybit")
        if int(obj.get("retCode", -1)) != 0:
            raise RuntimeError(f"Bybit {symbol}: {obj.get('retCode')} {obj.get('retMsg')}")
        batch = obj.get("result", {}).get("list") or []
        if not batch:
            break
        rows.extend([[int(x[0]), x[1], x[2], x[3], x[4], x[5]] for x in batch])
        oldest = min(int(x[0]) for x in batch)
        if oldest <= start:
            break
        if oldest >= cursor:
            raise RuntimeError(f"Bybit pagination stalled for {symbol}")
        cursor = oldest - 1
        if len(batch) < 1000:
            break
    return rows


def read_csv_rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return [[int(r["timestamp"]), r["open"], r["high"], r["low"], r["close"], r["volume"]]
                for r in csv.DictReader(f)]


def save_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "open", "high", "low", "close", "volume"])
        for x in rows:
            w.writerow([int(x[0]), x[1], x[2], x[3], x[4], x[5]])


def normalize(rows, start, end):
    unique = {}
    for x in rows:
        ts = int(x[0])
        if start <= ts < end and ts % BAR == 0:
            unique[ts] = [ts, str(x[1]), str(x[2]), str(x[3]), str(x[4]), str(x[5])]
    return [unique[k] for k in sorted(unique)]


def coverage_check(rows):
    if len(rows) < 60:
        return False, f"only {len(rows)} 4H candles; fewer than 60"
    gaps = []
    for a, b in zip(rows, rows[1:]):
        if int(b[0]) - int(a[0]) != BAR:
            gaps.append((int(a[0]), int(b[0])))
            if len(gaps) >= 5:
                break
    if gaps:
        return False, "non-contiguous 4H history; first gaps: " + "; ".join(
            iso(a) + " -> " + iso(b) for a, b in gaps
        )
    return True, "continuous 4H history"


def aggregate_daily(rows):
    grouped = defaultdict(list)
    for x in rows:
        grouped[int(x[0]) // DAY * DAY].append(x)
    daily = []
    for day, bars in sorted(grouped.items()):
        bars.sort(key=lambda x: int(x[0]))
        if len(bars) == 6 and int(bars[0][0]) == day and int(bars[-1][0]) + BAR == day + DAY:
            daily.append([day, bars[0][1], max(float(x[2]) for x in bars),
                          min(float(x[3]) for x in bars), bars[-1][4],
                          sum(float(x[5]) for x in bars)])
    return daily


def load_cached_binance(cache_dir, manifest_path):
    with manifest_path.open(newline="", encoding="utf-8") as f:
        manifest = {r["asset"]: r for r in csv.DictReader(f)}
    result, metadata = {}, {}
    for coin in ASSETS:
        rec = manifest.get(coin, {})
        p = cache_dir / f"{coin.lower()}_4h.csv"
        if rec.get("status") != "available" or not p.is_file():
            metadata[coin] = {"status": "unavailable", "reason": rec.get("error", "not present in verified five-year archive")}
            continue
        if digest(p) != rec.get("sha256"):
            raise RuntimeError(f"Cached Binance SHA-256 mismatch: {coin}")
        cached = read_csv_rows(p)
        # Reuse the complete archived 5-year range; download only the missing 2021 SMA warm-up.
        warmup = fetch_binance(coin + "USDT", WARMUP, START)
        rows = normalize(warmup + cached, WARMUP, END)
        ok, reason = coverage_check(rows)
        if not ok:
            metadata[coin] = {"status": "unavailable", "reason": reason, "rows": len(rows)}
            continue
        result[coin] = rows
        metadata[coin] = {"status": "available", "symbol": coin + "USDT",
                          "rows": len(rows), "first_utc": iso(rows[0][0]),
                          "last_utc": iso(rows[-1][0]), "reason": "verified 2022-2026 archive reused; only 2021 warm-up fetched"}
    return result, metadata


def fetch_other_venues(venue, start, end):
    result, metadata = {}, {}
    for coin in ASSETS:
        symbol = coin + "USDT" if venue == "bybit" else coin + "-USDT"
        try:
            rows = fetch_okx(symbol, start, end) if venue == "okx" else fetch_bybit(symbol, start, end)
            rows = normalize(rows, start, end)
            ok, reason = coverage_check(rows)
            if not ok:
                metadata[coin] = {"status": "unavailable", "symbol": symbol, "rows": len(rows), "reason": reason}
                continue
            result[coin] = rows
            metadata[coin] = {"status": "available", "symbol": symbol, "rows": len(rows),
                              "first_utc": iso(rows[0][0]), "last_utc": iso(rows[-1][0]),
                              "reason": "continuous Spot 4H history"}
        except Exception as e:
            metadata[coin] = {"status": "unavailable", "symbol": symbol,
                              "reason": f"{type(e).__name__}: {str(e)[:400]}"}
        print(f"{venue.upper()} {coin}: {metadata[coin]['status']} {metadata[coin].get('rows', '')} {metadata[coin]['reason']}", flush=True)
    return result, metadata


def prepare_venue(venue, rows_by_coin, out):
    data, filters, signals, daily_meta = {}, {}, {}, {}
    for coin, rows in rows_by_coin.items():
        raw = out / "raw" / venue / f"{coin.lower()}_4h.csv"
        save_rows(raw, rows)
        bars = load_candles(raw)
        daily = aggregate_daily(rows)
        if not daily:
            raise RuntimeError(f"{venue} {coin}: no complete UTC daily candles could be derived from 4H")
        data[coin] = bars
        signals[coin] = make_pullback(bars)
        filters[coin], daily_meta[coin] = daily_filter(daily, bars)
    return data, filters, signals, daily_meta


def result_summary(data, filters, signals, start, end):
    base = run(data, filters, signals, 0, start, end)
    slip5 = run(data, filters, signals, 5, start, end)
    years = []
    for year in range(2021, 2027):
        ys = max(start, int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp() * 1000))
        ye = min(end, int(datetime(year + 1, 1, 1, tzinfo=timezone.utc).timestamp() * 1000))
        if ys < ye:
            years.append({"year": year, **stats(run(data, filters, signals, 0, ys, ye))})
    return {"zero_slippage": stats(base), "slippage_5bps_per_side": stats(slip5),
            "yearly_independent_10000_usdt": years, "per_coin_contribution": coin_contributions(base)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cached-binance-dir", required=True)
    p.add_argument("--cached-manifest", required=True)
    p.add_argument("--output-dir", default="variant-a-cross-exchange-output")
    a = p.parse_args()
    out = Path(a.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    raw_binance, binance_meta = load_cached_binance(Path(a.cached_binance_dir), Path(a.cached_manifest))
    raw_okx, okx_meta = fetch_other_venues("okx", WARMUP, END)
    raw_bybit, bybit_meta = fetch_other_venues("bybit", WARMUP, END)
    raw_all = {"binance": raw_binance, "okx": raw_okx, "bybit": raw_bybit}
    meta_all = {"binance": binance_meta, "okx": okx_meta, "bybit": bybit_meta}

    prepared = {}
    for venue, rows in raw_all.items():
        prepared[venue] = prepare_venue(venue, rows, out)
    full_results = {}
    for venue, (data, filters, signals, daily_meta) in prepared.items():
        if not data:
            full_results[venue] = {"status": "NO_VALID_ASSETS"}
            continue
        full_results[venue] = {
            "status": "COMPLETED",
            "assets_included": list(data),
            "assets_excluded": [c for c in ASSETS if c not in data],
            "asset_data": meta_all[venue],
            "daily_filter_coverage": daily_meta,
            **result_summary(data, filters, signals, START, END)
        }

    common = sorted(set(raw_binance) & set(raw_okx) & set(raw_bybit))
    common_window_meta = {}
    common_prepared = {}
    if common:
        for venue, (data, filters, signals, daily_meta) in prepared.items():
            cd, cf, cs = {}, {}, {}
            for coin in common:
                first = max(prepared[v][0][coin][0].timestamp for v in prepared)
                last = min(prepared[v][0][coin][-1].timestamp for v in prepared)
                idx = [i for i, bar in enumerate(data[coin]) if first <= bar.timestamp <= last]
                if not idx:
                    continue
                cd[coin] = data[coin][idx[0]:idx[-1] + 1]
                cf[coin] = filters[coin][idx[0]:idx[-1] + 1]
                cs[coin] = signals[coin][idx[0]:idx[-1] + 1]
                common_window_meta[coin] = {"common_first_utc": iso(first), "common_last_utc": iso(last)}
            common_prepared[venue] = (cd, cf, cs)
    common_results = {}
    for venue, (data, filters, signals) in common_prepared.items():
        common_results[venue] = {
            "assets": list(data),
            **result_summary(data, filters, signals, START, END)
        } if data else {"status": "NO_COMMON_ASSETS"}

    report = {
        "status": "COMPLETED",
        "period_utc": "2021-12-13 00:00 inclusive through 2026-12-12 23:59:59 inclusive; end-exclusive 2026-12-13 00:00 UTC",
        "warmup_utc": "2021-01-01",
        "universe": ASSETS,
        "strategy": {
            "entry": "Completed 4H close: MA20 > MA50; previous completed close < previous MA20; signal close > signal MA20; Wilder RSI(14) 45-65 inclusive.",
            "daily_filter": "Each exchange's own 4H candles aggregated into complete UTC daily candles; latest completed daily close > its SMA200 and SMA200 > its value 30 completed daily candles earlier. Only completed UTC days; no look-ahead.",
            "exit": "MA20 cross below MA50 only. No RSI>80 exit, fixed stop, trailing stop, BTC filter or volume filter.",
            "execution": "Next 4H open; one position per asset; shared initial capital 10,000 USDT; 5% current-equity target allocation; simultaneous entries pro-rata scaled; fee 10 bps per side; long-only Spot; no leverage.",
            "slippage_scenario": "Additional 5 bps per side, separate from the 10 bps fee."
        },
        "data_method": "Binance 2022-2026 4H archive reused after SHA-256 verification; only missing 2021 warm-up fetched. OKX and Bybit Spot 4H histories downloaded from public market-data endpoints. Daily bars derived from each venue's own 4H bars to keep UTC close alignment consistent.",
        "venue_results_full_available_universe": full_results,
        "common_universe": common,
        "common_universe_windows": common_window_meta,
        "venue_results_same_common_universe": common_results,
        "limitations": [
            "The same 14-asset universe is requested on all venues, but assets not listed or without continuous 4H history on a venue are excluded from that venue's full-universe portfolio.",
            "Common-universe comparison uses only assets with continuous history on all three venues and clips each asset to the overlapping first/last candle timestamps.",
            "RENDER is tested under the current RENDER ticker only; RNDR history is not stitched across the 2024 trading suspension/relisting.",
            "Daily SMA200 and 30-day slope need 230 completed daily candles; newly listed assets remain ineligible until enough history exists.",
            "No taxes, spread, market impact, exchange minimum order rules, partial fills or custody risk are modeled.",
            "This is a historical Spot simulation, not a guarantee of future performance. Production scanner files were not changed."
        ]
    }
    (out / "cross_exchange_results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Variant A — Binance vs OKX vs Bybit (5-year Spot test)", "",
        "**Window:** 2021-12-13 through 2026-12-12 UTC. **Warm-up:** from 2021-01-01.",
        "**Rules:** frozen Variant A; no parameter optimization. Long-only Spot, no leverage; 10 bps fee per side; 5% target position allocation.", "",
        "## Full available universe by exchange", "",
        "| Exchange | Included assets | Trades | Win rate | Ending USDT | Return | Max DD | Fees USDT | Return with +5 bps/side |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|"
    ]
    for venue in ("binance", "okx", "bybit"):
        r = full_results[venue]
        if r.get("status") != "COMPLETED":
            lines.append(f"| {venue.upper()} | 0 | — | — | — | — | — | — | — |")
            continue
        s, sl = r["zero_slippage"], r["slippage_5bps_per_side"]
        lines.append(f"| {venue.upper()} | {len(r['assets_included'])}/14 | {s['trades']} | {s['win_rate_pct']:.2f}% | {s['ending_equity_usdt']:.2f} | {s['return_pct']:.2f}% | {s['max_drawdown_pct']:.2f}% | {s['fees_usdt']:.2f} | {sl['return_pct']:.2f}% |")
    lines += ["", "## Same common asset universe on all three exchanges", "",
              f"Common assets ({len(common)}): {', '.join(common) if common else 'None'}.", "",
              "| Exchange | Assets | Trades | Win rate | Ending USDT | Return | Max DD | Fees USDT |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for venue in ("binance", "okx", "bybit"):
        r = common_results.get(venue, {})
        if "zero_slippage" not in r:
            lines.append(f"| {venue.upper()} | 0 | — | — | — | — | — | — |")
            continue
        s = r["zero_slippage"]
        lines.append(f"| {venue.upper()} | {len(r['assets'])} | {s['trades']} | {s['win_rate_pct']:.2f}% | {s['ending_equity_usdt']:.2f} | {s['return_pct']:.2f}% | {s['max_drawdown_pct']:.2f}% | {s['fees_usdt']:.2f} |")
    lines += ["", "## Data coverage by exchange", "",
              "| Exchange | Asset | Status | 4H rows | First UTC | Last UTC | Reason |",
              "|---|---|---|---:|---|---|---|"]
    for venue in ("binance", "okx", "bybit"):
        for coin in ASSETS:
            m = meta_all[venue].get(coin, {})
            lines.append(f"| {venue.upper()} | {coin} | {m.get('status','missing')} | {m.get('rows','—')} | {m.get('first_utc','—')} | {m.get('last_utc','—')} | {m.get('reason','—')} |")
    lines += ["", "## Year-by-year results (each year independently starts with 10,000 USDT)", "",
              "| Exchange | Year | Trades | Win rate | Ending USDT | Return | Max DD | Fees |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for venue in ("binance", "okx", "bybit"):
        r = full_results[venue]
        for y in r.get("yearly_independent_10000_usdt", []):
            lines.append(f"| {venue.upper()} | {y['year']} | {y['trades']} | {y['win_rate_pct']:.2f}% | {y['ending_equity_usdt']:.2f} | {y['return_pct']:.2f}% | {y['max_drawdown_pct']:.2f}% | {y['fees_usdt']:.2f} |")
    lines += ["", "## Method and limitations", "",
              "- Binance 2022-2026 4H files were reused from the verified five-year artifact; only 2021 warm-up candles were fetched.",
              "- OKX and Bybit use their own Spot 4H OHLCV history. All histories are checked for duplicates, UTC 4H alignment and continuity.",
              "- Each exchange's daily bars are aggregated from its own six completed UTC 4H candles; partial days are excluded.",
              "- RENDER is not stitched from RNDR across the 2024 trading suspension/relisting.",
              "- Full-universe results may contain different numbers of assets. The common-universe table is the primary cross-exchange comparison.",
              "- No rules were optimized; production scanner was not modified.", ""]
    (out / "VARIANT_A_CROSS_EXCHANGE_5Y_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    hashes = [{"file": str(f.relative_to(out)), "size_bytes": f.stat().st_size, "sha256": digest(f)}
              for f in sorted(out.rglob("*")) if f.is_file() and f.name != "sha256_manifest.csv"]
    write_csv(out / "sha256_manifest.csv", hashes)
    print(json.dumps({"status": "COMPLETED", "common_universe": common,
                      "full": {v: full_results[v].get("zero_slippage") for v in full_results},
                      "common": {v: common_results.get(v, {}).get("zero_slippage") for v in common_results}},
                     ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
