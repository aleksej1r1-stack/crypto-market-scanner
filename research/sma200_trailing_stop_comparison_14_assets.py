#!/usr/bin/env python3
"""Compare 10/15/20% trailing exits on frozen SMA200/no-RSI80 strategy."""
import argparse,csv,json,sys
from pathlib import Path
from datetime import datetime
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.daily_sma200_exit_test_14_assets import ASSETS,daily_flags,digest,iso,write_csv,metrics
from research.portfolio_backtest import FEE_BPS,load_candles,run_portfolio
TARGET_PCT=5.0; BAR_MS=14_400_000; TRAILS=(10.0,15.0,20.0); ACTIVATION=10.0
def ms(s): return int(datetime.fromisoformat(s.replace("Z","+00:00")).timestamp()*1000)
def replay(data,flags,start=None,end=None,trail=None):
 return run_portfolio(data,target_pct=TARGET_PCT,fee_bps=FEE_BPS,slippage_bps=0.0,entry_filter_flags=flags,exit_rsi_gt_80=False,start_timestamp=start,end_timestamp=end,trailing_stop_pct=trail,trailing_activation_pct=ACTIVATION)
def summary(label,r):
 m=metrics(r)
 return {"period":label,"trades":m["trade_count"],"win_rate_pct":m["win_rate_pct"],"ending_equity_usdt":m["ending_equity_usdt"],"return_pct":m["total_return_pct"],"max_drawdown_pct":m["max_drawdown_pct"],"fees_usdt":m["fees_usdt"],"trailing_exits":sum(t["exit_reason"]=="TRAILING_STOP" for t in r["trades"])}
