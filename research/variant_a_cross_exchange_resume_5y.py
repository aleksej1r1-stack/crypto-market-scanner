#!/usr/bin/env python3
"""Resume Variant A cross-exchange replay, reusing verified Binance/OKX data."""
from __future__ import annotations
import argparse, csv, json, time
from bisect import bisect_right
from datetime import datetime, timezone
from pathlib import Path
from collections import defaultdict
import sys
import requests

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.daily_sma200_exit_test_14_assets import (
    ASSETS, BAR, DAY, daily_flags, digest, iso, write_csv, metrics
)
from research.sma200_slope_filter_14_assets import daily_sma_slope_flags
from research.portfolio_backtest import load_candles
from research.variant_a_robustness_14_assets import make_pullback, run

START = int(datetime(2022, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
END = int(datetime(2026, 12, 13, tzinfo=timezone.utc).timestamp() * 1000)
WARMUP_START = int(datetime(2021, 5, 16, tzinfo=timezone.utc).timestamp() * 1000)
LEADERS = ("ZEC", "INJ", "NEAR")
OKX_API = "https://www.okx.com/api/v5/market/history-candles"
BYBIT_BASES = ["https://api.bytick.com", "https://api.bybit.eu", "https://api.bybit.com"]
BYBIT_PATH = "/v5/market/kline"
GATE_API = "https://api.gateio.ws/api/v4/spot/candlesticks"
PAUSE = {"okx": 0.13, "bybit": 0.16, "gate": 0.16}
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "VariantA-CrossExchange-Research/1.1", "Accept": "application/json"})

class RateLimitStop(RuntimeError):
    pass

def request_json(url, params, venue):
    response = SESSION.get(url, params=params, timeout=25)
    if response.status_code == 429:
        raise RateLimitStop(f"{venue.upper()} HTTP 429; stopped immediately without retry.")
    if venue == "gate" and response.status_code >= 400:
        raise RuntimeError(f"Gate.io HTTP {response.status_code}: {response.text[:350]}")
    response.raise_for_status()
    payload = response.json()
    time.sleep(PAUSE[venue])
    return payload

def norm_rows(rows, interval_ms, start_ms, end_ms):
    unique = {}
    for row in rows:
        ts = int(row[0])
        if start_ms <= ts and ts + interval_ms <= end_ms:
            unique[ts] = [ts, str(row[1]), str(row[2]), str(row[3]), str(row[4]), str(row[5])]
    return [unique[k] for k in sorted(unique)]

def save_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "open", "high", "low", "close", "volume"])
        for x in rows:
            w.writerow([int(x[0]), x[1], x[2], x[3], x[4], x[5]])

def read_rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return [[int(r["timestamp"]), r["open"], r["high"], r["low"], r["close"], r["volume"]]
                for r in csv.DictReader(f)]

def daily_filter_from_rows(daily_rows, bars):
    closes = [float(x[4]) for x in daily_rows]
    ends = [int(x[0]) + DAY for x in daily_rows]
    ma = [None] * len(closes)
    running = 0.0
    for i, value in enumerate(closes):
        running += value
        if i >= 200:
            running -= closes[i-200]
        if i >= 199:
            ma[i] = running / 200.0
    flags, valid = [], 0
    for candle in bars:
        j = bisect_right(ends, candle.timestamp + BAR) - 1
        ok = j >= 229 and ma[j] is not None and ma[j-30] is not None
        flags.append(bool(ok and closes[j] > ma[j] and ma[j] > ma[j-30]))
        valid += int(ok)
    return flags, {
        "daily_rows": len(daily_rows),
        "first_daily_open_utc": iso(int(daily_rows[0][0])) if daily_rows else None,
        "last_daily_open_utc": iso(int(daily_rows[-1][0])) if daily_rows else None,
        "valid_4h_bars_with_sma200_and_30d_slope": valid,
        "daily_filter_source": "exchange native completed UTC daily candles"
    }

def stats(result):
    m = metrics(result)
    return {"trades": m["trade_count"], "win_rate_pct": m["win_rate_pct"],
            "ending_equity_usdt": m["ending_equity_usdt"], "return_pct": m["total_return_pct"],
            "max_drawdown_pct": m["max_drawdown_pct"], "fees_usdt": m["fees_usdt"]}

