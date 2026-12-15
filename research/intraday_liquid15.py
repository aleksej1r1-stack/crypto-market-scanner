#!/usr/bin/env python3
"""TASK-030 research-only Binance Spot liquid-15 intraday backtest."""
from __future__ import annotations
import json, math, os, re, sys, time, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import numpy as np
BASE="https://data-api.binance.vision"; FEE=.001; SLIP=.0005; START_CASH=100000.; FRACTION=.05; MAX_POS=15; DAYS=730
EXCLUDED={"USDT","USDC","BUSD","FDUSD","TUSD","USDP","DAI","USDE","USDS","UST","USTC","EUR","EURI","AEUR","GBP","TRY","PYUSD","USDD","GUSD","FRAX","LUSD","SUSD","CRVUSD","USD1","USDJ","EUSD","RLUSD","RWUSD","U","USAT","USX","USYC","TRYB","BKRW","BRL","AUD","IDRT","UAH","RUB","ZAR","PLN","RON","NGN","NVDAB","SOXLB","WBTC","WETH","WBNB","WBETH","BETH","STETH","WSTETH","RETH","CBETH","BTCB","WAVAX","WMATIC","WPOL","WSOL","WFTM","WFIL","WTON","WNEAR","WADA","WDOT","WATOM","WOSMO"}
LEVERAGED=re.compile(r"(UP|DOWN|BULL|BEAR|[0-9]+L|[0-9]+S)$",re.I)
def api(path,params=None):
 req=urllib.request.Request(BASE+path+"?"+urllib.parse.urlencode(params or {}),headers={"User-Agent":"TASK030-research/1.0"})
 for a in range(5):
  try:
   with urllib.request.urlopen(req,timeout=20) as r:return json.loads(r.read())
  except urllib.error.HTTPError as e:
   if e.code not in (418,429,500,502,503,504): raise
   if a==4: raise
   wait=float(e.headers.get("Retry-After",2**a))
   time.sleep(min(wait,30))
  except Exception:
   if a==4:raise
   time.sleep(2**a)
def symbols():
 x=api("/api/v3/exchangeInfo")
 return sorted({z["symbol"] for z in x["symbols"] if z.get("status")=="TRADING" and z.get("quoteAsset")=="USDT" and z.get("isSpotTradingAllowed",False) and z.get("baseAsset") not in EXCLUDED and not LEVERAGED.search(z.get("baseAsset",""))})
def klines(s,iv,start,end):
 out=[]; cur=start
 while cur<end:
  b=api("/api/v3/klines",{"symbol":s,"interval":iv,"startTime":cur,"endTime":end,"limit":1000})
  if not b:break
  out.extend(b); nxt=int(b[-1][0])+1
  if nxt<=cur:break
  cur=nxt
  if len(b)<1000:break
  time.sleep(.04)
 return out
def arrays(rows,now):
 rows=[r for r in rows if int(r[6])<now]
 if not rows:raise RuntimeError("No closed candles")
 a=np.asarray(rows,dtype=object)
 return {"open_time":a[:,0].astype(np.int64),"open":a[:,1].astype(float),"high":a[:,2].astype(float),"low":a[:,3].astype(float),"close":a[:,4].astype(float),"volume":a[:,5].astype(float),"close_time":a[:,6].astype(np.int64),"quote_volume":a[:,7].astype(float)}
def sma(x,n):
 o=np.full(len(x),np.nan)
 if len(x)>=n:
  c=np.cumsum(np.insert(x,0,0.));o[n-1:]=(c[n:]-c[:-n])/n
 return o
def atr(h,l,c,n=10):
 p=np.r_[c[0],c[:-1]];tr=np.maximum(h-l,np.maximum(abs(h-p),abs(l-p)));o=np.full(len(c),np.nan)
 if len(c)>=n:
  o[n-1]=np.mean(tr[:n])
  for i in range(n,len(c)):o[i]=(o[i-1]*(n-1)+tr[i])/n
 return o
def supertrend(h,l,c,n=10,m=3.):
 a=atr(h,l,c,n);mid=(h+l)/2;u=mid+m*a;lo=mid-m*a;fu=u.copy();fl=lo.copy();d=np.ones(len(c),dtype=np.int8);line=np.full(len(c),np.nan)
 valid=np.flatnonzero(~np.isnan(a))
 if len(valid)==0:return d,line
 first=int(valid[0]);fu[first]=u[first];fl[first]=lo[first];d[first]=1;line[first]=fl[first]
 for i in range(first+1,len(c)):
  fu[i]=u[i] if u[i]<fu[i-1] or c[i-1]>fu[i-1] else fu[i-1]
  fl[i]=lo[i] if lo[i]>fl[i-1] or c[i-1]<fl[i-1] else fl[i-1]
  d[i]=(-1 if c[i]<fl[i] else 1) if d[i-1]==1 else (1 if c[i]>fu[i] else -1)
  line[i]=fl[i] if d[i]==1 else fu[i]
 return d,line
