#!/usr/bin/env python3
"""TASK-006 signal display/ranking research. Main ranking is frozen from TASK-003..005."""
from __future__ import annotations
import argparse, json, math, statistics
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
try:
    from research import binance_top30_top50_daily_backtest as base
except ModuleNotFoundError:
    import binance_top30_top50_daily_backtest as base

START=base.START
BAR=base.BAR
DAY=base.DAY
TOP_UNIVERSE=100
FEE=base.FEE
INITIAL=base.INITIAL
MAX_POSITIONS=base.MAX_POSITIONS
POSITION_PCT=base.POSITION_PCT
BASELINE=base.BASELINE

# Pre-registered auxiliary score weights, fixed before fetching/analysing results.
SCORE_WEIGHTS={"coin_quality":20,"trend":25,"relative_strength":20,"entry_quality":20,"volatility":15}
AUX_TIEBREAK=["higher 24h quote volume","stronger 90d excess return vs BTC","lower 30d daily-scaled volatility","longer consecutive membership in hysteresis list","symbol alphabetically as deterministic final fallback"]
SCORE_SPEC={
 "coin_quality":{"volume_points":10,"history_points":5,"known_incident_free_points":5,"volume_full_score_usdt":50000000,"history_full_score_days":365},
 "trend":{"sma200_slope_points":15,"price_distance_points":10,"slope_full_score_pct":10,"distance_optimum_pct":10,"distance_zero_score_at_pct":20},
 "relative_strength":{"excess_vs_btc_30d_points":10,"excess_vs_btc_90d_points":10,"full_score_at_excess_pct":20},
 "entry_quality":{"rsi_points":10,"rsi_optimum":55,"rsi_zero_score_distance":10,"volume_normality_points":10,"volume_ratio_optimum":1.0,"volume_ratio_zero_score_at":3.0},
 "volatility":{"points":15,"daily_vol_zero_score_at_pct":10}
}

def finite(x):
    return float(x) if x is not None and np.isfinite(x) else None

