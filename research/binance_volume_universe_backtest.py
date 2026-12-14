#!/usr/bin/env python3
"""Five-year Binance Spot USDT rolling-volume universe research.

Downloads only public Binance Vision archives. Stops this source immediately on HTTP 429.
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
TOP_N = 500
MAX_POSITIONS = 15
POSITION_PCT = 5.0
FEE = 0.001
INITIAL = 10_000.0
BASELINE = ["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ZEC","APE"]
STABLE = {"USDC","BUSD","FDUSD","TUSD","DAI","USDP","USDE","USDS","PYUSD","FRAX","USDD","UST","USTC","LUSD","GUSD","EUR","EURT","EURC","EURS","XAUT","PAXG","USDP","USDX","USDK","USDSB","AEUR","EURI","USD1"}
WRAPPED = {"WBTC","BTCB","WETH","WBNB","WBETH","BETH","WSTETH","RENBTC","HBTC","TBTC","BTCST","BBTC","WAVAX","WFTM","WONE","WMATIC","WGLMR","WROSE","WCELO","WCFG","WTRX","WNEAR","WADA","WXTZ","WBNB"}
LEVERAGED_SUFFIXES = ("UP","DOWN","BULL","BEAR","3L","3S","5L","5S")
ACE_INCIDENT_MS = int(datetime(2026,11,22,tzinfo=timezone.utc).timestamp()*1000)
BASE_URL = "https://data.binance.vision/"
SESSION = requests.Session()
REQUESTS = 0
RATE_LIMITED = False

class RateLimited(RuntimeError): pass

def get(url, params=None, binary=False):
    global REQUESTS, RATE_LIMITED
    time.sleep(0.12)
    r = SESSION.get(url, params=params, timeout=60)
    REQUESTS += 1
    if r.status_code == 429:
        RATE_LIMITED = True
        raise RateLimited("Binance Vision returned HTTP 429; stopped Binance source immediately.")
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return r.content if binary else r.text

def local(tag):
    return tag.rsplit("}",1)[-1]

def list_s3(prefix, delimiter=None):
    token = None
    keys, prefixes = [], []
    while True:
        params = {"list-type":"2","prefix":prefix,"max-keys":"1000"}
        if delimiter: params["delimiter"] = delimiter
        if token: params["continuation-token"] = token
        raw = get(BASE_URL, params)
        root = ET.fromstring(raw)
        for node in root.iter():
            name = local(node.tag)
            if name == "Key" and node.text: keys.append(node.text)
            elif name == "Prefix" and node.text: prefixes.append(node.text)
        truncated = next((x.text for x in root.iter() if local(x.tag)=="IsTruncated"),"false")
        token = next((x.text for x in root.iter() if local(x.tag)=="NextContinuationToken"),None)
        if truncated.lower() != "true": break
        if not token: raise RuntimeError("S3 listing truncated without continuation token")
    return keys, prefixes

def parse_zip(raw, symbol, source_key):
    out=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        bad=z.testzip()
        if bad: raise RuntimeError(f"ZIP CRC failure {source_key}: {bad}")
        for name in z.namelist():
            with z.open(name) as f:
                text=f.read().decode("utf-8-sig")
            for row in csv.reader(io.StringIO(text)):
                if not row or not row[0].strip().isdigit(): continue
                ts=int(row[0]); close_ts=int(row[6])
                if ts > 100_000_000_000_000: ts//=1000
                if close_ts > 100_000_000_000_000: close_ts//=1000
                if ts < WARMUP or ts >= int(datetime(2026,12,15,tzinfo=timezone.utc).timestamp()*1000): continue
                out.append((ts,float(row[1]),float(row[2]),float(row[3]),float(row[4]),float(row[5]),float(row[7]),int(float(row[8]))))
    return out

def is_excluded_base(base):
    return (base in STABLE or base in WRAPPED or base.endswith(LEVERAGED_SUFFIXES))

def discover_and_download():
    global RATE_LIMITED
    raw_info=get("https://api.binance.com/api/v3/exchangeInfo")
    info=json.loads(raw_info)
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
    stats={"current_exchange_info_usdt_symbols":len(current),"baseline_legacy_symbols_added":len(set(BASELINE)-{s[:-4] for s in current}),
           "candidate_symbols":len(symbols),"monthly_files_downloaded":0,"daily_files_downloaded":0,
           "missing_files_404":0,"invalid_zip_files":0,"rows_read":0,"requests":REQUESTS,
           "rate_limited":False,"zip_crc_verified":True,
           "candidate_pool_note":"Current TRADING Binance Spot USDT exchangeInfo symbols plus fixed-14 legacy symbols; not a complete historical symbol catalogue."}
    first_month=datetime(2021,4,1,tzinfo=timezone.utc)
    last_month=datetime(2026,11,1,tzinfo=timezone.utc)
    months=[]
    cursor=first_month
    while cursor<=last_month:
        months.append(cursor.strftime("%Y-%m"))
        cursor=(cursor.replace(day=28)+timedelta(days=4)).replace(day=1)
    daily_dates=[(datetime(2026,12,1,tzinfo=timezone.utc)+timedelta(days=i)).strftime("%Y-%m-%d") for i in range(13)]
    for ix,symbol in enumerate(symbols,1):
        meta=candidates[symbol]
        onboard=meta.get("onboardDate")
        symbol_start=first_month
        if onboard:
            try:
                onboard_dt=datetime.fromtimestamp(int(onboard)/1000,timezone.utc).replace(day=1,hour=0,minute=0,second=0,microsecond=0)
                if onboard_dt>symbol_start: symbol_start=onboard_dt
            except Exception:
                pass
        rows=[]
        for month in months:
            month_dt=datetime.strptime(month,"%Y-%m").replace(tzinfo=timezone.utc)
            if month_dt<symbol_start: continue
            key=f"data/spot/monthly/klines/{symbol}/4h/{symbol}-4h-{month}.zip"
            raw=get(BASE_URL+key,binary=True)
            if raw is None:
                stats["missing_files_404"]+=1
                continue
            try:
                parsed=parse_zip(raw,symbol,key)
            except Exception:
                stats["invalid_zip_files"]+=1
                continue
            rows.extend(parsed); stats["monthly_files_downloaded"]+=1; stats["rows_read"]+=len(parsed)
        for day in daily_dates:
            key=f"data/spot/daily/klines/{symbol}/4h/{symbol}-4h-{day}.zip"
            raw=get(BASE_URL+key,binary=True)
            if raw is None:
                stats["missing_files_404"]+=1
                continue
            try:
                parsed=parse_zip(raw,symbol,key)
            except Exception:
                stats["invalid_zip_files"]+=1
                continue
            rows.extend(parsed); stats["daily_files_downloaded"]+=1; stats["rows_read"]+=len(parsed)
        if rows:
            rows.sort(key=lambda x:x[0]); dedup={}
            for row in rows: dedup[row[0]]=row
            datasets[symbol]=[dedup[k] for k in sorted(dedup)]
        if ix%50==0:
            print(f"Binance archive download: {ix}/{len(symbols)} candidate symbols; {stats['monthly_files_downloaded']} monthly ZIPs; {stats['rows_read']} rows",flush=True)
    stats["requests"]=REQUESTS; stats["rate_limited"]=RATE_LIMITED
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
    from research.backtest_v1 import sma_series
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
        ma20=sma_series(closes,20); ma50=sma_series(closes,50); rsi=rsi_wilder(closes,14)
        daily_groups=defaultdict(list)
        for row in rows: daily_groups[row[0]//DAY*DAY].append(row)
        daily=[]
        for day,bars in sorted(daily_groups.items()):
            bars.sort(key=lambda x:x[0])
            if bars and bars[-1][0]+BAR==day+DAY:
                daily.append((day+DAY,bars[-1][4]))
        daily_ends=[x[0] for x in daily]
        daily_closes=[x[1] for x in daily]
        daily_sma=sma_series(daily_closes,200)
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
        prepared[symbol]={**arr,"valid":valid,"entry":entry,"exit":exit_,"eligible":eligible}
    return timeline,prepared

def build_events(timeline, prepared, dynamic=True):
    n=len(timeline); open_set=set(); pending_e=defaultdict(list); pending_x=defaultdict(list)
    entries=defaultdict(list); exits=defaultdict(list)
    eligible_counts=[]; signal_counts=[]; top500_counts=[]; accepted_counts=[]
    frequency=defaultdict(int)
    baseline_set={x+"USDT" for x in BASELINE if x+"USDT" in prepared}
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
            pool=[]
            for a,d in prepared.items():
                if d["valid"][t] and d["eligible"][t] and np.isfinite(d["volume24"][t]):
                    pool.append((a,float(d["volume24"][t])))
            eligible_counts.append(len(pool))
            pool.sort(key=lambda x:(-x[1],x[0]))
            top=pool[:TOP_N]
            top500_counts.append(len(top))
            top_set={x[0] for x in top}
            candidates=[]
            for a,_ in top:
                d=prepared[a]
                if d["entry"][t] and a not in open_set and np.isfinite(d["spread"][t]) and np.isfinite(d["slope"][t]) and np.isfinite(d["rsi"][t]):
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
        chosen=candidates[:slots]
        accepted_counts.append(len(chosen))
        for item in chosen:
            a=item[0]
            if t+1<n and prepared[a]["valid"][t+1]:
                pending_e[t+1].append(a); frequency[a]+=1
        if exit_now: pending_x[t+1].extend(exit_now)
    stats={}
    if dynamic:
        stats={"eligible_mean":float(np.mean(eligible_counts)) if eligible_counts else 0,
               "eligible_median":float(np.median(eligible_counts)) if eligible_counts else 0,
               "eligible_max":max(eligible_counts,default=0),
               "top500_mean":float(np.mean(top500_counts)) if top500_counts else 0,
               "signals_mean":float(np.mean(signal_counts)) if signal_counts else 0,
               "signals_median":float(np.median(signal_counts)) if signal_counts else 0,
               "signals_max":max(signal_counts,default=0),
               "accepted_mean":float(np.mean(accepted_counts)) if accepted_counts else 0,
               "accepted_max":max(accepted_counts,default=0),
               "top15_frequency":sorted([{"symbol":k,"accepted_entries":v} for k,v in frequency.items()],key=lambda x:(-x["accepted_entries"],x["symbol"]))}
    else: stats={"baseline_assets_available":len(baseline_set),"baseline_assets_missing":sorted({x+"USDT" for x in BASELINE}-baseline_set)}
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

def run_experiment(timeline,prepared,dynamic):
    entries,exits,selection=build_events(timeline,prepared,dynamic)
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
    p=argparse.ArgumentParser(); p.add_argument("--output",required=True); p.add_argument("--data-dir",default="/tmp/binance_top500")
    args=p.parse_args(); out=Path(args.output); data_dir=Path(args.data_dir); data_dir.mkdir(parents=True,exist_ok=True)
    result={"source":"Binance public Spot archive","status":"STARTED","exclusions":{"stablecoins":sorted(STABLE),"wrapped_bridged":sorted(WRAPPED),"leveraged_suffixes":list(LEVERAGED_SUFFIXES),"incident":{"ACE":"2026-11-22 onward; no clear timestamp supplied"}}}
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
        dynamic=run_experiment(timeline,prepared,True)
        fixed=run_experiment(timeline,prepared,False)
        result["dynamic_top500"]=dynamic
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
    print(json.dumps({k:v for k,v in result.items() if k not in ("dynamic_top500","fixed14_same_engine")},ensure_ascii=False,indent=2),flush=True)
    if result["status"]!="COMPLETED": raise SystemExit(2)

if __name__=="__main__": main()
