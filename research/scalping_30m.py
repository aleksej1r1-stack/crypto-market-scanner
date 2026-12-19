#!/usr/bin/env python3
"""Frozen TASK-032 Binance Spot 30m research; isolated from production."""
import argparse,csv,hashlib,json,math,time,urllib.error,urllib.parse,urllib.request
from bisect import bisect_right
from datetime import datetime,timezone
from pathlib import Path
SYMBOLS=["BTCUSDT","ETHUSDT","SOLUSDT","ZECUSDT","XRPUSDT","BNBUSDT","NEARUSDT","HYPEUSDT","PEPEUSDT","DOGEUSDT","UNIUSDT","TRXUSDT","ENAUSDT","SUIUSDT","STRKUSDT"]
STRATS=["donchian_20_10","ema_9_21","vwap_reclaim","volume_breakout"]
MS={"30m":1800000,"4h":14400000};FEE=.001;SLIP=.0005;CAP=10000.;NOTIONAL=500.;BASE="https://data-api.binance.vision"
def date_ms(s):return int(datetime.strptime(s,"%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()*1000)
def fetch(sym,iv,start,end):
 step,cursor=MS[iv],start;found={}
 while cursor<=end:
  q=urllib.parse.urlencode({"symbol":sym,"interval":iv,"startTime":cursor,"endTime":end,"limit":1000})
  req=urllib.request.Request(BASE+"/api/v3/klines?"+q,headers={"User-Agent":"TASK032-research/1.0"})
  data=None
  for attempt in range(5):
   try:
    with urllib.request.urlopen(req,timeout=30) as r:data=json.loads(r.read().decode())
    break
   except urllib.error.HTTPError as e:
    if e.code not in (418,429,500,502,503,504) or attempt==4:raise RuntimeError(f"Binance HTTP {e.code}: {sym} {iv}") from e
    time.sleep(2**attempt)
   except (TimeoutError,urllib.error.URLError) as e:
    if attempt==4:raise RuntimeError(f"Binance request failed: {sym} {iv}: {e}") from e
    time.sleep(2**attempt)
  if not isinstance(data,list):raise RuntimeError(f"Unexpected Binance response: {sym} {iv}")
  if not data:break
  for x in data:
   t,ct=int(x[0]),int(x[6])
   if start<=t and ct<end:found[t]={"timestamp":t,"open":float(x[1]),"high":float(x[2]),"low":float(x[3]),"close":float(x[4]),"volume":float(x[5])}
  nxt=int(data[-1][0])+step
  if nxt<=cursor:raise RuntimeError(f"Pagination stalled: {sym} {iv}")
  cursor=nxt
  if len(data)<1000:break
  time.sleep(.10)
 rows=[found[t] for t in sorted(found)]
 if not rows:raise RuntimeError(f"No Binance Spot {iv} history")
 for a,b in zip(rows,rows[1:]):
  if b["timestamp"]-a["timestamp"]!=step:raise RuntimeError(f"History gap: {sym} {iv}; missing {(b['timestamp']-a['timestamp'])//step-1} candles")
 return rows
def roll(a,n):
 out=[None]*len(a);s=0.
 for i,x in enumerate(a):
  s+=x
  if i>=n:s-=a[i-n]
  if i>=n-1:out[i]=s/n
 return out
def ext(a,n,hi):
 o=[None]*len(a)
 for i in range(n,len(a)):
  w=a[i-n:i];o[i]=max(w) if hi else min(w)
 return o
def ema(a,n):
 o=[None]*len(a)
 if len(a)<n:return o
 x=sum(a[:n])/n;o[n-1]=x;alpha=2/(n+1)
 for i in range(n,len(a)):x=alpha*a[i]+(1-alpha)*x;o[i]=x
 return o
def signals(bars,h4):
 c=[x["close"] for x in bars];h=[x["high"] for x in bars];l=[x["low"] for x in bars];v=[x["volume"] for x in bars]
 ma20=roll(c,20);vol20=roll(v,20);dh=ext(h,20,True);dl=ext(l,10,False);e9=ema(c,9);e21=ema(c,21)
 typ=[(x["high"]+x["low"]+x["close"])/3 for x in bars];vw=[None]*len(bars)
 for i in range(19,len(bars)):
  vv=sum(v[i-19:i+1])
  if vv:vw[i]=sum(typ[j]*v[j] for j in range(i-19,i+1))/vv
 hma=roll([x["close"] for x in h4],50);ht=[x["timestamp"]+MS["4h"] for x in h4];flt=[]
 for b in bars:
  j=bisect_right(ht,b["timestamp"]+MS["30m"])-1;flt.append(j>=0 and hma[j] is not None and b["close"]>hma[j])
 out={}
 for s in STRATS:
  en=[False]*len(bars);ex=[False]*len(bars)
  for i in range(1,len(bars)):
   if s=="donchian_20_10":en[i]=dh[i]!=None and flt[i] and c[i]>dh[i];ex[i]=dl[i]!=None and c[i]<dl[i]
   elif s=="ema_9_21":
    en[i]=e9[i]!=None and e9[i-1]!=None and e21[i]!=None and e21[i-1]!=None and e9[i-1]<=e21[i-1] and e9[i]>e21[i] and flt[i]
    ex[i]=e9[i]!=None and e9[i-1]!=None and e21[i]!=None and e21[i-1]!=None and e9[i-1]>=e21[i-1] and e9[i]<e21[i]
   elif s=="vwap_reclaim":
    en[i]=vw[i]!=None and vw[i-1]!=None and c[i-1]<=vw[i-1] and c[i]>vw[i] and vol20[i-1]!=None and v[i]>1.5*vol20[i-1] and flt[i]
    ex[i]=vw[i]!=None and vw[i-1]!=None and c[i-1]>=vw[i-1] and c[i]<vw[i]
   else:en[i]=dh[i]!=None and flt[i] and c[i]>dh[i] and vol20[i-1]!=None and v[i]>2*vol20[i-1];ex[i]=ma20[i]!=None and c[i]<ma20[i]
  out[s]={"entry":en,"exit":ex}
 return out
def close_trade(p,sym,strat,ts,raw,kind):
 q=p["qty"];fill=raw*(1-SLIP);feeout=fill*q*FEE;gross=(raw-p["raw_entry"])*q
 slip=(p["fill_entry"]-p["raw_entry"])*q+(raw-fill)*q;fees=p["fee_in"]+feeout;net=gross-slip-fees
 return {**p,"symbol":sym,"strategy":strat,"exit_timestamp":ts,"raw_exit":raw,"fill_exit":fill,"gross_pnl":gross,"slippage_cost":slip,"fees":fees,"net_pnl":net,"return_pct":100*net/p["notional"],"exit_type":kind}
def backtest(data,sig,start,end):
 timeline=sorted({b["timestamp"] for a in data.values() for b in a});idx={s:{b["timestamp"]:i for i,b in enumerate(a)} for s,a in data.items()};mid=(start+end)//2;allr={}
 for strat in STRATS:
  pos={};pin=set();pout=set();last={};trades=[];real=0.;peak=CAP;dd=0.;maxpos=0
  for ts in timeline:
   now={}
   for sym,rows in data.items():
    i=idx[sym].get(ts)
    if i is None:continue
    b=rows[i];now[sym]=(i,b)
    if sym in pout and sym in pos:
     t=close_trade(pos.pop(sym),sym,strat,ts,b["open"],"SIGNAL");trades.append(t);real+=t["net_pnl"];pout.discard(sym)
    if sym in pin and sym not in pos:
     raw=b["open"];fill=raw*(1+SLIP);q=NOTIONAL/fill
     pos[sym]={"entry_timestamp":ts,"raw_entry":raw,"fill_entry":fill,"qty":q,"fee_in":fill*q*FEE,"notional":NOTIONAL};pin.discard(sym)
    last[sym]=b["close"]
   maxpos=max(maxpos,len(pos));unreal=0.
   for sym,p in pos.items():
    mark=last[sym]*(1-SLIP);unreal+=(mark-p["fill_entry"])*p["qty"]-p["fee_in"]-mark*p["qty"]*FEE
   equity=CAP+real+unreal;peak=max(peak,equity)
   if peak>0:dd=max(dd,(peak-equity)/peak*100)
   for sym,(i,b) in now.items():
    if sym in pos:
     if sig[sym][strat]["exit"][i]:pout.add(sym)
    elif sig[sym][strat]["entry"][i] and i+1<len(data[sym]):pin.add(sym)
    if i==len(data[sym])-1 and sym in pos:
     t=close_trade(pos.pop(sym),sym,strat,ts,b["close"],"DATA_END");trades.append(t);real+=t["net_pnl"];pout.discard(sym)
  wins=sum(t["net_pnl"] for t in trades if t["net_pnl"]>0);loss=abs(sum(t["net_pnl"] for t in trades if t["net_pnl"]<0));fees=sum(t["fees"] for t in trades);slip=sum(t["slippage_cost"] for t in trades)
  first=sum(t["net_pnl"] for t in trades if t["exit_timestamp"]<mid);second=sum(t["net_pnl"] for t in trades if t["exit_timestamp"]>=mid);per={}
  for sym in data:
   a=[t for t in trades if t["symbol"]==sym];per[sym]={"trades":len(a),"net_pnl_usdt":sum(t["net_pnl"] for t in a),"win_rate_pct":100*sum(t["net_pnl"]>0 for t in a)/len(a) if a else 0,"fees_usdt":sum(t["fees"] for t in a),"slippage_usdt":sum(t["slippage_cost"] for t in a)}
  allr[strat]={"trade_count":len(trades),"win_rate_pct":100*sum(t["net_pnl"]>0 for t in trades)/len(trades) if trades else 0,"profit_factor":wins/loss if loss else (1e9 if wins else 0),
   "gross_pnl_usdt":sum(t["gross_pnl"] for t in trades),"net_pnl_usdt":sum(t["net_pnl"] for t in trades),"net_return_pct":100*sum(t["net_pnl"] for t in trades)/CAP,
   "max_drawdown_pct":dd,"first_half_net_usdt":first,"first_half_return_pct":100*first/CAP,"second_half_net_usdt":second,"second_half_return_pct":100*second/CAP,
   "fees_usdt":fees,"fees_pct_of_initial_capital":100*fees/CAP,"slippage_usdt":slip,"slippage_pct_of_initial_capital":100*slip/CAP,
   "friction_usdt":fees+slip,"friction_pct_of_initial_capital":100*(fees+slip)/CAP,"max_concurrent_positions":maxpos,"per_symbol":per,"trades":trades}
 return allr
def main():
 p=argparse.ArgumentParser();p.add_argument("--start",default="2025-12-15");p.add_argument("--end");p.add_argument("--output-dir",default="task032-output");a=p.parse_args()
 start=date_ms(a.start);end=date_ms(a.end)+86400000-1 if a.end else int(datetime.now(timezone.utc).timestamp()*1000);out=Path(a.output_dir);out.mkdir(parents=True,exist_ok=True)
 data={};h4s={};coverage=[];hashes={}
 for sym in SYMBOLS:
  item={"symbol":sym}
  try:
   bars=fetch(sym,"30m",start,end);h4=fetch(sym,"4h",start,end)
   if len(h4)<50:raise RuntimeError("менше 50 закритих 4h свічок для MA50")
   data[sym]=bars;h4s[sym]=h4;item.update({"status":"OK","bars_30m":len(bars),"bars_4h":len(h4),"first_utc":datetime.fromtimestamp(bars[0]["timestamp"]/1000,timezone.utc).isoformat(),"last_utc":datetime.fromtimestamp(bars[-1]["timestamp"]/1000,timezone.utc).isoformat(),"history_days":round((bars[-1]["timestamp"]-bars[0]["timestamp"])/86400000,2),"hype_limited_history":sym=="HYPEUSDT" and bars[0]["timestamp"]>start})
   for iv,rows in (("30m",bars),("4h",h4)):
    path=out/f"{sym}_{iv}.csv"
    with path.open("w",newline="",encoding="utf-8") as f:w=csv.DictWriter(f,fieldnames=["timestamp","open","high","low","close","volume"]);w.writeheader();w.writerows(rows)
    h=hashlib.sha256(path.read_bytes()).hexdigest();hashes[path.name]={"rows":len(rows),"sha256":h}
  except Exception as e:item.update({"status":"EXCLUDED","reason":str(e)})
  coverage.append(item);print(sym,item["status"],item.get("bars_30m",""),item.get("reason",""),flush=True)
 if not data:raise SystemExit("Жодної монети з повною Binance Spot історією; результат не створено")
 sig={s:signals(data[s],h4s[s]) for s in data};res=backtest(data,sig,start,end);verdict={}
 for n,r in res.items():
  g={"positive_both_halves":r["first_half_net_usdt"]>0 and r["second_half_net_usdt"]>0,"drawdown_below_35pct":r["max_drawdown_pct"]<35,"profit_factor_above_1_1":r["profit_factor"]>1.1,"at_least_50_trades":r["trade_count"]>=50};verdict[n]={"gates":g,"passed":all(g.values())}
 trades=[t for r in res.values() for t in r.pop("trades")];fields=["strategy","symbol","entry_timestamp","exit_timestamp","raw_entry","fill_entry","raw_exit","fill_exit","qty","notional","gross_pnl","slippage_cost","fees","net_pnl","return_pct","exit_type"]
 with (out/"trades.csv").open("w",newline="",encoding="utf-8") as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
  for t in trades:w.writerow({k:t.get(k,"") for k in fields})
 assumptions={"source":"Binance Spot public klines only; no cross-exchange fallback.","execution":"Completed 30m signal candle close; entry/exit at next 30m open. Positions remaining at symbol data end close at final close.","fee":"0.10% on entry and 0.10% on exit.","slippage":"Adverse 5 bps on entry and 5 bps on exit; separate from fees.","portfolio":"10,000 USDT start; fixed 500 USDT notional per symbol (5%); one open position per symbol; maximum 15 simultaneous.","drawdown":"Portfolio mark-to-market each 30m timestamp; open positions marked to adverse hypothetical liquidation including exit slippage and fee.","split":"Trade PnL attributed to half containing its exit; midpoint divides requested UTC interval.","donchian":"Enter close above prior 20 completed 30m highs; exit below prior 10 completed 30m lows.","ema":"EMA9 crosses above EMA21 to enter; crosses below to exit.","vwap":"Rolling 20-bar typical-price VWAP; enter close reclaim above VWAP with current volume >1.5x prior 20-bar average; exit close crossing below VWAP.","volume_breakout":"Enter close above prior 20 highs with volume >2x prior 20-bar average; exit close below current 20-bar SMA.","htf":"30m close above SMA50 of latest fully closed 4h candle.","risk":"Spot LONG only; no leverage, shorts, stop-loss, take-profit or trailing stop.","selection":"Net PnL positive in both halves, max DD <35%, PF >1.1, at least 50 completed trades; all required.","limits":"Fixed universe has survivorship/listing bias; Binance pair history begins at listing; HYPE coverage reported separately."}
 report={"task":"TASK-032","period_start_utc":datetime.fromtimestamp(start/1000,timezone.utc).isoformat(),"period_end_utc":datetime.fromtimestamp(end/1000,timezone.utc).isoformat(),"split_midpoint_utc":datetime.fromtimestamp((start+end)//2/1000,timezone.utc).isoformat(),"universe":SYMBOLS,"eligible_symbols":list(data),"coverage":coverage,"assumptions":assumptions,"results":res,"verdicts":verdict,"dataset_hashes":hashes,"trade_ledger_rows":len(trades)}
 (out/"results.json").write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
 lines=["# TASK-032 — Scalping 30m: історичне дослідження","",f"- Період: {report['period_start_utc']} — {report['period_end_utc']}","- Джерело: Binance Spot public klines only; без fallback на інші біржі.",f"- Універсум: {', '.join(SYMBOLS)}; придатні: {', '.join(data)}.","- Початковий портфель: 10 000 USDT; позиція 500 USDT (5%); максимум 15 одночасних позицій.","- Комісія: 0,10% на вхід + 0,10% на вихід; прослизання 5 bps на кожну сторону.","","## Покриття історії","","| Монета | Статус | 30m | 4h | Діапазон |","|---|---:|---:|---:|---|"]
 for x in coverage:
  span=f"{x.get('first_utc','—')} — {x.get('last_utc','—')}"+(" (обмежена історія HYPE)" if x.get("hype_limited_history") else "")
  lines.append(f"| {x['symbol']} | {x['status']} | {x.get('bars_30m','—')} | {x.get('bars_4h','—')} | {span} |")
 lines += ["","## Портфельні результати","","| Стратегія | Угоди | Win rate | PF | Net PnL | Net % | Max DD | H1 | H2 | Комісії USDT (% капіталу) | Прослизання USDT (% капіталу) | Вердикт |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
 for n,r in res.items():
  pf="∞" if r["profit_factor"]>=1e8 else f"{r['profit_factor']:.3f}";v="ПРОЙШЛА" if verdict[n]["passed"] else "НЕ ПРОЙШЛА"
  lines.append(f"| {n} | {r['trade_count']} | {r['win_rate_pct']:.2f}% | {pf} | {r['net_pnl_usdt']:.2f} | {r['net_return_pct']:.2f}% | {r['max_drawdown_pct']:.2f}% | {r['first_half_return_pct']:.2f}% | {r['second_half_return_pct']:.2f}% | {r['fees_usdt']:.2f} ({r['fees_pct_of_initial_capital']:.3f}%) | {r['slippage_usdt']:.2f} ({r['slippage_pct_of_initial_capital']:.3f}%) | {v} |")
 lines += ["","## Результати по монетах","","| Стратегія | Монета | Угоди | Net PnL USDT | Win rate | Комісії | Прослизання |","|---|---|---:|---:|---:|---:|---:|"]
 for n,r in res.items():
  for sym,x in r["per_symbol"].items():lines.append(f"| {n} | {sym} | {x['trades']} | {x['net_pnl_usdt']:.2f} | {x['win_rate_pct']:.2f}% | {x['fees_usdt']:.2f} | {x['slippage_usdt']:.2f} |")
 lines += ["","## Заморожене правило відбору","","Усі умови обов'язкові: net PnL >0 в обох половинах, max DD <35%, PF >1,1, щонайменше 50 завершених угод. Параметри не оптимізувалися під результат.","","## Методологія"]
 for k,v in assumptions.items():lines.append(f"- **{k}:** {v}")
 lines += ["","## SHA-256 наборів даних","","| Файл | Рядки | SHA-256 |","|---|---:|---|"]
 for n,x in hashes.items():lines.append(f"| {n} | {x['rows']} | {x['sha256']} |")
 lines += ["",f"Повний ledger: {len(trades)} угод у trades.csv; повні числа в results.json та GitHub Actions artifact.",""]
 (out/"SCALPING_30M_REPORT.md").write_text("\n".join(lines),encoding="utf-8")
 print(json.dumps({"eligible":list(data),"verdicts":verdict,"results":{k:{a:b for a,b in v.items() if a!="per_symbol"} for k,v in res.items()}},indent=2),flush=True)
if __name__=="__main__":main()
