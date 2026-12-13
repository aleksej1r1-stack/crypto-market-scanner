#!/usr/bin/env python3
"""Robustness by calendar year/half and top-coin concentration for SMA200/no-RSI80."""
import argparse,csv,hashlib,json,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.daily_sma200_exit_test_14_assets import ASSETS,daily_flags,digest,iso,write_csv,metrics
from research.portfolio_backtest import FEE_BPS,INITIAL_EQUITY,load_candles,run_portfolio

STRATEGY="Daily close > SMA200 entry filter; v1 entry unchanged; exit only on SMA20 cross below SMA50; RSI>80 exit disabled"
TOP3=["ZEC","INJ","NEAR"]
SLIPPAGE=0.0
TARGET_PCT=5.0
BAR_MS=14_400_000

def ms(s):
 return int(datetime.fromisoformat(s.replace("Z","+00:00")).timestamp()*1000)
def window_run(data,flags,start,end):
 return run_portfolio(data,target_pct=TARGET_PCT,fee_bps=FEE_BPS,slippage_bps=SLIPPAGE,
  entry_filter_flags=flags,exit_rsi_gt_80=False,start_timestamp=start,end_timestamp=end)
def period_summary(label,data,flags,start,end):
 r=window_run(data,flags,start,end)
 s=metrics(r)
 return {"period":label,"start_utc":iso(start),"end_exclusive_utc":iso(end),
  "trade_count":s["trade_count"],"win_rate_pct":s["win_rate_pct"],
  "ending_equity_usdt":s["ending_equity_usdt"],"return_pct":s["total_return_pct"],
  "max_drawdown_pct":s["max_drawdown_pct"],"fees_usdt":s["fees_usdt"],
  "profit_factor":s["profit_factor"],"average_holding_days":s["average_holding_days"],
  "net_pnl_usdt":s["ending_equity_usdt"]-INITIAL_EQUITY,
  "trade_ledger":r["trades"],"equity_curve":r["equity_curve"]}

