#!/usr/bin/env python3
"""BTC daily SMA200 regime filter on frozen 14-asset SMA200/no-RSI80 strategy."""
# Re-trigger after fixing cross-run artifact permissions in the workflow.
import argparse,csv,json,sys
from bisect import bisect_right
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.daily_sma200_exit_test_14_assets import ASSETS,BAR,DAY,daily_flags,digest,iso,write_csv,metrics
from research.portfolio_backtest import FEE_BPS,load_candles,run_portfolio,prepare_asset

TARGET_PCT=5.0
LEADERS=("ZEC","INJ","NEAR")
START= int(datetime.fromisoformat("2022-01-01T00:00:00+00:00").timestamp()*1000)
def ms(s): return int(datetime.fromisoformat(s.replace("Z","+00:00")).timestamp()*1000)
def stats(label,r):
 m=metrics(r)
 return {"period":label,"trades":m["trade_count"],"win_rate_pct":m["win_rate_pct"],
 "ending_equity_usdt":m["ending_equity_usdt"],"return_pct":m["total_return_pct"],
 "max_drawdown_pct":m["max_drawdown_pct"],"fees_usdt":m["fees_usdt"]}
def run(data,flags,start=None,end=None):
 return run_portfolio(data,target_pct=TARGET_PCT,fee_bps=FEE_BPS,slippage_bps=0.0,
  entry_filter_flags=flags,exit_rsi_gt_80=False,start_timestamp=start,end_timestamp=end)