def daily_filter(h,d):
 ix=np.searchsorted(d["close_time"],h["close_time"],side="right")-1;ds=sma(d["close"],200);o=np.full(len(ix),np.nan);v=ix>=199;o[v]=ds[ix[v]];return o
def signals(x,ds):
 h,l,c,v=x["high"],x["low"],x["close"],x["volume"];n=len(c);vi=np.zeros(n,bool);vo=np.zeros(n,bool);di=np.zeros(n,bool);do=np.zeros(n,bool);si=np.zeros(n,bool);so=np.zeros(n,bool);av=sma(v,20);ma=sma(c,20)
 for i in range(55,n):
  di[i]=c[i]>np.max(h[i-55:i]) and c[i]>ds[i];do[i]=c[i]<np.min(l[i-20:i])
 for i in range(20,n):
  vi[i]=c[i]>np.max(h[i-20:i]) and v[i]>2*av[i-1] and c[i]>ds[i];vo[i]=c[i]<ma[i]
 direction,_=supertrend(h,l,c);si[1:]=(direction[1:]==1)&(direction[:-1]==-1)&(c[1:]>ds[1:]);so[1:]=(direction[1:]==-1)&(direction[:-1]==1)
 return {"Volume breakout 20H":(vi,vo),"Donchian 55/20":(di,do),"Supertrend(10,3)":(si,so)}
def backtest(packs,name,start,end):
 timeline=sorted(set(t for p in packs.values() for t in p["x"]["open_time"].tolist()));cash=START_CASH;pos={};trades=[];curve=[];mid=start+(end-start)//2;first=None
 for t in timeline:
  for s in sorted(list(pos)):
   p=packs[s];x=p["x"];j=np.searchsorted(x["open_time"],t)
   if j<len(x["open_time"]) and x["open_time"][j]==t and j>0 and p["sig"][name][1][j-1]:
    q=pos.pop(s);pro=q["qty"]*x["open"][j]*(1-SLIP)*(1-FEE);cash+=pro;trades.append((pro-q["cost"],q["cost"]))
  for s in sorted(packs):
   if s in pos or len(pos)>=MAX_POS:continue
   p=packs[s];x=p["x"];j=np.searchsorted(x["open_time"],t)
   if j>=len(x["open_time"]) or x["open_time"][j]!=t or j==0 or not p["sig"][name][0][j-1]:continue
   equity=cash
   for ps,q in pos.items():
    xx=packs[ps]["x"];k=np.searchsorted(xx["open_time"],t,side="right")-1
    if k>=0:equity+=q["qty"]*xx["close"][k]
   budget=min(equity*FRACTION,cash/(1+FEE));px=x["open"][j]*(1+SLIP);qty=budget/(px*(1+FEE));cost=qty*px*(1+FEE)
   if cost<=cash and qty>0:cash-=cost;pos[s]={"qty":qty,"cost":cost}
  equity=cash
  for s,q in pos.items():
   x=packs[s]["x"];j=np.searchsorted(x["open_time"],t,side="right")-1
   if j>=0:equity+=q["qty"]*x["close"][j]
  curve.append((t,equity))
  if t<=mid:first=equity
 ft=timeline[-1]
 for s,q in pos.items():
  x=packs[s]["x"];j=np.searchsorted(x["open_time"],ft,side="right")-1;pro=q["qty"]*x["close"][j]*(1-SLIP)*(1-FEE);cash+=pro;trades.append((pro-q["cost"],q["cost"]))
 if curve:curve[-1]=(ft,cash)
 vals=np.array([v for _,v in curve]);dd=(vals/np.maximum.accumulate(vals)-1)*100;pn=np.array([z[0] for z in trades]);wins=pn[pn>0];loss=pn[pn<0];pf=float(wins.sum()/abs(loss.sum())) if len(loss) else (float("inf") if len(wins) else 0.)
 first=first or START_CASH
 return {"net_return_pct":(cash/START_CASH-1)*100,"max_drawdown_pct":abs(float(dd.min())) if len(dd) else 0.,"trades":len(trades),"win_rate_pct":len(wins)/len(trades)*100 if trades else 0.,"profit_factor":pf,"first_half_return_pct":(first/START_CASH-1)*100,"second_half_return_pct":(cash/first-1)*100,"final_equity":cash}
