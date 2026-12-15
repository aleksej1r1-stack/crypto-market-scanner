#!/usr/bin/env python3
"""TASK-026 independent validation of frozen TASK-025 Swing candidates."""
from __future__ import annotations
import argparse, bisect, hashlib, json, math, time, urllib.error, urllib.parse, urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

U=["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","APE"]
DAY=86400000
FOUR=14400000
FEE_BPS=10.0
BASE_SLIP_BPS=5.0
ALLOC=.05
MAXPOS=15
CAP=10000.0
CANDIDATES=[
 ("SW-DON55","Donchian 55/20 + daily SMA200"),
 ("SW-WMOM4","Weekly 4-week momentum + daily SMA200"),
]
def ms(s): return int(datetime.fromisoformat(s.replace("Z","+00:00")).timestamp()*1000)
def stamp(t): return datetime.fromtimestamp(t/1000,timezone.utc).strftime("%Y-%m-%d %H:%M")
def digest(rows):
 raw="".join(",".join([str(r[0])]+[format(x,".12g") for x in r[1:]])+"\n" for r in rows).encode()
 return hashlib.sha256(raw).hexdigest()
def get_json(url,headers=None):
 req=urllib.request.Request(url,headers=headers or {"User-Agent":"TASK026-SwingValidation/1.0"})
 for attempt in range(7):
  try:
   with urllib.request.urlopen(req,timeout=30) as response:return json.loads(response.read().decode())
  except urllib.error.HTTPError as e:
   if e.code not in (418,429,500,502,503,504) or attempt==6:raise
   time.sleep(min(2**attempt,20))
  except (TimeoutError,urllib.error.URLError):
   if attempt==6:raise
   time.sleep(min(2**attempt,20))
 raise RuntimeError("unreachable")
def validate(rows,step,label):
 if not rows:raise RuntimeError(f"{label}: no candles")
 rows=sorted(rows,key=lambda x:x[0]);dedup={}
 for r in rows:
  if len(r)!=6 or not all(math.isfinite(x) for x in r[1:]) or min(r[1:5])<=0 or r[5]<0 or r[2]<max(r[1],r[3],r[4]) or r[3]>min(r[1],r[2],r[4]):raise RuntimeError(f"{label}: invalid OHLCV at {r[0]}")
  if r[0] in dedup and dedup[r[0]]!=r:raise RuntimeError(f"{label}: conflicting duplicate")
  dedup[r[0]]=r
 out=[dedup[k] for k in sorted(dedup)]
 for a,b in zip(out,out[1:]):
  if b[0]-a[0]!=step:raise RuntimeError(f"{label}: gap {stamp(a[0])} -> {stamp(b[0])}")
 return out
def fetch_binance(asset,interval,start,end):
 step={"1d":DAY,"4h":FOUR}[interval];cur=start;out=[];requests=0
 while cur<end:
  q=urllib.parse.urlencode({"symbol":asset+"USDT","interval":interval,"startTime":cur,"endTime":end-1,"limit":1000})
  payload=get_json("https://data-api.binance.vision/api/v3/klines?"+q)
  requests+=1
  if not isinstance(payload,list):raise RuntimeError(f"Binance {asset} {interval}: {payload}")
  if not payload:break
  for x in payload:
   t=int(x[0])
   if start<=t<end and int(x[6])<t+step:out.append((t,*map(float,x[1:6])))
  nxt=int(payload[-1][0])+step
  if nxt<=cur:raise RuntimeError(f"Binance pagination stalled {asset} {interval}")
  cur=nxt
  if len(payload)<1000:break
  time.sleep(.025)
 return validate(out,step,f"Binance {asset} {interval}"),requests
