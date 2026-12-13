#!/usr/bin/env python3
"""Five-year 15-asset frozen-v1 Binance Spot reproduction."""
from __future__ import annotations
import argparse, csv, hashlib, json, os, sys, time, traceback, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from historical_data import fetch_binance_4h
from research.backtest_v1 import backtest_v1, buy_and_hold, parse_utc_date
from research.portfolio_backtest import run_portfolio, INITIAL_EQUITY, FEE_BPS

UNIVERSE = ["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","APE"]
SLIPPAGE = (0.0, 2.0, 5.0)
TARGET_PCT = 5.0
BAR_MS = 14_400_000
RENDER_POLICY = {
    "old_symbol": "RNDRUSDT", "old_pair_delisted_utc": "2024-07-22T03:00:00Z",
    "new_symbol": "RENDERUSDT", "new_pair_opened_utc": "2024-07-26T08:00:00Z",
    "conversion_ratio": "1 RNDR = 1 RENDER",
    "announcement": "https://www.binance.com/en/support/announcement/detail/d1f2ae8d99b24439a7a900caa9bb6b3b",
    "completed": "https://www.binance.com/en/support/announcement/detail/7aa2bb48ab194bb9aebbc3f72b5819ed",
    "treatment": "Use RENDERUSDT only from its own first candle; do not stitch RNDRUSDT through the trading suspension."
}

def iso(ms):
    return datetime.fromtimestamp(ms/1000, timezone.utc).isoformat().replace("+00:00","Z")

def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        if fields:
            with path.open("w", newline="", encoding="utf-8") as f: csv.DictWriter(f, fieldnames=fields).writeheader()
        else: path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        w=csv.DictWriter(f, fieldnames=fields or list(rows[0])); w.writeheader(); w.writerows(rows)

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def retry_open(req, timeout=30):
    last=None
    for attempt in range(6):
        try: return urllib.request.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            last=e
            if e.code not in (418,429,500,502,503,504): raise
            delay=min(60,float(e.headers.get("Retry-After", min(30,2**attempt))))
        except (urllib.error.URLError,TimeoutError) as e:
            last=e; delay=min(30,2**attempt)
        if attempt<5: time.sleep(delay)
    raise RuntimeError(f"Binance request failed after retries: {last}") from last

def fetch_all(start,end,out):
    ddir=out/"datasets"; ddir.mkdir(parents=True,exist_ok=True)
    a,b=parse_utc_date(start),parse_utc_date(end,end_of_day=True)
    data,meta=[],{}
    for asset in UNIVERSE:
        symbol=("RENDER" if asset=="RENDER" else asset)+"USDT"
        rec={"asset":asset,"symbol":symbol,"market":"Binance Spot","quote":"USDT"}
        if asset=="RENDER": rec["migration_policy"]=RENDER_POLICY
        try:
            candles=fetch_binance_4h(symbol,a,b,opener=retry_open)
            if len(candles)<60: raise RuntimeError(f"only {len(candles)} candles; MA50/RSI warm-up requires at least 60")
            p=ddir/f"{asset.lower()}_4h.csv"
            rows=[{"timestamp":c.timestamp,"open":c.open,"high":c.high,"low":c.low,"close":c.close,"volume":c.volume} for c in candles]
            write_csv(p,rows)
            expected=(candles[-1].timestamp-candles[0].timestamp)//BAR_MS+1
            if expected!=len(candles): raise RuntimeError(f"contiguity mismatch: expected {expected}, got {len(candles)}")
            rec.update(status="available",row_count=len(candles),first_utc=iso(candles[0].timestamp),last_utc=iso(candles[-1].timestamp),
                       sha256=digest(p),dataset_file=f"datasets/{p.name}",contiguous_4h="passed",expected_rows=expected)
            data[asset]=candles
        except Exception as e:\n            traceback.print_exc()\n            rec.update(status="unavailable",error=f"{type(e).__name__}: {str(e)[:700]}")
        meta[asset]=rec
        print(f"DATA {asset}: {rec['status']} {rec.get('row_count','')} {rec.get('error','')}",flush=True)
    if "BTC" not in data: raise RuntimeError("BTCUSDT unavailable; refusing to publish a full reproduction without the BTC control")
    return data,meta

