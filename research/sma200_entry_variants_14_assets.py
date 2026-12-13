#!/usr/bin/env python3
"""Compare pullback and volume-confirmed entries over the frozen 30d SMA200 regime."""
# Trigger workflow after custom entry signal override support is committed.
import argparse,csv,json,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.daily_sma200_exit_test_14_assets import ASSETS,BAR,daily_flags,digest,iso,write_csv,metrics
from research.sma200_slope_filter_14_assets import daily_sma_slope_flags
from research.portfolio_backtest import FEE_BPS,INITIAL_EQUITY,load_candles,run_portfolio,prepare_asset
from research.backtest_v1 import rsi_wilder,sma_series,_entry_signal

LEADERS=("ZEC","INJ","NEAR")
START=int(datetime(2022,1,1,tzinfo=timezone.utc).timestamp()*1000)
TARGET_PCT=5.0
VARIANTS=("A_pullback","B_volume_1_2","B_volume_1_5","C_pullback_volume_1_5")

def stats(label,result):
    m=metrics(result)
    return {"period":label,"trades":m["trade_count"],"win_rate_pct":m["win_rate_pct"],
        "ending_equity_usdt":m["ending_equity_usdt"],"return_pct":m["total_return_pct"],
        "max_drawdown_pct":m["max_drawdown_pct"],"fees_usdt":m["fees_usdt"]}

def run(data,filters,overrides=None,start=None,end=None):
    return run_portfolio(data,target_pct=TARGET_PCT,fee_bps=FEE_BPS,slippage_bps=0.0,
        entry_filter_flags=filters,entry_signal_overrides=overrides,
        exit_rsi_gt_80=False,start_timestamp=start,end_timestamp=end)

