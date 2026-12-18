#!/usr/bin/env python3
"""Frozen TASK-025 research: eight long-only Binance Spot strategies, no tuning."""
from __future__ import annotations
import argparse,bisect,hashlib,json,math,time,urllib.error,urllib.parse,urllib.request
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
U=["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","APE"]
DAY,HOUR,M15=86400000,3600000,900000
FEE,SLIP,ALLOC,MAXPOS,CAP=10.0,5.0,.05,15,10000.0
C=[
("SW-DON55","Swing","Donchian 55/20 + daily SMA200","1d"),
("SW-GC50-200","Swing","Golden Cross SMA50/200","1d"),
("SW-WMOM4","Swing","Weekly 4-week momentum + daily SMA200","1d"),
("IN-EMA9-21","Intraday","1h EMA9/21 cross + daily SMA200","1h"),
("IN-DON20-10","Intraday","1h Donchian 20/10 + daily SMA200","1h"),
("IN-RSI2","Intraday","1h RSI(2) <10/>90 + SMA50 + daily SMA200","1h"),
("SC-EMA9-21","Scalping","15m EMA9/21 cross + completed 1h SMA50","15m"),
("SC-DON20-10","Scalping","15m Donchian 20/10 + completed 1h SMA50","15m")]
def ms(s): return int(datetime.fromisoformat(s.replace("Z","+00:00")).timestamp()*1000)
def stamp(t): return datetime.fromtimestamp(t/1000,timezone.utc).strftime("%Y-%m-%d %H:%M")
def fetch(sym,itv,start,end):
 step={"1d":DAY,"1h":HOUR,"15m":M15}[itv]; cur=start; out=[]; reqs=0
 while cur<=end:
  q=urllib.parse.urlencode({"symbol":sym+"USDT","interval":itv,"startTime":cur,"endTime":end,"limit":1000})
  req=urllib.request.Request("https://data-api.binance.vision/api/v3/klines?"+q,headers={"User-Agent":"TASK025-HorizonResearch/1.0"})
  for attempt in range(7):
   try:
    with urllib.request.urlopen(req,timeout=30) as r: payload=json.loads(r.read().decode())
    reqs+=1; break
   except urllib.error.HTTPError as e:
    if e.code not in (418,429,500,502,503,504) or attempt==6: raise
    time.sleep(min(2**attempt,30))
   except (TimeoutError,urllib.error.URLError):
    if attempt==6: raise
    time.sleep(min(2**attempt,20))
  if not isinstance(payload,list): raise RuntimeError(f"Binance API error {sym} {itv}: {str(payload)[:200]}")
  if not payload: break
  for x in payload:
   t=int(x[0])
   if start<=t<=end and int(x[6])<t+step: out.append((t,*map(float,x[1:6])))
  nxt=int(payload[-1][0])+step
  if nxt<=cur: raise RuntimeError(f"Pagination stalled {sym} {itv}")
  cur=nxt
  if len(payload)<1000: break
  time.sleep(.025)
 dedup={}
 for r in out:
  if r[0] in dedup and dedup[r[0]]!=r: raise RuntimeError(f"Conflicting duplicate {sym} {itv} {r[0]}")
  dedup[r[0]]=r
 out=[dedup[k] for k in sorted(dedup)]
 if not out: raise RuntimeError(f"No Binance Spot candles for {sym}USDT {itv}")
 for r in out:
  t,o,h,l,c,v=r
  if not all(math.isfinite(z) for z in (o,h,l,c,v)) or min(o,h,l,c)<=0 or v<0 or h<max(o,l,c) or l>min(o,h,c): raise RuntimeError(f"Invalid OHLCV {sym} {itv} {t}")
 for a,b in zip(out,out[1:]):
  if b[0]-a[0]!=step: raise RuntimeError(f"History gap {sym} {itv}: {stamp(a[0])} -> {stamp(b[0])}; no gap filling")
 return out,reqs
def digest(rows):
 raw="".join(",".join([str(r[0])]+[format(x,".12g") for x in r[1:]])+"\n" for r in rows).encode()
 return hashlib.sha256(raw).hexdigest()
def sma(v,n):
 o=[None]*len(v); total=0.
 for i,x in enumerate(v):
  total+=x
  if i>=n: total-=v[i-n]
  if i>=n-1:o[i]=total/n
 return o
def ema(v,n):
 o=[None]*len(v)
 if len(v)<n:return o
 o[n-1]=sum(v[:n])/n; a=2/(n+1)
 for i in range(n,len(v)):o[i]=v[i]*a+o[i-1]*(1-a)
 return o
