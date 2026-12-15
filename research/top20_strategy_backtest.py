#!/usr/bin/env python3
"""TASK-008: frozen top-20 strategy replay on the shared TASK-004 top-100 engine.

Signals are evaluated only after a completed candle and queued for next-bar OPEN.
No parameter search, no external data fallback, and HTTP 429 aborts the Binance source.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import math
import sys
import numpy as np

try:
    from research import binance_top100_daily_backtest as base
except ModuleNotFoundError:
    import binance_top100_daily_backtest as base

START, BAR, DAY = base.START, base.BAR, base.DAY
WEEK = 7 * DAY
INITIAL, FEE = base.INITIAL, base.FEE
MAX_POSITIONS, POSITION_PCT = base.MAX_POSITIONS, base.POSITION_PCT
TOP_N = base.TOP_N

# The exact rules/parameters are frozen in the TASK-008 preregistration document.
RULES = {
 "donchian20_sma200_4h": {"tf":"4H+1D","entry":"4H close crosses above prior 20-bar high; daily close > SMA200","exit":"4H close below prior 10-bar low"},
 "donchian55_daily": {"tf":"1D","entry":"daily close crosses above prior 55-day high","exit":"daily close below prior 20-day low"},
 "golden_cross_50_200": {"tf":"1D","entry":"daily SMA50 crosses above SMA200","exit":"daily SMA50 crosses below SMA200"},
 "ema20_50_daily_trend": {"tf":"4H+1D","entry":"4H EMA20 crosses above EMA50 and daily close > SMA200","exit":"EMA20 crosses below EMA50 or daily close < SMA200"},
 "supertrend_10_3": {"tf":"4H","entry":"Supertrend ATR10 factor 3 flips bullish","exit":"Supertrend flips bearish"},
 "weekly_momentum_1w": {"tf":"1W","entry":"completed weekly close > previous completed weekly close","exit":"completed weekly close <= previous weekly close"},
 "faber_sma200_timing": {"tf":"1D","entry":"daily close > SMA200","exit":"daily close < SMA200"},
 "rsi14_trend_pullback": {"tf":"1D","entry":"daily close > SMA200 and RSI14 crosses up 30","exit":"RSI14 crosses up 50 or daily close < SMA200"},
 "macd_12_26_9": {"tf":"4H","entry":"MACD(12,26) crosses above signal EMA9","exit":"MACD crosses below signal"},
 "bollinger_breakout_20_2": {"tf":"4H","entry":"4H close crosses above SMA20 + 2 population SD20","exit":"4H close < SMA20"},
 "adx_di_14": {"tf":"4H","entry":"ADX14 > 25 and +DI crosses above -DI","exit":"-DI crosses above +DI or ADX14 < 20"},
 "ichimoku_9_26_52": {"tf":"1D","entry":"daily close above correctly shifted cloud and Tenkan9 > Kijun26","exit":"daily close < Kijun26 or Tenkan9 < Kijun26"},
 "parabolic_sar_02_02_20": {"tf":"4H","entry":"SAR flips from above to below price; AF .02/.02/.20","exit":"SAR flips above price"},
 "keltner_20_10_2": {"tf":"4H","entry":"4H close crosses above EMA20 + 2*ATR10","exit":"4H close < EMA20"},
 "roc12": {"tf":"1D","entry":"daily ROC12 crosses above zero","exit":"daily ROC12 crosses below zero"},
 "stochastic_14_3_3_pullback": {"tf":"1D","entry":"daily close > SMA200 and %K crosses above %D while both < 20","exit":"%K crosses below %D while both > 80 or daily close < SMA200"},
 "obv_sma20": {"tf":"1D","entry":"daily OBV crosses above SMA20(OBV)","exit":"daily OBV crosses below SMA20"},
 "williams_r14_pullback": {"tf":"1D","entry":"daily close > SMA200 and Williams %R14 crosses up -80","exit":"Williams %R14 crosses down -20 or daily close < SMA200"},
 "connors_rsi2": {"tf":"1D","entry":"daily close > SMA200 and RSI2 < 10","exit":"daily close > SMA5"},
 "bollinger_reversal_20_2": {"tf":"4H","entry":"previous 4H close < previous lower BB20,2; current close recovers above lower band","exit":"close >= SMA20 or close < lower band"},
}

def sma(x, n):
    out=[None]*len(x)
    for i in range(n-1,len(x)):
        w=x[i-n+1:i+1]
        if all(v is not None and math.isfinite(v) for v in w): out[i]=sum(w)/n
    return out

def ema(x,n):
    out=[None]*len(x)
    vals=[(i,float(v)) for i,v in enumerate(x) if v is not None and math.isfinite(v)]
    if len(vals)<n: return out
    # Standard EMA seed: arithmetic mean of the first n observations.
    seed=vals[:n]
    if any(seed[j][0] != seed[j-1][0]+1 for j in range(1,n)): return out
    prev=sum(v for _,v in seed)/n
    out[seed[-1][0]]=prev
    alpha=2/(n+1)
    for k in range(n,len(vals)):
        idx,v=vals[k]
        if idx != vals[k-1][0]+1: prev=None
        if prev is None:
            # Restart only after a complete contiguous seed window.
            if k+n<=len(vals) and all(vals[q][0]==vals[q-1][0]+1 for q in range(k+1,k+n)):
                prev=sum(vals[q][1] for q in range(k,k+n))/n
                out[vals[k+n-1][0]]=prev
            continue
        prev=alpha*v+(1-alpha)*prev
        out[idx]=prev
    return out

def rsi(x,n=14):
    out=[None]*len(x)
    if len(x)<=n:return out
    gains=[0.0]*len(x); losses=[0.0]*len(x)
    for i in range(1,len(x)):
        if x[i] is None or x[i-1] is None: continue
        d=x[i]-x[i-1]; gains[i]=max(d,0); losses[i]=max(-d,0)
    ag=sum(gains[1:n+1])/n; al=sum(losses[1:n+1])/n
    out[n]=100.0 if al==0 and ag>0 else (50.0 if al==0 else 100-100/(1+ag/al))
    for i in range(n+1,len(x)):
        ag=(ag*(n-1)+gains[i])/n; al=(al*(n-1)+losses[i])/n
        out[i]=100.0 if al==0 and ag>0 else (50.0 if al==0 else 100-100/(1+ag/al))
    return out

def tr_atr(high,low,close,n):
    tr=[None]*len(close)
    for i in range(len(close)):
        if high[i] is None or low[i] is None: continue
        tr[i]=high[i]-low[i] if i==0 or close[i-1] is None else max(high[i]-low[i],abs(high[i]-close[i-1]),abs(low[i]-close[i-1]))
    out=[None]*len(close)
    if len(close)>n and all(v is not None for v in tr[1:n+1]):
        prev=sum(tr[1:n+1])/n; out[n]=prev
        for i in range(n+1,len(close)):
            if tr[i] is None: prev=None
            elif prev is None:
                if i+n<len(close) and all(v is not None for v in tr[i-n+1:i+1]): prev=sum(tr[i-n+1:i+1])/n; out[i]=prev
            else: prev=(prev*(n-1)+tr[i])/n; out[i]=prev
    return tr,out

def roll_extreme(x,n,kind="max"):
    out=[None]*len(x)
    for i in range(n,len(x)):
        w=x[i-n:i]
        if all(v is not None and math.isfinite(v) for v in w): out[i]=max(w) if kind=="max" else min(w)
    return out

def cross_up(a,b,i):
    return i>0 and a[i] is not None and b[i] is not None and a[i-1] is not None and b[i-1] is not None and a[i]>b[i] and a[i-1]<=b[i-1]
def cross_down(a,b,i):
    return i>0 and a[i] is not None and b[i] is not None and a[i-1] is not None and b[i-1] is not None and a[i]<b[i] and a[i-1]>=b[i-1]
def cross_up_level(a,level,i):
    return i>0 and a[i] is not None and a[i-1] is not None and a[i]>level and a[i-1]<=level
def cross_down_level(a,level,i):
    return i>0 and a[i] is not None and a[i-1] is not None and a[i]<level and a[i-1]>=level

def bollinger(close,n=20,mult=2):
    mid=sma(close,n); lo=[None]*len(close); hi=[None]*len(close)
    for i in range(n-1,len(close)):
        w=close[i-n+1:i+1]
        if all(v is not None for v in w):
            mean=mid[i]; sd=math.sqrt(sum((v-mean)**2 for v in w)/n)
            lo[i]=mean-mult*sd; hi[i]=mean+mult*sd
    return mid,hi,lo

def adx_di(high,low,close,n=14):
    m=len(close); plus=[None]*m; minus=[None]*m; adx=[None]*m
    pdm=[0.0]*m; mdm=[0.0]*m; trs=[0.0]*m
    for i in range(1,m):
        up=high[i]-high[i-1]; dn=low[i-1]-low[i]
        pdm[i]=up if up>dn and up>0 else 0
        mdm[i]=dn if dn>up and dn>0 else 0
        trs[i]=max(high[i]-low[i],abs(high[i]-close[i-1]),abs(low[i]-close[i-1]))
    if m<=2*n:return adx,plus,minus
    sp=sum(pdm[1:n+1]); sm=sum(mdm[1:n+1]); st=sum(trs[1:n+1])
    dx=[None]*m
    for i in range(n,m):
        if i>n: sp=sp-sp/n+pdm[i]; sm=sm-sm/n+mdm[i]; st=st-st/n+trs[i]
        if st>0:
            plus[i]=100*sp/st; minus[i]=100*sm/st
            den=plus[i]+minus[i]
            if den>0: dx[i]=100*abs(plus[i]-minus[i])/den
    first=[v for v in dx[n:2*n] if v is not None]
    if len(first)==n:
        adx[2*n-1]=sum(first)/n
        for i in range(2*n,m):
            if dx[i] is not None: adx[i]=(adx[i-1]*(n-1)+dx[i])/n
    return adx,plus,minus

def supertrend(high,low,close,n=10,mult=3):
    _,atr=tr_atr(high,low,close,n); upper=[None]*len(close); lower=[None]*len(close); trend=[None]*len(close)
    for i in range(len(close)):
        if atr[i] is None: continue
        mid=(high[i]+low[i])/2; bu=mid+mult*atr[i]; bl=mid-mult*atr[i]
        if i==0 or upper[i-1] is None:
            upper[i]=bu; lower[i]=bl; trend[i]=-1
        else:
            upper[i]=bu if bu<upper[i-1] or close[i-1]>upper[i-1] else upper[i-1]
            lower[i]=bl if bl>lower[i-1] or close[i-1]<lower[i-1] else lower[i-1]
            prev=trend[i-1]
            trend[i]=1 if prev<0 and close[i]>upper[i-1] else (-1 if prev>0 and close[i]<lower[i-1] else prev)
    return trend

def psar(high,low,close,step=.02,maximum=.20):
    n=len(close); out=[None]*n
    if n<2:return out
    bull=close[1]>=close[0]; af=step; ep=high[0] if bull else low[0]; out[0]=low[0] if bull else high[0]
    for i in range(1,n):
        prev=out[i-1]
        if prev is None: continue
        sar=prev+af*(ep-prev)
        if bull:
            sar=min(sar,low[i-1],low[i-2] if i>1 else low[i-1])
            if low[i]<sar:
                bull=False; sar=ep; ep=low[i]; af=step
            elif high[i]>ep: ep=high[i]; af=min(maximum,af+step)
        else:
            sar=max(sar,high[i-1],high[i-2] if i>1 else high[i-1])
            if high[i]>sar:
                bull=True; sar=ep; ep=high[i]; af=step
            elif low[i]<ep: ep=low[i]; af=min(maximum,af+step)
        out[i]=sar
    return out

def stochastic(high,low,close,n=14,k_smooth=3,d_smooth=3):
    raw=[None]*len(close)
    for i in range(n-1,len(close)):
        hh=max(high[i-n+1:i+1]); ll=min(low[i-n+1:i+1])
        if hh>ll: raw[i]=100*(close[i]-ll)/(hh-ll)
    k=sma(raw,k_smooth); d=sma(k,d_smooth)
    return k,d

def obv_series(close,volume):
    out=[0.0]*len(close)
    for i in range(1,len(close)):
        out[i]=out[i-1]+(volume[i] if close[i]>close[i-1] else (-volume[i] if close[i]<close[i-1] else 0))
    return out

def williams_r(high,low,close,n=14):
    out=[None]*len(close)
    for i in range(n-1,len(close)):
        hh=max(high[i-n+1:i+1]); ll=min(low[i-n+1:i+1])
        if hh>ll: out[i]=-100*(hh-close[i])/(hh-ll)
    return out

def midpoint(high,low,n):
    out=[None]*len(high)
    for i in range(n-1,len(high)): out[i]=(max(high[i-n+1:i+1])+min(low[i-n+1:i+1]))/2
    return out

def aggregate(rows, period_ms):
    groups=defaultdict(list)
    for row in rows:
        ts=int(row[0])
        if period_ms == WEEK:
            day=ts//DAY*DAY
            weekday=datetime.fromtimestamp(day/1000,timezone.utc).weekday()
            bucket=day-weekday*DAY
        else:
            bucket=(ts//period_ms)*period_ms
        groups[bucket].append(row)
    out=[]
    for bucket,items in sorted(groups.items()):
        items.sort(key=lambda r:r[0])
        end=bucket+period_ms
        if int(items[-1][0])+BAR==end:
            out.append({"start":bucket,"end":end,"open":float(items[0][1]),"high":max(float(x[2]) for x in items),
                        "low":min(float(x[3]) for x in items),"close":float(items[-1][4]),
                        "volume":sum(float(x[5]) for x in items)})
    return out

def make_flags(rows, timeline, symbol):
    n=len(timeline); entry={k:np.zeros(n,dtype=bool) for k in RULES}; exit_={k:np.zeros(n,dtype=bool) for k in RULES}
    # Map 4H bars by timestamp.
    ts_to_local={int(r[0]):i for i,r in enumerate(rows)}
    loc_to_global={i:(int(r[0])-START)//BAR for i,r in enumerate(rows) if int(r[0])>=START and (int(r[0])-START)%BAR==0}
    c=[float(r[4]) for r in rows]; h=[float(r[2]) for r in rows]; l=[float(r[3]) for r in rows]
    o=[float(r[1]) for r in rows]
    _,atr10=tr_atr(h,l,c,10)
    ema20=ema(c,20); ema50=ema(c,50); sma20=sma(c,20)
    _,bb_hi,bb_lo=bollinger(c,20,2)
    macd_fast=ema(c,12); macd_slow=ema(c,26)
    macd=[None if macd_fast[i] is None or macd_slow[i] is None else macd_fast[i]-macd_slow[i] for i in range(len(c))]
    macd_sig=ema(macd,9)
    adx,plus,minus=adx_di(h,l,c,14)
    st=supertrend(h,l,c,10,3)
    sar=psar(h,l,c,.02,.20)
    ema20_upper=[None if ema20[i] is None or atr10[i] is None else ema20[i]+2*atr10[i] for i in range(len(c))]
    don20h=roll_extreme(h,20,"max"); don10l=roll_extreme(l,10,"min")
    for i,g in loc_to_global.items():
        if not (0<=g<n): continue
        # Rule 1 Donchian 20 + daily SMA200 is filled below after daily series mapping.
        if i>0:
            entry["donchian20_sma200_4h"][g]=don20h[i] is not None and c[i]>don20h[i] and c[i-1]<=don20h[i-1] if don20h[i-1] is not None else False
            exit_["donchian20_sma200_4h"][g]=don10l[i] is not None and c[i]<don10l[i]
            entry["ema20_50_daily_trend"][g]=cross_up(ema20,ema50,i)
            exit_["ema20_50_daily_trend"][g]=cross_down(ema20,ema50,i)
            entry["supertrend_10_3"][g]=i>0 and st[i]==1 and st[i-1]!=1
            exit_["supertrend_10_3"][g]=i>0 and st[i]==-1 and st[i-1]!=-1
            entry["macd_12_26_9"][g]=cross_up(macd,macd_sig,i)
            exit_["macd_12_26_9"][g]=cross_down(macd,macd_sig,i)
            entry["bollinger_breakout_20_2"][g]=bb_hi[i] is not None and c[i]>bb_hi[i] and bb_hi[i-1] is not None and c[i-1]<=bb_hi[i-1]
            exit_["bollinger_breakout_20_2"][g]=sma20[i] is not None and c[i]<sma20[i]
            entry["adx_di_14"][g]=adx[i] is not None and adx[i]>25 and cross_up(plus,minus,i)
            exit_["adx_di_14"][g]=cross_up(minus,plus,i) or (adx[i] is not None and adx[i]<20)
            entry["parabolic_sar_02_02_20"][g]=i>0 and sar[i] is not None and sar[i-1] is not None and c[i]>sar[i] and c[i-1]<=sar[i-1]
            exit_["parabolic_sar_02_02_20"][g]=i>0 and sar[i] is not None and sar[i-1] is not None and c[i]<sar[i] and c[i-1]>=sar[i-1]
            entry["keltner_20_10_2"][g]=ema20_upper[i] is not None and c[i]>ema20_upper[i] and ema20_upper[i-1] is not None and c[i-1]<=ema20_upper[i-1]
            exit_["keltner_20_10_2"][g]=ema20[i] is not None and c[i]<ema20[i]
            entry["bollinger_reversal_20_2"][g]=bb_lo[i] is not None and bb_lo[i-1] is not None and c[i-1]<bb_lo[i-1] and c[i]>bb_lo[i]
            exit_["bollinger_reversal_20_2"][g]=(sma20[i] is not None and c[i]>=sma20[i]) or (bb_lo[i] is not None and c[i]<bb_lo[i])
    # Daily bars and their indicator values become visible only on the last 4H close of the UTC day.
    daily=aggregate(rows,DAY); dc=[x["close"] for x in daily]; dh=[x["high"] for x in daily]; dl=[x["low"] for x in daily]; dv=[x["volume"] for x in daily]
    dclose=np.array(dc); dsma200=sma(dc,200); dsma50=sma(dc,50); dsma5=sma(dc,5)
    drsi14=rsi(dc,14); drsi2=rsi(dc,2); dema20=ema(dc,20)
    dmacd_dummy=None
    don55=roll_extreme(dh,55,"max"); don20low=roll_extreme(dl,20,"min")
    roc12=[None]*len(dc)
    for i in range(12,len(dc)): roc12[i]=(dc[i]/dc[i-12]-1)*100
    d_obv=obv_series(dc,dv); d_obv_sma=sma(d_obv,20)
    wr=williams_r(dh,dl,dc,14); sk,sd=stochastic(dh,dl,dc,14,3,3)
    tenkan=midpoint(dh,dl,9); kijun=midpoint(dh,dl,26); span_b_raw=midpoint(dh,dl,52)
    span_a=[None]*len(dc); span_b=[None]*len(dc)
    for i in range(26,len(dc)):
        if tenkan[i-26] is not None and kijun[i-26] is not None: span_a[i]=(tenkan[i-26]+kijun[i-26])/2
        if span_b_raw[i-26] is not None: span_b[i]=span_b_raw[i-26]
    daily_map={x["end"]:i for i,x in enumerate(daily)}
    daily_state=np.zeros(n,dtype=bool)
    daily_cursor=0
    for g,ts in enumerate(timeline):
        end=ts+BAR
        while daily_cursor+1<len(daily) and daily[daily_cursor+1]["end"]<=end:
            daily_cursor+=1
        if daily and daily[daily_cursor]["end"]<=end:
            daily_state[g]=dsma200[daily_cursor] is not None and dc[daily_cursor]>dsma200[daily_cursor]
        di=daily_map.get(end)
        if di is None: continue
        # Daily rules fire only on the final 4H close of a completed UTC day.
        if di>0:
            entry["donchian55_daily"][g]=don55[di] is not None and dc[di]>don55[di] and dc[di-1]<=don55[di-1] if don55[di-1] is not None else False
            exit_["donchian55_daily"][g]=don20low[di] is not None and dc[di]<don20low[di]
            entry["golden_cross_50_200"][g]=cross_up(dsma50,dsma200,di)
            exit_["golden_cross_50_200"][g]=cross_down(dsma50,dsma200,di)
            entry["faber_sma200_timing"][g]=dsma200[di] is not None and dc[di]>dsma200[di]
            exit_["faber_sma200_timing"][g]=dsma200[di] is not None and dc[di]<dsma200[di]
            entry["rsi14_trend_pullback"][g]=dsma200[di] is not None and dc[di]>dsma200[di] and cross_up_level(drsi14,30,di)
            exit_["rsi14_trend_pullback"][g]=cross_up_level(drsi14,50,di) or (dsma200[di] is not None and dc[di]<dsma200[di])
            entry["roc12"][g]=cross_up_level(roc12,0,di)
            exit_["roc12"][g]=cross_down_level(roc12,0,di)
            entry["stochastic_14_3_3_pullback"][g]=dsma200[di] is not None and dc[di]>dsma200[di] and cross_up(sk,sd,di) and sk[di]<20 and sd[di]<20
            exit_["stochastic_14_3_3_pullback"][g]=(cross_down(sk,sd,di) and sk[di]>80 and sd[di]>80) or (dsma200[di] is not None and dc[di]<dsma200[di])
            entry["obv_sma20"][g]=cross_up(d_obv,d_obv_sma,di)
            exit_["obv_sma20"][g]=cross_down(d_obv,d_obv_sma,di)
            entry["williams_r14_pullback"][g]=dsma200[di] is not None and dc[di]>dsma200[di] and cross_up_level(wr,-80,di)
            exit_["williams_r14_pullback"][g]=cross_down_level(wr,-20,di) or (dsma200[di] is not None and dc[di]<dsma200[di])
            entry["connors_rsi2"][g]=dsma200[di] is not None and dc[di]>dsma200[di] and drsi2[di] is not None and drsi2[di]<10
            exit_["connors_rsi2"][g]=dsma5[di] is not None and dc[di]>dsma5[di]
            entry["ichimoku_9_26_52"][g]=(span_a[di] is not None and span_b[di] is not None and kijun[di] is not None and tenkan[di] is not None and dc[di]>max(span_a[di],span_b[di]) and tenkan[di]>kijun[di])
            exit_["ichimoku_9_26_52"][g]=(kijun[di] is not None and dc[di]<kijun[di]) or (tenkan[di] is not None and kijun[di] is not None and tenkan[di]<kijun[di])
            # The daily SMA200 loss is an exit event, known only at this completed daily close.
            if dsma200[di] is not None and dc[di]<dsma200[di]:
                exit_["ema20_50_daily_trend"][g]=True
        # Apply the last completed daily SMA200 state to every 4H close until the next UTC daily close.
    for g in range(n):
        entry["donchian20_sma200_4h"][g]=bool(entry["donchian20_sma200_4h"][g] and daily_state[g])
        entry["ema20_50_daily_trend"][g]=bool(entry["ema20_50_daily_trend"][g] and daily_state[g])
    # Weekly signal at each completed UTC week close (Monday 00:00 boundary).
    weekly=aggregate(rows,WEEK)
    week_close=[x["close"] for x in weekly]
    week_map={x["end"]:i for i,x in enumerate(weekly)}
    for g,ts in enumerate(timeline):
        wi=week_map.get(ts+BAR)
        if wi is not None and wi>0:
            positive=week_close[wi]>week_close[wi-1]
            entry["weekly_momentum_1w"][g]=positive
            exit_["weekly_momentum_1w"][g]=not positive
    return entry,exit_

def build_events(timeline,prepared,signals,excluded_symbols=None):
    excluded_symbols=set(excluded_symbols or [])
    n=len(timeline); open_set=set(); pending_e=defaultdict(list); pending_x=defaultdict(list)
    entries=defaultdict(list); exits=defaultdict(list)
    current_top,initial_count=base.rank_daily_universe(prepared,initial=True)
    refreshes=0; signal_count=0; accepted_count=0; frequency=defaultdict(int)
    for t,ts in enumerate(timeline):
        for sym in pending_x.pop(t,[]): open_set.discard(sym); exits[t].append(sym)
        for sym in pending_e.pop(t,[]):
            if prepared[sym]["valid"][t] and sym not in open_set: open_set.add(sym); entries[t].append(sym)
        exit_now=[]
        for sym in list(open_set):
            if prepared[sym]["valid"][t] and signals[sym][1][t] and t+1<n and prepared[sym]["valid"][t+1]:
                exit_now.append(sym)
        if (ts+BAR)%DAY==0:
            current_top,_=base.rank_daily_universe(prepared,t=t)
            refreshes+=1
        candidates=[]
        for sym in current_top:
            if sym in excluded_symbols or sym in open_set: continue
            if prepared[sym]["valid"][t] and signals[sym][0][t]:
                candidates.append(sym)
        candidates.sort()  # deterministic and identical for all strategies; no score/rank tuning.
        signal_count+=len(candidates)
        slots=max(0,MAX_POSITIONS-len(open_set)+len(exit_now))
        for sym in candidates[:slots]:
            if t+1<n and prepared[sym]["valid"][t+1]:
                pending_e[t+1].append(sym); frequency[sym]+=1; accepted_count+=1
        if exit_now: pending_x[t+1].extend(exit_now)
    return entries,exits,{"initial_eligible_assets":initial_count,"daily_universe_refreshes":refreshes,
        "raw_signals":signal_count,"accepted_entries":accepted_count,
        "symbols_entered":len(frequency),"most_frequent_symbols":sorted(
            [{"symbol":k,"entries":v} for k,v in frequency.items()],key=lambda x:(-x["entries"],x["symbol"]))[:15]}

def trade_metrics(sim):
    pnls=[float(x["net_pnl"]) for x in sim["trades"]]
    wins=[x for x in pnls if x>0]; losses=[x for x in pnls if x<0]
    return {"trade_count":len(pnls),"win_rate_pct":100*len(wins)/len(pnls) if pnls else 0,
        "profit_factor":sum(wins)/abs(sum(losses)) if losses else (None if not wins else None),
        "return_pct":sim["return_pct"],"max_drawdown_pct":sim["max_drawdown_pct"],
        "ending_equity_usdt":sim["ending_equity_usdt"],"fees_usdt":sim["fees_usdt"],
        "max_open_positions":sim["max_open_positions"],"top3_best_symbols":sim["top3"],
        "net_by_asset":sim["net_by_asset"]}

def strategy_signal_view(signals,name):
    """Adapt make_flags' per-strategy dictionaries to the shared event engine API."""
    return {sym:(per_symbol[0][name],per_symbol[1][name]) for sym,per_symbol in signals.items()}