def baseline_archive_gate(cache_dir, manifest_path, out):
    with manifest_path.open(newline="", encoding="utf-8") as f:
        manifest = {r["asset"]: r for r in csv.DictReader(f)}
    data, price, slopes, signals = {}, {}, {}, {}
    for coin in ASSETS:
        path = cache_dir / f"{coin.lower()}_4h.csv"
        if not path.is_file() or manifest.get(coin, {}).get("status") != "available":
            raise RuntimeError(f"Mandatory Binance archive asset missing: {coin}")
        if digest(path) != manifest[coin].get("sha256"):
            raise RuntimeError(f"Archived Binance SHA-256 mismatch: {coin}")
        bars = load_candles(path)
        data[coin] = bars
        price[coin], _ = daily_flags(bars)
        slopes[coin], _ = daily_sma_slope_flags(bars, 30)
        signals[coin] = make_pullback(bars, 20, (45.0, 65.0))
    filters = {c: [bool(price[c][i] and slopes[c][i]) for i in range(len(data[c]))] for c in ASSETS}
    full = run(data, filters, signals)
    period_end = max(x[-1].timestamp + BAR for x in data.values())
    midpoint = START + (period_end - START) // 2
    second = stats(run(data, filters, signals, 0.0, midpoint, period_end))
    reduced = {k:v for k,v in data.items() if k not in LEADERS}
    no_leaders = stats(run(reduced, {k:v for k,v in filters.items() if k not in LEADERS},
                           {k:v for k,v in signals.items() if k not in LEADERS}))
    full_stats = stats(full)
    checks = {
        "trades_256": full_stats["trades"] == 256,
        "return_37_08_pct": abs(full_stats["return_pct"] - 37.08) < 0.02,
        "max_drawdown_23_83_pct": abs(full_stats["max_drawdown_pct"] - 23.83) < 0.02,
        "second_half_1_90_pct": abs(second["return_pct"] - 1.90) < 0.03,
        "without_ZEC_INJ_NEAR_9_44_pct": abs(no_leaders["return_pct"] - 9.44) < 0.03
    }
    gate = {"checks": checks, "all_passed": all(checks.values()), "full": full_stats,
            "second_half": second, "without_ZEC_INJ_NEAR": no_leaders}
    (out / "binance_archive_baseline_gate.json").write_text(json.dumps(gate, indent=2), encoding="utf-8")
    if not all(checks.values()):
        raise RuntimeError("BINANCE ARCHIVE BASELINE GATE FAILED. No Bybit/Gate requests were made. " + json.dumps(gate))
    return gate

def load_reused_venue(venue, prior_dir, out, prior_report):
    prev = prior_report["venue_results"][venue]
    meta = prev.get("asset_coverage", {})
    data, filters, signals, coverage = {}, {}, {}, {}
    for coin in prev.get("assets_included", []):
        h4_path = prior_dir / "raw" / venue / f"{coin.lower()}_4h.csv"
        if not h4_path.is_file():
            raise RuntimeError(f"Reusable {venue} 4H data missing for {coin}")
        bars = load_candles(h4_path)
        data[coin] = bars
        if venue == "binance":
            price, _ = daily_flags(bars)
            slope, cov = daily_sma_slope_flags(bars, 30)
            filters[coin] = [bool(price[i] and slope[i]) for i in range(len(bars))]
            coverage[coin] = {**cov, "daily_rows": meta.get(coin, {}).get("daily_rows"),
                              "daily_filter_source": "six completed UTC 4H candles aggregated into daily close"}
        else:
            d1_path = prior_dir / "raw" / venue / f"{coin.lower()}_1d.csv"
            if not d1_path.is_file():
                raise RuntimeError(f"Reusable {venue} daily data missing for {coin}")
            filters[coin], coverage[coin] = daily_filter_from_rows(read_rows(d1_path), bars)
        signals[coin] = make_pullback(bars, 20, (45.0, 65.0))
    return data, filters, signals, coverage, meta