def rsi(v,n):
 o=[None]*len(v)
 if len(v)<=n:return o
 g=[];l=[]
 for i in range(1,n+1):
  d=v[i]-v[i-1];g.append(max(d,0));l.append(max(-d,0))
 ag=sum(g)/n;al=sum(l)/n
 o[n]=100. if al==0 and ag>0 else (50. if al==0 else 100-100/(1+ag/al))
 for i in range(n+1,len(v)):
  d=v[i]-v[i-1];ag=(ag*(n-1)+max(d,0))/n;al=(al*(n-1)+max(-d,0))/n
  o[i]=100. if al==0 and ag>0 else (50. if al==0 else 100-100/(1+ag/al))
 return o
def extreme(v,n,kind):
 o=[None]*len(v)
 for i in range(n,len(v)):o[i]=(max if kind=="max" else min)(v[i-n:i])
 return o
def aligned(src,vals,target,target_step):
 opens=[r[0] for r in src]; source_step=src[1][0]-src[0][0]
 out=[]
 for r in target:
  j=bisect.bisect_right(opens,r[0]+target_step-source_step)-1
  out.append(vals[j] if j>=0 else None)
 return out
def signals(cid,rows,daily=None,hourly=None):
 n=len(rows);c=[r[4] for r in rows];h=[r[2] for r in rows];l=[r[3] for r in rows];en=[False]*n;ex=[False]*n
 if cid=="SW-DON55":
  m=sma(c,200);hi=extreme(h,55,"max");lo=extreme(l,20,"min")
  for i in range(n):en[i]=hi[i]!=None and m[i]!=None and c[i]>hi[i] and c[i]>m[i];ex[i]=lo[i]!=None and c[i]<lo[i]
 elif cid=="SW-GC50-200":
  a,b=sma(c,50),sma(c,200)
  for i in range(1,n):
   en[i]=a[i-1]!=None and b[i-1]!=None and a[i]!=None and b[i]!=None and a[i-1]<=b[i-1] and a[i]>b[i]
   ex[i]=a[i-1]!=None and b[i-1]!=None and a[i]!=None and b[i]!=None and a[i-1]>=b[i-1] and a[i]<b[i]
 elif cid=="SW-WMOM4":
  m=sma(c,200);sun=[i for i,r in enumerate(rows) if datetime.fromtimestamp(r[0]/1000,timezone.utc).weekday()==6]
  for k,i in enumerate(sun):
   if k<4 or m[i]==None:continue
   ret=c[i]/c[sun[k-4]]-1;en[i]=ret>0 and c[i]>m[i];ex[i]=ret<0
 elif cid=="IN-EMA9-21":
  a,b=ema(c,9),ema(c,21);f=aligned(daily,sma([r[4] for r in daily],200),rows,HOUR)
  for i in range(1,n):
   up=a[i-1]!=None and b[i-1]!=None and a[i]!=None and b[i]!=None and a[i-1]<=b[i-1] and a[i]>b[i]
   en[i]=up and f[i]!=None and c[i]>f[i]
   ex[i]=a[i-1]!=None and b[i-1]!=None and a[i]!=None and b[i]!=None and a[i-1]>=b[i-1] and a[i]<b[i]
 elif cid=="IN-DON20-10":
  hi,lo=extreme(h,20,"max"),extreme(l,10,"min");f=aligned(daily,sma([r[4] for r in daily],200),rows,HOUR)
  for i in range(n):en[i]=hi[i]!=None and f[i]!=None and c[i]>hi[i] and c[i]>f[i];ex[i]=lo[i]!=None and c[i]<lo[i]
 elif cid=="IN-RSI2":
  r,ma=rsi(c,2),sma(c,50);f=aligned(daily,sma([x[4] for x in daily],200),rows,HOUR)
  for i in range(n):en[i]=r[i]!=None and ma[i]!=None and f[i]!=None and r[i]<10 and c[i]>ma[i] and c[i]>f[i];ex[i]=r[i]!=None and r[i]>90
 elif cid=="SC-EMA9-21":
  a,b=ema(c,9),ema(c,21);f=aligned(hourly,sma([x[4] for x in hourly],50),rows,M15)
  for i in range(1,n):
   up=a[i-1]!=None and b[i-1]!=None and a[i]!=None and b[i]!=None and a[i-1]<=b[i-1] and a[i]>b[i]
   en[i]=up and f[i]!=None and c[i]>f[i]
   ex[i]=a[i-1]!=None and b[i-1]!=None and a[i]!=None and b[i]!=None and a[i-1]>=b[i-1] and a[i]<b[i]
 elif cid=="SC-DON20-10":
  hi,lo=extreme(h,20,"max"),extreme(l,10,"min");f=aligned(hourly,sma([x[4] for x in hourly],50),rows,M15)
  for i in range(n):en[i]=hi[i]!=None and f[i]!=None and c[i]>hi[i] and c[i]>f[i];ex[i]=lo[i]!=None and c[i]<lo[i]
 else:raise ValueError(cid)
 return en,ex