def build_daily_sma(datasets,timeline):
    out={}
    for sym,rows in datasets.items():
        groups=defaultdict(list)
        for r in rows:
            groups[r[0]//DAY*DAY].append(r)
        daily=[]
        for day,bars in sorted(groups.items()):
            bars.sort(key=lambda x:x[0])
            if bars and bars[-1][0]+BAR==day+DAY:
                daily.append((day+DAY,float(bars[-1][4])))
        closes=[x[1] for x in daily]
        sma=base.rolling_mean(closes,200)
        ends=[x[0] for x in daily]
        aligned=np.full(len(timeline),np.nan)
        close_aligned=np.full(len(timeline),np.nan)
        j=0
        for i,ts in enumerate(timeline):
            while j+1<len(ends) and ends[j+1]<=ts+BAR: j+=1
            if ends and ends[j]<=ts+BAR:
                close_aligned[i]=closes[j]
                if sma[j] is not None: aligned[i]=sma[j]
        out[sym]=(aligned,close_aligned)
    return out

def value_at(a,i,back=0):
    j=i-back
    if j<0 or j>=len(a) or not np.isfinite(a[j]): return None
    return float(a[j])

def aux_score(sym,i,d,prepared,daily_sma,btc_data,history_start):
    close=value_at(d["close"],i)
    vol=value_at(d["volume24"],i)
    rsi=value_at(d["rsi"],i)
    slope=value_at(d["slope"],i)
    sma,dayclose=daily_sma[sym]
    sma_now=value_at(sma,i)
    price_dist=(close/sma_now-1)*100 if close and sma_now else None
    hist_days=max(0,(START+i*BAR-history_start[sym])/DAY)
    qvol=vol or 0
    vol_pts=10*min(1,max(0,math.log10(max(qvol,5_000_000)/5_000_000)/math.log10(10)))
    hist_pts=5*min(1,hist_days/365)
    # Incident register available in source research is limited to ACE; ACE is already excluded after 2026-11-22.
    incident_pts=0  # No complete incident register exists; do not infer incident-free status.
    quality=vol_pts+hist_pts+incident_pts
    slope_pts=15*min(1,max(0,(slope or 0)/10))
    if price_dist is None: dist_pts=0
    else: dist_pts=10*max(0,1-abs(price_dist-10)/10)
    trend=slope_pts+dist_pts
    def excess(back):
        own=value_at(d["close"],i)/value_at(d["close"],i-back)-1 if value_at(d["close"],i) and value_at(d["close"],i-back) else None
        btc=value_at(btc_data["close"],i)/value_at(btc_data["close"],i-back)-1 if value_at(btc_data["close"],i) and value_at(btc_data["close"],i-back) else None
        return None if own is None or btc is None else (own-btc)*100
    e30=excess(180); e90=excess(540)
    rs30=0 if e30 is None else 10*min(1,max(0,(e30+20)/40))
    rs90=0 if e90 is None else 10*min(1,max(0,(e90+20)/40))
    relative=rs30+rs90
    rsi_pts=0 if rsi is None else 10*max(0,1-abs(rsi-55)/10)
    recent=d["volume24"][max(0,i-180):i+1]
    recent=recent[np.isfinite(recent)&(recent>0)]
    med=float(np.median(recent)) if len(recent) else None
    ratio=(vol/med) if vol and med else None
    volnorm=0 if ratio is None else 10*max(0,1-abs(ratio-1)/2)
    entry=rsi_pts+volnorm
    # 4h return standard deviation scaled to daily volatility.
    closes=d["close"][max(0,i-180):i+1]
    closes=closes[np.isfinite(closes)&(closes>0)]
    daily_vol=None
    if len(closes)>20:
        rets=np.diff(closes)/closes[:-1]
        daily_vol=float(np.std(rets)*math.sqrt(6)*100)
    volscore=0 if daily_vol is None else 15*max(0,1-min(daily_vol/10,1))
    total=quality+trend+relative+entry+volscore
    return {"total":total,"coin_quality":quality,"trend":trend,"relative_strength":relative,
            "entry_quality":entry,"volatility":volscore,"price_distance_sma200_pct":price_dist,
            "relative_vs_btc_30d_pct":e30,"relative_vs_btc_90d_pct":e90,
            "volume_ratio_30d_median":ratio,"daily_volatility_pct":daily_vol}

def make_signal_events(timeline,prepared,datasets):
    daily_sma=build_daily_sma(datasets,timeline)
    history_start={s:rows[0][0] for s,rows in datasets.items() if rows}
    btc=prepared.get("BTCUSDT")
    if btc is None: raise RuntimeError("BTCUSDT is required for the auxiliary relative-strength score")
    n=len(timeline); current,_=base.rank_daily_universe(prepared,initial=True,top_n=TOP_UNIVERSE); open_set=set(); pending_e=defaultdict(list); pending_x=defaultdict(list)
    events=[]; counts=np.zeros(n,dtype=int); screen_counts=np.zeros(n,dtype=int)
    simple_top=[]; hysteretic=[]; current_h=set(); churn_simple=[]; churn_h=[]; last_simple=set(); holding_age={}
    for i,ts in enumerate(timeline):
        for sym in pending_x.pop(i,[]): open_set.discard(sym)
        for sym in pending_e.pop(i,[]): open_set.add(sym)
        exit_now=[s for s in list(open_set) if prepared[s]["valid"][i] and prepared[s]["exit"][i] and i+1<n and prepared[s]["valid"][i+1]]
        if (ts+BAR)%DAY==0:
            current,_=base.rank_daily_universe(prepared,t=i,top_n=TOP_UNIVERSE)
            score_rows=[]
            for sym in current:
                sc=aux_score(sym,i,prepared[sym],prepared,daily_sma,btc,history_start)
                score_rows.append((sym,sc,float(prepared[sym]["volume24"][i]),holding_age.get(sym,0)))
            score_rows.sort(key=lambda x:(-x[1]["total"],-x[2],-(x[1]["relative_vs_btc_90d_pct"] if x[1]["relative_vs_btc_90d_pct"] is not None else -1e9),x[1]["daily_volatility_pct"] if x[1]["daily_volatility_pct"] is not None else 1e9,-x[3],x[0]))
            simple=set(s for s,_,_,_ in score_rows[:30])
            simple_top.append({"timestamp":ts,"size":len(simple)})
            churn_simple.append(len(simple^last_simple)); last_simple=simple
            # Hysteresis: admit top-30; retain existing members through rank 40,
            # except immediate exit if price is below SMA200 or SMA200 slope <= 0.
            rank={s:k+1 for k,(s,_,_,_) in enumerate(score_rows)}
            next_h=set()
            for s in current_h:
                d=prepared[s]; sma,_=daily_sma[s]
                px=value_at(d["close"],i); sm=value_at(sma,i); sl=value_at(d["slope"],i)
                trend_break=(px is None or sm is None or px<=sm or sl is None or sl<=0)
                if rank.get(s,10**9)<=40 and not trend_break: next_h.add(s)
            for s,_,_,_ in score_rows:
                if len(next_h)>=30: break
                if s not in next_h: next_h.add(s)
            churn_h.append(len(next_h^current_h)); current_h=next_h
            holding_age={s:holding_age.get(s,0)+1 for s in current_h}
            hysteretic.append({"timestamp":ts,"size":len(current_h)})
        candidates=[]
        for sym in current:
            d=prepared[sym]
            if d["valid"][i] and d["entry"][i] and sym not in open_set and all(np.isfinite(d[k][i]) for k in ("spread","slope","rsi","volume24")):
                tup=(float(d["spread"][i]),float(d["slope"][i]),abs(float(d["rsi"][i])-55),-float(d["volume24"][i]),sym)
                sc=aux_score(sym,i,d,prepared,daily_sma,btc,history_start)
                candidates.append((sym,tup,sc))
        candidates.sort(key=lambda x:(-x[1][0],-x[1][1],x[1][2],x[1][3],x[1][4]))
        aux_order=sorted(candidates,key=lambda x:(-x[2]["total"],-float(prepared[x[0]]["volume24"][i]),-(x[2]["relative_vs_btc_90d_pct"] if x[2]["relative_vs_btc_90d_pct"] is not None else -1e9),x[2]["daily_volatility_pct"] if x[2]["daily_volatility_pct"] is not None else 1e9,-holding_age.get(x[0],0),x[0]))
        aux_rank={item[0]:rank for rank,item in enumerate(aux_order,1)}
        counts[i]=len(candidates); screen_counts[i]=len(candidates)
        for rank,(sym,tup,sc) in enumerate(candidates,1):
            events.append({"id":len(events),"index":i,"timestamp":ts,"symbol":sym,"rank":rank,
                           "rank_tuple":{"ma20_ma50_spread_pct":tup[0],"sma200_slope_pct":tup[1],
                                         "rsi_distance_from_55":tup[2],"negative_quote_volume24":tup[3]},
                           "aux_score":sc["total"],"aux_rank":aux_rank[sym],"aux_components":sc,"outcomes":{}})
            if i+1<n and prepared[sym]["valid"][i+1]: pending_e[i+1].append(sym)
        for sym in exit_now: pending_x[i+1].append(sym)
    return events,counts,screen_counts,{"daily_simple_top30_turnover_mean":float(np.mean(churn_simple)) if churn_simple else 0,
        "daily_hysteresis_top30_turnover_mean":float(np.mean(churn_h)) if churn_h else 0,
        "turnover_reduction_pct":(1-float(np.mean(churn_h))/float(np.mean(churn_simple)))*100 if churn_simple and np.mean(churn_simple)>0 else 0,
        "daily_refreshes":len(simple_top),"simple_membership_changes":int(sum(churn_simple)),
        "hysteresis_membership_changes":int(sum(churn_h))}

def score_signal_outcomes(events,timeline,prepared):
    by_symbol=defaultdict(list)
    for e in events: by_symbol[e["symbol"]].append(e)
    for slip_bps in (0,2,5):
        slip=slip_bps/10000
        for sym,evs in by_symbol.items():
            d=prepared[sym]; active=None; ev_by_i={e["index"]:e for e in evs}
            for i in range(len(timeline)):
                if active is not None and d["valid"][i] and d["exit"][i] and i+1<len(timeline) and d["valid"][i+1]:
                    fill=float(d["open"][i+1])*(1-slip)
                    entry_fill=active["entry_fill"]
                    net=(fill*(1-FEE)/(entry_fill*(1+FEE))-1)*100
                    active["event"]["outcomes"][str(slip_bps)]={"return_pct":net,"bars_held":i+1-active["entry_index"]}
                    active=None
                e=ev_by_i.get(i)
                if e is not None and active is None and i+1<len(timeline) and d["valid"][i+1]:
                    entry_fill=float(d["open"][i+1])*(1+slip)
                    active={"event":e,"entry_index":i+1,"entry_fill":entry_fill}
            if active is not None:
                i=len(timeline)-1
                px=value_at(d["close"],i)
                if px:
                    fill=px*(1-slip); net=(fill*(1-FEE)/(active["entry_fill"]*(1+FEE))-1)*100
                    active["event"]["outcomes"][str(slip_bps)]={"return_pct":net,"bars_held":i-active["entry_index"]}
    return events

def aggregate_group(events,slip,period=None):
    rows=[e for e in events if e["rank"] in range(1,6) if False] if False else []
    if period:
        lo,hi=period
        events=[e for e in events if lo<=e["timestamp"]<hi]
    result={}
    for name,pred in (("1-5",lambda r:1<=r<=5),("6-15",lambda r:6<=r<=15),("16+",lambda r:r>=16)):
        xs=[e for e in events if pred(e["rank"]) and str(slip) in e.get("outcomes",{})]
        rets=[e["outcomes"][str(slip)]["return_pct"] for e in xs]
        holds=[e["outcomes"][str(slip)]["bars_held"] for e in xs]
        result[name]={"signals":len(xs),"win_rate_pct":100*sum(x>0 for x in rets)/len(rets) if rets else 0,
            "mean_trade_return_pct":float(np.mean(rets)) if rets else 0,"median_trade_return_pct":float(np.median(rets)) if rets else 0,
            "mean_duration_bars":float(np.mean(holds)) if holds else 0}
    return result

def portfolio_events(timeline,prepared,events,limit):
    by_i=defaultdict(list)
    for e in events: by_i[e["index"]].append(e)
    open_set=set(); pending_e=defaultdict(list); pending_x=defaultdict(list)
    entries=defaultdict(list); exits=defaultdict(list)
    for i in range(len(timeline)):
        for s in pending_x.pop(i,[]): open_set.discard(s); exits[i].append(s)
        for s in pending_e.pop(i,[]): open_set.add(s); entries[i].append(s)
        exit_now=[s for s in list(open_set) if prepared[s]["valid"][i] and prepared[s]["exit"][i] and i+1<len(timeline) and prepared[s]["valid"][i+1]]
        candidates=[e for e in by_i[i] if e["symbol"] not in open_set]
        slots=max(0,MAX_POSITIONS-len(open_set)+len(exit_now))
        selected=candidates[:slots]
        if limit is not None: selected=selected[:limit]
        for e in selected:
            s=e["symbol"]
            if i+1<len(timeline) and prepared[s]["valid"][i+1]: pending_e[i+1].append(s)
        for s in exit_now: pending_x[i+1].append(s)
    return entries,exits

def portfolio_result(timeline,prepared,entries,exits):
    sims={str(s):base.simulate(timeline,prepared,entries,exits,s) for s in (0,2,5)}
    main=sims["0"]; start=timeline[0]; end=timeline[-1]+BAR; mid=start+(end-start)//2
    years=[]
    for y in range(datetime.fromtimestamp(start/1000,timezone.utc).year,datetime.fromtimestamp((end-1)/1000,timezone.utc).year+1):
        a=int(datetime(y,1,1,tzinfo=timezone.utc).timestamp()*1000); b=int(datetime(y+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
        years.append(base.period_stats(main,timeline,a,b,str(y)))
    halves=[base.period_stats(main,timeline,start,mid,"first_half"),base.period_stats(main,timeline,mid,end,"second_half")]
    return {"scenarios":{k:{kk:v for kk,v in s.items() if kk not in ("trades","equity_curve","net_by_asset")} for k,s in sims.items()},
            "yearly_0bps":years,"halves_0bps":halves}

def summary_stats(events,counts,timeline):
    start=timeline[0]; end=timeline[-1]+BAR; mid=start+(end-start)//2
    def section(lo,hi):
        es=[e for e in events if lo<=e["timestamp"]<hi]
        idx=[i for i,t in enumerate(timeline) if lo<=t<hi]
        daily=defaultdict(int); weekly=defaultdict(int); active=[int(counts[i]) for i in idx]
        for e in es:
            dt=datetime.fromtimestamp(e["timestamp"]/1000,timezone.utc)
            daily[dt.strftime("%Y-%m-%d")]+=1
            iso=dt.isocalendar(); weekly[f"{iso.year}-W{iso.week:02d}"]+=1
        first_day=datetime.fromtimestamp(lo/1000,timezone.utc).date()
        last_day=datetime.fromtimestamp((hi-1)/1000,timezone.utc).date()
        cur=first_day
        while cur<=last_day:
            daily.setdefault(cur.isoformat(),0)
            iso=cur.isocalendar(); weekly.setdefault(f"{iso.year}-W{iso.week:02d}",0)
            cur=cur+timedelta(days=1)
        consecutive=0; repeated=0; prev={}
        for e in es:
            last=prev.get(e["symbol"])
            if last is not None and e["timestamp"]-last==BAR: consecutive+=1
            if last is not None: repeated+=1
            prev[e["symbol"]]=e["timestamp"]
        return {"signals":len(es),"new_signals_per_day_mean":float(np.mean(list(daily.values()))) if daily else 0,
            "new_signals_per_day_median":float(np.median(list(daily.values()))) if daily else 0,
            "new_signals_per_week_mean":float(np.mean(list(weekly.values()))) if weekly else 0,
            "new_signals_per_week_median":float(np.median(list(weekly.values()))) if weekly else 0,
            "simultaneous_on_screen_mean":float(np.mean(active)) if active else 0,
            "simultaneous_on_screen_median":float(np.median(active)) if active else 0,
            "simultaneous_on_screen_max":max(active,default=0),
            "fraction_4h_bars_over_5_pct":100*sum(x>5 for x in active)/len(active) if active else 0,
            "fraction_4h_bars_over_15_pct":100*sum(x>15 for x in active)/len(active) if active else 0,
            "same_coin_repeat_signals":repeated,"same_coin_consecutive_4h_repeats":consecutive}
    return {"full":section(start,end),"first_half":section(start,mid),"second_half":section(mid,end)}

def main():
    p=argparse.ArgumentParser(); p.add_argument("--output",required=True); p.add_argument("--data-dir",default="/tmp/task006")
    args=p.parse_args(); out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True)
    result={"task":"TASK-006","status":"STARTED","source":"Binance public Spot REST klines via data-api.binance.vision",
        "universe":"daily rolling top-100 Binance Spot USDT by six latest fully closed 4H quote-volume bars",
        "reuse":{"TASK-004/005_raw_candles":"not reusable; previous summary JSONs contain aggregates/trades, not raw candle arrays; no raw candle artifact was archived",
                 "TASK-004/005_method":"reuse only the documented frozen Strategy A and source/filter conventions; download candles anew"},
        "primary_rank_formula":"candidates.sort(key=lambda x:(-x[1],-x[2],x[3],-x[4],x[0])) where tuple=(symbol, MA20/MA50 spread %, SMA200 30d slope %, abs(RSI-55), 24h quote volume).",
        "primary_rank_source":"research/binance_top30_top50_daily_backtest.py: build_events(), candidate tuple and candidates.sort",
        "auxiliary_score":{"weights":SCORE_WEIGHTS,"spec":SCORE_SPEC,"tie_break":AUX_TIEBREAK,"fixed_before_results":True,
            "limitations":"The 5-point incident-free subcomponent is unscored for every asset because no complete incident registry exists; do not infer absence of incidents."}}
    try:
        datasets,download=base.discover_and_download(); result["download"]=download
        if base.RATE_LIMITED: raise base.RateLimited("HTTP 429")
        if not datasets: raise RuntimeError("No Binance datasets")
        timeline,prepared=base.prepare_assets(datasets,START)
        result["timeline"]={"bars":len(timeline),"first_utc":datetime.fromtimestamp(timeline[0]/1000,timezone.utc).isoformat(),
                            "last_closed_4h_utc":datetime.fromtimestamp((timeline[-1]+BAR)/1000,timezone.utc).isoformat()}
        events,counts,screen,turnover=make_signal_events(timeline,prepared,datasets)
        events=score_signal_outcomes(events,timeline,prepared)
        result["display_stats"]=summary_stats(events,counts,timeline)
        result["primary_rank_groups"]={str(s):{"full":aggregate_group(events,s),
            "first_half":aggregate_group(events,s,(timeline[0],timeline[0]+(timeline[-1]+BAR-timeline[0])//2)),
            "second_half":aggregate_group(events,s,(timeline[0]+(timeline[-1]+BAR-timeline[0])//2,timeline[-1]+BAR))} for s in (0,2,5)}
        result["auxiliary_score_rankings"]={"signals_scored":len(events),
            "aux_rank_groups":{g:{"signals":sum(1 for e in events if pred(e["aux_rank"])),"mean_score":float(np.mean([e["aux_score"] for e in events if pred(e["aux_rank"])])) if any(pred(e["aux_rank"]) for e in events) else 0} for g,pred in (("1-5",lambda x:1<=x<=5),("6-15",lambda x:6<=x<=15),("16+",lambda x:x>=16))},
            "score_mean":float(np.mean([e["aux_score"] for e in events])) if events else 0,
            "hysteresis":turnover,"score_weights":SCORE_WEIGHTS,"score_spec":SCORE_SPEC}
        portfolios={}
        for label,limit in (("top5",5),("top15",15),("all_signals",None)):
            en,ex=portfolio_events(timeline,prepared,events,limit)
            portfolios[label]=portfolio_result(timeline,prepared,en,ex)
        en,ex,_=base.build_events(timeline,prepared,dynamic=False)
        portfolios["fixed14"]=portfolio_result(timeline,prepared,en,ex)
        result["portfolios"]=portfolios
        result["status"]="COMPLETED"
    except base.RateLimited as e:
        result["status"]="ABORTED_429"; result["error"]=str(e)
    except Exception as e:
        result["status"]="FAILED"; result["error"]=repr(e)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k not in ("events",)},ensure_ascii=False,indent=2),flush=True)
    if result["status"]!="COMPLETED": raise SystemExit(2)

if __name__=="__main__": main()
