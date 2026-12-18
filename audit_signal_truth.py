#!/usr/bin/env python3
"""Independent closed-candle audit of published strategy signal histories."""
from __future__ import annotations
import argparse, concurrent.futures, datetime as dt, json, math, re, time
import urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE = "https://data-api.binance.vision"
COINS = ["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","APE"]
SCALPING_COINS = ["BTC","ETH","SOL"]
INTERVAL_MS = {"4h":14400000,"1d":86400000,"30m":1800000}

def parse_time(value):
    if isinstance(value,(int,float)): return int(value if value>1e12 else value*1000)
    x=dt.datetime.fromisoformat(str(value).replace("Z","+00:00"))
    if x.tzinfo is None: x=x.replace(tzinfo=dt.timezone.utc)
    return int(x.timestamp()*1000)

def iso_time(ms): return dt.datetime.fromtimestamp(ms/1000,dt.timezone.utc).isoformat()

def request_json(url):
    last=None
    for attempt in range(6):
        req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"CryptoScanner-SignalTruthAudit/1.0"})
        try:
            with urllib.request.urlopen(req,timeout=30) as r: return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last=e
            if e.code not in (408,425,429,500,502,503,504) or attempt==5: raise
            try: delay=float(e.headers.get("Retry-After") or min(2**attempt,20))
            except (TypeError,ValueError): delay=min(2**attempt,20)
            time.sleep(max(1,delay))
        except (urllib.error.URLError,TimeoutError) as e:
            last=e
            if attempt==5: raise
            time.sleep(min(2**attempt,20))
    raise RuntimeError(f"Binance request failed: {last}")

def fetch_klines(symbol,interval,start_open_ms,end_close_ms):
    rows=[]; cursor=int(start_open_ms); end_ms=int(end_close_ms)
    while cursor<=end_ms:
        q=urllib.parse.urlencode({"symbol":symbol+"USDT","interval":interval,"limit":1000,"startTime":cursor,"endTime":end_ms})
        batch=request_json(BASE+"/api/v3/klines?"+q)
        if not isinstance(batch,list) or not batch: break
        for r in batch:
            close_time=int(r[6])
            if close_time<=end_ms:
                rows.append({"open_time":int(r[0]),"close_time":close_time,"open":float(r[1]),
                    "high":float(r[2]),"low":float(r[3]),"close":float(r[4]),"volume":float(r[5])})
        nxt=int(batch[-1][0])+1
        if nxt<=cursor or len(batch)<1000: break
        cursor=nxt
    unique={x["open_time"]:x for x in rows}
    return [unique[k] for k in sorted(unique)]

def fetch_symbol_history(symbol,snapshot,common4,common1d,common30):
    medium=snapshot["strategyA"]["states"][symbol]
    four_start=parse_time(medium["history_4h_start_at"])-INTERVAL_MS["4h"]+1
    day_start=parse_time(medium["history_1d_start_at"])-INTERVAL_MS["1d"]+1
    four=fetch_klines(symbol,"4h",four_start,common4)
    daily=fetch_klines(symbol,"1d",day_start,max(common4,common1d))
    thirty=[]
    if symbol in SCALPING_COINS:
        start=parse_time(snapshot["scalping"]["states"][symbol]["history_30m_start_at"])
        thirty=fetch_klines(symbol,"30m",start,common30)
    return symbol,{"4h":four,"1d":daily,"30m":thirty}

def sma(values,n):
    out=[None]*len(values); running=0.0
    for i,v in enumerate(values):
        running+=v
        if i>=n: running-=values[i-n]
        if i>=n-1: out[i]=running/n
    return out

def rsi_wilder(values,n=14):
    out=[None]*len(values)
    if len(values)<=n: return out
    changes=[values[i]-values[i-1] for i in range(1,len(values))]
    gain=sum(max(x,0.0) for x in changes[:n])/n
    loss=sum(max(-x,0.0) for x in changes[:n])/n
    def val(g,l): return 100.0 if l==0 and g else 50.0 if l==0 else 100-100/(1+g/l)
    out[n]=val(gain,loss)
    for i in range(n+1,len(values)):
        x=changes[i-1]; gain=(gain*(n-1)+max(x,0.0))/n; loss=(loss*(n-1)+max(-x,0.0))/n
        out[i]=val(gain,loss)
    return out

