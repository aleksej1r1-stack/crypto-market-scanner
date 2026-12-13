#!/usr/bin/env python3
"""Daily SMA200 slope filter comparison on frozen 14-asset no-RSI80 strategy."""
# Re-run after making report publishing idempotent.
import argparse,csv,json,sys,hashlib
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.daily_sma200_exit_test_14_assets import ASSETS,BAR,DAY,daily_flags,digest,iso,write_csv,metrics
from research.portfolio_backtest import FEE_BPS,INITIAL_EQUITY,load_candles,run_portfolio,prepare_asset

TARGET_PCT=5.0
LEADERS=("ZEC","INJ","NEAR")
START=int(datetime.fromisoformat("2022-01-01T00:00:00+00:00").timestamp()*1000)

def daily_sma_slope_flags(candles,lookback):
    groups=defaultdict(list)
    for c in candles:
        groups[c.timestamp//DAY*DAY].append(c)
    daily=[]
    for start,bars in sorted(groups.items()):
        bars=sorted(bars,key=lambda x:x.timestamp)
        if bars and bars[-1].timestamp+BAR==start+DAY:
            daily.append((start+DAY,bars[-1].close))
    ends=[x[0] for x in daily]
    closes=[x[1] for x in daily]
    ma=[None]*len(closes)
    running=0.0
    for i,value in enumerate(closes):
        running+=value
        if i>=200: running-=closes[i-200]
        if i>=199: ma[i]=running/200
    flags=[]
    valid=positive=0
    for candle in candles:
        # Signal is known only after this 4H candle has closed.
        j=bisect_right(ends,candle.timestamp+BAR)-1
        ok=(j>=199+lookback and ma[j] is not None and ma[j-lookback] is not None)
        rising=bool(ok and ma[j]>ma[j-lookback])
        flags.append(rising)
        if ok:
            valid+=1
            positive+=int(rising)
    return flags,{"lookback_days":lookback,"valid_4h_bars":valid,
        "rising_4h_bars":positive,"rising_pct_of_valid_time":positive/valid*100 if valid else 0,
        "first_valid_slope_close_utc":iso(ends[199+lookback]) if len(ends)>199+lookback else None}

def align_flags(asset_bars,daily_flags_by_asset):
    # The flags were calculated on each asset's own 4H timestamps; assert exact alignment.
    if len(asset_bars)!=len(daily_flags_by_asset):
        raise ValueError("SMA slope flags length mismatch")
    return daily_flags_by_asset

def run(data,flags,start=None,end=None):
    return run_portfolio(data,target_pct=TARGET_PCT,fee_bps=FEE_BPS,slippage_bps=0.0,
        entry_filter_flags=flags,exit_rsi_gt_80=False,start_timestamp=start,end_timestamp=end)

def stats(label,result):
    m=metrics(result)
    return {"period":label,"trades":m["trade_count"],"win_rate_pct":m["win_rate_pct"],
        "ending_equity_usdt":m["ending_equity_usdt"],"return_pct":m["total_return_pct"],
        "max_drawdown_pct":m["max_drawdown_pct"],"fees_usdt":m["fees_usdt"]}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--datasets-dir",required=True)
    parser.add_argument("--source-manifest",required=True)
    parser.add_argument("--output-dir",default="sma200-slope-output")
    args=parser.parse_args()
    data_dir=Path(args.datasets_dir); out=Path(args.output_dir); out.mkdir(parents=True,exist_ok=True)
    with Path(args.source_manifest).open(newline="",encoding="utf-8") as f:
        manifest={row["asset"]:row for row in csv.DictReader(f)}
    data={}; price_flags={}; slope_flags={10:{},30:{}}; inputs=[]; slope_coverage={}
    for asset in ASSETS:
        path=data_dir/(asset.lower()+"_4h.csv")
        sha=digest(path)
        if manifest.get(asset,{}).get("sha256")!=sha:
            raise RuntimeError("Archived dataset SHA-256 mismatch: "+asset)
        bars=load_candles(path); data[asset]=bars
        price_flags[asset],_=daily_flags(bars)
        inputs.append({"asset":asset,"rows":len(bars),"first_utc":iso(bars[0].timestamp),
            "last_utc":iso(bars[-1].timestamp),"sha256":sha})
        for days in (10,30):
            slope_flags[days][asset],slope_coverage.setdefault(str(days),{})[asset]=daily_sma_slope_flags(bars,days)
    write_csv(out/"input_manifest_14_assets.csv",inputs)
    base=run(data,price_flags)
    base_stats=stats("full_5y",base)
    base_metrics=metrics(base)
    period_end=max(c[-1].timestamp+BAR for c in data.values())
    midpoint=START+(period_end-START)//2
    base_second=stats("second_half",run(data,price_flags,midpoint,period_end))
    # Mandatory stop gate: do not calculate or publish slope results if frozen baseline drifts.
    checks={
        "trades":base_stats["trades"]==336,
        "return":abs(base_stats["return_pct"]-27.47)<0.02,
        "max_drawdown":abs(base_stats["max_drawdown_pct"]-25.35)<0.02,
        "second_half_return":abs(base_second["return_pct"]-(-8.17))<0.03
    }
    if not all(checks.values()):
        raise RuntimeError("BASELINE REPRODUCTION FAILED; slope variants not run. "+json.dumps({
            "checks":checks,"baseline":base_stats,"second_half":base_second},ensure_ascii=False))
    raw_signals=0
    for asset,bars in data.items():
        entries,_=prepare_asset(bars,exit_rsi_gt_80=False)
        raw_signals+=sum(bool(entries[i] and price_flags[asset][i]) for i in range(len(bars)))
    results={}
    for days in (10,30):
        combined={}
        removed_by_asset={}
        allowed_signals=0
        for asset,bars in data.items():
            sf=align_flags(bars,slope_flags[days][asset])
            combined[asset]=[bool(price_flags[asset][i] and sf[i]) for i in range(len(bars))]
            entries,_=prepare_asset(bars,exit_rsi_gt_80=False)
            before=sum(bool(entries[i] and price_flags[asset][i]) for i in range(len(bars)))
            after=sum(bool(entries[i] and combined[asset][i]) for i in range(len(bars)))
            removed_by_asset[asset]={"eligible_before_slope":before,"eligible_after_slope":after,"removed":before-after}
            allowed_signals+=after
        full=run(data,combined)
        if full["trade_count"]!=allowed_signals:
            raise RuntimeError(f"{days}-day signal/trade reconciliation failed: {full['trade_count']} vs {allowed_signals}")
        # Independently reset account each calendar year and each elapsed-time half.
        yearly=[]
        for year in range(2022,2027):
            st=int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000)
            en=int(datetime(year+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
            if year==2026: en=period_end
            yearly.append(stats(str(year),run(data,combined,st,en)))
        halves=[
            stats("first_half",run(data,combined,START,midpoint)),
            stats("second_half",run(data,combined,midpoint,period_end))]
        leader_pnl={}
        for coin in LEADERS:
            trades=[t for t in full["trades"] if t["asset"]==coin]
            base_trades=[t for t in base["trades"] if t["asset"]==coin]
            leader_pnl[coin]={"trades":len(trades),"net_pnl_usdt":round(sum(t["net_pnl"] for t in trades),2),
                "baseline_trades":len(base_trades),"baseline_net_pnl_usdt":round(sum(t["net_pnl"] for t in base_trades),2)}
        reduced_data={k:v for k,v in data.items() if k not in LEADERS}
        reduced_flags={k:v for k,v in combined.items() if k not in LEADERS}
        reduced=run(reduced_data,reduced_flags)
        reduced_base=run(reduced_data,{k:v for k,v in price_flags.items() if k not in LEADERS})
        slope_time={}
        for coin in ASSETS:
            cov=slope_coverage[str(days)][coin]
            slope_time[coin]=cov
        results[str(days)]={
            "full":stats("full_5y",full),"signals":{"eligible_before_slope":raw_signals,
                "eligible_after_slope":allowed_signals,"removed":raw_signals-allowed_signals,
                "removed_pct":(raw_signals-allowed_signals)/raw_signals*100 if raw_signals else 0,
                "by_asset":removed_by_asset},
            "yearly":yearly,"halves":halves,"leader_coins":leader_pnl,
            "without_ZEC_INJ_NEAR":{"baseline":stats("full_5y",reduced_base),"slope_filter":stats("full_5y",reduced)},
            "slope_time_by_asset":slope_time}
        write_csv(out/f"entry_signals_{days}d.csv",[{"asset":k,**v} for k,v in removed_by_asset.items()])
        write_csv(out/f"trades_{days}d.csv",full["trades"])
        write_csv(out/f"equity_{days}d.csv",full["equity_curve"])
    report={"status":"COMPLETED","universe":ASSETS,"excluded_asset":"ACE",
        "data_source":"Exact archived Binance Spot 4H data from research-five-year-15-asset-v1; SHA-256 verified; no redownload.",
        "rules":"Frozen v1 entries; each asset daily close above its own daily SMA200; exit only MA20 cross below MA50; RSI>80 disabled; no fixed stop, no trailing stop, no BTC filter.",
        "slope_definition":"At each completed 4H signal close, select the latest completed UTC daily candle whose close timestamp is <= the signal close. Calculate SMA200 from 200 completed daily closes. Rising condition is current SMA200 > SMA200 value exactly 10 or 30 completed daily closes earlier. Daily SMA flags are timestamp-aligned; no unfinished daily candle or look-ahead.",
        "settings":{"initial_equity_usdt":INITIAL_EQUITY,"target_position_pct":TARGET_PCT,"fee_bps_per_side":FEE_BPS,"additional_slippage_bps":0},
        "baseline_gate":{"checks":checks,"full":base_stats,"second_half":base_second},
        "variants":results,
        "periods":{"years":"Each year independently reset to 10,000 USDT; 2026 partial to last archived candle.",
            "halves":"Equal elapsed-time split; common midpoint "+iso(midpoint)},
        "limitations":["Shared-capital long-only Spot portfolio; simultaneous signals share available cash pro-rata.",
            "Fees included; extra slippage 0 bps. Positions liquidated at evaluation-window end.",
            "No taxes, market impact, funding, leverage, exchange minimums or partial-fill model.",
            "Research only; production scanner unchanged."]}
    (out/"sma200_slope_comparison.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["# Daily SMA200 slope filter — 14 assets, no RSI>80 exit","","## Baseline reproduction gate",
        f"- Full period: {base_stats['trades']} trades; {base_stats['return_pct']:.2f}% return; max DD {base_stats['max_drawdown_pct']:.2f}%; fees {base_stats['fees_usdt']:.2f} USDT.",
        f"- Second half: {base_second['return_pct']:.2f}%. All four mandatory checks passed.","",
        "## Full five-year results","",
        "| Variant | Trades | Win rate | Ending USDT | Return | Max DD | Fees | Signals removed |",
        "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for days in ("10","30"):
        x=results[days]
        lines.append(f"| SMA200 rising vs {days}d ago | {x['full']['trades']} | {x['full']['win_rate_pct']:.2f}% | {x['full']['ending_equity_usdt']:.2f} | {x['full']['return_pct']:.2f}% | {x['full']['max_drawdown_pct']:.2f}% | {x['full']['fees_usdt']:.2f} | {x['signals']['removed']} ({x['signals']['removed_pct']:.2f}%) |")
    for days in ("10","30"):
        x=results[days]
        lines += ["",f"## {days}-day slope — yearly results (each year starts at 10,000 USDT)","",
            "| Year | Trades | Win rate | Ending USDT | Return | Max DD | Fees |","|---|---:|---:|---:|---:|---:|---:|"]
        for y in x["yearly"]:
            lines.append(f"| {y['period']} | {y['trades']} | {y['win_rate_pct']:.2f}% | {y['ending_equity_usdt']:.2f} | {y['return_pct']:.2f}% | {y['max_drawdown_pct']:.2f}% | {y['fees_usdt']:.2f} |")
        lines += ["",f"## {days}-day slope — first and second halves","",
            "| Half | Trades | Win rate | Ending USDT | Return | Max DD | Fees |","|---|---:|---:|---:|---:|---:|---:|"]
        for h in x["halves"]:
            lines.append(f"| {h['period']} | {h['trades']} | {h['win_rate_pct']:.2f}% | {h['ending_equity_usdt']:.2f} | {h['return_pct']:.2f}% | {h['max_drawdown_pct']:.2f}% | {h['fees_usdt']:.2f} |")
        lines += ["",f"## {days}-day slope — ZEC, INJ, NEAR contribution","",
            "| Coin | Trades | Net PnL USDT | Baseline trades | Baseline net PnL |","|---|---:|---:|---:|---:|"]
        for coin,v in x["leader_coins"].items():
            lines.append(f"| {coin} | {v['trades']} | {v['net_pnl_usdt']:.2f} | {v['baseline_trades']} | {v['baseline_net_pnl_usdt']:.2f} |")
        for label,key in [("Baseline without three leaders","baseline"),("Slope variant without three leaders","slope_filter")]:
            v=x["without_ZEC_INJ_NEAR"][key]
            lines.append(f"- **{label}:** {v['trades']} trades; {v['return_pct']:.2f}% return; ending {v['ending_equity_usdt']:.2f} USDT; max DD {v['max_drawdown_pct']:.2f}%; fees {v['fees_usdt']:.2f} USDT.")
        lines += ["",f"## {days}-day slope — daily SMA slope availability by asset","",
            "| Asset | Rising % of valid time | Valid 4H bars | First valid slope close |","|---|---:|---:|---|"]
        for coin,v in x["slope_time_by_asset"].items():
            lines.append(f"| {coin} | {v['rising_pct_of_valid_time']:.2f}% | {v['valid_4h_bars']} | {v['first_valid_slope_close_utc']} |")
    lines += ["","## Interpretation rule","","The preferred slope, if any, must improve the second-half return and the result excluding ZEC/INJ/NEAR without materially sacrificing the full-period return. The baseline without the three leaders is −7.41%.",
        "","2026 is partial through the last archived candle. Production scanner unchanged."]
    (out/"sma200_slope_comparison.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    hashes=[{"file":str(f.relative_to(out)),"size_bytes":f.stat().st_size,"sha256":digest(f)}
        for f in sorted(out.rglob("*")) if f.is_file() and f.name!="sha256_manifest.csv"]
    write_csv(out/"sha256_manifest.csv",hashes)
    print(json.dumps({"baseline":report["baseline_gate"],"variants":{k:{"full":v["full"],"signals":v["signals"],"halves":v["halves"],"without_leaders":v["without_ZEC_INJ_NEAR"]} for k,v in results.items()}},ensure_ascii=False,indent=2))

if __name__=="__main__": main()