def fetch_okx_daily(asset,start,end):
 inst=asset+"-USDT";cursor=end;out={};requests=0
 while cursor>start:
  q=urllib.parse.urlencode({"instId":inst,"bar":"1Dutc","after":cursor,"limit":100})
  payload=get_json("https://www.okx.com/api/v5/market/history-candles?"+q)
  requests+=1
  if not isinstance(payload,dict) or payload.get("code")!="0":raise RuntimeError(f"OKX {inst}: {str(payload)[:250]}")
  rows=payload.get("data") or []
  if not rows:break
  stamps=[]
  for x in rows:
   if len(x)<9:raise RuntimeError(f"OKX malformed row {inst}")
   t=int(x[0]);stamps.append(t)
   if start<=t<end and str(x[8])=="1":
    out[t]=(t,float(x[1]),float(x[2]),float(x[3]),float(x[4]),float(x[5]))
  oldest=min(stamps)
  if oldest>=cursor:raise RuntimeError(f"OKX pagination stalled {inst}")
  cursor=oldest
  if len(rows)<100 or oldest<=start:break
  time.sleep(.11)
 return validate(list(out.values()),DAY,f"OKX {inst} 1Dutc"),requests
def sma(v,n):
 out=[None]*len(v);total=0.
 for i,x in enumerate(v):
  total+=x
  if i>=n:total-=v[i-n]
  if i>=n-1:out[i]=total/n
 return out
def rsi(v,n=14):
 out=[None]*len(v)
 if len(v)<=n:return out
 gains=[];losses=[]
 for i in range(1,n+1):
  d=v[i]-v[i-1];gains.append(max(d,0));losses.append(max(-d,0))
 ag=sum(gains)/n;al=sum(losses)/n
 out[n]=100. if al==0 and ag>0 else (50. if al==0 else 100-100/(1+ag/al))
 for i in range(n+1,len(v)):
  d=v[i]-v[i-1];ag=(ag*(n-1)+max(d,0))/n;al=(al*(n-1)+max(-d,0))/n
  out[i]=100. if al==0 and ag>0 else (50. if al==0 else 100-100/(1+ag/al))
 return out
def prior_extreme(v,n,kind):
 out=[None]*len(v)
 for i in range(n,len(v)):out[i]=(max if kind=="max" else min)(v[i-n:i])
 return out
def weekly_momentum_flags(rows):
 sunday=[i for i,r in enumerate(rows) if datetime.fromtimestamp(r[0]/1000,timezone.utc).weekday()==6]
 return set(sunday)
def swing_signals(cid,rows):
 c=[r[4] for r in rows];h=[r[2] for r in rows];l=[r[3] for r in rows]
 m=sma(c,200);en=[False]*len(rows);ex=[False]*len(rows)
 if cid=="SW-DON55":
  hi=prior_extreme(h,55,"max");lo=prior_extreme(l,20,"min")
  for i in range(len(rows)):
   en[i]=hi[i] is not None and m[i] is not None and c[i]>hi[i] and c[i]>m[i]
   ex[i]=lo[i] is not None and c[i]<lo[i]
 elif cid=="SW-WMOM4":
  sundays=sorted(weekly_momentum_flags(rows))
  for k,i in enumerate(sundays):
   if k<4 or m[i] is None:continue
   ret=c[i]/c[sundays[k-4]]-1
   en[i]=ret>0 and c[i]>m[i]
   ex[i]=ret<0
 else:raise ValueError(cid)
 return en,ex
def strategy_a_signals(rows,daily):
 c=[r[4] for r in rows];m20=sma(c,20);m50=sma(c,50);rr=rsi(c,14)
 dc=[r[4] for r in daily];dm=sma(dc,200);dt=[r[0]+DAY-1 for r in daily]
 en=[False]*len(rows);ex=[False]*len(rows);j=-1
 for i,r in enumerate(rows):
  close_time=r[0]+FOUR-1
  while j+1<len(dt) and dt[j+1]<=close_time:j+=1
  if i==0:continue
  current=dm[j] if j>=0 else None
  prior=dm[j-30] if j>=30 else None
  daily_ok=current is not None and prior is not None and r[4]>current and current>prior
  en[i]=(m20[i] is not None and m50[i] is not None and m20[i]>m50[i]
   and c[i-1]<m20[i-1] and c[i]>m20[i] and rr[i] is not None
   and 45<=rr[i]<=65 and daily_ok)
  ex[i]=(m20[i-1] is not None and m50[i-1] is not None and m20[i] is not None and m50[i] is not None
   and m20[i-1]>=m50[i-1] and m20[i]<m50[i])
 return en,ex