def calc_medium(four,daily,cutoff):
    four=[x for x in four if x["close_time"]<=cutoff]; daily=[x for x in daily if x["close_time"]<=cutoff]
    if len(four)<51 or len(daily)<230: return [],"NEUTRAL",None
    closes=[x["close"] for x in four]; m20=sma(closes,20); m50=sma(closes,50); rsi=rsi_wilder(closes)
    dc=[x["close"] for x in daily]; dtimes=[x["close_time"] for x in daily]
    dsma=sma(dc,200); dsma30=[dsma[i-30] if i>=30 else None for i in range(len(daily))]
    di=-1; pos=False; events=[]; status="NEUTRAL"
    for i,c in enumerate(four):
        while di+1<len(dtimes) and dtimes[di+1]<=c["close_time"]: di+=1
        if i==0: continue
        cur=dsma[di] if di>=0 else None; prev=dsma30[di] if di>=0 else None
        trend=cur is not None and prev is not None and c["close"]>cur and cur>prev
        enter=(m20[i] is not None and m50[i] is not None and m20[i]>m50[i]
            and closes[i-1]<m20[i-1] and closes[i]>m20[i] and rsi[i] is not None and 45<=rsi[i]<=65 and trend)
        leave=(m20[i-1] is not None and m50[i-1] is not None and m20[i] is not None and m50[i] is not None
            and m20[i-1]>=m50[i-1] and m20[i]<m50[i])
        if pos:
            if leave:
                events.append({"time":c["close_time"],"price":c["close"],"side":"EXIT"}); pos=False
                status="EXIT" if i==len(four)-1 else "NEUTRAL"
            else: status="HOLD" if i==len(four)-1 else "NEUTRAL"
        elif enter:
            events.append({"time":c["close_time"],"price":c["close"],"side":"LONG"}); pos=True
            status="LONG" if i==len(four)-1 else "NEUTRAL"
        else: status="NEUTRAL"
    return events,status,four[-1]["close_time"]

def calc_swing(daily,cutoff):
    rows=[x for x in daily if x["close_time"]<=cutoff]
    if len(rows)<200: return [],"NEUTRAL",None
    closes=[x["close"] for x in rows]; highs=[x["high"] for x in rows]; lows=[x["low"] for x in rows]
    trend=sma(closes,200); pos=False; events=[]; status="NEUTRAL"
    for i,c in enumerate(rows):
        entry_band=max(highs[i-55:i]) if i>=55 else None
        exit_band=min(lows[i-20:i]) if i>=20 else None
        enter=trend[i] is not None and entry_band is not None and c["close"]>entry_band and c["close"]>trend[i]
        leave=exit_band is not None and c["close"]<exit_band
        if pos:
            if leave:
                events.append({"time":c["close_time"],"price":c["close"],"side":"EXIT"}); pos=False
                status="EXIT" if i==len(rows)-1 else "NEUTRAL"
            else: status="HOLD" if i==len(rows)-1 else "NEUTRAL"
        elif enter:
            events.append({"time":c["close_time"],"price":c["close"],"side":"LONG"}); pos=True
            status="LONG" if i==len(rows)-1 else "NEUTRAL"
        else: status="NEUTRAL"
    return events,status,rows[-1]["close_time"]

def calc_scalping(thirty,four,cutoff):
    rows=[x for x in thirty if x["close_time"]<=cutoff]; four=[x for x in four if x["close_time"]<=cutoff]
    if len(rows)<56 or len(four)<200: return [],"NEUTRAL",None
    ft=[x["close_time"] for x in four]; fma=sma([x["close"] for x in four],200)
    pos=False; events=[]; status="NEUTRAL"
    for i,c in enumerate(rows):
        lo,hi=0,len(ft)
        while lo<hi:
            mid=(lo+hi)//2
            if ft[mid]<=c["close_time"]: lo=mid+1
            else: hi=mid
        fi=lo-1; ma=fma[fi] if fi>=0 else None
        breakout=max(x["high"] for x in rows[i-55:i]) if i>=55 else None
        exit_level=min(x["low"] for x in rows[i-20:i]) if i>=20 else None
        enter=not pos and breakout is not None and ma is not None and c["close"]>breakout and c["close"]>ma
        leave=pos and exit_level is not None and c["close"]<exit_level
        if enter:
            events.append({"time":c["close_time"],"price":c["close"],"side":"LONG"}); pos=True
            status="LONG" if i==len(rows)-1 else "HOLD"
        elif leave:
            events.append({"time":c["close_time"],"price":c["close"],"side":"EXIT"}); pos=False
            status="EXIT" if i==len(rows)-1 else "NEUTRAL"
        else: status="HOLD" if pos else "NEUTRAL"
    return events,status,rows[-1]["close_time"]

