#!/usr/bin/env python3
"""Frozen Variant A out-of-sample test on Binance Spot history, 2019-2021."""
import argparse,csv,hashlib,json,time,sys
from bisect import bisect_right
from datetime import datetime,timezone
from pathlib import Path
import requests

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.daily_sma200_exit_test_14_assets import ASSETS,BAR,DAY,digest,iso,write_csv,metrics
from research.sma200_slope_filter_14_assets import daily_sma_slope_flags
from research.portfolio_backtest import FEE_BPS,INITIAL_EQUITY,load_candles,run_portfolio
from research.backtest_v1 import rsi_wilder,sma_series

TARGET_PCT=5.0
START=int(datetime(2019,1,1,tzinfo=timezone.utc).timestamp()*1000)
END=int(datetime(2022,1,1,tzinfo=timezone.utc).timestamp()*1000)
WARMUP=int(datetime(2018,1,1,tzinfo=timezone.utc).timestamp()*1000)
BASELINE_START=int(datetime(2022,1,1,tzinfo=timezone.utc).timestamp()*1000)
API="https://data-api.binance.vision/api/v3/klines"
PAUSE_SECONDS=1.25
SYMBOLS={a:a+"USDT" for a in ASSETS}

class BinanceRateLimit(RuntimeError): pass

def fetch_klines(symbol,interval,start_ms,end_ms):
    rows=[]; cursor=start_ms
    while cursor<end_ms:
        response=requests.get(API,params={"symbol":symbol,"interval":interval,
            "startTime":cursor,"endTime":end_ms-1,"limit":1000},timeout=30)
        if response.status_code==429:
            raise BinanceRateLimit(f"Binance HTTP 429 for {symbol} {interval}; stopped immediately without retry.")
        response.raise_for_status()
        batch=response.json()
        if not batch: break
        rows.extend(batch)
        next_cursor=int(batch[-1][0])+1
        if next_cursor<=cursor: raise RuntimeError("Binance pagination did not advance")
        cursor=next_cursor
        if len(batch)<1000: break
        time.sleep(PAUSE_SECONDS)
    return rows

def save_4h(path,rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["timestamp","open","high","low","close","volume"])
        for x in rows: w.writerow([int(x[0]),x[1],x[2],x[3],x[4],x[5]])

def make_pullback(bars):
    closes=[x.close for x in bars]
    ma20=sma_series(closes,20); ma50=sma_series(closes,50); rsi=rsi_wilder(closes,14)
    flags=[False]*len(bars)
    for i in range(1,len(bars)):
        flags[i]=(ma20[i] is not None and ma50[i] is not None and ma20[i]>ma50[i]
          and ma20[i-1] is not None and closes[i-1]<ma20[i-1]
          and closes[i]>ma20[i] and rsi[i] is not None and 45<=rsi[i]<=65)
    return flags

def daily_filter(daily_rows,bars):
    closes=[float(x[4]) for x in daily_rows]
    ends=[int(x[0])+DAY for x in daily_rows]
    ma=[None]*len(closes); running=0.0
    for i,v in enumerate(closes):
        running+=v
        if i>=200: running-=closes[i-200]
        if i>=199: ma[i]=running/200.0
    flags=[]; valid=0
    for c in bars:
        j=bisect_right(ends,c.timestamp+BAR)-1
        ok=(j>=229 and ma[j] is not None and ma[j-30] is not None)
        allowed=bool(ok and closes[j]>ma[j] and ma[j]>ma[j-30])
        flags.append(allowed)
        valid+=int(ok)
    return flags,{"daily_rows":len(daily_rows),"first_daily_open_utc":iso(int(daily_rows[0][0])) if daily_rows else None,
      "last_daily_open_utc":iso(int(daily_rows[-1][0])) if daily_rows else None,
      "valid_4h_bars_with_sma200_and_30d_slope":valid}

def stats(r):
    return {"trades":r["trade_count"],"win_rate_pct":r["win_rate_pct"],
      "ending_equity_usdt":r["ending_equity"],"return_pct":r["total_return_pct"],
      "max_drawdown_pct":r["max_drawdown_pct"],"fees_usdt":r["total_fees"]}