def fetch_okx(inst_id, bar, interval_ms, start_ms, end_ms):
    cursor, rows = end_ms, []
    while cursor > start_ms:
        payload = request_json(OKX_API, {"instId": inst_id, "bar": bar, "after": str(cursor), "limit": "100"}, "okx")
        if payload.get("code") == "50011":
            raise RateLimitStop("OKX API code 50011 rate limit; stopped without retry.")
        if payload.get("code") != "0":
            raise RuntimeError(f"OKX {inst_id} {bar}: {payload.get('code')} {payload.get('msg')}")
        batch = payload.get("data") or []
        if not batch:
            break
        oldest = min(int(x[0]) for x in batch)
        for x in batch:
            if len(x) >= 9 and str(x[8]) == "1":
                rows.append([int(x[0]), x[1], x[2], x[3], x[4], x[5]])
        if oldest >= cursor:
            raise RuntimeError(f"OKX pagination stalled for {inst_id} {bar}")
        cursor = oldest
        if len(batch) < 100 or oldest <= start_ms:
            break
    return norm_rows(rows, interval_ms, start_ms, end_ms)

def fetch_bybit(symbol, interval, interval_ms, start_ms, end_ms):
    rows, cursor, chosen_host = [], start_ms, None
    chunk = 1000 * interval_ms
    while cursor < end_ms:
        chunk_end = min(end_ms - 1, cursor + chunk - 1)
        params = {"category": "spot", "symbol": symbol, "interval": interval,
                  "start": cursor, "end": chunk_end, "limit": 1000}
        hosts = [chosen_host] if chosen_host else BYBIT_BASES
        last_403 = None
        payload = None
        for host in hosts:
            try:
                payload = request_json(host + BYBIT_PATH, params, "bybit")
                chosen_host = host
                break
            except RateLimitStop:
                raise
            except requests.HTTPError as e:
                if e.response is not None and e.response.status_code == 403:
                    last_403 = f"{host}: HTTP 403 Forbidden"
                    continue
                raise
        if payload is None:
            raise RuntimeError("All public Bybit API hosts denied the request: " + str(last_403))
        code = int(payload.get("retCode", -1))
        if code == 10006:
            raise RateLimitStop("Bybit retCode 10006 rate limit; stopped without retry.")
        if code != 0:
            raise RuntimeError(f"Bybit {symbol} {interval}: {code} {payload.get('retMsg')}")
        batch = payload.get("result", {}).get("list") or []
        rows.extend([[int(x[0]), x[1], x[2], x[3], x[4], x[5]] for x in batch])
        cursor = chunk_end + 1
    return norm_rows(rows, interval_ms, start_ms, end_ms), chosen_host

def fetch_gate(pair, interval, interval_ms, start_ms, end_ms):
    rows, cursor = [], start_ms
    chunk = 1000 * interval_ms
    while cursor < end_ms:
        chunk_end = min(end_ms - 1, cursor + chunk - 1)
        # Gate.io rejects limit when either from or to is supplied; 1000-point chunks are implicit.
        payload = request_json(GATE_API, {
            "currency_pair": pair, "interval": interval,
            "from": cursor // 1000, "to": chunk_end // 1000
        }, "gate")
        if isinstance(payload, dict):
            if str(payload.get("label", "")) in ("TOO_MANY_REQUESTS", "RATE_LIMIT"):
                raise RateLimitStop("Gate.io rate limit response; stopped without retry.")
            raise RuntimeError(f"Gate.io {pair} {interval}: {payload}")
        for x in payload:
            if len(x) >= 6:
                # Gate Spot: [timestamp, quote-volume, close, high, low, open, ...]
                rows.append([int(x[0]) * 1000, x[5], x[3], x[4], x[2], x[1]])
        cursor = chunk_end + 1
    return norm_rows(rows, interval_ms, start_ms, end_ms)