def compare_events(published,calculated,candles):
    def norm(rows):
        result={}
        for e in rows or []: result[(str(e.get("side","")).upper(),parse_time(e["time"]))]=float(e["price"])
        return result
    pub,calc=norm(published),norm(calculated); missing=sorted(set(calc)-set(pub)); unexpected=sorted(set(pub)-set(calc))
    common=sorted(set(pub)&set(calc)); price=[]
    for k in common:
        if not math.isclose(pub[k],calc[k],rel_tol=1e-10,abs_tol=1e-10):
            price.append({"side":k[0],"time":iso_time(k[1]),"published":pub[k],"recalculated":calc[k]})
    candle_map={x["close_time"]:x for x in candles}; bad=[]
    for e in published or []:
        stamp=parse_time(e["time"]); c=candle_map.get(stamp)
        if c is None: bad.append({"side":e.get("side"),"time":iso_time(stamp),"reason":"timestamp_not_exact_closed_candle"})
        elif not math.isclose(float(e["price"]),c["close"],rel_tol=1e-10,abs_tol=1e-10):
            bad.append({"side":e.get("side"),"time":iso_time(stamp),"price":e["price"],"candle_close":c["close"],"reason":"price_not_candle_close"})
    matched=len(common)-len(price)
    return {"published":len(pub),"recalculated":len(calc),"matched":matched,
        "missing":[{"side":k[0],"time":iso_time(k[1]),"price":calc[k]} for k in missing],
        "unexpected":[{"side":k[0],"time":iso_time(k[1]),"price":pub[k]} for k in unexpected],
        "price_mismatch":price,"bad_candle":bad,
        "match":not(missing or unexpected or price or bad)}

def audit_timeframes(html):
    m=re.search(r"function strategySignalTimeframeMatches\(strategyId,interval\)\s*\{([^}]+)\}",html)
    if not m: return {"ok":False,"mapping":{},"one_inline_script":False}
    body=m.group(1); mapping={"classic_4h":"'4h'" in body and "classic_4h:" in body,
        "swing":"'1d'" in body and "swing:" in body,"scalping":"'30m'" in body and "scalping:" in body}
    scripts=re.findall(r"<script\b(?![^>]*\bsrc=)[^>]*>",html,re.I)
    return {"ok":all(mapping.values()),"mapping":mapping,"one_inline_script":len(scripts)==1}