def run(data,filters,signals,slip=0,start=None,end=None):
    return run_portfolio(data,target_pct=TARGET_PCT,fee_bps=FEE_BPS,slippage_bps=slip,
      entry_filter_flags=filters,entry_signal_overrides=signals,exit_rsi_gt_80=False,
      start_timestamp=start,end_timestamp=end)

def coin_contributions(result):
    rows=[]
    for asset in result["asset_results"]:
        ts=[t for t in result["trades"] if t["asset"]==asset]
        rows.append({"asset":asset,"trades":len(ts),"net_pnl_usdt":round(sum(t["net_pnl"] for t in ts),2)})
    return rows

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archived-dir",required=True); p.add_argument("--archive-manifest",required=True)
    p.add_argument("--output-dir",default="variant-a-oos-2019-2021-output")
    a=p.parse_args(); out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
    # First reproduce frozen Variant A on the exact archived 2022-2026 source.
    from research.variant_a_robustness_14_assets import make_pullback as archived_pullback
    ad=Path(a.archived_dir)
    with Path(a.archive_manifest).open(newline="",encoding="utf-8") as f: manifest={x["asset"]:x for x in csv.DictReader(f)}
    archived={}; af={}; sig={}
    for coin in ASSETS:
        path=ad/(coin.lower()+"_4h.csv")
        if digest(path)!=manifest[coin]["sha256"]: raise RuntimeError("Archived SHA-256 mismatch: "+coin)
        bars=load_candles(path); archived[coin]=bars
        from research.daily_sma200_exit_test_14_assets import daily_flags
        from research.sma200_slope_filter_14_assets import daily_sma_slope_flags
        price,_=daily_flags(bars); slope,_=daily_sma_slope_flags(bars,30)
        af[coin]=[bool(price[i] and slope[i]) for i in range(len(bars))]
        sig[coin]=archived_pullback(bars,20,(45.0,65.0))
    gate=run(archived,af,sig)
    end_archive=max(x[-1].timestamp+BAR for x in archived.values())
    mid=BASELINE_START+(end_archive-BASELINE_START)//2
    second=stats(run(archived,af,sig,0,mid,end_archive))
    reduced={k:v for k,v in archived.items() if k not in ("ZEC","INJ","NEAR")}
    redf={k:v for k,v in af.items() if k not in ("ZEC","INJ","NEAR")}
    reds={k:v for k,v in sig.items() if k not in ("ZEC","INJ","NEAR")}
    no_leaders=run(reduced,redf,reds)
    checks={"trades":gate["trade_count"]==256,"return":abs(gate["total_return_pct"]-37.08)<0.02,
      "max_drawdown":abs(gate["max_drawdown_pct"]-23.83)<0.02,
      "second_half":abs(second["return_pct"]-1.90)<0.03,
      "without_ZEC_INJ_NEAR":abs(no_leaders["total_return_pct"]-9.44)<0.03}
    gate_report={"full":stats(gate),"second_half":second,"without_ZEC_INJ_NEAR":stats(no_leaders),"checks":checks}
    if not all(checks.values()):
        raise RuntimeError("FROZEN VARIANT A BASELINE GATE FAILED; Binance OOS download not started. "+json.dumps(gate_report,ensure_ascii=False))
    (out/"baseline_gate.json").write_text(json.dumps(gate_report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    # Sequential Binance requests only. 4H then 1d per asset; pause between every request.
    raw_dir=out/"raw"; raw_dir.mkdir(exist_ok=True)
    datasets={}; filters={}; signals={}; daily_meta={}; listing=[]; request_log=[]
    for coin in ASSETS:
        symbol=SYMBOLS[coin]
        h4=fetch_klines(symbol,"4h",WARMUP,END)
        request_log.append({"symbol":symbol,"interval":"4h","rows":len(h4)})
        time.sleep(PAUSE_SECONDS)
        d1=fetch_klines(symbol,"1d",WARMUP,END)
        request_log.append({"symbol":symbol,"interval":"1d","rows":len(d1)})
        time.sleep(PAUSE_SECONDS)
        first=iso(int(h4[0][0])) if h4 else None
        listing.append({"asset":coin,"binance_symbol":symbol,"included":bool(h4),"first_4h_open_utc":first,
          "last_4h_open_utc":iso(int(h4[-1][0])) if h4 else None,
          "four_hour_rows":len(h4),"daily_rows":len(d1),
          "reason":"Included: Binance Spot history available in requested period." if h4 else "Excluded: no Binance Spot 4H candles returned in requested period."})
        if not h4: continue
        if not d1: raise RuntimeError(f"{coin}: 4H candles exist but daily candles are missing; refusing to approximate daily filter.")
        path=raw_dir/(coin.lower()+"_4h.csv"); save_4h(path,h4)
        bars=load_candles(path)
        # Keep 2018 warm-up for indicators; simulator only starts placing orders at 2019-01-01.
        datasets[coin]=bars
        filters[coin],daily_meta[coin]=daily_filter(d1,bars)
        signals[coin]=make_pullback(bars)
    if not datasets: raise RuntimeError("No assets have Binance history in the requested period.")
    if len(datasets)!=len(listing): raise RuntimeError("Internal asset universe mismatch.")
    write_csv(out/"asset_listing_dates.csv",listing)
    write_csv(out/"binance_request_log.csv",request_log)
    # The portfolio engine needs all timestamps but only counts trades from 2019-01-01.
    base=run(datasets,filters,signals,0,START,END)
    slip5=run(datasets,filters,signals,5,START,END)
    years=[]
    for year in (2019,2020,2021):
        st=int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000)
        en=int(datetime(year+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
        years.append({"year":year,**stats(run(datasets,filters,signals,0,st,en))})
    no_zec={k:v for k,v in datasets.items() if k!="ZEC"}
    no_zec_f={k:v for k,v in filters.items() if k!="ZEC"}
    no_zec_s={k:v for k,v in signals.items() if k!="ZEC"}
    without_zec=run(no_zec,no_zec_f,no_zec_s,0,START,END)
    coin_rows=coin_contributions(base)
    top3=sorted(coin_rows,key=lambda x:x["net_pnl_usdt"],reverse=True)[:3]
    top3_names={x["asset"] for x in top3}
    nd={k:v for k,v in datasets.items() if k not in top3_names}
    nf={k:v for k,v in filters.items() if k not in top3_names}
    ns={k:v for k,v in signals.items() if k not in top3_names}
    without_top3=run(nd,nf,ns,0,START,END)
    report={"status":"COMPLETED","period_utc":"2019-01-01 through 2021-12-13 inclusive",
      "warmup_utc":"2018-01-01","universe_requested":ASSETS,"excluded_ACE":True,
      "asset_listing_dates":listing,"daily_alignment":daily_meta,
      "frozen_rules":{"entry":"MA20>MA50; previous completed 4H close < previous MA20; signal completed 4H close > signal MA20; Wilder RSI14 45-65 inclusive.",
      "daily_filter":"Binance UTC 1d candles; 200-day SMA; signal allowed only if latest completed daily close timestamp <= completed 4H signal close, daily close > SMA200 and SMA200 > SMA200 from 30 completed daily closes earlier.",
      "exit":"MA20 cross below MA50 only; no RSI>80, stop, trailing, BTC filter or volume filter.",
      "execution":"Signal close; fill next 4H open; one position per asset; 5% of current portfolio equity target allocation per new position; 10 bps fee per side.",
      "sizing":"Same as prior tests: shared 10,000 USDT capital, 5% target position, pro-rata scaling across simultaneous entries."},
      "baseline_gate_2022_2026":gate_report,
      "out_of_sample":{"zero_slippage":stats(base),"yearly_independent_10000_usdt":years,
        "per_coin_contribution":coin_rows,"without_ZEC":stats(without_zec),
        "top_three_by_net_pnl":top3,"without_top_three":stats(without_top3),
        "slippage_5bps_per_side":stats(slip5)},
      "data_source":"Binance Spot API klines, sequential requests; 1.25-second pauses; no retries on HTTP 429.",
      "limitations":["Coins without 4H candles in the requested window are excluded by availability only, never by performance.",
      "2021 final evaluation ends at 2022-01-01 UTC; no future candles used for signals. Positions are liquidated at final available close.",
      "Shared capital; 5% target position per new entry; simultaneous entries are pro-rata scaled to available cash.",
      "The 2018 history is indicator warm-up only; entries and portfolio accounting start 2019-01-01.",
      "Research only; production scanner unchanged."]}
    (out/"oos_results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    lines=["# Variant A — out-of-sample Binance Spot test (2019–2021)","",
      "## Frozen baseline gate on original 2022–2026 archive","",
      f"- Trades: {gate_report['full']['trades']}; return: {gate_report['full']['return_pct']:.2f}%; max DD: {gate_report['full']['max_drawdown_pct']:.2f}%; second half: {second['return_pct']:.2f}%; without ZEC/INJ/NEAR: {no_leaders['total_return_pct']:.2f}%.",
      "- All five baseline checks passed before any Binance historical request.","",
      "## Binance listing coverage","",
      "| Coin | Included | First 4H candle UTC | 4H rows | 1D rows | Reason |","|---|---|---|---:|---:|---|"]
    for x in listing: lines.append(f"| {x['asset']} | {'Yes' if x['included'] else 'No'} | {x['first_4h_open_utc'] or '—'} | {x['four_hour_rows']} | {x['daily_rows']} | {x['reason']} |")
    lines += ["","## Out-of-sample aggregate results","",
      "| Scenario | Trades | Win rate | Ending USDT | Return | Max DD | Fees USDT |","|---|---:|---:|---:|---:|---:|---:|"]
    for label,r in [("2019–2021, 0 bps",stats(base)),("2019–2021, 5 bps/side",stats(slip5))]:
        lines.append(f"| {label} | {r['trades']} | {r['win_rate_pct']:.2f}% | {r['ending_equity_usdt']:.2f} | {r['return_pct']:.2f}% | {r['max_drawdown_pct']:.2f}% | {r['fees_usdt']:.2f} |")
    lines += ["","## Independent calendar years (each starts with 10,000 USDT)","","| Year | Trades | Win rate | Ending USDT | Return | Max DD | Fees USDT |","|---|---:|---:|---:|---:|---:|---:|"]
    for r in years: lines.append(f"| {r['year']} | {r['trades']} | {r['win_rate_pct']:.2f}% | {r['ending_equity_usdt']:.2f} | {r['return_pct']:.2f}% | {r['max_drawdown_pct']:.2f}% | {r['fees_usdt']:.2f} |")
    lines += ["","## Per-coin contribution (shared portfolio USDT)","","| Coin | Trades | Net contribution USDT |","|---|---:|---:|"]
    for x in coin_rows: lines.append(f"| {x['asset']} | {x['trades']} | {x['net_pnl_usdt']:.2f} |")
    lines += ["","## Excluding leaders","","- Without ZEC: "+f"{stats(without_zec)['trades']} trades, {stats(without_zec)['return_pct']:.2f}% return.",
      "- Top three by realized net PnL: "+", ".join(x['asset'] for x in top3)+".",
      "- Without those three: "+f"{stats(without_top3)['trades']} trades, {stats(without_top3)['return_pct']:.2f}% return.",
      "","## Interpretation","","No parameter changes or optimization were performed. Read the out-of-sample return as-is; a negative result is a failed confirmation, not a reason to retune the strategy.","",
      "Research only; production scanner unchanged."]
    (out/"VARIANT_A_OOS_2019_2021_REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    hashes=[{"file":str(f.relative_to(out)),"size_bytes":f.stat().st_size,"sha256":digest(f)}
      for f in sorted(out.rglob("*")) if f.is_file() and f.name!="sha256_manifest.csv"]
    write_csv(out/"sha256_manifest.csv",hashes)
    print(json.dumps({"baseline_gate":gate_report,"oos":report["out_of_sample"]},ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