def portfolio(data,sig,start,end,step,slippage_bps=BASE_SLIP_BPS):
 slip=slippage_bps/10000.;fee=FEE_BPS/10000.
 by=defaultdict(dict)
 for a,rows in data.items():
  for i,r in enumerate(rows):
   if start<=r[0]<end:by[r[0]][a]=(i,r)
 times=sorted(by)
 if not times:raise RuntimeError("No candles in requested portfolio window")
 cash=CAP;pos={};last={};pending=defaultdict(list);trades=[];curve=[]
 fees=slippage=0.;peak=CAP;dd=0.;maxpos=0
 for t in times:
  cur=by[t];orders=pending.pop(t,[])
  for a,act in orders:
   if act!="EXIT" or a not in pos or a not in cur:continue
   bar=cur[a][1];p=pos.pop(a);raw=bar[1];fill=raw*(1-slip)
   ef=p["qty"]*fill*fee;proceeds=p["qty"]*fill-ef;cash+=proceeds
   fees+=ef;slippage+=p["qty"]*(raw-fill)
   trades.append({"asset":a,"exit":t,"pnl":proceeds-p["cost"]})
  entries=sorted({a for a,act in orders if act=="ENTRY" and a not in pos and a in cur})
  entries=[a for a in entries if len(pos)<MAXPOS]
  if entries and cash>0:
   equity=cash
   for a,p in pos.items():
    mark=cur[a][1][1] if a in cur else last.get(a,p["entry"])
    equity+=p["qty"]*mark*(1-slip)*(1-fee)
   allocation=min(equity*ALLOC,cash/len(entries))
   for a in entries:
    if allocation<=0 or len(pos)>=MAXPOS:break
    raw=cur[a][1][1];fill=raw*(1+slip);qty=allocation/(fill*(1+fee))
    ef=qty*fill*fee;cash-=allocation;fees+=ef;slippage+=qty*(fill-raw)
    pos[a]={"qty":qty,"cost":allocation,"entry":fill}
  for a,(_,bar) in cur.items():last[a]=bar[4]
  equity=cash+sum(p["qty"]*last.get(a,p["entry"])*(1-slip)*(1-fee) for a,p in pos.items())
  peak=max(peak,equity);dd=max(dd,(peak-equity)/peak if peak>0 else 0)
  curve.append((t,equity))
  for a,(i,bar) in cur.items():
   if i+1>=len(data[a]):continue
   nt=data[a][i+1][0]
   if nt>=end:continue
   en,ex=sig[a]
   if a in pos and ex[i]:pending[nt].append((a,"EXIT"))
   elif a not in pos and en[i]:pending[nt].append((a,"ENTRY"))
  maxpos=max(maxpos,len(pos))
 for a,p in list(pos.items()):
  raw=last[a];fill=raw*(1-slip);ef=p["qty"]*fill*fee;proceeds=p["qty"]*fill-ef
  cash+=proceeds;fees+=ef;slippage+=p["qty"]*(raw-fill)
  trades.append({"asset":a,"exit":times[-1],"pnl":proceeds-p["cost"]})
 if curve:
  peak=max(peak,cash);dd=max(dd,(peak-cash)/peak if peak>0 else 0);curve[-1]=(curve[-1][0],cash)
 wins=[x["pnl"] for x in trades if x["pnl"]>0];loss=[-x["pnl"] for x in trades if x["pnl"]<0]
 pf=sum(wins)/sum(loss) if loss else ("INF" if wins else None)
 byasset={a:sum(x["pnl"] for x in trades if x["asset"]==a) for a in data}
 return {"trades":len(trades),"return_pct":(cash/CAP-1)*100,"ending_equity":cash,
  "max_drawdown_pct":dd*100,"win_rate_pct":len(wins)/len(trades)*100 if trades else 0,
  "profit_factor":pf,"fees_usdt":fees,"slippage_usdt":slippage,"max_open_positions":maxpos,
  "asset_net_pnl":byasset,"curve":curve,"trade_ledger":trades}
def annual_returns(curve,start,end):
 out={}
 for year in range(datetime.fromtimestamp(start/1000,timezone.utc).year,datetime.fromtimestamp((end-1)/1000,timezone.utc).year+1):
  a=ms(f"{year}-01-01T00:00:00Z");b=ms(f"{year+1}-01-01T00:00:00Z")
  before=[v for t,v in curve if t<a];during=[v for t,v in curve if a<=t<min(b,end)]
  if not during:out[str(year)]=None;continue
  base=before[-1] if before else CAP
  out[str(year)]=(during[-1]/base-1)*100
 return out
