#!/usr/bin/env python3
"""Robustness checks for frozen SMA200+30d slope Variant A pullback entries."""
import argparse,csv,json,sys,hashlib
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.daily_sma200_exit_test_14_assets import ASSETS,BAR,daily_flags,digest,iso,write_csv,metrics
from research.sma200_slope_filter_14_assets import daily_sma_slope_flags
from research.portfolio_backtest import FEE_BPS,INITIAL_EQUITY,load_candles,run_portfolio
from research.backtest_v1 import rsi_wilder,sma_series

LEADERS=("ZEC","INJ","NEAR")
START=int(datetime(2022,1,1,tzinfo=timezone.utc).timestamp()*1000)
TARGET_PCT=5.0
BASE_RSI=(45.0,65.0)

def stats(label,r):
    m=metrics(r)
    return {"period":label,"trades":m["trade_count"],"win_rate_pct":m["win_rate_pct"],
      "ending_equity_usdt":m["ending_equity_usdt"],"return_pct":m["total_return_pct"],
      "max_drawdown_pct":m["max_drawdown_pct"],"fees_usdt":m["fees_usdt"]}

def run(data,filters,signals,slip=0.0,start=None,end=None):
    return run_portfolio(data,target_pct=TARGET_PCT,fee_bps=FEE_BPS,
      slippage_bps=slip,entry_filter_flags=filters,entry_signal_overrides=signals,
      exit_rsi_gt_80=False,start_timestamp=start,end_timestamp=end)

def make_pullback(bars,pullback_ma=20,rsi_range=BASE_RSI):
    closes=[x.close for x in bars]
    ma20=sma_series(closes,20); ma50=sma_series(closes,50)
    pull_ma=sma_series(closes,pullback_ma); rsi=rsi_wilder(closes,14)
    flags=[False]*len(bars)
    for i in range(1,len(bars)):
        flags[i]=(ma20[i] is not None and ma50[i] is not None and ma20[i]>ma50[i]
          and pull_ma[i-1] is not None and pull_ma[i] is not None
          and closes[i-1]<pull_ma[i-1] and closes[i]>pull_ma[i]
          and rsi[i] is not None and rsi_range[0]<=rsi[i]<=rsi_range[1])
    return flags

def summarize_variant(name,data,filters,signals,period_end,midpoint,slip=0.0):
    full=run(data,filters,signals,slip)
    second=stats("second_half",run(data,filters,signals,slip,midpoint,period_end))
    reduced_data={k:v for k,v in data.items() if k not in LEADERS}
    reduced_filters={k:v for k,v in filters.items() if k not in LEADERS}
    reduced_signals={k:v for k,v in signals.items() if k not in LEADERS}
    reduced=run(reduced_data,reduced_filters,reduced_signals,slip)
    return {"name":name,"full":stats("full_5y",full),"second_half":second,
      "without_ZEC_INJ_NEAR":stats("full_5y",reduced),"raw_signals":sum(sum(x) for x in signals.values()),
      "_result":full}

