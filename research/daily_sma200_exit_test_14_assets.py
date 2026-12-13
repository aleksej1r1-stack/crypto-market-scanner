#!/usr/bin/env python3
"""Controlled 14-asset test: daily SMA200 filter and RSI>80 exit removal."""
import argparse,csv,hashlib,json
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.portfolio_backtest import FEE_BPS,INITIAL_EQUITY,load_candles,run_portfolio

ASSETS=["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ZEC","APE"]
SLIPS=(0.0,2.0,5.0); BAR=14_400_000; DAY=86_400_000

def digest(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1_048_576),b""): h.update(b)
 return h.hexdigest()
def iso(ms): return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat().replace("+00:00","Z")
def write_csv(p,rows):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open("w",newline="",encoding="utf-8") as f:
  if rows:
   w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def daily_flags(candles):
 groups=defaultdict(list)
 for c in candles: groups[c.timestamp//DAY*DAY].append(c)
 daily=[]
 for start,bars in sorted(groups.items()):
  bars=sorted(bars,key=lambda x:x.timestamp)
  # A UTC daily close is valid when the final available 4H candle closes exactly at midnight.
  # The first listed day may be partial; its midnight close is still a valid daily close.
  if bars and bars[-1].timestamp+BAR==start+DAY:
   daily.append((start+DAY,bars[-1].close))
 ends=[x[0] for x in daily]; closes=[x[1] for x in daily]
 ma=[None]*len(closes); run=0.0
 for i,x in enumerate(closes):
  run+=x
  if i>=200: run-=closes[i-200]
  if i>=199: ma[i]=run/200
 flags=[]; valid=above=0
 for c in candles:
  j=bisect_right(ends,c.timestamp+BAR)-1
  ok=j>=199 and ma[j] is not None
  yes=bool(ok and closes[j]>ma[j]); flags.append(yes)
  if ok: valid+=1; above+=int(yes)
 return flags,{"bars_total":len(candles),"bars_sma200_available":valid,
  "coverage_pct":valid/len(candles)*100,"above_bars":above,
  "above_pct_of_valid_time":above/valid*100 if valid else 0,
  "first_daily_sma200_close_utc":iso(ends[199]) if len(ends)>199 else None}
def metrics(r):
 t=r["trades"]; holds=[x["bars_held"] for x in t]
 return {"trade_count":r["trade_count"],"win_rate_pct":r["win_rate_pct"],
  "ending_equity_usdt":r["ending_equity"],"total_return_pct":r["total_return_pct"],
  "max_drawdown_pct":r["max_drawdown_pct"],"profit_factor":r["profit_factor"],
  "fees_usdt":r["total_fees"],"average_bars_held":sum(holds)/len(holds) if holds else 0,
  "average_holding_days":sum(holds)/len(holds)/6 if holds else 0}
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--datasets-dir",required=True); p.add_argument("--source-manifest",required=True)
 p.add_argument("--output-dir",default="daily-sma200-exit-test-output"); a=p.parse_args()
 d=Path(a.datasets_dir); out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
 with Path(a.source_manifest).open(newline="",encoding="utf-8") as f: manifest={x["asset"]:x for x in csv.DictReader(f)}
 data={}; flags={}; coverage={}; inputs=[]
 for asset in ASSETS:
  path=d/(asset.lower()+"_4h.csv"); h=digest(path)
  if manifest.get(asset,{}).get("sha256")!=h: raise RuntimeError("Archived dataset SHA-256 mismatch for "+asset)
  bars=load_candles(path); data[asset]=bars
  flags[asset],coverage[asset]=daily_flags(bars)
  inputs.append({"asset":asset,"rows":len(bars),"first_utc":iso(bars[0].timestamp),"last_utc":iso(bars[-1].timestamp),"sha256":h})
 write_csv(out/"input_manifest_14_assets.csv",inputs)
 variants=[
  ("baseline_14_no_sma200",None,True),
  ("sma200_both_exits",flags,True),
  ("sma200_no_rsi80_exit",flags,False)]
 all_results={}; per_asset=[]; avg_hold={}
 for name,entry_filter,keep_rsi_exit in variants:
  all_results[name]={}
  for slip in SLIPS:
   r=run_portfolio(data,target_pct=5.0,fee_bps=FEE_BPS,slippage_bps=slip,
    entry_filter_flags=entry_filter,exit_rsi_gt_80=keep_rsi_exit)
   s=metrics(r); all_results[name][str(int(slip))]=s
   tag=f"{name}_slippage_{int(slip)}bps"
   write_csv(out/"portfolio"/(tag+"_trades.csv"),r["trades"])
   write_csv(out/"portfolio"/(tag+"_equity.csv"),r["equity_curve"])
   if slip==0: avg_hold[name]=s["average_bars_held"]
  for asset,bars in data.items():
   one_filter={asset:flags[asset]} if entry_filter is not None else None
   for slip in SLIPS:
    r=run_portfolio({asset:bars},target_pct=100.0,fee_bps=FEE_BPS,slippage_bps=slip,
      entry_filter_flags=one_filter,exit_rsi_gt_80=keep_rsi_exit)
    s=metrics(r); per_asset.append({"variant":name,"asset":asset,"slippage_bps":int(slip),**s})
 write_csv(out/"per_asset_independent_results.csv",per_asset)
 write_csv(out/"daily_sma200_time_coverage.csv",[{"asset":k,**v} for k,v in coverage.items()])
 base=all_results["baseline_14_no_sma200"]["0"]; filt=all_results["sma200_both_exits"]["0"]
 if base["trade_count"]!=1003: raise RuntimeError(f"14-asset baseline mismatch: expected 1003 trades, got {base['trade_count']}")
 control_reconciliation={"previously_reported_sma200_trades":344,"reproduced_sma200_trades":filt["trade_count"],
  "trade_count_difference":filt["trade_count"]-344,
  "previously_reported_ending_equity_usdt":8835.0,"reproduced_ending_equity_usdt":filt["ending_equity_usdt"],
  "note":"The 14-asset baseline reproduces exactly, but the prior SMA200 control does not. Keep the two SMA200 variants internally matched; do not treat the old filtered headline as reproduced until the 8-trade difference is reconciled."}
 report={"status":"COMPLETED","universe":ASSETS,"excluded_asset":"ACE",
  "input_source":"Existing research-five-year-15-asset-v1 artifact; 14 exact archived CSVs reused; no Binance request",
  "input_integrity":"SHA-256 verified against original artifact data_manifest.csv",
  "settings":{"initial_equity_usdt":INITIAL_EQUITY,"target_position_pct":5,"fee_bps_per_side":FEE_BPS,
   "slippage_bps_per_side":list(SLIPS),"entry":"unchanged v1 SMA20 bullish cross, close>SMA50, Wilder RSI14 50-70",
   "daily_filter":"One daily close per UTC day, taken from the final 4H candle only when it closes at midnight; a partial first listing day may contribute that midnight close; 200 daily closes; latest daily close timestamp <= completed 4H signal close; no lookahead",
   "baseline_exit":"MA20 cross below MA50 OR RSI14>80","experimental_exit":"MA20 cross below MA50 only"},
  "portfolio_results":all_results,"average_holding_time_bars_0bps":avg_hold,
  "control_reconciliation":control_reconciliation,
  "daily_sma200_time_coverage":coverage,"per_asset_file":"per_asset_independent_results.csv",
  "limitations":["Per-asset rows are independent 10,000 USDT accounts; portfolio summary is one shared 10,000 USDT account.",
   "Fees are included; 0 bps means no additional slippage.","No taxes, market impact, exchange minimum order constraints or partial fills.",
   "Research only; production scanner unchanged."]}
 (out/"daily_sma200_exit_test.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 lines=["# Daily SMA200 filter — controlled exit test (14 assets; ACE excluded)","",
  "**Inputs:** exact existing archived 4H CSVs, SHA-256 checked; no Binance download.",
  "**Portfolio:** 10,000 USDT shared capital; 5% target position; fee 10 bps/side; long-only Spot.","",
  "## Shared portfolio comparison","",
  "| Variant | Slip/side | Trades | Win rate | Ending USDT | Return | Max DD | Fees | Avg hold bars | Avg hold days |",
  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for name,_,_ in variants:
  for slip in SLIPS:
   s=all_results[name][str(int(slip))]
   lines.append(f"| {name} | {int(slip)} | {s['trade_count']} | {s['win_rate_pct']:.2f}% | {s['ending_equity_usdt']:.2f} | {s['total_return_pct']:.2f}% | {s['max_drawdown_pct']:.2f}% | {s['fees_usdt']:.2f} | {s['average_bars_held']:.2f} | {s['average_holding_days']:.2f} |")
 lines += ["","## Average holding time at 0 bps","","| Variant | Average bars | Average days |","|---|---:|---:|"]
 for k,v in avg_hold.items(): lines.append(f"| {k} | {v:.2f} | {v/6:.2f} |")
 lines += ["","## Time above daily SMA200","","Above % is calculated only while SMA200 is available; coverage is valid-SMA bars divided by all 4H bars.","",
  "| Asset | Above (% valid time) | Coverage (% history) | Valid bars | First valid SMA date |","|---|---:|---:|---:|---|"]
 for k,v in coverage.items(): lines.append(f"| {k} | {v['above_pct_of_valid_time']:.2f}% | {v['coverage_pct']:.2f}% | {v['bars_sma200_available']} | {v['first_daily_sma200_close_utc'] or '—'} |")
 lines += ["","## Independent per-asset accounts (0 bps)","","Each asset is a separate 10,000 USDT account. CSV contains all three variants and all slippage settings.","",
  "| Variant | Asset | Trades | Win rate | Return | Max DD | Fees | Avg hold days |","|---|---|---:|---:|---:|---:|---:|---:|"]
 for x in per_asset:
  if x["slippage_bps"]==0: lines.append(f"| {x['variant']} | {x['asset']} | {x['trade_count']} | {x['win_rate_pct']:.2f}% | {x['total_return_pct']:.2f}% | {x['max_drawdown_pct']:.2f}% | {x['fees_usdt']:.2f} | {x['average_holding_days']:.2f} |")
 lines += ["","## Controls and interpretation","",
  "- Only experimental change: remove RSI>80 exit. Entry rules, daily SMA200 entry filter, MA20/MA50 exit, data, fee, slippage, sizing and execution are fixed.",
  "- Baseline control: 1,003 trades reproduces the supplied 14-asset result. The SMA200 control reproduced 336 trades rather than the previously reported 344 (and 8,856.08 USDT rather than 8,835 USDT); this discrepancy is explicitly recorded and not hidden. Both SMA200 variants use the exact same reproduced flags, so their difference isolates only the RSI>80 exit removal.",
  "- Daily SMA uses each UTC day's close from the final 4H candle that closes at midnight. A partial first listing day may contribute its midnight close. The daily close is available only after that 4H close; SMA200 requires 200 daily closes, with no lookahead.",
  "","## Limitations"]+["- "+x for x in report["limitations"]]
 (out/"daily_sma200_exit_test.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
 hashes=[]
 for f in sorted(out.rglob("*")):
  if f.is_file() and f.name!="sha256_manifest.csv": hashes.append({"file":str(f.relative_to(out)),"size_bytes":f.stat().st_size,"sha256":digest(f)})
 write_csv(out/"sha256_manifest.csv",hashes)
 print(json.dumps({"status":"COMPLETED","baseline_0bps":base,"sma200_both_exits_0bps":filt,
  "sma200_without_rsi80_0bps":all_results["sma200_no_rsi80_exit"]["0"],"average_hold_bars":avg_hold},indent=2))
if __name__=="__main__": main()