def btc_hold(rows,start,end,slippage_bps=BASE_SLIP_BPS):
 selected=[r for r in rows if start<=r[0]<end]
 if not selected:return None
 slip=slippage_bps/10000.;fee=FEE_BPS/10000.
 entry=selected[0][1]*(1+slip);qty=CAP/(entry*(1+fee))
 exitp=selected[-1][4]*(1-slip);final=qty*exitp*(1-fee)
 return {"return_pct":(final/CAP-1)*100,"ending_equity":final,"entry":stamp(selected[0][0]),"exit":stamp(selected[-1][0])}
def leader_assets(metrics,n=3):
 ranked=sorted(metrics["asset_net_pnl"].items(),key=lambda x:x[1],reverse=True)
 return [a for a,_ in ranked[:n]],ranked
def compact(m):
 return {k:m[k] for k in ("trades","return_pct","max_drawdown_pct","win_rate_pct","profit_factor","fees_usdt","slippage_usdt","ending_equity","max_open_positions")}
def run(out):
 out.mkdir(parents=True,exist_ok=True)
 end_day=(int(time.time()*1000)//DAY)*DAY
 end4h=min(end_day,(int(time.time()*1000)//FOUR)*FOUR)
 start=ms("2021-01-01T00:00:00Z")
 warm_daily=ms("2018-01-01T00:00:00Z");warm4h=ms("2020-06-01T00:00:00Z")
 bin_daily={};bin4h={};okx={};coverage={};req_bin=req_okx=0;manifest={}
 for a in U:
  d,n=fetch_binance(a,"1d",warm_daily,end_day);req_bin+=n;bin_daily[a]=d
  h,n=fetch_binance(a,"4h",warm4h,end4h);req_bin+=n;bin4h[a]=h
  manifest["BINANCE_"+a+"_1d"]={"rows":len(d),"first":stamp(d[0][0]),"last":stamp(d[-1][0]),"sha256":digest(d)}
  manifest["BINANCE_"+a+"_4h"]={"rows":len(h),"first":stamp(h[0][0]),"last":stamp(h[-1][0]),"sha256":digest(h)}
 for a in U:
  try:
   rows,n=fetch_okx_daily(a,warm_daily,end_day);req_okx+=n;okx[a]=rows
   coverage[a]={"status":"valid","rows":len(rows),"first":stamp(rows[0][0]),"last":stamp(rows[-1][0])}
   manifest["OKX_"+a+"_1d"]={"rows":len(rows),"first":stamp(rows[0][0]),"last":stamp(rows[-1][0]),"sha256":digest(rows)}
  except Exception as e:
   coverage[a]={"status":"unavailable_or_invalid","reason":str(e)[:300]}
 candidates={}
 for cid,_ in CANDIDATES:
  sig={a:swing_signals(cid,r) for a,r in bin_daily.items()}
  base=portfolio(bin_daily,sig,start,end_day,DAY,5)
  leaders,ranked=leader_assets(base)
  nolead_data={a:r for a,r in bin_daily.items() if a not in leaders}
  nolead_sig={a:swing_signals(cid,r) for a,r in nolead_data.items()}
  nolead=portfolio(nolead_data,nolead_sig,start,end_day,DAY,5)
  highslip=portfolio(bin_daily,sig,start,end_day,DAY,10)
  pair_data={a:bin_daily[a] for a in ("BTC","ETH")}
  pair_sig={a:swing_signals(cid,r) for a,r in pair_data.items()}
  pair=portfolio(pair_data,pair_sig,start,end_day,DAY,5)
  osig={a:swing_signals(cid,r) for a,r in okx.items()}
  okx_result=portfolio(okx,osig,start,end_day,DAY,5) if okx else None
  years=annual_returns(base["curve"],start,end_day)
  losing=sum(v is not None and v<0 for v in years.values())
  gates={"without_top3_positive":nolead["return_pct"]>0,"okx_positive":okx_result is not None and okx_result["return_pct"]>0,
   "slippage_10bps_positive":highslip["return_pct"]>0,"no_more_than_two_losing_years":losing<=2}
  candidates[cid]={"baseline":compact(base),"leaders_removed":leaders,"leader_contributions":{a:round(v,6) for a,v in ranked},
   "without_leaders":compact(nolead),"slippage_10bps":compact(highslip),"btc_eth_only":compact(pair),
   "okx":compact(okx_result) if okx_result else None,"okx_assets_used":list(okx),
   "annual_returns_pct":years,"losing_years":losing,"gates":gates,"qualifies":all(gates.values())}
 a_sig={a:strategy_a_signals(bin4h[a],bin_daily[a]) for a in U}
 strat_a=portfolio(bin4h,a_sig,start,end_day,FOUR,5)
 bh=btc_hold(bin4h["BTC"],start,end_day,5)
 summary={"task":"TASK-026","period":{"start":stamp(start),"end_exclusive":stamp(end_day),"strategy_a_4h_end_exclusive":stamp(end4h)},
  "method":{"candidate_rules":"Unchanged from TASK-025; SW-DON55 and SW-WMOM4 exact signal definitions",
   "source":"Binance public Spot REST API and OKX public Spot history-candles; no keys; no fallback",
   "fee_bps_per_side":FEE_BPS,"base_slippage_bps_per_side":BASE_SLIP_BPS,"sensitivity_slippage_bps_per_side":10,
   "position_pct_current_equity":ALLOC*100,"max_positions":MAXPOS,"initial_equity_usdt":CAP,
   "execution":"completed candle close signal; next candle open fill; final liquidation at last close",
   "spot_long_only":True,"stops":"none","leaders":"top three assets ranked by baseline net realized trade PnL, removed per candidate",
   "btc_eth":"only BTC and ETH retained; same position sizing and shared portfolio cash",
   "strategy_a":"main-branch strategy_a.py frozen rule: 4H MA20/MA50 cross-up, prior close below prior MA20 and current close above MA20, Wilder RSI14 45-65, close above latest completed daily SMA200 and daily SMA200 above its value 30 days earlier; exit 4H MA20/MA50 cross-down",
   "frozen_candidate_rules":True},
  "requests":{"binance":req_bin,"okx":req_okx},"datasets":manifest,"okx_coverage":coverage,
  "candidates":candidates,"benchmarks":{"strategy_a_4h":compact(strat_a),"strategy_a_annual_returns_pct":annual_returns(strat_a["curve"],start,end_day),
   "btc_buy_hold":bh},"decision":"Swing remains research-only unless at least one frozen candidate passes all four TASK-026 gates."}
 (out/"task026_swing_validation_summary.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
 lines=["# TASK-026 — Swing independent validation","",f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}","",
 f"Period: {stamp(start)} UTC to {stamp(end_day)} UTC (end exclusive). Initial shared equity: 10,000 USDT. Fee: 10 bps/side. Base slippage: 5 bps/side; sensitivity: 10 bps/side.","",
 "## Frozen methodology","",
 "- Candidate signal definitions are unchanged from TASK-025: Donchian 55/20 + daily SMA200 and weekly 4-week momentum + daily SMA200. No thresholds or candidate rules were adjusted.",
 "- Binance Spot is the primary source. OKX Spot is a separately fetched validation source; no exchange fallback or synthetic gap filling.",
 "- Spot long-only, 5% of current equity per new position, max 15, one position per asset, shared 10,000 USDT account, next-open fills, 10 bps fee per side, no stops.",
 "- The three leader assets are selected separately per candidate by highest net realized trade PnL in its full-universe Binance baseline; those three are then removed and the remaining universe is replayed.",
 "- BTC+ETH-only scenario keeps only those two assets and the same sizing rules.",
 "- Strategy A comparison uses the exact main-branch \`strategy_a.py\` 4H rules on the same UTC evaluation window; BTC buy-and-hold uses same fee/slippage assumptions.",
 "- Annual returns are extracted from the continuous baseline equity curve, not independently reset yearly.","",
 "## Candidate validation results","",
 "| Candidate | Binance baseline | No top-3 leaders | OKX Spot | 10 bps slippage | BTC+ETH only | Losing years | Qualifies? |",
 "|---|---:|---:|---:|---:|---:|---:|---|"]
 for cid,_ in CANDIDATES:
  x=candidates[cid]
  def cell(z):return f'{z["return_pct"]:+.2f}% / DD {z["max_drawdown_pct"]:.2f}% / {z["trades"]} trades' if z else "n/a"
  lines.append(f'| {cid} | {cell(x["baseline"])} | {cell(x["without_leaders"])} | {cell(x["okx"])} | {cell(x["slippage_10bps"])} | {cell(x["btc_eth_only"])} | {x["losing_years"]}/6 | {"PASS" if x["qualifies"] else "FAIL"} |')
 lines += ["","## Annual returns — Binance baseline","",
 "| Year | SW-DON55 | SW-WMOM4 |","|---:|---:|---:|"]
 for y in range(2021,datetime.fromtimestamp((end_day-1)/1000,timezone.utc).year+1):
  vals=[]
  for cid,_ in CANDIDATES:
   v=candidates[cid]["annual_returns_pct"].get(str(y));vals.append("n/a" if v is None else f"{v:+.2f}%")
  lines.append(f"| {y} | {vals[0]} | {vals[1]} |")
 lines += ["","## Benchmark comparison","",
 "| Benchmark | Net return | Max DD | Trades | Win rate | PF |",
 "|---|---:|---:|---:|---:|---:|",
 f'| Strategy A 4H (main-branch rules) | {strat_a["return_pct"]:+.2f}% | {strat_a["max_drawdown_pct"]:.2f}% | {strat_a["trades"]} | {strat_a["win_rate_pct"]:.2f}% | {strat_a["profit_factor"]} |',
 f'| BTC buy-and-hold | {bh["return_pct"]:+.2f}% | n/a | 1 | n/a | n/a |' if bh else "| BTC buy-and-hold | n/a | n/a | n/a | n/a | n/a |",
 "","## Leader attribution",""]
 for cid,_ in CANDIDATES:
  x=candidates[cid]
  lines.append(f'- **{cid}:** removed {", ".join(x["leaders_removed"])}. Net realized PnL contribution: '+", ".join(f'{a} {v:+.2f} USDT' for a,v in x["leader_contributions"].items())+".")
 lines += ["","## OKX coverage","",f"Valid OKX Spot datasets: {len(okx)}/15 — {', '.join(okx) if okx else 'none'}.",""]
 for a,v in coverage.items():
  if v["status"]!="valid":lines.append(f'- {a}: unavailable/invalid — {v["reason"]}')
 lines += ["","## Decision",""]
 if any(x["qualifies"] for x in candidates.values()):
  passed=[k for k,v in candidates.items() if v["qualifies"]]
  lines.append("At least one candidate passed all four frozen TASK-026 gates: "+", ".join(passed)+". This is a research result only; it is not an automatic production enablement.")
 else:lines.append("Neither candidate passed all four frozen TASK-026 gates. **Swing remains research-only and must not be enabled.**")
 lines += ["","## Reproducibility","",f"- Binance successful requests: {req_bin}; OKX successful requests: {req_okx}.",
 f"- Validated datasets with SHA-256: {len(manifest)}. Full manifest is in \`research/results/task026_swing_validation_summary.json\`.",
 "- OKX coverage is reported explicitly; unavailable/invalid assets were not substituted with Binance data.",
 "- All internal candle gaps abort that dataset; no missing candles are filled.",
 "- Strategy A is recalculated on the same period from the exact frozen main-branch rule implementation, rather than reusing the historical +37.08% figure from a different interval/sample.",
 "","No production code, scanner workflow, or production configuration was changed."]
 (out/"SWING_VALIDATION_REPORT.md").write_text("\n".join(lines)+"\n")
 print(json.dumps({"binance_requests":req_bin,"okx_requests":req_okx,"okx_valid":len(okx),"datasets":len(manifest),"candidates":{k:{"baseline":v["baseline"],"without_leaders":v["without_leaders"],"okx":v["okx"],"slippage_10bps":v["slippage_10bps"],"btc_eth_only":v["btc_eth_only"],"annual":v["annual_returns_pct"],"leaders":v["leaders_removed"],"qualifies":v["qualifies"]} for k,v in candidates.items()},"strategy_a":compact(strat_a),"btc_hold":bh},indent=2))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--output-dir",default="task026-output");args=p.parse_args();run(Path(args.output_dir))
