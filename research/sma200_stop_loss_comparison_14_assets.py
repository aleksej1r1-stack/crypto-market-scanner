#!/usr/bin/env python3
"""Compare 8/10/12% intrabar stops on frozen SMA200/no-RSI80 strategy."""
import argparse,csv,json,sys
from pathlib import Path
from datetime import datetime
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.daily_sma200_exit_test_14_assets import ASSETS,daily_flags,digest,iso,write_csv,metrics
from research.portfolio_backtest import FEE_BPS,INITIAL_EQUITY,load_candles,run_portfolio
TARGET_PCT=5.0
BAR_MS=14_400_000
STOPS=(8.0,10.0,12.0)

def ms(s): return int(datetime.fromisoformat(s.replace("Z","+00:00")).timestamp()*1000)
def replay(data,flags,start=None,end=None,stop=None):
 return run_portfolio(data,target_pct=TARGET_PCT,fee_bps=FEE_BPS,slippage_bps=0.0,
  entry_filter_flags=flags,exit_rsi_gt_80=False,start_timestamp=start,end_timestamp=end,stop_loss_pct=stop)
def summarize(label,r):
 m=metrics(r)
 return {"period":label,"trades":m["trade_count"],"win_rate_pct":m["win_rate_pct"],
  "ending_equity_usdt":m["ending_equity_usdt"],"return_pct":m["total_return_pct"],
  "max_drawdown_pct":m["max_drawdown_pct"],"fees_usdt":m["fees_usdt"],
  "stop_loss_trades":sum(t["exit_reason"]=="STOP_LOSS" for t in r["trades"]),
  "profit_factor":m["profit_factor"],"trade_ledger":r["trades"],"equity_curve":r["equity_curve"]}
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--datasets-dir",required=True); p.add_argument("--source-manifest",required=True); p.add_argument("--output-dir",default="stop-loss-output")
 a=p.parse_args(); d=Path(a.datasets_dir); out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
 with open(a.source_manifest,newline="",encoding="utf-8") as f: manifest={x["asset"]:x for x in csv.DictReader(f)}
 data={}; flags={}; inputs=[]
 for asset in ASSETS:
  path=d/(asset.lower()+"_4h.csv"); h=digest(path)
  if manifest.get(asset,{}).get("sha256")!=h: raise RuntimeError("SHA-256 mismatch: "+asset)
  bars=load_candles(path); data[asset]=bars; flags[asset],_=daily_flags(bars)
  inputs.append({"asset":asset,"rows":len(bars),"sha256":h,"first_utc":iso(bars[0].timestamp),"last_utc":iso(bars[-1].timestamp)})
 write_csv(out/"input_manifest_14_assets.csv",inputs)
 base=replay(data,flags)
 bm=metrics(base)
 if bm["trade_count"]!=336 or abs(bm["ending_equity_usdt"]-12746.7244497)>0.03:
  raise RuntimeError(f"Baseline mismatch: {bm['trade_count']} trades, {bm['ending_equity_usdt']}")
 years=[]; start0=ms("2022-01-01T00:00:00Z"); period_end=max(c[-1].timestamp+BAR_MS for c in data.values())
 for y in range(2022,2027):
  st=ms(f"{y}-01-01T00:00:00Z"); en=ms(f"{y+1}-01-01T00:00:00Z")
  if y==2026: en=period_end
  years.append((str(y),st,en))
 mid=start0+(period_end-start0)//2
 halves=[("first_half",start0,mid),("second_half",mid,period_end)]
 results={}
 for stop in STOPS:
  full=replay(data,flags,stop=stop); result={"full":summarize("full_5y",full),"years":[],"halves":[]}
  for label,st,en in years: result["years"].append(summarize(label,replay(data,flags,st,en,stop)))
  for label,st,en in halves: result["halves"].append(summarize(label,replay(data,flags,st,en,stop)))
  result["stop_loss_pct"]=stop
  results[str(int(stop))]=result
  # Detailed trade and equity ledgers for reproducibility
  for label,r in [("full",full)]:
   for trade in r["trades"]: trade.setdefault("stop_loss_pct",None)
   write_csv(out/f"stop_{int(stop)}pct_{label}_trades.csv",r["trades"])
   write_csv(out/f"stop_{int(stop)}pct_{label}_equity.csv",r["equity_curve"])
  for period in result["years"]+result["halves"]:
   st,en=(next((x[1],x[2]) for x in years+halves if x[0]==period["period"]))
   rr=replay(data,flags,st,en,stop)
   for trade in rr["trades"]: trade.setdefault("stop_loss_pct",None)
   write_csv(out/f"stop_{int(stop)}pct_{period['period']}_trades.csv",rr["trades"])
   write_csv(out/f"stop_{int(stop)}pct_{period['period']}_equity.csv",rr["equity_curve"])
  for x in [result["full"]]+result["years"]+result["halves"]: x.pop("trade_ledger",None); x.pop("equity_curve",None)
 report={"status":"COMPLETED","strategy":"Frozen v1 entry; daily close > SMA200 entry filter; exit only SMA20 cross below SMA50; RSI>80 exit disabled; 14 assets; ACE excluded.",
 "data":"Exact existing archived Binance Spot 4H CSVs, SHA-256 verified; no redownload.",
 "execution":"Signal close fills next 4H open. Stop active from entry candle: if 4H open <= stop, fill at open; else if 4H low <= stop, fill at stop. Fees 10 bps each side; extra slippage 0 bps.",
 "portfolio":{"starting_equity_usdt":10000,"position_target_pct":5,"fee_bps_per_side":10,"additional_slippage_bps":0},
 "baseline_without_stop":{"trades":bm["trade_count"],"win_rate_pct":bm["win_rate_pct"],"ending_equity_usdt":bm["ending_equity_usdt"],"return_pct":bm["total_return_pct"],"max_drawdown_pct":bm["max_drawdown_pct"],"fees_usdt":bm["fees_usdt"],
 "second_half_return_pct":summarize("second_half",replay(data,flags,mid,period_end))["return_pct"]},
 "period_definitions":{"years":"Each year independently reset to 10,000 USDT; 2026 partial to last available candle.","halves":"Equal elapsed-time split; midpoint "+iso(mid),"windows":"Full preceding candle history retained only for indicator/SMA200 warm-up; any open position force-liquidated at window end."},
 "scenarios":results,
 "limitations":["Independent annual and half-period resets; not compounded subperiods.","Stop is checked against OHLC 4H bars; intrabar path is unknown. Gap-through exits at open, otherwise at stop, per requested conservative rule.","No added slippage beyond the requested gap rule; spot long-only; no leverage/funding/tax/market-impact model."]}
 (out/"stop_loss_comparison.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 lines=["# Stop-loss test — SMA200 without RSI>80 exit","",report["strategy"],"",report["execution"],"",
 "## No-stop baseline","",f"- {bm['trade_count']} trades; win rate {bm['win_rate_pct']:.2f}%; ending equity {bm['ending_equity_usdt']:.2f}; return {bm['total_return_pct']:.2f}%; max DD {bm['max_drawdown_pct']:.2f}%; fees {bm['fees_usdt']:.2f}.",
 "","## Full five-year results","", "| Stop | Trades | Win rate | Ending equity | Return | Max DD | Fees | Stop exits |","|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for k,v in results.items():
  x=v["full"]; lines.append(f"| -{k}% | {x['trades']} | {x['win_rate_pct']:.2f}% | {x['ending_equity_usdt']:.2f} | {x['return_pct']:.2f}% | {x['max_drawdown_pct']:.2f}% | {x['fees_usdt']:.2f} | {x['stop_loss_trades']} |")
 for k,v in results.items():
  lines += ["",f"## Stop -{k}% — yearly results","", "| Year | Trades | Win rate | Ending equity | Return | Max DD | Fees | Stop exits |","|---|---:|---:|---:|---:|---:|---:|---:|"]
  for x in v["years"]: lines.append(f"| {x['period']} | {x['trades']} | {x['win_rate_pct']:.2f}% | {x['ending_equity_usdt']:.2f} | {x['return_pct']:.2f}% | {x['max_drawdown_pct']:.2f}% | {x['fees_usdt']:.2f} | {x['stop_loss_trades']} |")
  lines += ["",f"## Stop -{k}% — halves","", "| Half | Trades | Win rate | Ending equity | Return | Max DD | Fees | Stop exits |","|---|---:|---:|---:|---:|---:|---:|---:|"]
  for x in v["halves"]: lines.append(f"| {x['period']} | {x['trades']} | {x['win_rate_pct']:.2f}% | {x['ending_equity_usdt']:.2f} | {x['return_pct']:.2f}% | {x['max_drawdown_pct']:.2f}% | {x['fees_usdt']:.2f} | {x['stop_loss_trades']} |")
 lines += ["","## Interpretation notes","",
 "Compare second-half return and drawdown directly with the no-stop baseline. A stop that reduces drawdown but materially worsens second-half return may simply crystallize temporary volatility. Annual windows and halves each start from a separate 10,000 USDT account.",
 "","2026 is partial through the last available candle. No parameters or entries were tuned; ACE excluded. Production scanner untouched."]
 (out/"stop_loss_comparison.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
 hashes=[{"file":str(f.relative_to(out)),"size_bytes":f.stat().st_size,"sha256":digest(f)} for f in sorted(out.rglob("*")) if f.is_file() and f.name!="sha256_manifest.csv"]
 write_csv(out/"sha256_manifest.csv",hashes)
 print(json.dumps({"baseline":report["baseline_without_stop"],"scenarios":{k:{"full":v["full"],"years":v["years"],"halves":v["halves"]} for k,v in results.items()}},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