def portfolio(data,sig,start,end,step):
 by=defaultdict(dict)
 for a,rows in data.items():
  for i,r in enumerate(rows):
   if start<=r[0]<end:by[r[0]][a]=(i,r)
 times=sorted(by)
 if not times:raise RuntimeError("No candles in evaluation period")
 cash=CAP;pos={};last={};pending=defaultdict(list);trades=[];curve=[];fees=slip=0.;peak=CAP;dd=0.;maxp=0
 for t in times:
  cur=by[t];orders=pending.pop(t,[])
  for a,act in orders:
   if act!="EXIT" or a not in pos or a not in cur:continue
   bar=cur[a][1];p=pos.pop(a);raw=bar[1];fill=raw*(1-SLIP/10000);fee=p["qty"]*fill*FEE/10000
   proceeds=p["qty"]*fill-fee;cash+=proceeds;fees+=fee;slip+=p["qty"]*(raw-fill)
   trades.append({"asset":a,"exit":t,"pnl":proceeds-p["cost"]})
  entries=sorted({a for a,act in orders if act=="ENTRY" and a not in pos and a in cur})
  entries=[a for a in entries if len(pos)<MAXPOS]
  if entries and cash>0:
   eq=cash
   for a,p in pos.items():
    mark=cur[a][1][1] if a in cur else last.get(a,p["entry"])
    eq+=p["qty"]*mark*(1-SLIP/10000)*(1-FEE/10000)
   allocation=min(eq*ALLOC,cash/len(entries))
   for a in entries:
    if allocation<=0 or len(pos)>=MAXPOS:break
    raw=cur[a][1][1];fill=raw*(1+SLIP/10000);qty=allocation/(fill*(1+FEE/10000));fee=qty*fill*FEE/10000
    cash-=allocation;fees+=fee;slip+=qty*(fill-raw);pos[a]={"qty":qty,"cost":allocation,"entry":fill}
  for a,(_,bar) in cur.items():last[a]=bar[4]
  equity=cash+sum(p["qty"]*last.get(a,p["entry"])*(1-SLIP/10000)*(1-FEE/10000) for a,p in pos.items())
  peak=max(peak,equity);dd=max(dd,(peak-equity)/peak if peak>0 else 0);curve.append((t,equity))
  for a,(i,bar) in cur.items():
   if i+1>=len(data[a]):continue
   nt=data[a][i+1][0]
   if nt>=end:continue
   en,ex=sig[a]
   if a in pos and ex[i]:pending[nt].append((a,"EXIT"))
   elif a not in pos and en[i]:pending[nt].append((a,"ENTRY"))
  maxp=max(maxp,len(pos))
 for a,p in list(pos.items()):
  raw=last[a];fill=raw*(1-SLIP/10000);fee=p["qty"]*fill*FEE/10000
  proceeds=p["qty"]*fill-fee;cash+=proceeds;fees+=fee;slip+=p["qty"]*(raw-fill)
  trades.append({"asset":a,"exit":times[-1],"pnl":proceeds-p["cost"]})
 if curve:
  peak=max(peak,cash);dd=max(dd,(peak-cash)/peak if peak>0 else 0);curve[-1]=(curve[-1][0],cash)
 trades.sort(key=lambda x:(x["exit"],x["asset"]));wins=[x["pnl"] for x in trades if x["pnl"]>0];loss=[-x["pnl"] for x in trades if x["pnl"]<0]
 mid=start+(end-start)//2;prior=[v for t,v in curve if t<mid];me=prior[-1] if prior else CAP
 pf=sum(wins)/sum(loss) if loss else ("INF" if wins else None)
 return {"trades":len(trades),"return_pct":(cash/CAP-1)*100,"max_drawdown_pct":dd*100,
 "win_rate_pct":len(wins)/len(trades)*100 if trades else 0,"profit_factor":pf,
 "first_half_return_pct":(me/CAP-1)*100,"second_half_return_pct":(cash/me-1)*100 if me>0 else None,
 "fees_usdt":fees,"fees_pct_initial_equity":fees/CAP*100,"slippage_usdt":slip,"slippage_pct_initial_equity":slip/CAP*100,
 "ending_equity":cash,"max_open_positions":maxp,"trades_by_asset":{a:sum(x["asset"]==a for x in trades) for a in data},
 "period_start_utc":stamp(start),"period_end_exclusive_utc":stamp(end)}