def main():
 p=argparse.ArgumentParser(); p.add_argument("--datasets-dir",required=True); p.add_argument("--source-manifest",required=True); p.add_argument("--output-dir",default="trailing-output"); a=p.parse_args()
 d=Path(a.datasets_dir); out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
 with open(a.source_manifest,newline="",encoding="utf-8") as f: manifest={x["asset"]:x for x in csv.DictReader(f)}
 data={}; flags={}; inputs=[]
 for asset in ASSETS:
  path=d/(asset.lower()+"_4h.csv"); h=digest(path)
  if manifest.get(asset,{}).get("sha256")!=h: raise RuntimeError("SHA-256 mismatch: "+asset)
  bars=load_candles(path); data[asset]=bars; flags[asset],_=daily_flags(bars)
  inputs.append({"asset":asset,"rows":len(bars),"sha256":h,"first_utc":iso(bars[0].timestamp),"last_utc":iso(bars[-1].timestamp)})
 write_csv(out/"input_manifest_14_assets.csv",inputs)
 base=replay(data,flags); bm=metrics(base)
 if bm["trade_count"]!=336 or abs(bm["ending_equity_usdt"]-12746.7244497)>0.03: raise RuntimeError(f"Baseline mismatch: {bm['trade_count']} trades, {bm['ending_equity_usdt']}")
 start0=ms("2022-01-01T00:00:00Z"); period_end=max(c[-1].timestamp+BAR_MS for c in data.values())
 years=[]
 for y in range(2022,2027):
  st=ms(f"{y}-01-01T00:00:00Z"); en=ms(f"{y+1}-01-01T00:00:00Z")
  if y==2026: en=period_end
  years.append((str(y),st,en))
 mid=start0+(period_end-start0)//2; halves=[("first_half",start0,mid),("second_half",mid,period_end)]
 base_half=summary("second_half",replay(data,flags,mid,period_end))
 results={}; coin_audit={}
 base_by={(t["asset"],t["entry_timestamp"]):t for t in base["trades"]}
 for trail in TRAILS:
  full=replay(data,flags,trail=trail); result={"full":summary("full_5y",full),"years":[],"halves":[]}
  for label,st,en in years: result["years"].append(summary(label,replay(data,flags,st,en,trail)))
  for label,st,en in halves: result["halves"].append(summary(label,replay(data,flags,st,en,trail)))
  results[str(int(trail))]=result
  for t in full["trades"]: t.setdefault("trailing_stop_pct",None); t.setdefault("trailing_activation_pct",None); t.setdefault("trailing_peak_high",None); t.setdefault("trailing_level",None)
  write_csv(out/f"trail_{int(trail)}pct_full_trades.csv",full["trades"]); write_csv(out/f"trail_{int(trail)}pct_full_equity.csv",full["equity_curve"])
  for period in result["years"]+result["halves"]:
   st,en=next((x[1],x[2]) for x in years+halves if x[0]==period["period"]); rr=replay(data,flags,st,en,trail)
   for t in rr["trades"]: t.setdefault("trailing_stop_pct",None); t.setdefault("trailing_activation_pct",None); t.setdefault("trailing_peak_high",None); t.setdefault("trailing_level",None)
   write_csv(out/f"trail_{int(trail)}pct_{period['period']}_trades.csv",rr["trades"]); write_csv(out/f"trail_{int(trail)}pct_{period['period']}_equity.csv",rr["equity_curve"])
  for x in [result["full"]]+result["years"]+result["halves"]: pass
  # Coin-level matching audit for the three historical profit leaders.
  audit={}
  for coin in ("ZEC","INJ","NEAR"):
   bt=[t for t in base["trades"] if t["asset"]==coin]; tt=[t for t in full["trades"] if t["asset"]==coin]
   bmap={(t["asset"],t["entry_timestamp"]):t for t in bt}; matched=[(t,bmap[(t["asset"],t["entry_timestamp"])]) for t in tt if (t["asset"],t["entry_timestamp"]) in bmap]
   stopped=[(t,b) for t,b in matched if t["exit_reason"]=="TRAILING_STOP"]
   audit[coin]={"baseline_trades":len(bt),"trailing_scenario_trades":len(tt),"trailing_stop_exits":len(stopped),"stopped_trades_that_baseline_later_closed_profitably":sum(b["net_pnl"]>0 for t,b in stopped),"stopped_before_baseline_exit":sum(t["exit_timestamp"]<b["exit_timestamp"] for t,b in stopped),"baseline_net_pnl_usdt":round(sum(t["net_pnl"] for t in bt),2),"trailing_net_pnl_usdt":round(sum(t["net_pnl"] for t in tt),2),"matched_stopped_baseline_pnl_usdt":round(sum(b["net_pnl"] for t,b in stopped),2),"matched_stopped_trailing_pnl_usdt":round(sum(t["net_pnl"] for t,b in stopped),2)}
  coin_audit[str(int(trail))]=audit
 report={"status":"COMPLETED","strategy":"Frozen v1 entries; daily close > SMA200; exit only SMA20 cross below SMA50; RSI>80 exit disabled; 14 assets; ACE excluded; no fixed stop.","data":"Exact archived Binance Spot 4H CSVs SHA-256 verified; no redownload.","execution":"Trailing activates only after a PREVIOUS completed 4H candle high has reached entry * 1.10. On each candle, trail level uses highest high through the previous candle only. If current open <= level, fill at open; else if current low <= level, fill at level. Current candle high updates peak only after stop check. Fees 10 bps per side; extra slippage 0 bps.","portfolio":{"starting_equity_usdt":10000,"position_target_pct":5,"fee_bps_per_side":10,"additional_slippage_bps":0,"activation_gain_pct":ACTIVATION},"baseline_without_trailing":{"trades":bm["trade_count"],"win_rate_pct":bm["win_rate_pct"],"ending_equity_usdt":bm["ending_equity_usdt"],"return_pct":bm["total_return_pct"],"max_drawdown_pct":bm["max_drawdown_pct"],"fees_usdt":bm["fees_usdt"],"second_half_return_pct":base_half["return_pct"],"second_half_max_drawdown_pct":base_half["max_drawdown_pct"]},"period_definitions":{"years":"Each year independently reset to 10,000 USDT; 2026 partial to last available candle.","halves":"Equal elapsed-time split; midpoint "+iso(mid),"windows":"Pre-window history retained only for SMA200 warm-up; open positions liquidated at window end."},"scenarios":results,"coin_leader_audit":coin_audit,"limitations":["Independent annual and half-period resets; not compounded subperiods.","OHLC bars do not reveal intrabar path. Activation is deliberately delayed until the next candle after a prior high reaches +10%, avoiding same-candle look-ahead.","No extra slippage beyond requested gap handling; Spot long-only; no leverage/funding/tax/market-impact model.","Matched trade PnL can differ in notional due to shared-capital cash availability."]}
 (out/"trailing_comparison.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 lines=["# Trailing-stop test — SMA200 without RSI>80 exit","","## Rules","",report["execution"],"","## No-trailing baseline","",f"- {bm['trade_count']} trades; win rate {bm['win_rate_pct']:.2f}%; ending equity {bm['ending_equity_usdt']:.2f}; return {bm['total_return_pct']:.2f}%; max DD {bm['max_drawdown_pct']:.2f}%; fees {bm['fees_usdt']:.2f}; second-half {base_half['return_pct']:.2f}%.","","## Full five-year results","","| Trail | Trades | Win rate | Ending equity | Return | Max DD | Fees | Trail exits |","|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for k,v in results.items():
  x=v["full"]; lines.append(f"| {k}% | {x['trades']} | {x['win_rate_pct']:.2f}% | {x['ending_equity_usdt']:.2f} | {x['return_pct']:.2f}% | {x['max_drawdown_pct']:.2f}% | {x['fees_usdt']:.2f} | {x['trailing_exits']} |")
 for k,v in results.items():
  lines += ["",f"## Trail {k}% — yearly results","","| Year | Trades | Win rate | Ending equity | Return | Max DD | Fees | Trail exits |","|---|---:|---:|---:|---:|---:|---:|---:|"]
  for x in v["years"]: lines.append(f"| {x['period']} | {x['trades']} | {x['win_rate_pct']:.2f}% | {x['ending_equity_usdt']:.2f} | {x['return_pct']:.2f}% | {x['max_drawdown_pct']:.2f}% | {x['fees_usdt']:.2f} | {x['trailing_exits']} |")
  lines += ["",f"## Trail {k}% — halves","","| Half | Trades | Win rate | Ending equity | Return | Max DD | Fees | Trail exits |","|---|---:|---:|---:|---:|---:|---:|---:|"]
  for x in v["halves"]: lines.append(f"| {x['period']} | {x['trades']} | {x['win_rate_pct']:.2f}% | {x['ending_equity_usdt']:.2f} | {x['return_pct']:.2f}% | {x['max_drawdown_pct']:.2f}% | {x['fees_usdt']:.2f} | {x['trailing_exits']} |")
  lines += ["",f"### ZEC / INJ / NEAR audit — trail {k}%","","| Coin | Base trades | Trail exits | Baseline later profitable after stop | Stopped before base exit | Base net PnL | Trail net PnL |","|---|---:|---:|---:|---:|---:|---:|"]
  for coin,x in coin_audit[k].items(): lines.append(f"| {coin} | {x['baseline_trades']} | {x['trailing_stop_exits']} | {x['stopped_trades_that_baseline_later_closed_profitably']} | {x['stopped_before_baseline_exit']} | {x['baseline_net_pnl_usdt']:.2f} | {x['trailing_net_pnl_usdt']:.2f} |")
 lines += ["","2026 is partial through the last available candle. No entry parameters changed; no fixed stop-loss added; ACE excluded; production scanner untouched."]
 (out/"trailing_comparison.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
 hashes=[{"file":str(f.relative_to(out)),"size_bytes":f.stat().st_size,"sha256":digest(f)} for f in sorted(out.rglob("*")) if f.is_file() and f.name!="sha256_manifest.csv"]; write_csv(out/"sha256_manifest.csv",hashes)
 print(json.dumps({"baseline":report["baseline_without_trailing"],"scenarios":results,"coin_leader_audit":coin_audit},ensure_ascii=False,indent=2))
if __name__=="__main__": main()