def build_report(snapshot,histories,html):
    cutoffs={"strategyA":parse_time(snapshot["strategyA"]["last_closed_at"]),
        "swing":parse_time(snapshot["swing"]["last_closed_at"]),
        "scalping":parse_time(snapshot["scalping"]["last_closed_at"])}
    definitions=[("Medium-term 4h","strategyA","4h",calc_medium),
        ("Swing 1d","swing","1d",calc_swing),("Scalping 30m","scalping","30m",calc_scalping)]
    totals={"published":0,"recalculated":0,"matched":0,"missing":0,"unexpected":0,"price_mismatch":0,
        "bad_candle":0,"hold_published":0,"hold_recalculated":0,"hold_mismatch":0,"status_mismatch":0}
    details={}; lines=["# Signal truth audit — deployed scanner-data vs independent Binance recalculation","",
        f"- Published snapshot: {snapshot.get('generatedAt')}",
        f"- Medium-term cutoff: {iso_time(cutoffs['strategyA'])}",
        f"- Swing cutoff: {iso_time(cutoffs['swing'])}",
        f"- Scalping cutoff: {iso_time(cutoffs['scalping'])}",
        "- Binance Spot OHLCV; only fully closed candles at/before each published cutoff are included.",
        "- Signal rules recalculated independently; production strategy functions are not imported or called.","",
        "| Strategy / coin | Published LONG+EXIT | Recalculated | Exact matches | Missing | Unexpected | Price mismatches | Bad candle time/price | HOLD |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for label,key,interval,fn in definitions:
        syms=SCALPING_COINS if key=="scalping" else COINS
        for symbol in syms:
            state=snapshot[key]["states"][symbol]; candles=histories[symbol][interval]
            if key=="strategyA": events,status,last=fn(candles,histories[symbol]["1d"],cutoffs[key])
            elif key=="swing": events,status,last=fn(candles,cutoffs[key])
            else: events,status,last=fn(candles,histories[symbol]["4h"],cutoffs[key])
            comp=compare_events(state.get("signal_history",[]),events,candles)
            pstatus=str(state.get("status","NEUTRAL")).upper()
            status_ok=pstatus==status
            hp=pstatus=="HOLD"; hc=status=="HOLD"; hold_ok=status_ok
            if hp:
                last_long=next((e for e in reversed(state.get("signal_history",[])) if str(e.get("side","")).upper()=="LONG"),None)
                hold_stamp=parse_time(state.get("last_closed_at") or cutoffs[key])
                hold_ok=hold_ok and last is not None and hold_stamp==last and last_long is not None
            totals["published"]+=comp["published"]; totals["recalculated"]+=comp["recalculated"]; totals["matched"]+=comp["matched"]
            for field in ("missing","unexpected","price_mismatch","bad_candle"): totals[field]+=len(comp[field])
            totals["hold_published"]+=int(hp); totals["hold_recalculated"]+=int(hc)
            totals["hold_mismatch"]+=int(not hold_ok); totals["status_mismatch"]+=int(not status_ok)
            details[f"{key}:{symbol}"]={"strategy":label,"symbol":symbol,"published_status":pstatus,
                "recalculated_status":status,"status_match":status_ok,"hold_match":hold_ok,**comp}
            lines.append(f"| {label} / {symbol} | {comp['published']} | {comp['recalculated']} | {comp['matched']} | "
                f"{len(comp['missing'])} | {len(comp['unexpected'])} | {len(comp['price_mismatch'])} | "
                f"{len(comp['bad_candle'])} | {'OK' if hold_ok else 'MISMATCH'} ({pstatus}/{status}) |")
    tf=audit_timeframes(html)
    lines += ["",f"Totals: published {totals['published']}, recalculated {totals['recalculated']}, exact matches {totals['matched']}, "
        f"missing {totals['missing']}, unexpected {totals['unexpected']}, price mismatches {totals['price_mismatch']}, "
        f"bad candle time/price {totals['bad_candle']}.",
        f"HOLD: published {totals['hold_published']}, recalculated {totals['hold_recalculated']}, mismatches {totals['hold_mismatch']}.",
        f"Final status mismatches: {totals['status_mismatch']}.","",
        "## Timeframe isolation",
        f"- Medium-term 4h: {'PASS' if tf['mapping'].get('classic_4h') else 'FAIL'}",
        f"- Swing 1d: {'PASS' if tf['mapping'].get('swing') else 'FAIL'}",
        f"- Scalping 30m: {'PASS' if tf['mapping'].get('scalping') else 'FAIL'}",
        f"- Exactly one inline script: {'PASS' if tf['one_inline_script'] else 'FAIL'}",
        "- The chart marker renderer also gates display by exact equality between active strategy and loaded interval.","",
        "## Discrepancies"]
    bad=[(k,v) for k,v in details.items() if not v["match"] or not v["status_match"] or not v["hold_match"]]
    if not bad: lines.append("No event, price, closed-candle, final-status, or HOLD discrepancies.")
    for key,v in bad:
        lines.append(f"### {key}")
        for field in ("missing","unexpected","price_mismatch","bad_candle"):
            for item in v[field][:200]: lines.append(f"- {field}: {json.dumps(item,ensure_ascii=False,sort_keys=True)}")
        if not v["status_match"]: lines.append(f"- Status: published {v['published_status']}, recalculated {v['recalculated_status']}")
    lines += ["","## Meaning of HOLD",
        "HOLD is an active-position state on the latest fully closed candle, not an additional LONG/EXIT event. Its marker is anchored to that latest closed candle; its displayed price is the active position's last LONG entry price.",
        "Every LONG/EXIT event is checked for an exact Binance candle-close timestamp and exact candle-close price (tolerance 1e-10)."]
    success=(totals["published"]==totals["recalculated"] and all(totals[x]==0 for x in
        ("missing","unexpected","price_mismatch","bad_candle","hold_mismatch","status_mismatch"))
        and tf["ok"] and tf["one_inline_script"])
    lines.insert(2,f"- Audit result: {'PASS' if success else 'FAIL'}")
    return "\n".join(lines)+"\n",{"success":success,"snapshot_generated_at":snapshot.get("generatedAt"),
        "totals":totals,"timeframes":tf,"results":details}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--snapshot",required=True); p.add_argument("--html",default="index.html")
    p.add_argument("--report",default="signal-truth-audit.md"); p.add_argument("--json",default="signal-truth-audit.json")
    a=p.parse_args(); snapshot=json.loads(Path(a.snapshot).read_text(encoding="utf-8")); html=Path(a.html).read_text(encoding="utf-8")
    c4=parse_time(snapshot["strategyA"]["last_closed_at"]); c1=parse_time(snapshot["swing"]["last_closed_at"]); c30=parse_time(snapshot["scalping"]["last_closed_at"])
    histories={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        jobs=[pool.submit(fetch_symbol_history,s,snapshot,c4,c1,c30) for s in COINS]
        for job in concurrent.futures.as_completed(jobs):
            symbol,data=job.result(); histories[symbol]=data
            print(f"Fetched {symbol}: 4h={len(data['4h'])} 1d={len(data['1d'])} 30m={len(data['30m'])}",flush=True)
    report,result=build_report(snapshot,histories,html)
    Path(a.report).write_text(report,encoding="utf-8"); Path(a.json).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(report); print("AUDIT_RESULT="+json.dumps({"success":result["success"],"totals":result["totals"]},ensure_ascii=False))
    if not result["success"]: raise SystemExit(1)

if __name__=="__main__": main()