def main():
 now=datetime.now(timezone.utc);nowms=int(now.timestamp()*1000);start=now-timedelta(days=DAYS);startms=int(start.timestamp()*1000);print("TASK030_START_UTC",now.isoformat(),flush=True)
 eligible=symbols()
 ranked=[]
 def daily_volume(s):
  d=klines(s,"1d",nowms-40*86400000,nowms)
  closed=[r for r in d if int(r[6])<nowms][-30:]
  if len(closed)!=30: return None
  return (s,sum(float(r[7]) for r in closed)/30)
 with ThreadPoolExecutor(max_workers=8) as pool:
  futures={pool.submit(daily_volume,s):s for s in eligible}
  for idx,future in enumerate(as_completed(futures),1):
   s=futures[future]
   try:
    value=future.result()
    if value:ranked.append(value)
   except Exception as e:print("UNIVERSE_SKIP",s,str(e),flush=True)
   if idx%25==0 or idx==len(eligible):print("UNIVERSE_PROGRESS",idx,"/",len(eligible),flush=True)
 ranked.sort(key=lambda z:(-z[1],z[0]));selected=ranked[:15]
 if len(selected)!=15:raise RuntimeError("Could not select 15 eligible symbols: "+str(len(selected)))
 universe=[{"rank":i+1,"symbol":s,"avg_daily_quote_volume_usdt":q} for i,(s,q) in enumerate(selected)]
 Path("task030_universe.json").write_text(json.dumps(universe,indent=2));print("FROZEN_UNIVERSE_BEGIN\n"+json.dumps(universe,indent=2)+"\nFROZEN_UNIVERSE_END",flush=True)
 packs={}
 for s,_ in selected:
  x=arrays(klines(s,"1h",startms,nowms),nowms);d=arrays(klines(s,"1d",startms-220*86400000,nowms),nowms);packs[s]={"x":x,"sig":signals(x,daily_filter(x,d))}
  print("DATA",s,len(x["close"]),"closed 1H",len(d["close"]),"daily",flush=True)
 results={}
 for name in ("Volume breakout 20H","Donchian 55/20","Supertrend(10,3)"):
  r=backtest(packs,name,startms,nowms);r["gate"]=bool(r["first_half_return_pct"]>0 and r["second_half_return_pct"]>0 and r["max_drawdown_pct"]<35 and r["profit_factor"]>1.1 and r["trades"]>=50);r={k:(v.item() if hasattr(v,"item") else v) for k,v in r.items()};results[name]=r;print("RESULT",name,json.dumps(r,allow_nan=True),flush=True)
 lines=["# TASK-030 — Intraday на найліквідніших 15 монетах","",f"- Запуск UTC: {now.isoformat()}",f"- Період: {start.isoformat()} — {now.isoformat()}, тільки закриті 1H свічки.","- Джерело: Binance Spot klines; quote volume 30 останніх повністю закритих 1D свічок.","- Universe: top-15 за середнім quote volume 30 останніх повністю закритих денних свічок; stablecoins, wrapped та leveraged assets виключені.","- Обмеження: universe зафіксовано сьогодні, є survivorship bias; результат не є історичним тестом тодішнього top-15.","- Fee 0,1%/сторона; slippage 5 bps/сторона; позиція 5%; одна на монету; max 15; спільний cash; next 1H open; Spot long-only; без стопів.","","## Заморожений universe — до результатів","","| # | Symbol | Avg daily quote volume, USDT |","|---:|---|---:|"]
 for u in universe:lines.append(f"| {u['rank']} | {u['symbol']} | {u['avg_daily_quote_volume_usdt']:,.2f} |")
 lines+=["","## Результати","","| Стратегія | Net return | Max DD | Trades | Win rate | PF | First half | Second half | Gate |","|---|---:|---:|---:|---:|---:|---:|---:|---|"]
 for n,r in results.items():
  pf="∞" if math.isinf(r["profit_factor"]) else f"{r['profit_factor']:.3f}"
  lines.append(f"| {n} | {r['net_return_pct']:+.2f}% | {r['max_drawdown_pct']:.2f}% | {r['trades']} | {r['win_rate_pct']:.2f}% | {pf} | {r['first_half_return_pct']:+.2f}% | {r['second_half_return_pct']:+.2f}% | {'PASS' if r['gate'] else 'FAIL'} |")
 lines+=["","## Заморожене правило відбору","","PASS тільки якщо одночасно: позитивний net return в обох половинах, max DD <35%, PF >1,1, trades >=50. Навіть PASS потребує незалежної перевірки; survivorship bias оцінюється окремо.","","## Методологія","","- Сигнали на закритті 1H, виконання на open наступної 1H свічки з fee та slippage.","- Daily SMA200 використовує тільки повністю закриту денну свічку, доступну на момент сигналу.","- Відкриті позиції ліквідуються на останньому доступному close з fee/slippage.","- Історична симуляція, не live performance і не гарантія результату.","","## Відтворюваність","",f"- Run ID: {os.getenv('GITHUB_RUN_ID','local')}",f"- Attempt: {os.getenv('GITHUB_RUN_ATTEMPT','local')}",f"- Source commit: {os.getenv('GITHUB_SHA','local')}",f"- Python: {sys.version.split()[0]}",""]
 Path("INTRADAY_LIQUID15_REPORT.md").write_text("\n".join(lines));print("REPORT_BEGIN\n"+"\n".join(lines)+"\nREPORT_END",flush=True)
if __name__=="__main__":main()