def coin_rows(result):
    rows=[]
    for coin,v in result["asset_results"].items():
        trades=[t for t in result["trades"] if t["asset"]==coin]
        pnl=sum(t["net_pnl"] for t in trades)
        deployed=sum(t["allocated_cash"] for t in trades)
        rows.append({"asset":coin,"trades":len(trades),"net_pnl_usdt":round(pnl,2),
          "portfolio_contribution_pct_of_10000":round(pnl/INITIAL_EQUITY*100,3),
          "return_pct_on_cumulative_allocated_cash":round(pnl/deployed*100,3) if deployed else 0.0,
          "wins":v["wins"],"losses":v["losses"]})
    return rows

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--datasets-dir",required=True); p.add_argument("--source-manifest",required=True)
    p.add_argument("--output-dir",default="variant-a-robustness-output")
    a=p.parse_args()
    d=Path(a.datasets_dir); out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
    with Path(a.source_manifest).open(newline="",encoding="utf-8") as f:
        manifest={x["asset"]:x for x in csv.DictReader(f)}
    data={}; price={}; slopes={}; inputs=[]
    for coin in ASSETS:
        path=d/(coin.lower()+"_4h.csv"); sha=digest(path)
        if manifest.get(coin,{}).get("sha256")!=sha:
            raise RuntimeError("Archived dataset SHA-256 mismatch: "+coin)
        bars=load_candles(path); data[coin]=bars
        price[coin],_=daily_flags(bars)
        slopes[coin]={}
        for days in (20,30,45):
            slopes[coin][days],_=daily_sma_slope_flags(bars,days)
        inputs.append({"asset":coin,"rows":len(bars),"first_utc":iso(bars[0].timestamp),
          "last_utc":iso(bars[-1].timestamp),"sha256":sha})
    write_csv(out/"input_manifest_14_assets.csv",inputs)
    filters={coin:[bool(price[coin][i] and slopes[coin][30][i]) for i in range(len(data[coin]))] for coin in ASSETS}
    base_signals={coin:make_pullback(data[coin],20,BASE_RSI) for coin in ASSETS}
    period_end=max(x[-1].timestamp+BAR for x in data.values())
    midpoint=START+(period_end-START)//2
    base=run(data,filters,base_signals)
    base_second=stats("second_half",run(data,filters,base_signals,0.0,midpoint,period_end))
    base_reduced=run({k:v for k,v in data.items() if k not in LEADERS},
      {k:v for k,v in filters.items() if k not in LEADERS},
      {k:v for k,v in base_signals.items() if k not in LEADERS})
    checks={
      "trades":base["trade_count"]==256,
      "return":abs(base["total_return_pct"]-37.08)<0.02,
      "max_drawdown":abs(base["max_drawdown_pct"]-23.83)<0.02,
      "second_half":abs(base_second["return_pct"]-1.90)<0.03,
      "without_three_leaders":abs(base_reduced["total_return_pct"]-9.44)<0.03}
    gate={"checks":checks,"full":stats("full_5y",base),"second_half":base_second,
      "without_ZEC_INJ_NEAR":stats("full_5y",base_reduced)}
    if not all(checks.values()):
        raise RuntimeError("VARIANT A BASELINE REPRODUCTION FAILED; ALL ROBUSTNESS TESTS STOPPED. "+json.dumps(gate,ensure_ascii=False))

    scenarios={}
    def add(name,filters_x,signals_x,slip=0.0):
        scenarios[name]=summarize_variant(name,data,filters_x,signals_x,period_end,midpoint,slip)
    add("baseline_A",filters,base_signals)
    # 1. Execution slippage only; same signals.
    for bps in (2.0,5.0): add(f"slippage_{int(bps)}bps_per_side",filters,base_signals,bps)
    # 2. RSI range only; same MA20 pullback and trend filters.
    for label,rng in (("RSI_40_60",(40.0,60.0)),("RSI_50_70",(50.0,70.0))):
        sig={c:make_pullback(data[c],20,rng) for c in ASSETS}; add(label,filters,sig)
    # 3. Pullback reference MA only; MA20>MA50 trend condition remains unchanged.
    for length in (15,25):
        sig={c:make_pullback(data[c],length,BASE_RSI) for c in ASSETS}; add(f"pullback_MA{length}",filters,sig)
    # 4. SMA200 slope lookback only.
    for days in (20,45):
        flt={c:[bool(price[c][i] and slopes[c][days][i]) for i in range(len(data[c]))] for c in ASSETS}
        add(f"SMA200_slope_{days}d",flt,base_signals)

    # Per-coin contribution in the shared baseline portfolio.
    per_coin=coin_rows(base)
    write_csv(out/"baseline_A_per_coin_shared_portfolio.csv",per_coin)

    # 6. Leave-one-coin-out: rerun the full shared-capital portfolio 14 times.
    loo=[]
    for omitted in ASSETS:
        dd={k:v for k,v in data.items() if k!=omitted}
        ff={k:v for k,v in filters.items() if k!=omitted}
        ss={k:v for k,v in base_signals.items() if k!=omitted}
        rr=run(dd,ff,ss)
        loo.append({"excluded_coin":omitted,**stats("full_5y",rr)})
    write_csv(out/"leave_one_coin_out_14_runs.csv",loo)
    worst=min(loo,key=lambda x:x["return_pct"]); best=max(loo,key=lambda x:x["return_pct"])

    # Save detailed ledgers for baseline and each independent one-variable scenario.
    for name,x in scenarios.items():
        rr=x.pop("_result")
        write_csv(out/f"{name}_trades.csv",rr["trades"])
        write_csv(out/f"{name}_equity.csv",rr["equity_curve"])

    report={"status":"COMPLETED","universe":ASSETS,"excluded_asset":"ACE",
      "source":"Exact archived Binance Spot 4H data from research-five-year-15-asset-v1; all 14 SHA-256 hashes verified; no redownload.",
      "rules":{"base_A":"MA20>MA50; previous 4H close below previous MA20; signal close above signal MA20; RSI14 45–65 inclusive.",
        "common":"Each coin price above own daily SMA200 AND daily SMA200 above its value N completed UTC daily closes earlier; daily flags timestamp-aligned to latest closed daily candle at completed 4H signal close. Exit only MA20 cross below MA50. No RSI>80 exit, no fixed/trailing stop, no BTC filter. 10 bps fee per side; signal close fills next 4H open; one position per coin; shared 10,000 USDT account; target 5% equity per new position.",
        "slippage":"2 and 5 bps per side are additional to the 10 bps fee; applied symmetrically at entry and exit.",
        "rsi_variants":"Only RSI range changed from inclusive 45–65 to inclusive 40–60 or 50–70.",
        "pullback_variants":"Only pullback reference MA changed to SMA15 or SMA25; bullish regime condition remains MA20>MA50.",
        "slope_variants":"Only SMA200 slope lookback changed from 30 completed daily closes to 20 or 45."},
      "baseline_gate":gate,"scenarios":scenarios,"per_coin_shared_portfolio":per_coin,
      "leave_one_coin_out":{"runs":loo,"worst":worst,"best":best},
      "periods":{"second_half":"Equal elapsed-time split; midpoint "+iso(midpoint),
        "2026":"Partial through last archived candle."},
      "limitations":["Shared-capital long-only Spot backtest; simultaneous entries receive pro-rata allocations.",
        "No taxes, market impact, minimum order sizes, exchange filters or partial-fill model.",
        "Per-coin cumulative allocated cash is the sum of each entry's allocation; coin contribution is net PnL to the shared 10,000 USDT portfolio.",
        "Each leave-one-out run starts with the same 10,000 USDT and recalculates shared cash allocation across the remaining 13 assets.",
        "Research only; production scanner unchanged."]}
    (out/"variant_a_robustness.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["# Variant A — robustness and sensitivity test","",
      "## Mandatory baseline A reproduction gate",
      f"- Full: {gate['full']['trades']} trades; {gate['full']['return_pct']:.2f}% return; max DD {gate['full']['max_drawdown_pct']:.2f}%.",
      f"- Second half: {gate['second_half']['return_pct']:.2f}%.",
      f"- Without ZEC/INJ/NEAR: {gate['without_ZEC_INJ_NEAR']['return_pct']:.2f}%.",
      "- All five mandatory checks passed; otherwise the workflow stops before running any sensitivity test.","",
      "## 1–4. One-variable-at-a-time comparisons","",
      "| Scenario | Trades | Return | Max DD | Second half | Without ZEC/INJ/NEAR |",
      "|---|---:|---:|---:|---:|---:|"]
    for name,x in scenarios.items():
        lines.append(f"| {name} | {x['full']['trades']} | {x['full']['return_pct']:.2f}% | {x['full']['max_drawdown_pct']:.2f}% | {x['second_half']['return_pct']:.2f}% | {x['without_ZEC_INJ_NEAR']['return_pct']:.2f}% |")
    lines += ["","## 5. Per-coin contribution in the shared baseline portfolio","",
      "Contribution is net PnL in USDT in the shared 10,000 USDT portfolio. Return on cumulative allocated cash is also shown; it is not a standalone equal-capital coin backtest.","",
      "| Coin | Trades | Net contribution USDT | Contribution to initial portfolio | Return on cumulative allocated cash | Wins | Losses |",
      "|---|---:|---:|---:|---:|---:|---:|"]
    for x in per_coin:
        lines.append(f"| {x['asset']} | {x['trades']} | {x['net_pnl_usdt']:.2f} | {x['portfolio_contribution_pct_of_10000']:.3f}% | {x['return_pct_on_cumulative_allocated_cash']:.2f}% | {x['wins']} | {x['losses']} |")
    lines += ["","## 6. Leave-one-coin-out (14 separate shared-portfolio runs)","",
      f"- Worst result: exclude **{worst['excluded_coin']}** → {worst['return_pct']:.2f}% return; {worst['trades']} trades; max DD {worst['max_drawdown_pct']:.2f}%.",
      f"- Best result: exclude **{best['excluded_coin']}** → {best['return_pct']:.2f}% return; {best['trades']} trades; max DD {best['max_drawdown_pct']:.2f}%.","",
      "| Excluded coin | Trades | Return | Max DD |",
      "|---|---:|---:|---:|"]
    for x in loo:
        lines.append(f"| {x['excluded_coin']} | {x['trades']} | {x['return_pct']:.2f}% | {x['max_drawdown_pct']:.2f}% |")
    lines += ["","## Interpretation","",
      "A is robust to a tested change only when the return remains positive in the full sample, in the second half, and without ZEC/INJ/NEAR. The leave-one-out test checks whether any single coin is indispensable to the portfolio result.",
      "A positive historical result under these finite perturbations is not proof of future profitability or proof against all forms of overfitting. A negative result identifies sensitivity to that specific change.",
      "2026 is partial through the last archived candle. Production scanner unchanged."]
    (out/"variant_a_robustness.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    hashes=[{"file":str(f.relative_to(out)),"size_bytes":f.stat().st_size,"sha256":digest(f)}
      for f in sorted(out.rglob("*")) if f.is_file() and f.name!="sha256_manifest.csv"]
    write_csv(out/"sha256_manifest.csv",hashes)
    print(json.dumps({"baseline_gate":gate,"scenarios":{k:{kk:vv for kk,vv in v.items() if kk!="_result"} for k,v in scenarios.items()},
      "leave_one_coin_out":{"worst":worst,"best":best}},ensure_ascii=False,indent=2))

if __name__=="__main__": main()