def pass_rule(m,minimum):
 p=m["profit_factor"]
 return m["return_pct"]>0 and m["first_half_return_pct"]>0 and m["second_half_return_pct"]>0 and m["max_drawdown_pct"]<35 and m["trades"]>=minimum and (p=="INF" or (p is not None and p>1.1))
def fmt(x):
 if x is None:return "n/a"
 if x=="INF":return "∞"
 return f"{x:.2f}"
def run(out):
 out.mkdir(parents=True,exist_ok=True);now=int(time.time()*1000)
 ed=(now//DAY)*DAY;eh=(now//HOUR)*HOUR;em=(now//M15)*M15
 starts={"1d":ms("2018-01-01T00:00:00Z"),"1h":ms("2024-04-01T00:00:00Z"),"15m":ms("2025-11-01T00:00:00Z")}
 ends={"1d":ed,"1h":eh,"15m":em};data={k:{} for k in starts};meta={};requests=0
 for itv in ("1d","1h","15m"):
  for a in U:
   rows,n=fetch(a,itv,starts[itv],ends[itv]-1);data[itv][a]=rows;requests+=n
   meta[a+"_"+itv]={"rows":len(rows),"first_open_utc":stamp(rows[0][0]),"last_open_utc":stamp(rows[-1][0]),"sha256":digest(rows)}
 main=ms("2021-01-01T00:00:00Z");leg=ms("2019-01-01T00:00:00Z");ih=eh-730*DAY;sc=em-365*DAY;results=[]
 for cid,mode,name,itv in C:
  base=data[itv];sg={a:signals(cid,r,data["1d"].get(a),data["1h"].get(a)) for a,r in base.items()}
  if mode=="Swing":primary=portfolio(base,sg,main,ed,DAY);legacy=portfolio(base,sg,leg,main,DAY);minimum=30
  elif mode=="Intraday":primary=portfolio(base,sg,ih,eh,HOUR);legacy=None;minimum=50
  else:primary=portfolio(base,sg,sc,em,M15);legacy=None;minimum=50
  results.append({"id":cid,"mode":mode,"candidate":name,"interval":itv,"minimum_trades":minimum,"primary":primary,"legacy_2019_2020":legacy,"accepted":pass_rule(primary,minimum)})
 summary={"task":"TASK-025","source":"Binance public Spot REST API data-api.binance.vision; klines; no API key; no exchange fallback",
 "universe":[a+"USDT" for a in U],"rules":{"fee_bps_per_side":FEE,"slippage_bps_per_side":SLIP,"allocation_pct_of_current_equity":ALLOC*100,"max_positions":MAXPOS,"initial_equity_usdt":CAP,"direction":"Spot LONG only","execution":"signal at completed candle close; fill at next candle open","stops":"none","selection":"positive total return and positive return in both halves; max DD <35%; >=50 trades (Swing >=30); PF >1.1","frozen":True},
 "download":{"successful_http_requests":requests,"datasets":meta},
 "periods":{"swing_main":{"start":stamp(main),"end_exclusive":stamp(ed)},"swing_legacy":{"start":stamp(leg),"end_exclusive":stamp(main)},"intraday":{"start":stamp(ih),"end_exclusive":stamp(eh)},"scalping":{"start":stamp(sc),"end_exclusive":stamp(em)}},"candidates":results}
 (out/"task025_horizon_summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
 L=["# TASK-025 — Horizon strategies research report","","Generated: "+stamp(int(time.time()*1000))+" UTC","","## Frozen methodology","",
 "- Binance Spot public klines; fixed 15-asset universe: "+", ".join(U)+".",
 "- Spot LONG only; no leverage, shorts, stop-losses or trailing stops. One position per asset; maximum 15; target allocation 5% of current equity.",
 "- Initial shared equity 10,000 USDT. Fee 0.10% per side; adverse slippage 5 bps per side, calculated separately.",
 "- Signals only on completed candles; execution at next candle OPEN. Open positions liquidated at final completed candle CLOSE with costs.",
 "- No missing candles filled, no cross-exchange substitutions. Any internal OHLCV gap aborts the run.",
 "- Higher-timeframe filters use only the latest fully completed higher-timeframe candle available at signal close.",
 "- Weekly momentum checks Sunday UTC closes only; 4-week return uses close four completed Sundays earlier; filter is daily SMA200.",
 "- RSI(2) uses Wilder smoothing. Donchian levels exclude signal candle; Donchian exits use prior 10-bar low.",
 "- Drawdown uses shared portfolio close-to-close liquidation-marked equity. Half periods split each primary evaluation window at its temporal midpoint.",
 "","## All eight candidates","","| ID | Mode / strategy | Trades | Net return | Max DD | Win rate | First half | Second half | PF | Fees USDT (% capital) | Slippage USDT (% capital) | Verdict |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
 for x in results:
  m=x["primary"];v="PASS — eligible for research review" if x["accepted"] else "FAIL — keep mode preparing"
  L.append("| "+x["id"]+" | "+x["candidate"]+" | "+str(m["trades"])+" | "+fmt(m["return_pct"])+"% | "+fmt(m["max_drawdown_pct"])+"% | "+fmt(m["win_rate_pct"])+"% | "+fmt(m["first_half_return_pct"])+"% | "+fmt(m["second_half_return_pct"])+"% | "+fmt(m["profit_factor"])+" | "+fmt(m["fees_usdt"])+" ("+fmt(m["fees_pct_initial_equity"])+"%) | "+fmt(m["slippage_usdt"])+" ("+fmt(m["slippage_pct_initial_equity"])+"%) | "+v+" |")
 L += ["","## Separate Swing legacy period (2019-01-01 to 2021-01-01)","","| Candidate | Trades | Net return | Max DD | Win rate | First half | Second half | PF | Fees USDT (% capital) | Slippage USDT (% capital) |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for x in [z for z in results if z["mode"]=="Swing"]:
  m=x["legacy_2019_2020"];L.append("| "+x["id"]+" | "+str(m["trades"])+" | "+fmt(m["return_pct"])+"% | "+fmt(m["max_drawdown_pct"])+"% | "+fmt(m["win_rate_pct"])+"% | "+fmt(m["first_half_return_pct"])+"% | "+fmt(m["second_half_return_pct"])+"% | "+fmt(m["profit_factor"])+" | "+fmt(m["fees_usdt"])+" ("+fmt(m["fees_pct_initial_equity"])+"%) | "+fmt(m["slippage_usdt"])+" ("+fmt(m["slippage_pct_initial_equity"])+"%) |")
 L += ["","## Data coverage and reproducibility","",f"- Successful HTTP requests: {requests}. All 45 asset/interval datasets validated as chronological, unique and contiguous; no synthetic gap filling.",
 "- Exact row counts, first/last candle timestamps and SHA-256 hashes for every downloaded asset/timeframe are recorded in the JSON summary.",
 "- Fees and slippage are also reported as percentages of initial 10,000 USDT in the JSON; for scalping this makes turnover costs explicit.",
 "- PASS means only that the frozen numeric selection rule was met on this historical sample. It is not production approval or a profitability guarantee.",
 "- Data listing history differs by asset; each dataset's first available candle is recorded. Assets with shorter history naturally produce fewer signals; none are silently substituted.",
 "","## Mode decision",""]
 for mode in ("Swing","Intraday","Scalping"):
  group=[x for x in results if x["mode"]==mode];passed=[x["id"] for x in group if x["accepted"]]
  L.append("- **"+mode+":** "+("numeric rule passed by "+", ".join(passed)+"; keep research-only pending independent review" if passed else "no candidate passed the frozen rule; mode remains «готується»")+".")
 L += ["","No parameters were tuned after seeing results. All eight candidate definitions and the acceptance rule were taken from TASK-025 before the data run."]
 (out/"HORIZON_STRATEGIES_REPORT.md").write_text("\n".join(L)+"\n")
 print(json.dumps({"requests":requests,"candidates":[{"id":x["id"],"trades":x["primary"]["trades"],"return_pct":x["primary"]["return_pct"],"max_dd":x["primary"]["max_drawdown_pct"],"pf":x["primary"]["profit_factor"],"accepted":x["accepted"]} for x in results]},indent=2))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--output-dir",default="task025-output");run(Path(p.parse_args().output_dir))
