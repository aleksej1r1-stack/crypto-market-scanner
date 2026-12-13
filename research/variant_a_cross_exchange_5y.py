#!/usr/bin/env python3
"""Frozen Variant A cross-exchange five-year replay with mandatory Binance archive gate."""
from __future__ import annotations
import argparse, csv, json, time, hashlib
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import sys
import requests

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.daily_sma200_exit_test_14_assets import (
    ASSETS, BAR, DAY, daily_flags, digest, iso, write_csv, metrics
)
from research.sma200_slope_filter_14_assets import daily_sma_slope_flags
from research.portfolio_backtest import load_candles, run_portfolio, FEE_BPS, INITIAL_EQUITY
from research.variant_a_robustness_14_assets import make_pullback, run

# Same archived five-year data window. Evaluation is the 2022-01-01 to 2026-12-12
# interval; the 2021 archive tail is indicator warm-up, as in the frozen Binance baseline.
ARCHIVE_START = int(datetime(2021, 12, 13, tzinfo=timezone.utc).timestamp() * 1000)
START = int(datetime(2022, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
END = int(datetime(2026, 12, 13, tzinfo=timezone.utc).timestamp() * 1000)
WARMUP_START = int(datetime(2021, 5, 16, tzinfo=timezone.utc).timestamp() * 1000)
TARGET_PCT = 5.0
LEADERS = ("ZEC", "INJ", "NEAR")
BINANCE_API = "https://data-api.binance.vision/api/v3/klines"
OKX_API = "https://www.okx.com/api/v5/market/history-candles"
BYBIT_API = "https://api.bybit.com/v5/market/kline"
GATE_API = "https://api.gateio.ws/api/v4/spot/candlesticks"
PAUSE = {"binance": 1.25, "okx": 0.13, "bybit": 0.16, "gate": 0.16}
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "VariantA-CrossExchange-Research/1.0", "Accept": "application/json"})

class RateLimitStop(RuntimeError):
    pass

def request_json(url, params, venue):
    response = SESSION.get(url, params=params, timeout=40)
    if response.status_code == 429:
        raise RateLimitStop(f"{venue.upper()} HTTP 429; stopped immediately without retry.")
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

def gap_metadata(rows, interval_ms):
    gaps = [(int(b[0]), int(a[0])) for a, b in zip(rows, rows[1:]) if int(b[0])-int(a[0]) != interval_ms]
    return {"gap_count": len(gaps), "first_gaps_utc": [
        {"previous": iso(a), "next": iso(b)} for a, b in gaps[:5]
    ]}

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
    price_flags, slope_flags = [], []
    valid = 0
    for candle in bars:
        j = bisect_right(ends, candle.timestamp + BAR) - 1
        ok = j >= 229 and ma[j] is not None and ma[j-30] is not None
        price_ok = bool(ok and closes[j] > ma[j])
        slope_ok = bool(ok and ma[j] > ma[j-30])
        price_flags.append(price_ok)
        slope_flags.append(slope_ok)
        valid += int(ok)
    return [bool(a and b) for a, b in zip(price_flags, slope_flags)], {
        "daily_rows": len(daily_rows),
        "first_daily_open_utc": iso(int(daily_rows[0][0])) if daily_rows else None,
        "last_daily_open_utc": iso(int(daily_rows[-1][0])) if daily_rows else None,
        "valid_4h_bars_with_sma200_and_30d_slope": valid,
        "daily_filter_source": "exchange native completed UTC daily candles"
    }