def align_btc_flags(asset_bars,btc_timestamps,btc_flags):
 if len(btc_timestamps)!=len(btc_flags):
  raise ValueError("BTC timestamps and flags length mismatch")
 aligned=[]
 for bar in asset_bars:
  j=bisect_right(btc_timestamps,bar.timestamp)-1
  aligned.append(bool(j>=0 and btc_flags[j]))
 return aligned
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--datasets-dir",required=True); p.add_argument("--source-manifest",required=True)
 p.add_argument("--output-dir",default="btc-regime-output"); a=p.parse_args()
 root=Path(a.datasets_dir); out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
 with open(a.source_manifest,newline="",encoding="utf-8") as f: manifest={x["asset"]:x for x in csv.DictReader(f)}
 data={}; own_flags={}; btc_flags=None; inputs=[]
 for asset in ASSETS:
  path=root/(asset.lower()+"_4h.csv"); sha=digest(path)
  if manifest.get(asset,{}).get("sha256")!=sha: raise RuntimeError("Archived dataset SHA-256 mismatch: "+asset)
  bars=load_candles(path); data[asset]=bars
  own_flags[asset],_=daily_flags(bars)
  inputs.append({"asset":asset,"rows":len(bars),"first_utc":iso(bars[0].timestamp),"last_utc":iso(bars[-1].timestamp),"sha256":sha})
  if asset=="BTC": btc_flags=own_flags[asset]
 if btc_flags is None: raise RuntimeError("BTC dataset missing")
 # Align BTC regime flags by candle timestamp, never by array index.
 btc_bars=data["BTC"]
 btc_timestamps=[bar.timestamp for bar in btc_bars]
 combined={}
 for asset,bars in data.items():
  btc_aligned=align_btc_flags(bars,btc_timestamps,btc_flags)
  combined[asset]=[bool(own_flags[asset][i] and btc_aligned[i]) for i in range(len(bars))]
 raw_signals=allowed_signals=removed_signals=0
 per_asset_removed={}
 for asset,bars in data.items():
  entries,_=prepare_asset(bars,exit_rsi_gt_80=False)
  raw=sum(bool(e and own_flags[asset][i]) for i,e in enumerate(entries))
  allowed=sum(bool(e and combined[asset][i]) for i,e in enumerate(entries))
  per_asset_removed[asset]={"eligible_before_btc_filter":raw,"eligible_after_btc_filter":allowed,"removed":raw-allowed}
  raw_signals+=raw; allowed_signals+=allowed; removed_signals+=raw-allowed
 write_csv(out/"input_manifest_14_assets.csv",inputs)
 baseline_flags=own_flags
 base=run(data,baseline_flags)
 bm=metrics(base)
 if bm["trade_count"]!=336 or abs(bm["ending_equity_usdt"]-12746.7244497)>0.03:
  raise RuntimeError(f"Frozen baseline reproduction failed: {bm['trade_count']} trades / {bm['ending_equity_usdt']}")
 filtered=run(data,combined); fm=metrics(filtered)
 if fm["trade_count"]!=allowed_signals:
  raise RuntimeError(f"Signal/trade reconciliation failed: {fm['trade_count']} trades vs {allowed_signals} eligible entries")
 period_end=max(c[-1].timestamp+BAR for c in data.values())
 years=[]
 for y in range(2022,2027):
  st=ms(f"{y}-01-01T00:00:00Z"); en=ms(f"{y+1}-01-01T00:00:00Z")
  if y==2026: en=period_end
  years.append((str(y),st,en))
 mid=START+(period_end-START)//2
 halves=[("first_half",START,mid),("second_half",mid,period_end)]
 yearly={"baseline":[],"btc_filter":[]}; half_results={"baseline":[],"btc_filter":[]}
 for label,st,en in years:
  yearly["baseline"].append(stats(label,run(data,baseline_flags,st,en)))
  yearly["btc_filter"].append(stats(label,run(data,combined,st,en)))
 for label,st,en in halves:
  half_results["baseline"].append(stats(label,run(data,baseline_flags,st,en)))
  half_results["btc_filter"].append(stats(label,run(data,combined,st,en)))
 # Coin PnL from shared portfolio; remove three leaders and replay the remaining 11 assets.
 coin_pnl={}
 for coin in LEADERS:
  trades=[t for t in filtered["trades"] if t["asset"]==coin]
  base_trades=[t for t in base["trades"] if t["asset"]==coin]
  coin_pnl[coin]={"trades":len(trades),"net_pnl_usdt":round(sum(t["net_pnl"] for t in trades),2),
   "baseline_trades":len(base_trades),"baseline_net_pnl_usdt":round(sum(t["net_pnl"] for t in base_trades),2)}
 reduced_data={k:v for k,v in data.items() if k not in LEADERS}
 reduced_flags={k:v for k,v in combined.items() if k not in LEADERS}
 reduced=run(reduced_data,reduced_flags); reduced_metrics=metrics(reduced)
 reduced_base=run({k:v for k,v in data.items() if k not in LEADERS},
  {k:v for k,v in baseline_flags.items() if k not in LEADERS})
 reduced_base_metrics=metrics(reduced_base)
 # BTC time share: only timestamps for which a valid daily SMA200 exists.
 _,btc_coverage=daily_flags(data["BTC"])
 report={"status":"COMPLETED","universe":ASSETS,"excluded_asset":"ACE",
  "rules":"Frozen v1 entry; own asset daily close>SMA200; additionally BTC daily close>SMA200 at signal time; exit only MA20 cross below MA50; RSI>80 disabled; no fixed stop or trailing stop.",
  "btc_filter":"BTC daily closes are constructed only from the final 4H candle of each complete UTC day. SMA200 uses 200 completed daily closes. At a 4H signal close, use the latest BTC daily close whose timestamp is <= that signal close; no unfinished daily candle and no look-ahead.",
  "data":"Exact archived Binance Spot 4H data; SHA-256 verified against original manifest; no redownload.",
  "settings":{"initial_equity_usdt":10000,"position_target_pct":TARGET_PCT,"fee_bps_per_side":FEE_BPS,"additional_slippage_bps":0},
  "baseline":stats("full_5y",base),"btc_filter_result":stats("full_5y",filtered),
  "signals":{"eligible_before_btc_filter":raw_signals,"eligible_after_btc_filter":allowed_signals,"removed_by_btc_filter":removed_signals,
   "removed_pct":removed_signals/raw_signals*100 if raw_signals else 0,"by_asset":per_asset_removed},
  "yearly":{"baseline":yearly["baseline"],"btc_filter":yearly["btc_filter"]},
  "halves":{"baseline":half_results["baseline"],"btc_filter":half_results["btc_filter"],"midpoint_utc":iso(mid)},
  "btc_time_above_sma200":{"above_pct_of_valid_time":btc_coverage["above_pct_of_valid_time"],
   "coverage_pct_of_full_4h_history":btc_coverage["coverage_pct"],"valid_4h_bars":btc_coverage["bars_sma200_available"],
   "above_4h_bars":btc_coverage["above_bars"],"first_valid_daily_sma200_close_utc":btc_coverage["first_daily_sma200_close_utc"]},
  "leader_coins":coin_pnl,
  "without_ZEC_INJ_NEAR":{"baseline":stats("full_5y",reduced_base),"btc_filter":stats("full_5y",reduced)},
  "period_definitions":{"years":"Independent account reset to 10,000 USDT each year; 2026 partial to last available candle.",
   "halves":"Equal elapsed-time split; same midpoint for both variants."},
  "limitations":["Portfolio is shared-capital, long-only Spot; simultaneous entries pro-rata.",
   "Each yearly and half-period replay is independently reset; positions are liquidated at window end.",
   "BTC filter time share is calculated only where BTC daily SMA200 is available, not during the initial 200-day warm-up.",
   "No taxes, market impact, funding, leverage, or partial-fill model."]}
 (out/"btc_regime_comparison.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 lines=["# BTC daily SMA200 regime filter — 14 assets, no RSI>80 exit","","## Rules","",report["btc_filter"],"",
 "## Full five-year comparison","","| Metric | Baseline | BTC filter |","|---|---:|---:|"]
 for key,label in [("trades","Trades"),("win_rate_pct","Win rate"),("ending_equity_usdt","Ending equity (USDT)"),("return_pct","Return"),("max_drawdown_pct","Max drawdown"),("fees_usdt","Fees (USDT)")]:
  x=report["baseline"][key]; y=report["btc_filter_result"][key]
  fmt=lambda z: f"{z:.2f}%" if key in ("win_rate_pct","return_pct","max_drawdown_pct") else (str(z) if key=="trades" else f"{z:.2f}")
  lines.append(f"| {label} | {fmt(x)} | {fmt(y)} |")
 lines += ["",f"BTC filter removed **{removed_signals} of {raw_signals}** otherwise eligible entry signals ({report['signals']['removed_pct']:.2f}%).",
 "","## Yearly results (each year starts with 10,000 USDT)","","| Year | Variant | Trades | Win rate | Ending USDT | Return | Max DD | Fees |","|---|---|---:|---:|---:|---:|---:|---:|"]
 for v in ("baseline","btc_filter"):
  for x in yearly[v]: lines.append(f"| {x['period']} | {v} | {x['trades']} | {x['win_rate_pct']:.2f}% | {x['ending_equity_usdt']:.2f} | {x['return_pct']:.2f}% | {x['max_drawdown_pct']:.2f}% | {x['fees_usdt']:.2f} |")
 lines += ["","## First and second halves","","| Half | Variant | Trades | Win rate | Ending USDT | Return | Max DD | Fees |","|---|---|---:|---:|---:|---:|---:|---:|"]
 for v in ("baseline","btc_filter"):
  for x in half_results[v]: lines.append(f"| {x['period']} | {v} | {x['trades']} | {x['win_rate_pct']:.2f}% | {x['ending_equity_usdt']:.2f} | {x['return_pct']:.2f}% | {x['max_drawdown_pct']:.2f}% | {x['fees_usdt']:.2f} |")
 lines += ["","## ZEC, INJ, NEAR contribution","","| Coin | BTC-filter trades | BTC-filter net PnL | Baseline trades | Baseline net PnL |","|---|---:|---:|---:|---:|"]
 for coin,x in coin_pnl.items(): lines.append(f"| {coin} | {x['trades']} | {x['net_pnl_usdt']:.2f} | {x['baseline_trades']} | {x['baseline_net_pnl_usdt']:.2f} |")
 for v,x in [("Baseline",reduced_base_metrics),("BTC filter",reduced_metrics)]:
  lines.append(f"- **{v}, without ZEC/INJ/NEAR:** {x['trade_count']} trades; {x['total_return_pct']:.2f}% return; max DD {x['max_drawdown_pct']:.2f}%; ending {x['ending_equity_usdt']:.2f} USDT; fees {x['fees_usdt']:.2f} USDT.")
 lines += ["","## BTC time above daily SMA200",f"- **{btc_coverage['above_pct_of_valid_time']:.2f}%** of the time for which BTC daily SMA200 is available.",
 f"- SMA200 coverage: {btc_coverage['coverage_pct']:.2f}% of the full 4H history; first valid daily close: {btc_coverage['first_daily_sma200_close_utc']}.",
 "","## Per-asset entry signals removed","","| Asset | Before BTC filter | After BTC filter | Removed |","|---|---:|---:|---:|"]
 for coin,x in per_asset_removed.items(): lines.append(f"| {coin} | {x['eligible_before_btc_filter']} | {x['eligible_after_btc_filter']} | {x['removed']} |")
 lines += ["","## Conclusion","", "The decision is based primarily on whether the BTC filter improves second-half return and the 11-asset result excluding ZEC/INJ/NEAR, not merely on fewer trades.","",
 "2026 is partial through the last available archived candle. Research only; production scanner unchanged."]
 (out/"btc_regime_comparison.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
 hashes=[{"file":str(f.relative_to(out)),"size_bytes":f.stat().st_size,"sha256":digest(f)} for f in sorted(out.rglob("*")) if f.is_file() and f.name!="sha256_manifest.csv"]
 write_csv(out/"sha256_manifest.csv",hashes)
 print(json.dumps({"baseline":report["baseline"],"btc_filter":report["btc_filter_result"],"signals":report["signals"],
  "yearly":report["yearly"],"halves":report["halves"],"btc_time":report["btc_time_above_sma200"],
  "leaders":coin_pnl,"without_leaders":report["without_ZEC_INJ_NEAR"]},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
