#!/usr/bin/env python3
"""Five-year Binance Spot USDT rolling-volume top-30 and top-50 daily-universe research.

TASK-005: evaluate both universe sizes from the same prepared candle dataset.

Uses the official unauthenticated data-api.binance.vision REST klines endpoint.
Requests are sequential and paced; HTTP 429 stops this source immediately.
"""
from __future__ import annotations
import argparse, csv, io, json, time, zipfile, hashlib
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from bisect import bisect_right
import xml.etree.ElementTree as ET

import numpy as np
import requests

START = int(datetime(2022, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
WARMUP = int(datetime(2021, 4, 1, tzinfo=timezone.utc).timestamp() * 1000)
BAR = 14_400_000
DAY = 86_400_000
MIN_VOL = 5_000_000.0
TOP_NS = (30, 50)
MAX_POSITIONS = 15
POSITION_PCT = 5.0
FEE = 0.001
INITIAL = 10_000.0
BASELINE = ["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ZEC","APE"]
STABLE = {"USDC","BUSD","FDUSD","TUSD","DAI","USDP","USDE","USDS","PYUSD","FRAX","USDD","UST","USTC","LUSD","GUSD","EUR","EURT","EURC","EURS","XAUT","PAXG","USDP","USDX","USDK","USDSB","AEUR","EURI","USD1"}
WRAPPED = {"WBTC","BTCB","WETH","WBNB","WBETH","BETH","WSTETH","RENBTC","HBTC","TBTC","BTCST","BBTC","WAVAX","WFTM","WONE","WMATIC","WGLMR","WROSE","WCELO","WCFG","WTRX","WNEAR","WADA","WXTZ","WBNB"}
LEVERAGED_SUFFIXES = ("UP","DOWN","BULL","BEAR","3L","3S","5L","5S")
ACE_INCIDENT_MS = int(datetime(2026,11,22,tzinfo=timezone.utc).timestamp()*1000)
API_BASE = "https://data-api.binance.vision"
SESSION = requests.Session()
REQUESTS = 0
RATE_LIMITED = False

class RateLimited(RuntimeError): pass

def get(url, params=None, binary=False):
    global REQUESTS, RATE_LIMITED
    time.sleep(0.25)
    r = SESSION.get(url, params=params, timeout=45)
    REQUESTS += 1
    if r.status_code == 429:
        RATE_LIMITED = True
        raise RateLimited(f"HTTP 429 from {API_BASE}; Binance source stopped immediately after request {REQUESTS}.")
    if r.status_code == 404:
        return None
    if r.status_code == 400:
        try:
            error = r.json()
        except Exception:
            error = {}
        if error.get("code") == -1121:
            return None
    r.raise_for_status()
    return r.content if binary else r.json()

def is_excluded_base(base):
    return (base in STABLE or base in WRAPPED or base.endswith(LEVERAGED_SUFFIXES))

def discover_and_download():
    global RATE_LIMITED
    info=get(API_BASE+"/api/v3/exchangeInfo")
    if not isinstance(info,dict):
        raise RuntimeError("data-api.binance.vision exchangeInfo returned an unexpected response")
    current={}
    for item in info.get("symbols",[]):
        if (item.get("quoteAsset")=="USDT" and item.get("status")=="TRADING"
            and item.get("isSpotTradingAllowed",True)):
            base=item.get("baseAsset","").upper()
            if base and not is_excluded_base(base):
                current[base+"USDT"]=item
    candidates=dict(current)
    for asset in BASELINE:
        candidates.setdefault(asset+"USDT",{})
    symbols=sorted(candidates)
    datasets={}
    now_ms=int(time.time()*1000)
    stats={
        "source":"https://data-api.binance.vision/api/v3",
        "current_exchange_info_usdt_symbols":len(current),
        "baseline_legacy_symbols_added":len(set(BASELINE)-{s[:-4] for s in current}),
        "candidate_symbols":len(symbols),
        "klines_calls":0,"bars_received":0,"symbols_with_data":0,
        "symbols_without_data":0,"requests":REQUESTS,"rate_limited":False,
        "request_pause_seconds":0.25,"interval":"4h","limit_per_request":1000,
        "candidate_pool_note":"Current TRADING Binance Spot USDT exchangeInfo symbols plus fixed-14 legacy symbols; not a complete historical symbol catalogue."
    }
    for ix,symbol in enumerate(symbols,1):
        rows=[]
        cursor=WARMUP
        meta=candidates[symbol]
        onboard=meta.get("onboardDate")
        if onboard:
            try: cursor=max(cursor,int(onboard))
            except (TypeError,ValueError): pass
        while cursor<now_ms:
            payload=get(API_BASE+"/api/v3/klines",params={
                "symbol":symbol,"interval":"4h","startTime":cursor,
                "endTime":now_ms,"limit":1000
            })
            stats["klines_calls"]+=1
            if payload is None or not isinstance(payload,list) or not payload:
                break
            for k in payload:
                ts=int(k[0]); close_ts=int(k[6])
                if ts<WARMUP or close_ts>=now_ms:
                    continue
                rows.append((ts,float(k[1]),float(k[2]),float(k[3]),float(k[4]),
                             float(k[5]),float(k[7]),int(float(k[8]))))
            last_open=int(payload[-1][0])
            next_cursor=last_open+BAR
            if next_cursor<=cursor:
                raise RuntimeError(f"Non-advancing Binance kline pagination for {symbol}: cursor={cursor}, last_open={last_open}")
            cursor=next_cursor
            if len(payload)<1000:
                break
        if rows:
            rows.sort(key=lambda x:x[0]); dedup={}
            for row in rows: dedup[row[0]]=row
            datasets[symbol]=[dedup[k] for k in sorted(dedup)]
            stats["symbols_with_data"]+=1
            stats["bars_received"]+=len(datasets[symbol])
        else:
            stats["symbols_without_data"]+=1
        if ix%25==0 or ix==len(symbols):
            print(f"Binance data-api klines: {ix}/{len(symbols)} symbols; {stats['klines_calls']} requests; {stats['bars_received']} closed 4H bars",flush=True)
    stats["requests"]=REQUESTS
    stats["rate_limited"]=RATE_LIMITED
    return datasets,stats

def rolling_mean(values, period):
    return [None if i+1<period else sum(values[i-period+1:i+1])/period for i in range(len(values))]

def rsi_wilder(values, period=14):
    out=[None]*len(values)
    if len(values)<=period: return out
    gains=[0.0]*len(values); losses=[0.0]*len(values)
    for i in range(1,len(values)):
        delta=values[i]-values[i-1]
        gains[i]=max(delta,0.0); losses[i]=max(-delta,0.0)
    ag=sum(gains[1:period+1])/period
    al=sum(losses[1:period+1])/period
    out[period]=100.0 if al==0 and ag>0 else (50.0 if al==0 else 100-100/(1+ag/al))
    for i in range(period+1,len(values)):
        ag=(ag*(period-1)+gains[i])/period
        al=(al*(period-1)+losses[i])/period
        out[i]=100.0 if al==0 and ag>0 else (50.0 if al==0 else 100-100/(1+ag/al))
    return out

def prepare_assets(datasets, start_ms):
    all_ts=[]
    for rows in datasets.values():
        all_ts.extend(r[0] for r in rows if r[0]>=start_ms)
    if not all_ts: raise RuntimeError("No Binance 4H bars found in evaluation window")
    first=start_ms
    last=max(all_ts)
    timeline=list(range(first,last+BAR,BAR))
    n=len(timeline)
    prepared={}
    for symbol,rows in datasets.items():
        local_ts=[r[0] for r in rows]
        opens=[r[1] for r in rows]; highs=[r[2] for r in rows]; lows=[r[3] for r in rows]
        closes=[r[4] for r in rows]; quote=[r[6] for r in rows]
        ma20=rolling_mean(closes,20); ma50=rolling_mean(closes,50); rsi=rsi_wilder(closes,14)
        daily_groups=defaultdict(list)
        for row in rows: daily_groups[row[0]//DAY*DAY].append(row)
        daily=[]
        for day,bars in sorted(daily_groups.items()):
            bars.sort(key=lambda x:x[0])
            if bars and bars[-1][0]+BAR==day+DAY:
                daily.append((day+DAY,bars[-1][4]))
        daily_ends=[x[0] for x in daily]
        daily_closes=[x[1] for x in daily]
        daily_sma=rolling_mean(daily_closes,200)
        # Sparse arrays keyed to global 4H index; NaN means no candle.
        arr={k:np.full(n,np.nan,dtype=float) for k in ("open","high","low","close","volume24","spread","slope","rsi")}
        valid=np.zeros(n,dtype=bool); entry=np.zeros(n,dtype=bool); exit_=np.zeros(n,dtype=bool); eligible=np.zeros(n,dtype=bool)
        for i,ts in enumerate(local_ts):
            if ts<first or ts>last or (ts-first)%BAR: continue
            g=(ts-first)//BAR
            valid[g]=True
            arr["open"][g]=opens[i]; arr["high"][g]=highs[i]; arr["low"][g]=lows[i]; arr["close"][g]=closes[i]
            if i>=5 and all(local_ts[j]==local_ts[j-1]+BAR for j in range(i-5,i+1)):
                vol24=sum(quote[i-5:i+1])
                arr["volume24"][g]=vol24
            else: vol24=None
            j=bisect_right(daily_ends,ts+BAR)-1
            daily_ok=j>=229 and daily_sma[j] is not None and daily_sma[j-30] is not None
            if daily_ok:
                arr["slope"][g]=(daily_sma[j]/daily_sma[j-30]-1.0)*100.0
                price_ok=closes[i]>daily_sma[j] and daily_sma[j]>daily_sma[j-30]
            else: price_ok=False
            if ma20[i] is not None and ma50[i] is not None and ma20[i]!=0:
                arr["spread"][g]=(ma20[i]/ma50[i]-1.0)*100.0 if ma50[i] else np.nan
            if rsi[i] is not None: arr["rsi"][g]=rsi[i]
            if i>0 and ma20[i] is not None and ma50[i] is not None and ma20[i-1] is not None and ma50[i-1] is not None:
                entry[g]=(ma20[i]>ma50[i] and closes[i-1]<ma20[i-1] and closes[i]>ma20[i]
                          and rsi[i] is not None and 45.0<=rsi[i]<=65.0 and price_ok)
                exit_[g]=(ma20[i-1]>=ma50[i-1] and ma20[i]<ma50[i])
            if vol24 is not None and vol24>=MIN_VOL and daily_ok and symbol[:-4]!="ACE":
                eligible[g]=True
            if symbol[:-4]=="ACE" and ts+BAR>=ACE_INCIDENT_MS:
                eligible[g]=False
        # Seed the 2022-01-01 universe from the last fully closed bar ending at the boundary.
        seed_volume = np.nan
        seed_eligible = False
        seed_i = bisect_right(local_ts, start_ms - BAR) - 1
        if seed_i >= 5 and local_ts[seed_i] == start_ms - BAR:
            if all(local_ts[j] == local_ts[j-1] + BAR for j in range(seed_i-5, seed_i+1)):
                seed_volume = float(sum(quote[seed_i-5:seed_i+1]))
                seed_close = local_ts[seed_i] + BAR
                seed_day_i = bisect_right(daily_ends, seed_close) - 1
                seed_daily_ok = seed_day_i >= 229 and daily_sma[seed_day_i] is not None and daily_sma[seed_day_i-30] is not None
                seed_eligible = seed_daily_ok and seed_volume >= MIN_VOL and symbol[:-4] != "ACE"
        prepared[symbol]={**arr,"valid":valid,"entry":entry,"exit":exit_,"eligible":eligible,
                          "seed_volume24":seed_volume,"seed_eligible":seed_eligible}
    return timeline,prepared

def rank_daily_universe(prepared, t=None, initial=False, top_n=30):
    pool=[]
    for symbol,data in prepared.items():
        eligible = data["seed_eligible"] if initial else (t is not None and data["valid"][t] and data["eligible"][t])
        volume = data["seed_volume24"] if initial else (data["volume24"][t] if t is not None else np.nan)
        if eligible and np.isfinite(volume):
            pool.append((symbol,float(volume)))
    pool.sort(key=lambda x:(-x[1],x[0]))
    return [symbol for symbol,_ in pool[:top_n]], len(pool)

def build_events(timeline, prepared, dynamic=True, top_n=30):
    n=len(timeline); open_set=set(); pending_e=defaultdict(list); pending_x=defaultdict(list)
    entries=defaultdict(list); exits=defaultdict(list)
    eligible_counts=[]; signal_counts=[]; retained_counts=[]; accepted_counts=[]; baseline_intersections=[]
    frequency=defaultdict(int); refresh_count=0
    baseline_set={x+"USDT" for x in BASELINE if x+"USDT" in prepared}
    current_top, initial_eligible_count = rank_daily_universe(prepared, initial=True, top_n=top_n)
    for t in range(n):
        for a in pending_x.pop(t,[]):
            open_set.discard(a); exits[t].append(a)
        for a in pending_e.pop(t,[]):
            if prepared[a]["valid"][t] and a not in open_set:
                open_set.add(a); entries[t].append(a)
        exit_now=[]
        for a in list(open_set):
            d=prepared[a]
            if d["valid"][t] and d["exit"][t] and t+1<n and d["valid"][t+1]:
                exit_now.append(a)
        if dynamic:
            # Refresh only on UTC daily closes; hold the selected list intraday.
            if (timeline[t]+BAR) % DAY == 0:
                current_top, _ = rank_daily_universe(prepared, t=t, top_n=top_n)
                refresh_count += 1
            eligible_now=sum(1 for d in prepared.values()
                             if d["valid"][t] and d["eligible"][t] and np.isfinite(d["volume24"][t]))
            eligible_counts.append(eligible_now)
            retained_counts.append(len(current_top))
            baseline_intersections.append(len(set(current_top) & baseline_set))
            candidates=[]
            for a in current_top:
                d=prepared[a]
                if d["valid"][t] and d["entry"][t] and a not in open_set and np.isfinite(d["spread"][t]) and np.isfinite(d["slope"][t]) and np.isfinite(d["rsi"][t]):
                    candidates.append((a,float(d["spread"][t]),float(d["slope"][t]),abs(float(d["rsi"][t])-55.0),float(d["volume24"][t])))
            candidates.sort(key=lambda x:(-x[1],-x[2],x[3],-x[4],x[0]))
            signal_counts.append(len(candidates))
        else:
            candidates=[]
            for a in sorted(baseline_set):
                d=prepared[a]
                if d["valid"][t] and d["entry"][t] and a not in open_set:
                    candidates.append((a,0,0,0,0))
            signal_counts.append(len(candidates))
        slots=max(0,MAX_POSITIONS-len(open_set)+len(exit_now))
        accepted=0
        for item in candidates[:slots]:
            a=item[0]
            if t+1<n and prepared[a]["valid"][t+1]:
                pending_e[t+1].append(a); frequency[a]+=1; accepted+=1
        accepted_counts.append(accepted)
        if exit_now: pending_x[t+1].extend(exit_now)
    if dynamic:
        stats={"eligible_mean":float(np.mean(eligible_counts)) if eligible_counts else 0,
               "eligible_median":float(np.median(eligible_counts)) if eligible_counts else 0,
               "eligible_max":max(eligible_counts,default=0),
               "retained_mean":float(np.mean(retained_counts)) if retained_counts else 0,
               "retained_median":float(np.median(retained_counts)) if retained_counts else 0,
               "fixed14_intersection_mean":float(np.mean(baseline_intersections)) if baseline_intersections else 0,
               "fixed14_intersection_median":float(np.median(baseline_intersections)) if baseline_intersections else 0,
               "signals_mean":float(np.mean(signal_counts)) if signal_counts else 0,
               "signals_median":float(np.median(signal_counts)) if signal_counts else 0,
               "signals_max":max(signal_counts,default=0),
               "accepted_mean":float(np.mean(accepted_counts)) if accepted_counts else 0,
               "accepted_max":max(accepted_counts,default=0),
               "daily_universe_refreshes":refresh_count,
               "initial_eligible_assets":initial_eligible_count,
               "top15_frequency":sorted([{"symbol":k,"accepted_entries":v} for k,v in frequency.items()],key=lambda x:(-x["accepted_entries"],x["symbol"]))}
    else:
        stats={"baseline_assets_available":len(baseline_set),"baseline_assets_missing":sorted({x+"USDT" for x in BASELINE}-baseline_set)}
    return entries,exits,stats

def simulate(timeline,prepared,entries,exits,slippage_bps):
    slip=slippage_bps/10000.0; fee=FEE
    cash=INITIAL; positions={}; last_close={}; peak=INITIAL; maxdd=0.0; trades=[]; curve=[]; fee_total=0.0; max_open=0
    for t,ts in enumerate(timeline):
        # Exits at next candle open precede new entries.
        for a in exits.get(t,[]):
            if a not in positions or not prepared[a]["valid"][t]: continue
            d=prepared[a]; pos=positions.pop(a); fill=float(d["open"][t])*(1-slip)
            exit_fee=pos["qty"]*fill*fee; proceeds=pos["qty"]*fill-exit_fee; cash+=proceeds; fee_total+=exit_fee
            trades.append({"symbol":a,"entry_ms":pos["entry_ms"],"exit_ms":ts,"entry_price":pos["entry"],"exit_price":fill,
                           "allocated_cash":pos["allocated"],"net_pnl":proceeds-pos["allocated"],"entry_fee":pos["entry_fee"],
                           "exit_fee":exit_fee,"bars_held":(ts-pos["entry_ms"])//BAR,"exit_reason":"MA20_MA50_REVERSE"})
        new=[a for a in entries.get(t,[]) if a not in positions and prepared[a]["valid"][t]]
        if new:
            equity_open=cash
            for a,p in positions.items():
                price=float(prepared[a]["open"][t]) if prepared[a]["valid"][t] else last_close.get(a,p["entry"])
                equity_open+=p["qty"]*price*(1-slip)*(1-fee)
            alloc=min(equity_open*POSITION_PCT/100.0,cash/len(new)) if cash>0 else 0.0
            for a in sorted(new):
                if alloc<=0: break
                fill=float(prepared[a]["open"][t])*(1+slip)
                qty=alloc/(fill*(1+fee)); entry_fee=qty*fill*fee
                positions[a]={"qty":qty,"allocated":alloc,"entry":fill,"entry_fee":entry_fee,"entry_ms":ts}
                cash-=alloc; fee_total+=entry_fee
        mark=cash; adverse=cash; exposure=0.0
        for a,p in positions.items():
            d=prepared[a]
            if d["valid"][t]:
                close=float(d["close"][t]); low=float(d["low"][t]); last_close[a]=close
            else:
                close=last_close.get(a,p["entry"]); low=close
            mark+=p["qty"]*close*(1-slip)*(1-fee)
            adverse+=p["qty"]*low*(1-slip)*(1-fee)
            exposure+=p["qty"]*close
        peak=max(peak,mark)
        if peak>0: maxdd=max(maxdd,(peak-adverse)/peak)
        curve.append({"timestamp":ts,"equity":mark,"cash":cash,"open_positions":len(positions),"gross_exposure":exposure})
        max_open=max(max_open,len(positions))
    final_ts=timeline[-1]
    for a,p in list(positions.items()):
        fill=last_close.get(a,p["entry"])*(1-slip)
        exit_fee=p["qty"]*fill*fee; proceeds=p["qty"]*fill-exit_fee; cash+=proceeds; fee_total+=exit_fee
        trades.append({"symbol":a,"entry_ms":p["entry_ms"],"exit_ms":final_ts,"entry_price":p["entry"],"exit_price":fill,
                       "allocated_cash":p["allocated"],"net_pnl":proceeds-p["allocated"],"entry_fee":p["entry_fee"],
                       "exit_fee":exit_fee,"bars_held":(final_ts-p["entry_ms"])//BAR,"exit_reason":"DATA_END"})
    peak=max(peak,cash)
    if peak>0: maxdd=max(maxdd,(peak-cash)/peak)
    if curve:
        curve[-1]["equity"]=cash; curve[-1]["cash"]=cash; curve[-1]["open_positions"]=0
    wins=sum(x["net_pnl"]>0 for x in trades)
    losses=sum(x["net_pnl"]<0 for x in trades)
    by_asset=defaultdict(float)
    for x in trades: by_asset[x["symbol"]]+=x["net_pnl"]
    top3=sorted([{"symbol":k,"net_pnl_usdt":round(v,2)} for k,v in by_asset.items()],key=lambda x:(-x["net_pnl_usdt"],x["symbol"]))[:3]
    return {"trades":trades,"equity_curve":curve,"trade_count":len(trades),"win_rate_pct":wins/len(trades)*100 if trades else 0,
            "ending_equity_usdt":cash,"return_pct":(cash/INITIAL-1)*100,"max_drawdown_pct":maxdd*100,
            "fees_usdt":fee_total,"max_open_positions":max_open,"top3":top3,"net_by_asset":dict(by_asset)}

def period_stats(result,timeline,start_ms,end_ms,label):
    curve=result["equity_curve"]
    idx=[i for i,x in enumerate(curve) if start_ms<=x["timestamp"]<end_ms]
    if not idx: return {"period":label,"status":"NO_DATA"}
    vals=[curve[i]["equity"] for i in idx]
    start_eq=curve[idx[0]-1]["equity"] if idx[0]>0 else INITIAL
    end_eq=vals[-1]
    peak=start_eq; dd=0
    for v in vals:
        peak=max(peak,v); dd=max(dd,(peak-v)/peak if peak else 0)
    ts=[x for x in result["trades"] if start_ms<=x["exit_ms"]<end_ms]
    return {"period":label,"trades":len(ts),"win_rate_pct":sum(x["net_pnl"]>0 for x in ts)/len(ts)*100 if ts else 0,
            "start_equity_usdt":start_eq,"end_equity_usdt":end_eq,"return_pct":(end_eq/start_eq-1)*100 if start_eq else 0,
            "max_drawdown_pct":dd*100,"fees_usdt":sum(x["entry_fee"]+x["exit_fee"] for x in ts)}

def run_experiment(timeline,prepared,dynamic,top_n=30):
    entries,exits,selection=build_events(timeline,prepared,dynamic,top_n=top_n)
    sims={}
    for slip in (0,2,5):
        sims[str(slip)]=simulate(timeline,prepared,entries,exits,slip)
    base=sims["0"]
    start=timeline[0]; end=timeline[-1]+BAR; mid=start+(end-start)//2
    years=[]
    for y in range(datetime.fromtimestamp(start/1000,timezone.utc).year,datetime.fromtimestamp((end-1)/1000,timezone.utc).year+1):
        st=int(datetime(y,1,1,tzinfo=timezone.utc).timestamp()*1000)
        en=int(datetime(y+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
        years.append(period_stats(base,timeline,st,en,str(y)))
    halves=[period_stats(base,timeline,start,mid,"first_half"),period_stats(base,timeline,mid,end,"second_half")]
    return {"selection":selection,"scenarios":{k:{kk:v for kk,v in s.items() if kk not in ("trades","equity_curve","net_by_asset")} for k,s in sims.items()},
            "yearly_0bps":years,"halves_0bps":halves,"top3_0bps":base["top3"],
            "top15_frequency":selection.get("top15_frequency",[]),
            "trade_samples":{k:s["trades"] for k,s in sims.items()},
            "net_by_asset_0bps":base["net_by_asset"]}

def main():
    p=argparse.ArgumentParser(); p.add_argument("--output",required=True); p.add_argument("--data-dir",default="/tmp/binance_top30_top50")
    args=p.parse_args(); out=Path(args.output); data_dir=Path(args.data_dir); data_dir.mkdir(parents=True,exist_ok=True)
    cached=Path("research/results/binance_top30_top50_summary.json")
    if cached.exists():
        try:
            cached_data=json.loads(cached.read_text(encoding="utf-8"))
            if cached_data.get("status") in ("COMPLETED","ABORTED_429"):
                out.parent.mkdir(parents=True,exist_ok=True)
                out.write_text(json.dumps(cached_data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
                print("Reusing terminal TASK-005 result artifact; no duplicate Binance requests.",flush=True)
                if cached_data.get("status")=="ABORTED_429":
                    raise SystemExit(2)
                return
        except (OSError,ValueError):
            pass
    result={"source":"Binance public Spot REST klines via data-api.binance.vision","status":"STARTED","requested_universes":[30,50],"exclusions":{"stablecoins":sorted(STABLE),"wrapped_bridged":sorted(WRAPPED),"leveraged_suffixes":list(LEVERAGED_SUFFIXES),"incident":{"ACE":"2026-11-22 onward; no clear timestamp supplied"}}}
    try:
        datasets,download=discover_and_download()
        result["download"]=download
        if RATE_LIMITED: raise RateLimited("HTTP 429")
        if not datasets: raise RuntimeError("No Binance USDT 4H archive datasets were retrieved")
        result["candidate_symbol_count"]=len(datasets)
        result["first_bar_utc"]=datetime.fromtimestamp(min(v[0][0] for v in datasets.values())/1000,timezone.utc).isoformat()
        result["last_bar_utc"]=datetime.fromtimestamp(max(v[-1][0] for v in datasets.values())/1000,timezone.utc).isoformat()
        timeline,prepared=prepare_assets(datasets,START)
        result["timeline"]={"4h_timestamps":len(timeline),"first_utc":datetime.fromtimestamp(timeline[0]/1000,timezone.utc).isoformat(),
                            "last_utc":datetime.fromtimestamp(timeline[-1]/1000,timezone.utc).isoformat()}
        dynamic30=run_experiment(timeline,prepared,True,top_n=30)
        dynamic50=run_experiment(timeline,prepared,True,top_n=50)
        fixed=run_experiment(timeline,prepared,False)
        result["dynamic_top30_daily"]=dynamic30
        result["dynamic_top50_daily"]=dynamic50
        result["fixed14_same_engine"]=fixed
        result["fixed14_assets_missing"]=fixed["selection"].get("baseline_assets_missing",[])
        baseline=fixed["scenarios"]["0"]
        result["baseline_reproduction_gate"]={"expected_trades":256,"expected_return_pct":37.08,"expected_max_dd_pct":23.83,
            "actual":baseline,"matches_reference":baseline["trade_count"]==256 and abs(baseline["return_pct"]-37.08)<0.15 and abs(baseline["max_drawdown_pct"]-23.83)<0.15}
        result["status"]="COMPLETED"
    except RateLimited as e:
        result["status"]="ABORTED_429"; result["error"]=str(e); result["download"]={"requests":REQUESTS,"rate_limited":True}
    except Exception as e:
        result["status"]="FAILED"; result["error"]=repr(e); result["download"]={"requests":REQUESTS,"rate_limited":RATE_LIMITED}
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k not in ("dynamic_top30_daily","dynamic_top50_daily","fixed14_same_engine")},ensure_ascii=False,indent=2),flush=True)
    if result["status"]!="COMPLETED": raise SystemExit(2)

if __name__=="__main__": main()