def main():
 p=argparse.ArgumentParser()
 p.add_argument("--datasets-dir",required=True); p.add_argument("--source-manifest",required=True)
 p.add_argument("--output-dir",default="sma200-stability-output")
 a=p.parse_args(); d=Path(a.datasets_dir); out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
 with Path(a.source_manifest).open(newline="",encoding="utf-8") as f: manifest={x["asset"]:x for x in csv.DictReader(f)}
 data={}; flags={}; inputs=[]
 for asset in ASSETS:
  path=d/(asset.lower()+"_4h.csv")
  h=digest(path)
  if manifest.get(asset,{}).get("sha256")!=h: raise RuntimeError("Archived source SHA-256 mismatch: "+asset)
  bars=load_candles(path); data[asset]=bars
  flags[asset],_=daily_flags(bars)
  inputs.append({"asset":asset,"rows":len(bars),"first_utc":iso(bars[0].timestamp),
   "last_utc":iso(bars[-1].timestamp),"sha256":h})
 write_csv(out/"input_manifest_14_assets.csv",inputs)
 # Re-run the exact five-year reference before slicing any windows.
 full=run_portfolio(data,target_pct=TARGET_PCT,fee_bps=FEE_BPS,slippage_bps=SLIPPAGE,
  entry_filter_flags=flags,exit_rsi_gt_80=False)
 full_s=metrics(full)
 if full_s["trade_count"]!=336 or abs(full_s["ending_equity_usdt"]-12746.72)>0.02:
  raise RuntimeError(f"Full-period reference mismatch: trades={full_s['trade_count']}, equity={full_s['ending_equity_usdt']}")
 # Requested calendar years. 2021 history is retained only for indicator/SMA warm-up.
 years=[]
 for year in range(2022,2027):
  start=ms(f"{year}-01-01T00:00:00Z")
  end=ms(f"{year+1}-01-01T00:00:00Z")
  if year==2026:
   end=max(c[-1].timestamp+BAR_MS for c in data.values())
  years.append(period_summary(str(year),data,flags,start,end))
 # Exact equal-duration split of the observed requested 2022-2026 test span.
 period_start=ms("2022-01-01T00:00:00Z")
 period_end=max(c[-1].timestamp+BAR_MS for c in data.values())
 midpoint=period_start+(period_end-period_start)//2
 halves=[
  period_summary("first_half",data,flags,period_start,midpoint),
  period_summary("second_half",data,flags,midpoint,period_end)]
 # Top coin contributions from the same full-period shared-capital trade ledger.
 by_asset={x:{"trades":0,"net_pnl_usdt":0.0,"wins":0,"losses":0} for x in ASSETS}
 for t in full["trades"]:
  x=by_asset[t["asset"]]; x["trades"]+=1; x["net_pnl_usdt"]+=t["net_pnl"]
  x["wins"]+=int(t["net_pnl"]>0); x["losses"]+=int(t["net_pnl"]<0)
 total_profit=full_s["ending_equity_usdt"]-INITIAL_EQUITY
 top_pnl=sum(by_asset[x]["net_pnl_usdt"] for x in TOP3)
 top_contribution_pct=top_pnl/total_profit*100 if total_profit else None
 remaining={x:data[x] for x in ASSETS if x not in TOP3}
 remaining_flags={x:flags[x] for x in remaining}
 ex=run_portfolio(remaining,target_pct=TARGET_PCT,fee_bps=FEE_BPS,slippage_bps=SLIPPAGE,
  entry_filter_flags=remaining_flags,exit_rsi_gt_80=False)
 ex_s=metrics(ex)
 asset_rows=[]
 for x,v in by_asset.items():
  asset_rows.append({"asset":x,"trades":v["trades"],"net_pnl_usdt":round(v["net_pnl_usdt"],2),
   "share_of_total_net_profit_pct":v["net_pnl_usdt"]/total_profit*100 if total_profit else None,
   "wins":v["wins"],"losses":v["losses"]})
 write_csv(out/"coin_profit_contribution.csv",asset_rows)
 write_csv(out/"yearly_metrics.csv",[{k:v for k,v in x.items() if k not in ("trade_ledger","equity_curve")} for x in years])
 write_csv(out/"half_period_metrics.csv",[{k:v for k,v in x.items() if k not in ("trade_ledger","equity_curve")} for x in halves])
 for x in years+halves:
  safe=x["period"].lower()
  write_csv(out/"ledgers"/(safe+"_trades.csv"),x["trade_ledger"])
  write_csv(out/"equity"/(safe+"_equity.csv"),x["equity_curve"])
 report={
  "status":"COMPLETED","strategy":STRATEGY,"universe":ASSETS,"excluded_asset":"ACE",
  "input_source":"Exact 14 CSV files from existing archived Binance Spot 4H artifact; no new download",
  "input_integrity":"SHA-256 verified against original v1 data_manifest.csv",
  "settings":{"initial_equity_each_window_usdt":INITIAL_EQUITY,"target_position_pct":TARGET_PCT,
   "fee_bps_per_side":FEE_BPS,"additional_slippage_bps_per_side":SLIPPAGE,
   "signal_execution":"4H completed close; next 4H open fill",
   "indicator_warmup":"Full preceding candle history retained to calculate SMA20/SMA50/RSI14 and daily SMA200; each measured period starts with a flat independent 10,000 USDT account",
   "year_boundary":"Trades are generated only within the calendar window, with one pre-window 4H candle retained only to allow a signal immediately before the boundary to fill at the first in-window open; any open position is liquidated at the last available close inside the window.",
   "half_split": "Equal-duration split of 2022-01-01 through final available 4H candle close, midpoint "+iso(midpoint),
   "annual_period_end_2026":iso(period_end)},
  "full_period_reference":{"trade_count":full_s["trade_count"],"win_rate_pct":full_s["win_rate_pct"],
   "ending_equity_usdt":full_s["ending_equity_usdt"],"return_pct":full_s["total_return_pct"],
   "max_drawdown_pct":full_s["max_drawdown_pct"],"fees_usdt":full_s["fees_usdt"],
   "profit_factor":full_s["profit_factor"],"average_holding_days":full_s["average_holding_days"]},
  "calendar_years":[{k:v for k,v in x.items() if k not in ("trade_ledger","equity_curve")} for x in years],
  "halves":[{k:v for k,v in x.items() if k not in ("trade_ledger","equity_curve")} for x in halves],
  "coin_contribution":asset_rows,"top3_assets":TOP3,"top3_net_pnl_usdt":top_pnl,
  "top3_share_of_total_net_profit_pct":top_contribution_pct,
  "without_top3":{"assets_removed":TOP3,"remaining_assets":[x for x in ASSETS if x not in TOP3],
   "trade_count":ex_s["trade_count"],"win_rate_pct":ex_s["win_rate_pct"],
   "ending_equity_usdt":ex_s["ending_equity_usdt"],"return_pct":ex_s["total_return_pct"],
   "max_drawdown_pct":ex_s["max_drawdown_pct"],"fees_usdt":ex_s["fees_usdt"],
   "profit_factor":ex_s["profit_factor"]},
  "caveats":["Annual and half-period figures are independent reset-capital experiments, not compounded segments of one continuous account.",
   "All indicator and daily SMA200 values use only information available at each signal close; the full preceding history is retained for warm-up.",
   "Trade count/win rate include positions force-liquidated at the end of each measurement window.",
   "The 2026 window ends at the final available candle close and is therefore a partial calendar year.",
   "No strategy parameter or trading rule was optimized or changed. ACE remains excluded. Production scanner untouched."]}
 (out/"sma200_stability_analysis.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 lines=["# SMA200 without RSI>80 exit — stability by year and coin concentration","",
  "**Strategy frozen:** "+STRATEGY+".",
  "**Universe:** "+", ".join(ASSETS)+" (ACE excluded). **Inputs:** exact existing archived 4H CSVs, SHA-256 checked; no Binance re-download.",
  "**Each period:** independent 10,000 USDT starting capital; 5% target position; fee 10 bps per side; 0 additional slippage; shared-capital portfolio.","",
  "## Full-period reference check","",
  f"- Trades: {full_s['trade_count']}; win rate: {full_s['win_rate_pct']:.2f}%; ending equity: {full_s['ending_equity_usdt']:.2f} USDT; return: {full_s['total_return_pct']:.2f}%; max DD: {full_s['max_drawdown_pct']:.2f}%; fees: {full_s['fees_usdt']:.2f} USDT.",
  "","## Calendar-year results (fresh 10,000 USDT at each year's start)","",
  "| Year | Trades | Win rate | Ending equity | Return | Max DD | Fees |","|---|---:|---:|---:|---:|---:|---:|"]
 for x in years: lines.append(f"| {x['period']} | {x['trade_count']} | {x['win_rate_pct']:.2f}% | {x['ending_equity_usdt']:.2f} | {x['return_pct']:.2f}% | {x['max_drawdown_pct']:.2f}% | {x['fees_usdt']:.2f} |")
 lines += ["","## First and second half (equal elapsed time)","","| Half | Exact interval | Trades | Win rate | Ending equity | Return | Max DD |",
  "|---|---|---:|---:|---:|---:|---:|"]
 for x in halves: lines.append(f"| {x['period']} | {x['start_utc']} — {x['end_exclusive_utc']} | {x['trade_count']} | {x['win_rate_pct']:.2f}% | {x['ending_equity_usdt']:.2f} | {x['return_pct']:.2f}% | {x['max_drawdown_pct']:.2f}% |")
 lines += ["","## Contribution of ZEC, INJ and NEAR","","Contribution is each coin's net realized PnL in the full shared-capital portfolio divided by the portfolio's total net profit. A contribution above 100% means other coins offset part of the gains.","",
  f"- Combined ZEC + INJ + NEAR net PnL: **{top_pnl:.2f} USDT**.",
  f"- Share of total portfolio net profit: **{top_contribution_pct:.2f}%**.",
  "","| Asset | Trades | Net PnL | Share of total net profit | Wins | Losses |","|---|---:|---:|---:|---:|---:|"]
 for x in asset_rows: lines.append(f"| {x['asset']} | {x['trades']} | {x['net_pnl_usdt']:.2f} | {x['share_of_total_net_profit_pct']:.2f}% | {x['wins']} | {x['losses']} |")
 lines += ["","## Same strategy with ZEC, INJ and NEAR removed","","| Assets | Trades | Win rate | Ending equity | Return | Max DD | Fees |",
  "|---|---:|---:|---:|---:|---:|---:|",
  f"| Remaining 11 coins | {ex_s['trade_count']} | {ex_s['win_rate_pct']:.2f}% | {ex_s['ending_equity_usdt']:.2f} | {ex_s['total_return_pct']:.2f}% | {ex_s['max_drawdown_pct']:.2f}% | {ex_s['fees_usdt']:.2f} |",
  "","## Method and limitations","",
  "- The 2022-2026 yearly windows each start with a flat 10,000 USDT portfolio. Full historical candles before each window are used only to warm up indicators and daily SMA200.",
  "- Each window is run independently. Any open position is liquidated at the last available candle close in that window.",
  "- First/second half split is by equal elapsed time from 2022-01-01 to the final available candle close; the exact midpoint is reported above.",
  "- 2026 is partial through the last available candle. It must not be compared to a full calendar year without that caveat.",
  "- No parameters or strategy rules were changed; ACE remains excluded; no production files or live scanner behavior changed."]
 (out/"sma200_stability_analysis.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
 hashes=[]
 for f in sorted(out.rglob("*")):
  if f.is_file() and f.name!="sha256_manifest.csv": hashes.append({"file":str(f.relative_to(out)),"size_bytes":f.stat().st_size,"sha256":digest(f)})
 write_csv(out/"sha256_manifest.csv",hashes)
 print(json.dumps({"full_period":report["full_period_reference"],"years":report["calendar_years"],
  "halves":report["halves"],"top3_net_pnl":top_pnl,"top3_share_pct":top_contribution_pct,
  "without_top3":report["without_top3"]},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