def make_candidates(bars):
    closes=[c.close for c in bars]
    ma20=sma_series(closes,20); ma50=sma_series(closes,50); rsi=rsi_wilder(closes,14)
    volumes=[c.volume for c in bars]
    ordinary=[False]*len(bars); pullback=[False]*len(bars)
    vol12=[False]*len(bars); vol15=[False]*len(bars); combo15=[False]*len(bars)
    for i in range(1,len(bars)):
        ordinary[i]=_entry_signal(i,closes,ma20,ma50,rsi)
        pullback[i]=(
            ma20[i] is not None and ma50[i] is not None and ma20[i]>ma50[i]
            and ma20[i-1] is not None and closes[i-1]<ma20[i-1]
            and closes[i]>ma20[i] and rsi[i] is not None and 45.0<=rsi[i]<=65.0
        )
        if i>=20:
            prior_avg=sum(volumes[i-20:i])/20.0
            vol_ok_12=volumes[i]>prior_avg*1.2
            vol_ok_15=volumes[i]>prior_avg*1.5
            vol12[i]=ordinary[i] and vol_ok_12
            vol15[i]=ordinary[i] and vol_ok_15
            combo15[i]=pullback[i] and vol_ok_15
    return {"A_pullback":pullback,"B_volume_1_2":vol12,
        "B_volume_1_5":vol15,"C_pullback_volume_1_5":combo15,
        "ordinary":ordinary}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--datasets-dir",required=True); p.add_argument("--source-manifest",required=True)
    p.add_argument("--output-dir",default="sma200-entry-variants-output")
    a=p.parse_args()
    data_dir=Path(a.datasets_dir); out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
    with Path(a.source_manifest).open(newline="",encoding="utf-8") as f:
        manifest={x["asset"]:x for x in csv.DictReader(f)}
    data={}; price={}; slope={}; candidates={}; inputs=[]
    for asset in ASSETS:
        path=data_dir/(asset.lower()+"_4h.csv")
        sha=digest(path)
        if manifest.get(asset,{}).get("sha256")!=sha: raise RuntimeError("Archived dataset SHA-256 mismatch: "+asset)
        bars=load_candles(path); data[asset]=bars
        price[asset],_=daily_flags(bars)
        slope[asset],_=daily_sma_slope_flags(bars,30)
        candidates[asset]=make_candidates(bars)
        inputs.append({"asset":asset,"rows":len(bars),"first_utc":iso(bars[0].timestamp),
            "last_utc":iso(bars[-1].timestamp),"sha256":sha})
    write_csv(out/"input_manifest_14_assets.csv",inputs)
    trend={asset:[bool(price[asset][i] and slope[asset][i]) for i in range(len(data[asset]))] for asset in ASSETS}
    # Original 336-trade control includes each asset's own daily close > daily SMA200 filter.
    base_original=run(data,price)
    base_slope=run(data,trend)
    period_end=max(c[-1].timestamp+BAR for c in data.values())
    midpoint=START+(period_end-START)//2
    original_second=stats("second_half",run(data,price,start=midpoint,end=period_end))
    slope_second=stats("second_half",run(data,trend,start=midpoint,end=period_end))
    no_leaders={k:v for k,v in data.items() if k not in LEADERS}
    no_leader_trend={k:v for k,v in trend.items() if k not in LEADERS}
    base_slope_no_leaders=run(no_leaders,no_leader_trend)
    checks={
        "original_trades":base_original["trade_count"]==336,
        "original_return":abs(base_original["total_return_pct"]-27.47)<0.02,
        "original_max_dd":abs(base_original["max_drawdown_pct"]-25.35)<0.02,
        "original_second_half":abs(original_second["return_pct"]-(-8.17))<0.03,
        "slope30_trades":base_slope["trade_count"]==245,
        "slope30_return":abs(base_slope["total_return_pct"]-23.08)<0.02,
        "slope30_max_dd":abs(base_slope["max_drawdown_pct"]-22.48)<0.02,
        "slope30_second_half":abs(slope_second["return_pct"]-0.75)<0.03,
        "slope30_without_leaders":abs(base_slope_no_leaders["total_return_pct"]-(-11.76))<0.03,
    }
    baseline_report={"original":{"full":stats("full_5y",base_original),"second_half":original_second},
        "slope30":{"full":stats("full_5y",base_slope),"second_half":slope_second,
            "without_ZEC_INJ_NEAR":stats("full_5y",base_slope_no_leaders)}}
    if not all(checks.values()):
        raise RuntimeError("BASELINE REPRODUCTION FAILED; entry variants not run. "+json.dumps({"checks":checks,"baselines":baseline_report},ensure_ascii=False))
    raw_candidate_counts={}
    for variant in VARIANTS:
        raw_candidate_counts[variant]=sum(sum(bool(x) for x in candidates[asset][variant]) for asset in ASSETS)
    results={}
    for variant in VARIANTS:
        overrides={asset:candidates[asset][variant] for asset in ASSETS}
        before=sum(sum(bool(x) for x in overrides[asset]) for asset in ASSETS)
        after=sum(sum(bool(overrides[asset][i] and trend[asset][i]) for i in range(len(data[asset]))) for asset in ASSETS)
        full=run(data,trend,overrides)
        yearly=[]
        for year in range(2022,2027):
            st=int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000)
            en=int(datetime(year+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
            if year==2026: en=period_end
            yearly.append(stats(str(year),run(data,trend,overrides,st,en)))
        halves=[stats("first_half",run(data,trend,overrides,START,midpoint)),
            stats("second_half",run(data,trend,overrides,midpoint,period_end))]
        leader_pnl={}
        for coin in LEADERS:
            ts=[t for t in full["trades"] if t["asset"]==coin]
            bt=[t for t in base_slope["trades"] if t["asset"]==coin]
            leader_pnl[coin]={"trades":len(ts),"net_pnl_usdt":round(sum(t["net_pnl"] for t in ts),2),
                "slope30_baseline_trades":len(bt),"slope30_baseline_net_pnl_usdt":round(sum(t["net_pnl"] for t in bt),2)}
        reduced_data={k:v for k,v in data.items() if k not in LEADERS}
        reduced_filters={k:v for k,v in trend.items() if k not in LEADERS}
        reduced_overrides={k:v for k,v in overrides.items() if k not in LEADERS}
        reduced=run(reduced_data,reduced_filters,reduced_overrides)
        results[variant]={"full":stats("full_5y",full),
            "candidate_signals":{"before_trend_filter":before,"after_trend_filter":after,
                "removed_by_trend_filter":before-after,"removed_pct":(before-after)/before*100 if before else 0},
            "yearly":yearly,"halves":halves,"leader_coins":leader_pnl,
            "without_ZEC_INJ_NEAR":{"slope30_baseline":stats("full_5y",base_slope_no_leaders),
                "variant":stats("full_5y",reduced)}}
        write_csv(out/f"{variant}_trades.csv",full["trades"])
        write_csv(out/f"{variant}_equity.csv",full["equity_curve"])
    report={"status":"COMPLETED","universe":ASSETS,"excluded_asset":"ACE",
        "data_source":"Exact archived Binance Spot 4H data from research-five-year-15-asset-v1; SHA-256 verified; no redownload.",
        "rules":{"common":"Price above each asset's own daily SMA200 and daily SMA200 above its value 30 completed UTC daily closes earlier; daily flags timestamp-aligned to latest closed daily candle at completed 4H signal close. Exit only MA20 cross below MA50. No RSI>80 exit, fixed stop, trailing stop or BTC filter. 10 bps fee per side, 0 extra slippage; signal close fills next 4H open; one position per asset.",
        "A":"MA20>MA50; previous 4H close < previous MA20; signal close > signal MA20; RSI14 45–65 inclusive.",
        "B1.2":"Original bullish MA20/MA50 cross, close>SMA50, RSI14 50–70 inclusive; signal 4H volume > 1.2 times arithmetic mean of the previous 20 completed 4H candle volumes (signal candle excluded).",
        "B1.5":"Same as B1.2, but volume > 1.5 times previous-20-candle average.",
        "C":"Variant A pullback signal plus volume > 1.5 times previous-20-candle average."},
        "settings":{"initial_equity_usdt":INITIAL_EQUITY,"target_position_pct":TARGET_PCT,"fee_bps_per_side":FEE_BPS,"additional_slippage_bps":0},
        "baseline_gate":{"checks":checks,**baseline_report},
        "variants":results,
        "periods":{"years":"Each year independently reset to 10,000 USDT; 2026 partial to last archived candle.",
        "halves":"Equal elapsed-time split; common midpoint "+iso(midpoint)},
        "limitations":["Shared-capital long-only Spot portfolio; simultaneous signals share available cash pro-rata.",
        "Fees included; extra slippage 0 bps. Positions liquidated at evaluation-window end.",
        "No taxes, market impact, funding, leverage, exchange minimums or partial-fill model.",
        "Candidate-signal counts are raw condition matches before position-availability constraints; completed trades can be lower because only one position per asset is allowed.",
        "Research only; production scanner unchanged."]}
    (out/"sma200_entry_variants.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["# New 4H entry variants over daily SMA200 + 30-day slope filter","","## Mandatory baseline reproduction gate",
        f"- Original: {baseline_report['original']['full']['trades']} trades, {baseline_report['original']['full']['return_pct']:.2f}% return, max DD {baseline_report['original']['full']['max_drawdown_pct']:.2f}%, second half {original_second['return_pct']:.2f}%.",
        f"- SMA200 + 30d slope: {baseline_report['slope30']['full']['trades']} trades, {baseline_report['slope30']['full']['return_pct']:.2f}% return, max DD {baseline_report['slope30']['full']['max_drawdown_pct']:.2f}%, second half {slope_second['return_pct']:.2f}%, without leaders {base_slope_no_leaders['total_return_pct']:.2f}%.",
        "- All nine checks passed; variants evaluated.","","## Full five-year results","","| Variant | Trades | Win rate | Ending USDT | Return | Max DD | Fees | Candidate signals removed by trend |","|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name,x in results.items():
        c=x["candidate_signals"]
        lines.append(f"| {name} | {x['full']['trades']} | {x['full']['win_rate_pct']:.2f}% | {x['full']['ending_equity_usdt']:.2f} | {x['full']['return_pct']:.2f}% | {x['full']['max_drawdown_pct']:.2f}% | {x['full']['fees_usdt']:.2f} | {c['removed_by_trend_filter']} / {c['before_trend_filter']} ({c['removed_pct']:.2f}%) |")
    for name,x in results.items():
        lines += ["",f"## {name} — yearly results (each year starts at 10,000 USDT)","",
            "| Year | Trades | Win rate | Ending USDT | Return | Max DD | Fees |","|---|---:|---:|---:|---:|---:|---:|"]
        for y in x["yearly"]:
            lines.append(f"| {y['period']} | {y['trades']} | {y['win_rate_pct']:.2f}% | {y['ending_equity_usdt']:.2f} | {y['return_pct']:.2f}% | {y['max_drawdown_pct']:.2f}% | {y['fees_usdt']:.2f} |")
        lines += ["",f"## {name} — first and second halves","",
            "| Half | Trades | Win rate | Ending USDT | Return | Max DD | Fees |","|---|---:|---:|---:|---:|---:|---:|"]
        for h in x["halves"]:
            lines.append(f"| {h['period']} | {h['trades']} | {h['win_rate_pct']:.2f}% | {h['ending_equity_usdt']:.2f} | {h['return_pct']:.2f}% | {h['max_drawdown_pct']:.2f}% | {h['fees_usdt']:.2f} |")
        lines += ["",f"## {name} — ZEC, INJ, NEAR contribution","",
            "| Coin | Trades | Net PnL USDT | SMA200+30d baseline trades | SMA200+30d baseline net PnL |","|---|---:|---:|---:|---:|"]
        for coin,v in x["leader_coins"].items():
            lines.append(f"| {coin} | {v['trades']} | {v['net_pnl_usdt']:.2f} | {v['slope30_baseline_trades']} | {v['slope30_baseline_net_pnl_usdt']:.2f} |")
        for label,key in [("SMA200 + 30d slope baseline without leaders","slope30_baseline"),("Variant without leaders","variant")]:
            v=x["without_ZEC_INJ_NEAR"][key]
            lines.append(f"- **{label}:** {v['trades']} trades; {v['return_pct']:.2f}% return; ending {v['ending_equity_usdt']:.2f} USDT; max DD {v['max_drawdown_pct']:.2f}%; fees {v['fees_usdt']:.2f} USDT.")
    lines += ["","## Decision context","","Research baseline (SMA200 + 30d slope): +23.08% full period; +0.75% second half; −11.76% without ZEC/INJ/NEAR. Prefer an entry variant only if it improves the result without the three leaders, not merely the headline return.","","2026 is partial through the last archived candle. Production scanner unchanged."]
    (out/"sma200_entry_variants.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    hashes=[{"file":str(f.relative_to(out)),"size_bytes":f.stat().st_size,"sha256":digest(f)}
        for f in sorted(out.rglob("*")) if f.is_file() and f.name!="sha256_manifest.csv"]
    write_csv(out/"sha256_manifest.csv",hashes)
    print(json.dumps({"baseline_gate":report["baseline_gate"],"variants":{k:{"full":v["full"],"signals":v["candidate_signals"],"halves":v["halves"],"without_leaders":v["without_ZEC_INJ_NEAR"]} for k,v in results.items()}},ensure_ascii=False,indent=2))

if __name__=="__main__": main()