def per_asset(data,out):
    result=[]; ledger=out/"per_asset_trades"
    for asset in UNIVERSE:
        if asset not in data:
            result.append({"asset":asset,"status":"unavailable"}); continue
        candles=data[asset]; r={"asset":asset,"status":"available","candles":len(candles),"first_utc":iso(candles[0].timestamp),"last_utc":iso(candles[-1].timestamp)}
        for slip in SLIPPAGE:
            x=backtest_v1(candles,fee_bps=FEE_BPS,slippage_bps=slip); trades=x.pop("trades")
            label=f"slippage_{slip:g}_bps"
            write_csv(ledger/f"{asset.lower()}_{label}.csv",trades,list(trades[0]) if trades else ["entry_timestamp","exit_timestamp","net_pnl"])
            x["buy_and_hold_return_pct"]=buy_and_hold(candles,fee_bps=FEE_BPS,slippage_bps=slip)
            r[label]=x
        x=r["slippage_0_bps"]
        result.append({"asset":asset,"status":"available","candles":len(candles),"first_utc":r["first_utc"],"last_utc":r["last_utc"],
          "trades":x["trade_count"],"win_rate_pct":x["win_rate_pct"],"return_pct":x["total_return_pct"],"max_drawdown_pct":x["max_drawdown_pct"],
          "profit_factor":x["profit_factor"],"fees_usdt":x["total_fees"],"buy_hold_return_pct":x["buy_and_hold_return_pct"],
          "slippage_2bps_return_pct":r["slippage_2_bps"]["total_return_pct"],"slippage_5bps_return_pct":r["slippage_5_bps"]["total_return_pct"]})
    write_csv(out/"per_asset_summary.csv",result)
    return result

def fixed_benchmark(data,slip):
    fee,sl=FEE_BPS/10000,slip/10000
    allocation=INITIAL_EQUITY/len(UNIVERSE); ending=0; rows=[]
    for asset in UNIVERSE:
        if asset not in data:
            ending+=allocation; rows.append({"asset":asset,"status":"cash_no_history","allocation_usdt":allocation,"ending_value_usdt":allocation}); continue
        c=data[asset]; entry=c[0].open*(1+sl); qty=allocation/(entry*(1+fee)); exitp=c[-1].close*(1-sl); value=qty*exitp*(1-fee); ending+=value
        rows.append({"asset":asset,"status":"invested_from_first_available_candle","allocation_usdt":allocation,"first_utc":iso(c[0].timestamp),"last_utc":iso(c[-1].timestamp),"ending_value_usdt":value,"return_pct":(value/allocation-1)*100})
    return {"slippage_bps_per_side":slip,"ending_equity":ending,"total_return_pct":(ending/INITIAL_EQUITY-1)*100,
            "allocation_per_universe_slot":allocation,"method":"Fixed 1/15 starting capital per declared asset; later listings wait in cash; unavailable assets remain cash; no rebalancing."},rows

def portfolio(data,out):
    pdir=out/"portfolio"; scenarios=[]; benchmarks=[]
    for slip in SLIPPAGE:
        r=run_portfolio(data,target_pct=TARGET_PCT,fee_bps=FEE_BPS,slippage_bps=slip)
        write_csv(pdir/f"slippage_{slip:g}_bps_trades.csv",r["trades"])
        write_csv(pdir/f"slippage_{slip:g}_bps_equity.csv",r["equity_curve"])
        s={k:v for k,v in r.items() if k not in ("trades","equity_curve")}; s["slippage_bps_per_side"]=slip; scenarios.append(s)
        b,rows=fixed_benchmark(data,slip); benchmarks.append(b)
        if slip==0: write_csv(pdir/"buy_and_hold_by_asset.csv",rows)
    return scenarios,benchmarks