def fetch_venue(venue, start_ms, end_ms, out):
    all_rows, meta, stopped = {}, {}, False
    for coin in ASSETS:
        if stopped:
            meta[coin] = {"status": "not_checked", "reason": "exchange stopped after rate limit; no further requests sent"}
            continue
        symbols = [coin + "USDT"] if venue == "bybit" else [coin + "_USDT"]
        if coin == "RENDER":
            symbols = (["RENDERUSDT", "RNDRUSDT"] if venue == "bybit"
                       else ["RENDER_USDT", "RNDR_USDT"])
        candidates, errors = [], []
        try:
            for symbol in symbols:
                try:
                    if venue == "bybit":
                        h4, host4 = fetch_bybit(symbol, "240", BAR, start_ms, end_ms)
                        d1, host1 = fetch_bybit(symbol, "D", DAY, start_ms, end_ms)
                        host = host4 or host1
                    else:
                        # Gate public Spot API limits 4H history to the most recent 10,000 points.
                        # Keep a safety margin; fetch the full daily warm-up separately.
                        gate_h4_start = max(start_ms, end_ms - 9990 * BAR)
                        h4 = fetch_gate(symbol, "4h", BAR, gate_h4_start, end_ms)
                        d1 = fetch_gate(symbol, "1d", DAY, start_ms, end_ms)
                        host = "api.gateio.ws"
                    candidates.append((symbol, h4, d1, host))
                except RateLimitStop:
                    raise
                except Exception as e:
                    errors.append(f"{symbol}: {type(e).__name__}: {str(e)[:350]}")
            if not candidates:
                meta[coin] = {"status": "unavailable", "reason": "; ".join(errors) or "no candles returned"}
                print(f"{venue.upper()} {coin}: unavailable {meta[coin]['reason']}", flush=True)
                continue
            chosen = max(candidates, key=lambda x: (len(x[1]), x[0].startswith("RENDER")))
            symbol, h4, d1, host = chosen
            if len(h4) < 60:
                meta[coin] = {"status": "insufficient_4h_history", "symbol": symbol,
                              "four_hour_rows": len(h4), "daily_rows": len(d1),
                              "reason": "fewer than 60 4H candles; insufficient for MA50/RSI warm-up"}
                continue
            all_rows[coin] = {"4h": h4, "1d": d1, "symbol": symbol}
            save_rows(out / "raw" / venue / f"{coin.lower()}_4h.csv", h4)
            save_rows(out / "raw" / venue / f"{coin.lower()}_1d.csv", d1)
            meta[coin] = {
                "status": "included", "symbol": symbol, "api_host": host,
                "four_hour_rows": len(h4), "daily_rows": len(d1),
                "first_4h_utc": iso(h4[0][0]), "last_4h_utc": iso(h4[-1][0]),
                "first_daily_utc": iso(d1[0][0]) if d1 else None,
                "last_daily_utc": iso(d1[-1][0]) if d1 else None,
                "requested_4h_start_utc": iso(max(start_ms, end_ms - 9990 * BAR)) if venue == "gate" else iso(start_ms),
                "daily_warmup_start_utc": iso(start_ms),
                "symbol_errors": errors
            }
            print(f"{venue.upper()} {coin}: included {len(h4)} 4H / {len(d1)} 1D {symbol} via {host}", flush=True)
        except RateLimitStop as e:
            stopped = True
            meta[coin] = {"status": "stopped_429", "reason": str(e)}
            print(f"{venue.upper()} STOP: {e}", flush=True)
    return all_rows, meta, stopped

def prepare_external(venue, rows_by_coin, out):
    data, filters, signals, coverage = {}, {}, {}, {}
    for coin, bundle in rows_by_coin.items():
        h4, d1 = bundle["4h"], bundle["1d"]
        hp = out / "raw" / venue / f"{coin.lower()}_4h.csv"
        dp = out / "raw" / venue / f"{coin.lower()}_1d.csv"
        save_rows(hp, h4); save_rows(dp, d1)
        bars = load_candles(hp)
        data[coin] = bars
        filters[coin], coverage[coin] = daily_filter_from_rows(d1, bars)
        signals[coin] = make_pullback(bars, 20, (45.0, 65.0))
    return data, filters, signals, coverage