def daily_from_4h(rows):
    grouped = defaultdict(list)
    for x in rows:
        grouped[int(x[0]) // DAY * DAY].append(x)
    out = []
    for day, bars in sorted(grouped.items()):
        bars.sort(key=lambda x: int(x[0]))
        if len(bars) == 6 and int(bars[0][0]) == day and int(bars[-1][0]) + BAR == day + DAY:
            out.append([day, bars[0][1], max(float(x[2]) for x in bars),
                        min(float(x[3]) for x in bars), bars[-1][4],
                        sum(float(x[5]) for x in bars)])
    return out

def stats(result):
    m = metrics(result)
    return {
        "trades": m["trade_count"], "win_rate_pct": m["win_rate_pct"],
        "ending_equity_usdt": m["ending_equity_usdt"], "return_pct": m["total_return_pct"],
        "max_drawdown_pct": m["max_drawdown_pct"], "fees_usdt": m["fees_usdt"]
    }

def baseline_archive_gate(cache_dir, manifest_path, out):
    with manifest_path.open(newline="", encoding="utf-8") as f:
        manifest = {r["asset"]: r for r in csv.DictReader(f)}
    data, price, slopes, signals = {}, {}, {}, {}
    for coin in ASSETS:
        path = cache_dir / f"{coin.lower()}_4h.csv"
        if not path.is_file() or manifest.get(coin, {}).get("status") != "available":
            raise RuntimeError(f"Mandatory Binance archive asset missing: {coin}")
        sha = digest(path)
        if sha != manifest[coin].get("sha256"):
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
    reduced_f = {k:v for k,v in filters.items() if k not in LEADERS}
    reduced_s = {k:v for k,v in signals.items() if k not in LEADERS}
    no_leaders = stats(run(reduced, reduced_f, reduced_s))
    full_stats = stats(full)
    checks = {
        "trades_256": full_stats["trades"] == 256,
        "return_37_08_pct": abs(full_stats["return_pct"] - 37.08) < 0.02,
        "max_drawdown_23_83_pct": abs(full_stats["max_drawdown_pct"] - 23.83) < 0.02,
        "second_half_1_90_pct": abs(second["return_pct"] - 1.90) < 0.03,
        "without_ZEC_INJ_NEAR_9_44_pct": abs(no_leaders["return_pct"] - 9.44) < 0.03
    }
    gate = {"checks": checks, "all_passed": all(checks.values()), "full": full_stats,
            "second_half": second, "without_ZEC_INJ_NEAR": no_leaders,
            "archive_assets": list(data), "archive_start_by_asset": {
                c: iso(data[c][0].timestamp) for c in data
            }}
    (out / "binance_archive_baseline_gate.json").write_text(json.dumps(gate, indent=2), encoding="utf-8")
    print("BINANCE ARCHIVE GATE " + json.dumps(gate, ensure_ascii=False), flush=True)
    if not all(checks.values()):
        raise RuntimeError("BINANCE ARCHIVE BASELINE GATE FAILED. No exchange API requests were made. " + json.dumps(gate))
    return data, gate

def fetch_binance_warmup(symbol, start_ms, end_ms):
    cursor, rows = start_ms, []
    while cursor < end_ms:
        payload = request_json(BINANCE_API, {
            "symbol": symbol, "interval": "4h", "startTime": cursor,
            "endTime": end_ms - 1, "limit": 1000
        }, "binance")
        if not isinstance(payload, list):
            raise RuntimeError(f"Unexpected Binance response for {symbol}: {str(payload)[:250]}")
        if not payload:
            break
        rows.extend([[int(x[0]), x[1], x[2], x[3], x[4], x[5]] for x in payload])
        nxt = int(payload[-1][0]) + BAR
        if nxt <= cursor:
            raise RuntimeError(f"Binance warm-up pagination stalled for {symbol}")
        cursor = nxt
        if len(payload) < 1000:
            break
    return norm_rows(rows, BAR, start_ms, end_ms)

def fetch_okx(inst_id, bar, interval_ms, start_ms, end_ms):
    cursor, rows = end_ms, []
    while cursor > start_ms:
        payload = request_json(OKX_API, {
            "instId": inst_id, "bar": bar, "after": str(cursor), "limit": "100"
        }, "okx")
        if payload.get("code") == "50011":
            raise RateLimitStop("OKX API code 50011 rate limit; stopped without retry.")
        if payload.get("code") != "0":
            raise RuntimeError(f"OKX {inst_id} {bar}: {payload.get('code')} {payload.get('msg')}")
        batch = payload.get("data") or []
        if not batch:
            break
        oldest = min(int(x[0]) for x in batch)
        for x in batch:
            if len(x) < 9:
                raise RuntimeError(f"Malformed OKX candle for {inst_id} {bar}")
            if str(x[8]) == "1":
                rows.append([int(x[0]), x[1], x[2], x[3], x[4], x[5]])
        if oldest >= cursor:
            raise RuntimeError(f"OKX pagination stalled for {inst_id} {bar}")
        cursor = oldest
        if len(batch) < 100 or oldest <= start_ms:
            break
    return norm_rows(rows, interval_ms, start_ms, end_ms)

def fetch_bybit(symbol, interval, interval_ms, start_ms, end_ms):
    rows, cursor = [], start_ms
    chunk = 1000 * interval_ms
    while cursor < end_ms:
        chunk_end = min(end_ms - 1, cursor + chunk - 1)
        payload = request_json(BYBIT_API, {
            "category": "spot", "symbol": symbol, "interval": interval,
            "start": cursor, "end": chunk_end, "limit": 1000
        }, "bybit")
        code = int(payload.get("retCode", -1))
        if code == 10006:
            raise RateLimitStop("Bybit retCode 10006 rate limit; stopped without retry.")
        if code != 0:
            raise RuntimeError(f"Bybit {symbol} {interval}: {code} {payload.get('retMsg')}")
        batch = payload.get("result", {}).get("list") or []
        rows.extend([[int(x[0]), x[1], x[2], x[3], x[4], x[5]] for x in batch])
        cursor = chunk_end + 1
    return norm_rows(rows, interval_ms, start_ms, end_ms)

def fetch_gate(pair, interval, interval_ms, start_ms, end_ms):
    rows, cursor = [], start_ms
    chunk = 1000 * interval_ms
    while cursor < end_ms:
        chunk_end = min(end_ms - 1, cursor + chunk - 1)
        payload = request_json(GATE_API, {
            "currency_pair": pair, "interval": interval,
            "from": cursor // 1000, "to": chunk_end // 1000, "limit": 1000
        }, "gate")
        if isinstance(payload, dict):
            label = str(payload.get("label", ""))
            if label in ("TOO_MANY_REQUESTS", "RATE_LIMIT"):
                raise RateLimitStop("Gate.io rate limit response; stopped without retry.")
            raise RuntimeError(f"Gate.io {pair} {interval}: {payload}")
        for x in payload:
            # Gate spot candles: [timestamp, volume, close, high, low, open, amount, ...]
            rows.append([int(x[0]) * 1000, x[5], x[3], x[4], x[2], x[1]])
        cursor = chunk_end + 1
    return norm_rows(rows, interval_ms, start_ms, end_ms)

def venue_fetch(venue, asset, symbol, start_ms, end_ms):
    if venue == "okx":
        h4 = fetch_okx(symbol, "4H", BAR, start_ms, end_ms)
        d1 = fetch_okx(symbol, "1Dutc", DAY, start_ms, end_ms)
    elif venue == "bybit":
        h4 = fetch_bybit(symbol, "240", BAR, start_ms, end_ms)
        d1 = fetch_bybit(symbol, "D", DAY, start_ms, end_ms)
    else:
        pair = symbol.replace("-", "_")
        h4 = fetch_gate(pair, "4h", BAR, start_ms, end_ms)
        d1 = fetch_gate(pair, "1d", DAY, start_ms, end_ms)
    return h4, d1

def fetch_venue(venue, start_ms, end_ms, out):
    all_rows, meta = {}, {}
    stopped = False
    for coin in ASSETS:
        if stopped:
            meta[coin] = {"status": "not_checked", "reason": "exchange stopped after rate limit; no further requests sent"}
            continue
        symbols = [coin + "-USDT"] if venue == "okx" else [coin + "USDT"] if venue == "bybit" else [coin + "_USDT"]
        if coin == "RENDER":
            symbols = (["RENDER-USDT", "RNDR-USDT"] if venue == "okx"
                       else ["RENDERUSDT", "RNDRUSDT"] if venue == "bybit"
                       else ["RENDER_USDT", "RNDR_USDT"])
        candidates = []
        errors = []
        try:
            for symbol in symbols:
                try:
                    h4, d1 = venue_fetch(venue, coin, symbol, start_ms, end_ms)
                    candidates.append((symbol, h4, d1))
                except RateLimitStop:
                    raise
                except Exception as e:
                    errors.append(f"{symbol}: {type(e).__name__}: {str(e)[:250]}")
            if not candidates:
                meta[coin] = {"status": "unavailable", "reason": "; ".join(errors) or "no candles returned"}
                print(f"{venue.upper()} {coin}: unavailable {meta[coin]['reason']}", flush=True)
                continue
            # RENDER/RNDR are never stitched. Select the single ticker with the most 4H history;
            # on a tie, prefer the current RENDER ticker.
            chosen = max(candidates, key=lambda x: (len(x[1]), x[0].startswith("RENDER")))
            symbol, h4, d1 = chosen
            if len(h4) < 60:
                meta[coin] = {"status": "insufficient_4h_history", "symbol": symbol,
                              "four_hour_rows": len(h4), "daily_rows": len(d1),
                              "reason": "fewer than 60 4H candles; insufficient for MA50/RSI warm-up"}
                print(f"{venue.upper()} {coin}: insufficient history {len(h4)}", flush=True)
                continue
            all_rows[coin] = {"4h": h4, "1d": d1, "symbol": symbol}
            gaps4 = gap_metadata(h4, BAR)
            gaps1 = gap_metadata(d1, DAY)
            meta[coin] = {
                "status": "included", "symbol": symbol, "four_hour_rows": len(h4), "daily_rows": len(d1),
                "first_4h_utc": iso(h4[0][0]), "last_4h_utc": iso(h4[-1][0]),
                "first_daily_utc": iso(d1[0][0]) if d1 else None,
                "last_daily_utc": iso(d1[-1][0]) if d1 else None,
                "four_hour_gaps": gaps4, "daily_gaps": gaps1,
                "symbol_errors": errors
            }
            print(f"{venue.upper()} {coin}: included {len(h4)} 4H / {len(d1)} 1D {symbol}", flush=True)
        except RateLimitStop as e:
            stopped = True
            meta[coin] = {"status": "stopped_429", "reason": str(e)}
            print(f"{venue.upper()} STOP: {e}", flush=True)
    return all_rows, meta, stopped

def prepare_external(venue, rows_by_coin, out):
    data, filters, signals, coverage = {}, {}, {}, {}
    for coin, bundle in rows_by_coin.items():
        h4, d1 = bundle["4h"], bundle["1d"]
        h4_path = out / "raw" / venue / f"{coin.lower()}_4h.csv"
        d1_path = out / "raw" / venue / f"{coin.lower()}_1d.csv"
        save_rows(h4_path, h4)
        save_rows(d1_path, d1)
        bars = load_candles(h4_path)
        data[coin] = bars
        filters[coin], coverage[coin] = daily_filter_from_rows(d1, bars)
        signals[coin] = make_pullback(bars, 20, (45.0, 65.0))
    return data, filters, signals, coverage

def prepare_binance(archive_data, cache_dir, out):
    data, filters, signals, coverage, meta = {}, {}, {}, {}, {}
    stopped = False
    for coin in ASSETS:
        if stopped:
            warm = []
            status = "not_checked_after_429"
        else:
            try:
                warm = fetch_binance_warmup(coin + "USDT", WARMUP_START, ARCHIVE_START)
                status = "downloaded"
            except RateLimitStop:
                stopped = True
                warm, status = [], "stopped_after_HTTP_429"
            except Exception as e:
                warm, status = [], f"warmup_unavailable: {type(e).__name__}: {str(e)[:250]}"
        cached = read_rows(cache_dir / f"{coin.lower()}_4h.csv")
        combined = norm_rows(warm + cached, BAR, WARMUP_START, END)
        h4_path = out / "raw" / "binance" / f"{coin.lower()}_4h.csv"
        save_rows(h4_path, combined)
        d1 = daily_from_4h(combined)
        d1_path = out / "raw" / "binance" / f"{coin.lower()}_1d_derived_from_4h.csv"
        save_rows(d1_path, d1)
        bars = load_candles(h4_path)
        data[coin] = bars
        # The archive's exact daily method is retained: aggregate six UTC 4H candles per day.
        price, _ = daily_flags(bars)
        slope, cov = daily_sma_slope_flags(bars, 30)
        filters[coin] = [bool(price[i] and slope[i]) for i in range(len(bars))]
        signals[coin] = make_pullback(bars, 20, (45.0, 65.0))
        coverage[coin] = {**cov, "daily_rows": len(d1), "daily_filter_source": "six completed UTC 4H candles aggregated into daily close"}
        meta[coin] = {"status": "included", "symbol": coin + "USDT", "warmup_status": status,
                      "warmup_4h_rows": len(warm), "archive_4h_rows_reused": len(cached), "four_hour_rows": len(bars),
                      "daily_rows": len(daily_from_4h(combined)), "first_daily_utc": iso(daily_from_4h(combined)[0][0]) if daily_from_4h(combined) else None,
                      "first_4h_utc": iso(bars[0].timestamp), "last_4h_utc": iso(bars[-1].timestamp)}
        print(f"BINANCE {coin}: {len(warm)} warm-up + {len(cached)} archived 4H candles; {status}", flush=True)
    return data, filters, signals, coverage, meta, stopped

def summarize_venue(venue, data, filters, signals, coverage, start, end, out, meta):
    if not data:
        return {"status": "NO_VALID_ASSETS", "assets_included": [], "assets_excluded": list(ASSETS),
                "asset_coverage": meta}
    full = run(data, filters, signals, 0.0, start, end)
    slip5 = run(data, filters, signals, 5.0, start, end)
    no_leader_data = {k:v for k,v in data.items() if k not in LEADERS}
    no_leader_filters = {k:v for k,v in filters.items() if k not in LEADERS}
    no_leader_signals = {k:v for k,v in signals.items() if k not in LEADERS}
    no_leaders = run(no_leader_data, no_leader_filters, no_leader_signals, 0.0, start, end)
    period_end = min(end, max(x[-1].timestamp + BAR for x in data.values()))
    midpoint = start + (period_end - start) // 2
    halves = {
        "first_half": stats(run(data, filters, signals, 0.0, start, midpoint)),
        "second_half": stats(run(data, filters, signals, 0.0, midpoint, period_end))
    }
    years = []
    for year in range(2022, 2027):
        ys = max(start, int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp() * 1000))
        ye = min(period_end, int(datetime(year + 1, 1, 1, tzinfo=timezone.utc).timestamp() * 1000))
        if ys < ye:
            years.append({"year": year, **stats(run(data, filters, signals, 0.0, ys, ye))})
    coin = []
    for asset in ASSETS:
        trades = [t for t in full["trades"] if t["asset"] == asset]
        if asset in data:
            coin.append({"asset": asset, "included": True, "trades": len(trades),
                         "net_pnl_usdt": round(sum(t["net_pnl"] for t in trades), 2)})
        else:
            coin.append({"asset": asset, "included": False, "trades": 0, "net_pnl_usdt": 0.0,
                         "reason": meta.get(asset, {}).get("reason", meta.get(asset, {}).get("status", "unavailable"))})
    write_csv(out / f"{venue}_trades.csv", full["trades"])
    write_csv(out / f"{venue}_equity_curve.csv", full["equity_curve"])
    return {
        "status": "COMPLETED", "assets_included": list(data),
        "assets_excluded": [c for c in ASSETS if c not in data],
        "asset_coverage": meta, "daily_filter_coverage": coverage,
        "zero_slippage": stats(full), "slippage_5bps_per_side": stats(slip5),
        "without_ZEC_INJ_NEAR": stats(no_leaders),
        "halves_independent_10000_usdt": halves,
        "yearly_independent_10000_usdt": years,
        "per_coin_contribution": coin,
        "evaluation_window_utc": {"start": iso(start), "end_exclusive": iso(period_end)}
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cached-binance-dir", required=True)
    parser.add_argument("--cached-manifest", required=True)
    parser.add_argument("--output-dir", default="variant-a-cross-exchange-5y-output")
    args = parser.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Hard stop before any network call: archived Binance baseline must reproduce exactly.
    archive_data, gate = baseline_archive_gate(Path(args.cached_binance_dir), Path(args.cached_manifest), out)

    # Complete the missing pre-archive SMA warm-up for Binance without re-downloading archived candles.
    bin_data, bin_filters, bin_signals, bin_cov, bin_meta, bin_429 = prepare_binance(
        archive_data, Path(args.cached_binance_dir), out
    )
    bin_result = summarize_venue("binance", bin_data, bin_filters, bin_signals, bin_cov, START, END, out, bin_meta)

    # External venues are isolated: one venue's failure/rate limit never triggers requests to it again,
    # and never substitutes data from another exchange.
    venue_results = {"binance": bin_result}
    venue_stop = {"binance": bin_429}
    for venue in ("okx", "bybit", "gate"):
        rows, meta, stopped = fetch_venue(venue, WARMUP_START, END, out)
        data, filters, signals, coverage = prepare_external(venue, rows, out)
        venue_results[venue] = summarize_venue(venue, data, filters, signals, coverage, START, END, out, meta)
        venue_stop[venue] = stopped

    report = {
        "status": "COMPLETED",
        "period_utc": "Evaluation 2022-01-01 00:00 UTC through 2026-12-12 23:59 UTC; end-exclusive 2026-12-13 00:00 UTC.",
        "warmup_utc": "2021-05-16 00:00 UTC through 2021-12-31; at least 230 completed daily candles before/into the 2022 evaluation for SMA200 and 30-day slope.",
        "universe": ASSETS, "excluded_ACE": True,
        "baseline_archive_gate": gate,
        "strategy": {
            "entry": "Completed 4H close: MA20 > MA50; previous completed 4H close < previous MA20; signal close > signal MA20; Wilder RSI(14) 45-65 inclusive.",
            "daily_filter": "Latest completed daily close > its SMA200 AND SMA200 > its value 30 completed daily candles earlier; daily close timestamp <= completed 4H signal close; no look-ahead.",
            "exit": "MA20 cross below MA50 only. No RSI>80 exit, fixed stop, trailing stop, BTC filter or volume filter.",
            "execution": "Signal at completed 4H close, entry/exit at next 4H open; long-only Spot, no leverage; one open position per asset; shared 10,000 USDT; 5% current-equity target allocation; simultaneous entries pro-rata scaled; 10 bps fee per side.",
            "slippage": "Separate scenario adds 5 bps per side at entry and exit, in addition to the 10 bps fee."
        },
        "data_method": {
            "binance": "Exact 2022-2026 archive was SHA-256 verified and reused; only missing pre-archive 4H warm-up was fetched. Daily filter retains the archived Binance method: six completed UTC 4H candles aggregated to one daily close.",
            "okx": "Public /api/v5/market/history-candles; Spot instruments; 4H and 1Dutc; confirmed candles only.",
            "bybit": "Public /v5/market/kline; category=spot; intervals 240 and D; complete candles only.",
            "gate": "Public /api/v4/spot/candlesticks; Spot pairs; intervals 4h and 1d; complete candles only.",
            "render": "RENDER and RNDR symbols are checked independently; never stitched. The symbol with the larger 4H history is used; current RENDER wins ties.",
            "rate_limits": "Sequential per venue and per symbol, pauses between requests; HTTP 429 and venue-specific rate-limit codes stop that venue immediately without retry. Other venues continue."
        },
        "venue_results": venue_results,
        "venue_rate_limit_stops": venue_stop,
        "limitations": [
            "The mandatory archive gate reproduces the original Binance Variant A result before any other-exchange request. The main four-venue comparison then uses a full pre-evaluation SMA warm-up; Binance archived 4H candles are reused and only missing earlier warm-up is fetched.",
            "Different listing dates and exchange-specific gaps can produce different eligible asset sets. All availability exclusions are documented; no coin is excluded based on its trading result.",
            "RENDER and RNDR histories are not stitched across ticker migration or any trading suspension.",
            "No spread, market impact, minimum order size, partial fill, taxes, custody or outage costs are modeled.",
            "If daily history is shorter than 230 completed candles, the daily filter remains false until enough data exists; no synthetic daily candles are added.",
            "Research only. No production scanner files are modified."
        ]
    }
    (out / "cross_exchange_results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    labels = [("binance", "Binance"), ("okx", "OKX"), ("bybit", "Bybit"), ("gate", "Gate.io")]
    lines = [
        "# Variant A — Binance vs OKX vs Bybit vs Gate.io (five-year Spot test)", "",
        "**Evaluation:** 2022-01-01 to 2026-12-12 UTC. **Indicator warm-up:** from 2021-05-16. **No parameter fitting.**",
        "", "## Mandatory archived Binance baseline gate", "",
        f"- {gate['full']['trades']} trades; {gate['full']['return_pct']:.2f}% return; max drawdown {gate['full']['max_drawdown_pct']:.2f}%; second half {gate['second_half']['return_pct']:.2f}%; without ZEC/INJ/NEAR {gate['without_ZEC_INJ_NEAR']['return_pct']:.2f}%.",
        "- All five checks passed before any exchange API request.", "",
        "## Main comparison — full SMA warm-up", "",
        "| Exchange | Included assets | Trades | Win rate | Ending USDT | Return | Max DD | Fees USDT | Without ZEC/INJ/NEAR | +5 bps/side return |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|"
    ]
    for key, label in labels:
        r = venue_results[key]
        if r.get("status") != "COMPLETED":
            lines.append(f"| {label} | 0/14 | — | — | — | — | — | — | — | — |")
        else:
            s, nz, sl = r["zero_slippage"], r["without_ZEC_INJ_NEAR"], r["slippage_5bps_per_side"]
            lines.append(f"| {label} | {len(r['assets_included'])}/14 | {s['trades']} | {s['win_rate_pct']:.2f}% | {s['ending_equity_usdt']:.2f} | {s['return_pct']:.2f}% | {s['max_drawdown_pct']:.2f}% | {s['fees_usdt']:.2f} | {nz['return_pct']:.2f}% | {sl['return_pct']:.2f}% |")
    for key, label in labels:
        r = venue_results[key]
        lines += ["", f"## {label} — halves and yearly results", "",
                  "| Period | Trades | Win rate | Ending USDT | Return | Max DD | Fees USDT |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        if r.get("status") == "COMPLETED":
            for half, s in r["halves_independent_10000_usdt"].items():
                lines.append(f"| {half} | {s['trades']} | {s['win_rate_pct']:.2f}% | {s['ending_equity_usdt']:.2f} | {s['return_pct']:.2f}% | {s['max_drawdown_pct']:.2f}% | {s['fees_usdt']:.2f} |")
            for y in r["yearly_independent_10000_usdt"]:
                lines.append(f"| {y['year']} | {y['trades']} | {y['win_rate_pct']:.2f}% | {y['ending_equity_usdt']:.2f} | {y['return_pct']:.2f}% | {y['max_drawdown_pct']:.2f}% | {y['fees_usdt']:.2f} |")
    for key, label in labels:
        r = venue_results[key]
        lines += ["", f"## {label} — per-coin contribution (shared portfolio USDT)", "",
                  "| Coin | Included | Trades | Net PnL USDT |",
                  "|---|---:|---:|---:|"]
        if r.get("status") == "COMPLETED":
            for x in r["per_coin_contribution"]:
                lines.append(f"| {x['asset']} | {'Yes' if x['included'] else 'No'} | {x['trades']} | {x['net_pnl_usdt']:.2f} |")
    lines += ["", "## Listing coverage and ticker choices", "",
              "| Exchange | Coin | Status | Symbol used | 4H rows | First 4H UTC | 1D rows | First 1D UTC |",
              "|---|---|---|---|---:|---|---:|---|"]
    for key, label in labels:
        r = venue_results[key]
        for coin in ASSETS:
            m = r.get("asset_coverage", {}).get(coin, {})
            lines.append(f"| {label} | {coin} | {m.get('status','not available')} | {m.get('symbol','—')} | {m.get('four_hour_rows',m.get('archive_4h_rows_reused','—'))} | {m.get('first_4h_utc','—')} | {m.get('daily_rows','—')} | {m.get('first_daily_utc','—')} |")
    lines += ["", "## Rate-limit status", ""]
    for key, label in labels:
        lines.append(f"- **{label}:** {'stopped after rate limit; no further requests sent' if venue_stop.get(key) else 'no rate-limit stop recorded'}.")
    lines += ["", "## Method and limitations", "",
              "- The mandatory Binance archive reproduction is an independent hard gate; if any of the five checks fails, the workflow stops before requesting other exchanges.",
              "- The main comparison uses a full SMA200 plus 30-day slope warm-up before the 2022-01-01 evaluation start. Cached Binance 4H history is reused; only the missing earlier warm-up is fetched.",
              "- Daily bars from OKX, Bybit and Gate.io are native completed UTC daily candles. Binance daily closes are aggregated from six completed UTC 4H candles to preserve the archive's original calculation.",
              "- RENDER and RNDR are evaluated as separate candidate tickers; histories are never stitched.",
              "- Different listings and missing candles are reported; no asset is removed because of performance.",
              "- No parameter was changed or optimized; production scanner was not modified.", ""]
    (out / "VARIANT_A_CROSS_EXCHANGE_5Y_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    manifest = []
    for f in sorted(out.rglob("*")):
        if f.is_file() and f.name != "sha256_manifest.csv":
            manifest.append({"file": str(f.relative_to(out)), "size_bytes": f.stat().st_size, "sha256": digest(f)})
    write_csv(out / "sha256_manifest.csv", manifest)
    print("FINAL_SUMMARY " + json.dumps({
        key: venue_results[key].get("zero_slippage") for key, _ in labels
    }, ensure_ascii=False), flush=True)

if __name__ == "__main__":
    main()