def build_report(start,end,out,data,meta,assets,ports,benchmarks):
    available=[meta[a] for a in UNIVERSE if meta[a]["status"]=="available"]
    manifest=[{"asset":a,"symbol":meta[a]["symbol"],"status":meta[a]["status"],"candles":meta[a].get("row_count",""),
               "first_utc":meta[a].get("first_utc",""),"last_utc":meta[a].get("last_utc",""),"sha256":meta[a].get("sha256",""),"error":meta[a].get("error","")} for a in UNIVERSE]
    write_csv(out/"data_manifest.csv",manifest)
    report={"status":"COMPLETED" if len(available)==15 else "COMPLETED_WITH_UNAVAILABLE_ASSETS",
      "generated_at_utc":datetime.now(timezone.utc).isoformat(),"git_commit":os.getenv("GITHUB_SHA","unknown"),
      "requested_window_utc":{"start":start,"end":end},"source":"Binance Spot public /api/v3/klines; USDT quote; no other-exchange substitution",
      "universe":UNIVERSE,"assets_requested":15,"assets_available":len(available),"assets_unavailable":15-len(available),
      "asset_data":[meta[a] for a in UNIVERSE],
      "frozen_v1":{"entry":"SMA20 crosses above SMA50; close above SMA50; Wilder RSI14 in [50,70]",
       "exit":"SMA20 crosses below SMA50 or Wilder RSI14 > 80","signal":"completed 4H close; fill at next 4H open",
       "direction":"long-only Spot","leverage":"none","fee_bps_per_side":FEE_BPS,"slippage_bps_per_side":list(SLIPPAGE),
       "warmup":"per-market first available history; no pre-listing candles","stops_or_targets":"none"},
      "per_asset_independent_10000_usdt_replays":assets,
      "shared_capital_portfolio":{"initial_equity_usdt":INITIAL_EQUITY,"target_position_notional_pct_of_current_equity":TARGET_PCT,
       "simultaneous_entries":"equal pro-rata allocation; scale down if cash insufficient","scenarios":ports,
       "buy_and_hold":benchmarks,"buy_hold_policy":"fixed 1/15 initial capital per declared asset; later listings wait in cash; unavailable slices remain cash",
       "risk_per_trade":"undefined: v1 has no stop-loss; 5% is position notional, not maximum loss"},
      "symbol_migration":{"RENDER":RENDER_POLICY},
      "integrity":{"strict_contiguous_4h_validation":"passed for each available dataset; duplicate/order/OHLC/volume/gap checks enforced",
       "timestamps":"UTC Unix milliseconds, candle-open times","unfinished_candles":"excluded by close-time boundary validation",
       "sha256_by_asset":{a:meta[a]["sha256"] for a in UNIVERSE if meta[a]["status"]=="available"}},
      "limitations":["Five calendar years requested does not mean each token has five years of listing history.",
       "RENDERUSDT is not stitched to RNDRUSDT across the Binance trading suspension; indicators restart on RENDERUSDT.",
       "Per-asset accounts are independent compounding simulations; they are not the shared-capital portfolio.",
       "Shared-capital 5% position sizing is a fixed research comparison, not a recommendation; no stop-loss means no defined risk-per-trade.",
       "No taxes, funding (Spot), liquidity/market impact, minimum order filters, or partial fills are modeled.",
       "The legacy five-year trade ledger reconciliation is a separate step; no old CSV results are assumed to match this replay.",
       "Research only; no production scanner or alert code changed."]}
    (out/"five_year_15_asset_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["# Five-year Binance Spot 4H v1 reproduction — 15 assets","",f"- Requested UTC window: {start} through {end}",f"- Validated assets: {len(available)}/15",
      "- Frozen v1; long-only Spot; fee 10 bps per side; slippage 0/2/5 bps per side.","",
      "## Data coverage","","| Asset | Symbol | Status | Candles | First UTC | Last UTC |","|---|---|---:|---:|---|---|"]
    for a in UNIVERSE:
        m=meta[a]; lines.append(f"| {a} | {m['symbol']} | {m['status']} | {m.get('row_count','—')} | {m.get('first_utc','—')} | {m.get('last_utc','—')} |")
    lines += ["","## Independent per-asset accounts — 0 bps slippage","","Each asset is a separate 10,000 USDT compounding account.","","| Asset | Trades | Win rate | Return | Max DD | PF | Fees | Buy & hold |","|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in assets:
        if r["status"]!="available": lines.append(f"| {r['asset']} | — | — | unavailable | — | — | — | — |")
        else:
            pf="n/a" if r["profit_factor"] is None else f"{r['profit_factor']:.3f}"
            lines.append(f"| {r['asset']} | {r['trades']} | {r['win_rate_pct']:.2f}% | {r['return_pct']:.2f}% | {r['max_drawdown_pct']:.2f}% | {pf} | {r['fees_usdt']:.2f} | {r['buy_hold_return_pct']:.2f}% |")
    lines += ["","## Shared-capital portfolio","","Initial 10,000 USDT; 5% target position notional per new position; pro-rata simultaneous signals.","",
      "| Slippage/side | Trades | Win rate | Return | Max DD | PF | Fees | Skipped entries | Max positions |","|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in ports:
        pf="n/a" if r["profit_factor"] is None else f"{r['profit_factor']:.3f}"
        lines.append(f"| {r['slippage_bps_per_side']:.0f} bps | {r['trade_count']} | {r['win_rate_pct']:.2f}% | {r['total_return_pct']:.2f}% | {r['max_drawdown_pct']:.2f}% | {pf} | {r['total_fees']:.2f} | {r['entries_skipped_zero_cash']} | {r['max_open_positions']} |")
    lines += ["","## Fixed-universe buy-and-hold benchmark","","| Slippage/side | Ending equity | Return |","|---:|---:|---:|"]
    for r in benchmarks: lines.append(f"| {r['slippage_bps_per_side']:.0f} bps | {r['ending_equity']:.2f} USDT | {r['total_return_pct']:.2f}% |")
    lines += ["","## Symbol transition: RENDER","","Binance delisted RNDR spot pairs on 2024-07-22 03:00 UTC and opened RENDER spot pairs on 2024-07-26 08:00 UTC; conversion ratio was 1:1. This report does not bridge the trading suspension: it uses RENDERUSDT only and starts indicators from its first available candle. Official notices: "+RENDER_POLICY["announcement"]+" and "+RENDER_POLICY["completed"]+".",
      "","## Limitations",""]
    lines += ["- "+x for x in report["limitations"]]
    lines += ["","## Reproducibility outputs","",
      "- data_manifest.csv — per-symbol coverage, validation, hashes",
      "- datasets/ — normalized Binance Spot 4H OHLCV",
      "- per_asset_trades/ — 45 per-asset/slippage ledgers",
      "- portfolio/ — shared-capital ledgers, equity curves, benchmark slices",
      "- five_year_15_asset_report.json — full machine-readable results",""]
    (out/"five_year_15_asset_report.md").write_text("\n".join(lines),encoding="utf-8")
    hashes=[]
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name!="sha256_manifest.csv":
            hashes.append({"file":str(p.relative_to(out)),"size_bytes":p.stat().st_size,"sha256":digest(p)})
    write_csv(out/"sha256_manifest.csv",hashes)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--start",default="2021-12-13"); p.add_argument("--end",default="2026-12-12"); p.add_argument("--output-dir",default="five-year-15-asset-output"); a=p.parse_args()
    out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
    data,meta=fetch_all(a.start,a.end,out)
    assets=per_asset(data,out); ports,benchmarks=portfolio(data,out)
    report=build_report(a.start,a.end,out,data,meta,assets,ports,benchmarks)
    print(json.dumps({"status":report["status"],"assets_available":report["assets_available"],"assets_unavailable":report["assets_unavailable"],
      "portfolio":[{"slippage_bps":x["slippage_bps_per_side"],"trades":x["trade_count"],"return_pct":x["total_return_pct"],"max_dd_pct":x["max_drawdown_pct"]} for x in ports]},indent=2),flush=True)
    return 0
if __name__=="__main__": raise SystemExit(main())