def evaluate_strategy(name,timeline,prepared,signals):
    selected_signals=strategy_signal_view(signals,name)
    entries,exits,selection=build_events(timeline,prepared,selected_signals)
    sims={str(s):base.simulate(timeline,prepared,entries,exits,s) for s in (0,2,5)}
    main=sims["0"]; start=timeline[0]; end=timeline[-1]+BAR; mid=start+(end-start)//2
    years=[]
    for y in range(datetime.fromtimestamp(start/1000,timezone.utc).year,datetime.fromtimestamp((end-1)/1000,timezone.utc).year+1):
        a=int(datetime(y,1,1,tzinfo=timezone.utc).timestamp()*1000); b=int(datetime(y+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
        years.append(base.period_stats(main,timeline,a,b,str(y)))
    halves=[base.period_stats(main,timeline,start,mid,"first_half"),base.period_stats(main,timeline,mid,end,"second_half")]
    five=sims["5"]
    halves_5bps=[base.period_stats(five,timeline,start,mid,"first_half"),base.period_stats(five,timeline,mid,end,"second_half")]
    years_5bps=[]
    for y in range(datetime.fromtimestamp(start/1000,timezone.utc).year,datetime.fromtimestamp((end-1)/1000,timezone.utc).year+1):
        a=int(datetime(y,1,1,tzinfo=timezone.utc).timestamp()*1000); b=int(datetime(y+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
        years_5bps.append(base.period_stats(five,timeline,a,b,str(y)))
    top3=[x["symbol"] for x in five["top3"]]
    ex_entries,ex_exits,_=build_events(timeline,prepared,selected_signals,excluded_symbols=top3)
    no_top3=base.simulate(timeline,prepared,ex_entries,ex_exits,5)
    return {"rules":RULES[name],"selection":selection,
        "scenarios":{k:trade_metrics(v) for k,v in sims.items()},
        "yearly_0bps":years,"yearly_5bps":years_5bps,
        "halves_0bps":halves,"halves_5bps":halves_5bps,
        "return_without_top3_best_symbols_5bps_pct":no_top3["return_pct"],
        "top3_exclusion_symbols":top3}

def btc_buy_hold(timeline,prepared):
    d=prepared.get("BTCUSDT")
    if d is None: return {"status":"MISSING_BTC"}
    first=next((i for i in range(len(timeline)) if d["valid"][i]),None)
    last=next((i for i in range(len(timeline)-1,-1,-1) if d["valid"][i]),None)
    if first is None or last is None:return {"status":"NO_BTC_DATA"}
    out={}
    for slip in (0,2,5):
        rate=slip/10000
        entry=float(d["open"][first])*(1+rate); exit=float(d["close"][last])*(1-rate)
        qty=INITIAL/(entry*(1+FEE))
        end=qty*exit*(1-FEE)
        out[str(slip)]={"return_pct":(end/INITIAL-1)*100,"ending_equity_usdt":end,
            "buy_timestamp":timeline[first],"sell_timestamp":timeline[last]}
    return {"method":"100% initial equity BTC Spot buy at first available 4H open; sell at last available 4H close; fees both sides","scenarios":out}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True)
    result={"task":"TASK-008","status":"STARTED","branch":"research/top20-strategies",
        "engine":"research/binance_top100_daily_backtest.py (TASK-004 top-100 universe, next-open portfolio simulation)",
        "signal_replay_reference":"research/signal_display_ranking_research.py (TASK-006 completed-close signal convention)",
        "source":"https://data-api.binance.vision/api/v3","strategy_count":len(RULES),
        "preregistered_rules":RULES,
        "portfolio":{"initial_equity_usdt":INITIAL,"position_size_pct":POSITION_PCT,"max_positions":MAX_POSITIONS,
            "max_positions_per_symbol":1,"fee_per_side_pct":FEE*100,"slippage_bps":[0,2,5],
            "market":"Binance Spot USDT","side":"LONG only"},
        "universe":{"top_n":TOP_N,"daily_rank":"sum of six latest completed 4H quote-volume bars",
            "minimum_quote_volume_usdt":base.MIN_VOL,"minimum_daily_bars":230,
            "exclusions":"stablecoins, wrapped/bridged, leveraged; ACE from 2026-11-22",
            "candidate_catalogue_limit":"current Binance exchangeInfo TRADING Spot USDT symbols plus fixed-14 legacy assets; not a complete historical delisting catalogue"}}
    try:
        datasets,download=base.discover_and_download()
        result["download"]=download
        if base.RATE_LIMITED: raise base.RateLimited("HTTP 429")
        if not datasets: raise RuntimeError("No Binance historical datasets were downloaded")
        timeline,prepared=base.prepare_assets(datasets,START)
        result["timeline"]={"bars_4h":len(timeline),
            "first_open_utc":datetime.fromtimestamp(timeline[0]/1000,timezone.utc).isoformat(),
            "last_open_utc":datetime.fromtimestamp(timeline[-1]/1000,timezone.utc).isoformat(),
            "last_close_utc":datetime.fromtimestamp((timeline[-1]+BAR)/1000,timezone.utc).isoformat(),
            "symbols_with_data":len(datasets)}
        signals={}
        for sym,rows in datasets.items():
            entry,exit_=make_flags(rows,timeline,sym)
            signals[sym]=(entry,exit_)
        result["strategies"]={}
        for name in RULES:
            result["strategies"][name]=evaluate_strategy(name,timeline,prepared,signals)
            print(f"Completed {name}: {result['strategies'][name]['scenarios']['5']['return_pct']:.2f}% at 5 bps",flush=True)
        # Controls run through the same portfolio simulator and same downloaded dataset.
        a_entries,a_exits,a_selection=base.build_events(timeline,prepared,True)
        a_sims={str(s):base.simulate(timeline,prepared,a_entries,a_exits,s) for s in (0,2,5)}
        fixed_entries,fixed_exits,fixed_selection=base.build_events(timeline,prepared,False)
        fixed_sims={str(s):base.simulate(timeline,prepared,fixed_entries,fixed_exits,s) for s in (0,2,5)}
        result["controls"]={
            "strategy_A_top100":{"selection":a_selection,"scenarios":{k:trade_metrics(v) for k,v in a_sims.items()}},
            "strategy_A_fixed14":{"selection":fixed_selection,"scenarios":{k:trade_metrics(v) for k,v in fixed_sims.items()},
                "reference_expected_return_pct":31.46,"reference_expected_max_drawdown_pct":24.10},
            "btc_buy_hold":btc_buy_hold(timeline,prepared)}
        result["selection_rule"]={"return_5bps_gt_pct":0,"both_halves_positive":True,
            "max_drawdown_5bps_lte_pct":35,"return_without_top3_best_symbols_5bps_gte_pct":-10}
        result["status"]="COMPLETED"
    except base.RateLimited as exc:
        result["status"]="ABORTED_429"; result["error"]=str(exc)
        result["download"]={"requests":base.REQUESTS,"rate_limited":True}
    except Exception as exc:
        result["status"]="FAILED"; result["error"]=repr(exc)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"error":result.get("error"),
        "download":result.get("download"),"timeline":result.get("timeline")},ensure_ascii=False,indent=2),flush=True)
    if result["status"]!="COMPLETED": raise SystemExit(2)

if __name__=="__main__": main()