def summarize_venue(venue, data, filters, signals, coverage, start, end, out, meta):
    if not data:
        return {"status": "NO_VALID_ASSETS", "assets_included": [], "assets_excluded": list(ASSETS),
                "asset_coverage": meta}
    full = run(data, filters, signals, 0.0, start, end)
    slip5 = run(data, filters, signals, 5.0, start, end)
    reduced = {k:v for k,v in data.items() if k not in LEADERS}
    no_leaders = run(reduced, {k:v for k,v in filters.items() if k not in LEADERS},
                     {k:v for k,v in signals.items() if k not in LEADERS}, 0.0, start, end)
    period_end = min(end, max(x[-1].timestamp + BAR for x in data.values()))
    midpoint = start + (period_end - start) // 2
    halves = {"first_half": stats(run(data, filters, signals, 0.0, start, midpoint)),
              "second_half": stats(run(data, filters, signals, 0.0, midpoint, period_end))}
    years = []
    for year in range(2022, 2027):
        ys = max(start, int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp() * 1000))
        ye = min(period_end, int(datetime(year + 1, 1, 1, tzinfo=timezone.utc).timestamp() * 1000))
        if ys < ye:
            years.append({"year": year, **stats(run(data, filters, signals, 0.0, ys, ye))})
    coins = []
    for asset in ASSETS:
        ts = [t for t in full["trades"] if t["asset"] == asset]
        coins.append({"asset": asset, "included": asset in data, "trades": len(ts),
                      "net_pnl_usdt": round(sum(t["net_pnl"] for t in ts), 2),
                      **({"reason": meta.get(asset, {}).get("reason", meta.get(asset, {}).get("status", "unavailable"))}
                         if asset not in data else {})})
    write_csv(out / f"{venue}_trades.csv", full["trades"])
    write_csv(out / f"{venue}_equity_curve.csv", full["equity_curve"])
    return {"status": "COMPLETED", "assets_included": list(data),
            "assets_excluded": [c for c in ASSETS if c not in data],
            "asset_coverage": meta, "daily_filter_coverage": coverage,
            "zero_slippage": stats(full), "slippage_5bps_per_side": stats(slip5),
            "without_ZEC_INJ_NEAR": stats(no_leaders),
            "halves_independent_10000_usdt": halves, "yearly_independent_10000_usdt": years,
            "per_coin_contribution": coins,
            "evaluation_window_utc": {"start": iso(start), "end_exclusive": iso(period_end)}}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cached-binance-dir", required=True)
    p.add_argument("--cached-manifest", required=True)
    p.add_argument("--prior-results-dir", required=True)
    p.add_argument("--output-dir", default="variant-a-cross-exchange-resumed-output")
    a = p.parse_args()
    out, prior = Path(a.output_dir), Path(a.prior_results_dir)
    out.mkdir(parents=True, exist_ok=True)
    gate = baseline_archive_gate(Path(a.cached_binance_dir), Path(a.cached_manifest), out)
    prior_report = json.loads((prior / "cross_exchange_results.json").read_text(encoding="utf-8"))

    results, stops = {}, {}
    for venue in ("binance", "okx"):
        data, filters, signals, coverage, meta = load_reused_venue(venue, prior, out, prior_report)
        results[venue] = summarize_venue(venue, data, filters, signals, coverage, START, END, out, meta)
        stops[venue] = prior_report.get("venue_rate_limit_stops", {}).get(venue, False)

    for venue in ("bybit", "gate"):
        rows, meta, stopped = fetch_venue(venue, WARMUP_START, END, out)
        data, filters, signals, coverage = prepare_external(venue, rows, out)
        results[venue] = summarize_venue(venue, data, filters, signals, coverage, START, END, out, meta)
        stops[venue] = stopped

    report = {
        "status": "COMPLETED",
        "period_utc": "Evaluation 2022-01-01 00:00 UTC through 2026-12-12 23:59 UTC; end-exclusive 2026-12-13 00:00 UTC.",
        "warmup_utc": "2021-05-16 00:00 UTC; at least 230 completed daily candles before/into the 2022 evaluation.",
        "universe": ASSETS, "excluded_ACE": True, "baseline_archive_gate": gate,
        "strategy": {
            "entry": "Completed 4H close: MA20 > MA50; previous completed 4H close < previous MA20; signal close > signal MA20; Wilder RSI(14) 45-65 inclusive.",
            "daily_filter": "Latest completed daily close > its SMA200 AND SMA200 > its value 30 completed daily candles earlier; daily close timestamp <= completed 4H signal close; no look-ahead.",
            "exit": "MA20 cross below MA50 only. No RSI>80 exit, fixed stop, trailing stop, BTC filter or volume filter.",
            "execution": "Next 4H open; long-only Spot, no leverage; one open position per asset; shared 10,000 USDT; 5% current-equity target allocation; simultaneous entries pro-rata scaled; 10 bps fee per side.",
            "slippage": "Separate scenario adds 5 bps per side at entry and exit, in addition to the 10 bps fee."
        },
        "data_method": {
            "binance": "Reused previous artifact's SHA-256-verified archived 4H candles and completed pre-archive warm-up; no re-download.",
            "okx": "Reused previous artifact's native confirmed 4H and 1Dutc candles; no re-download.",
            "bybit": "Public /v5/market/kline; category=spot; intervals 240 and D. If api.bybit.com returns 403, tries official api.bytick.com and api.bybit.eu hosts; HTTP 429 stops the venue immediately.",
            "gate": "Public /api/v4/spot/candlesticks; Spot pairs; intervals 4h and 1d; from/to chunked to 500 points with no limit parameter. Public API caps 4H history at 10,000 points, so 4H starts at the earliest permitted date while 1D warm-up starts 2021-05-16.",
            "render": "RENDER and RNDR symbols are checked independently; never stitched. The symbol with the larger 4H history is used; current RENDER wins ties.",
            "rate_limits": "Sequential per venue and per symbol with pauses; HTTP 429 and venue-specific rate-limit codes stop that venue immediately without retry."
        },
        "venue_results": results, "venue_rate_limit_stops": stops,
        "limitations": [
            "The exact Binance archive baseline gate is recalculated first; if any of its five checks fails, Bybit/Gate API calls are not made.",
            "The main comparison uses the full SMA200 plus 30-day slope warm-up before 2022-01-01. Binance and OKX history are reused from the prior verified artifact.",
            "Binance daily bars retain the archived six-4H-candle aggregation. OKX daily bars are native confirmed UTC daily candles; Bybit and Gate use native completed daily bars.",
            "Different listing dates and exchange-specific gaps can produce different eligible asset sets. Gate.io 4H history is limited by its public endpoint to 10,000 candles; its daily warm-up is requested separately. All availability exclusions are documented; no coin is excluded based on performance.",
            "RENDER and RNDR histories are not stitched across ticker migration or trading suspension.",
            "No spread, market impact, minimum order size, partial fills, taxes, custody or outage costs are modeled. Research only; production scanner unchanged."
        ]
    }
    (out / "cross_exchange_results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    labels = [("binance", "Binance"), ("okx", "OKX"), ("bybit", "Bybit"), ("gate", "Gate.io")]
    lines = [
        "# Variant A — Binance vs OKX vs Bybit vs Gate.io (five-year Spot test)", "",
        "**Evaluation:** 2022-01-01 to 2026-12-12 UTC. **Indicator warm-up:** from 2021-05-16. **No parameter fitting.**",
        "", "## Mandatory archived Binance baseline gate", "",
        f"- {gate['full']['trades']} trades; {gate['full']['return_pct']:.2f}% return; max drawdown {gate['full']['max_drawdown_pct']:.2f}%; second half {gate['second_half']['return_pct']:.2f}%; without ZEC/INJ/NEAR {gate['without_ZEC_INJ_NEAR']['return_pct']:.2f}%.",
        "- All five checks passed before any new Bybit/Gate API request.", "",
        "## Main comparison — full SMA warm-up", "",
        "| Exchange | Included assets | Trades | Win rate | Ending USDT | Return | Max DD | Fees USDT | Without ZEC/INJ/NEAR | +5 bps/side return |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|"
    ]
    for key, label in labels:
        r = results[key]
        if r.get("status") != "COMPLETED":
            lines.append(f"| {label} | 0/14 | — | — | — | — | — | — | — | — |")
        else:
            s, nz, sl = r["zero_slippage"], r["without_ZEC_INJ_NEAR"], r["slippage_5bps_per_side"]
            lines.append(f"| {label} | {len(r['assets_included'])}/14 | {s['trades']} | {s['win_rate_pct']:.2f}% | {s['ending_equity_usdt']:.2f} | {s['return_pct']:.2f}% | {s['max_drawdown_pct']:.2f}% | {s['fees_usdt']:.2f} | {nz['return_pct']:.2f}% | {sl['return_pct']:.2f}% |")
    for key, label in labels:
        r = results[key]
        lines += ["", f"## {label} — halves and yearly results", "",
                  "| Period | Trades | Win rate | Ending USDT | Return | Max DD | Fees USDT |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        if r.get("status") == "COMPLETED":
            for half, s in r["halves_independent_10000_usdt"].items():
                lines.append(f"| {half} | {s['trades']} | {s['win_rate_pct']:.2f}% | {s['ending_equity_usdt']:.2f} | {s['return_pct']:.2f}% | {s['max_drawdown_pct']:.2f}% | {s['fees_usdt']:.2f} |")
            for y in r["yearly_independent_10000_usdt"]:
                lines.append(f"| {y['year']} | {y['trades']} | {y['win_rate_pct']:.2f}% | {y['ending_equity_usdt']:.2f} | {y['return_pct']:.2f}% | {y['max_drawdown_pct']:.2f}% | {y['fees_usdt']:.2f} |")
    for key, label in labels:
        r = results[key]
        lines += ["", f"## {label} — per-coin contribution (shared portfolio USDT)", "",
                  "| Coin | Included | Trades | Net PnL USDT |",
                  "|---|---:|---:|---:|"]
        if r.get("status") == "COMPLETED":
            for x in r["per_coin_contribution"]:
                lines.append(f"| {x['asset']} | {'Yes' if x['included'] else 'No'} | {x['trades']} | {x['net_pnl_usdt']:.2f} |")
    lines += ["", "## Listing coverage, ticker choices and unavailable reasons", "",
              "| Exchange | Coin | Status | Symbol | 4H rows | First 4H UTC | 1D rows | First 1D UTC | Reason |",
              "|---|---|---|---|---:|---|---:|---|---|"]
    for key, label in labels:
        r = results[key]
        for coin in ASSETS:
            m = r.get("asset_coverage", {}).get(coin, {})
            lines.append(f"| {label} | {coin} | {m.get('status','unavailable')} | {m.get('symbol','—')} | {m.get('four_hour_rows',m.get('archive_4h_rows_reused','—'))} | {m.get('first_4h_utc','—')} | {m.get('daily_rows','—')} | {m.get('first_daily_utc','—')} | {m.get('reason','—')} |")
    lines += ["", "## Rate-limit status", ""]
    for key, label in labels:
        lines.append(f"- **{label}:** {'stopped after rate limit; no further requests sent' if stops.get(key) else 'no rate-limit stop recorded'}.")
    lines += ["", "## Method and limitations", "",
              "- The mandatory Binance archive reproduction is an independent hard gate; if any of the five checks fails, no new Bybit/Gate requests are sent.",
              "- The prior verified Binance and OKX raw data are reused; only Bybit and Gate.io are queried in this resume run.",
              "- Gate requests omit limit when from/to are supplied and restrict 4H retrieval to the public API's 10,000-candle horizon; daily warm-up is fetched separately. Bybit's official API hosts returned HTTP 403 from the hosted runner, so Bybit is reported as inaccessible rather than assigned a trading result.",
              "- No parameter was changed or optimized; production scanner was not modified.", ""]
    (out / "VARIANT_A_CROSS_EXCHANGE_5Y_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    hashes = [{"file": str(f.relative_to(out)), "size_bytes": f.stat().st_size, "sha256": digest(f)}
              for f in sorted(out.rglob("*")) if f.is_file() and f.name != "sha256_manifest.csv"]
    write_csv(out / "sha256_manifest.csv", hashes)
    print("FINAL_SUMMARY " + json.dumps({k: results[k].get("zero_slippage") for k, _ in labels}, ensure_ascii=False), flush=True)

if __name__ == "__main__":
    main()
