#!/usr/bin/env python3
"""Read-only multi-source crypto scanner: Binance Spot/Futures + CMC global metrics."""
import json, os, sys, time, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timezone

COINS=["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","IRYS","APE"]
BASE="https://data-api.binance.vision"
FUTURES="https://fapi.binance.com"

def request_json(url, timeout=20):
    req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"CryptoMarketScanner/3.0"})
    try:
        with urllib.request.urlopen(req,timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail=e.read().decode("utf-8",errors="replace")
        raise RuntimeError(f"HTTP {e.code}: {detail[:500]}") from e

def binance_symbol(sym):
    return sym+"USDT"

def sma(values,n):
    return sum(values[-n:])/n if len(values)>=n else None

def rsi(values,n=14):
    if len(values)<n+1:return None
    changes=[values[i]-values[i-1] for i in range(len(values)-n,len(values))]
    gains=sum(max(x,0) for x in changes)/n
    losses=sum(max(-x,0) for x in changes)/n
    if losses==0:return 100.0 if gains else 50.0
    return 100-100/(1+gains/losses)

def pct(a,b):
    return (b/a-1)*100 if a else None

def fetch_klines(symbol):
    params=urllib.parse.urlencode({"symbol":symbol,"interval":"4h","limit":250})
    rows=request_json(BASE+"/api/v3/klines?"+params)
    now_ms=int(time.time()*1000)
    # Use completed 4H candles only; never calculate indicators from a live candle.
    rows=[r for r in rows if int(r[6])<=now_ms]
    closes=[float(r[4]) for r in rows]
    highs=[float(r[2]) for r in rows]
    lows=[float(r[3]) for r in rows]
    quote_volumes=[float(r[7]) for r in rows]
    timestamps=[datetime.fromtimestamp(int(r[6])/1000,timezone.utc).isoformat() for r in rows]
    return closes,highs,lows,quote_volumes,timestamps

def fetch_24h(symbol):
    data=request_json(BASE+"/api/v3/ticker/24hr?"+urllib.parse.urlencode({"symbol":symbol}))
    return {"price":float(data["lastPrice"]),"change24":float(data["priceChangePercent"]),
            "volume24":float(data["quoteVolume"])}

def fetch_market_flow(symbol):
    """Snapshot of the latest up to 1000 Binance aggregate spot trades."""
    rows=request_json(BASE+"/api/v3/aggTrades?"+urllib.parse.urlencode({"symbol":symbol,"limit":1000}))
    buy= sell= large_buy= large_sell=0.0
    count=0
    threshold=25000.0
    for row in rows:
        quote=float(row["p"])*float(row["q"])
        # m=true means buyer was maker, so the aggressive/taker side was SELL.
        if row.get("m",False):
            sell+=quote
            if quote>=threshold: large_sell+=quote
        else:
            buy+=quote
            if quote>=threshold: large_buy+=quote
        count+=1
    total=buy+sell
    if not count or total<=0:
        raise RuntimeError("Binance не повернув угод для аналізу потоку")
    cvd=buy-sell
    cvd_ratio=cvd/total
    large_total=large_buy+large_sell
    large_imbalance=((large_buy-large_sell)/large_total) if large_total else 0.0
    score=max(0,min(100,round(50+35*cvd_ratio+15*large_imbalance)))
    return {"provider":"Binance Spot aggTrades","sample_trades":count,
        "buy_quote":buy,"sell_quote":sell,"cvd_quote":cvd,
        "buy_share_pct":buy/total*100,"sell_share_pct":sell/total*100,
        "large_threshold_usd":threshold,"large_buy_quote":large_buy,
        "large_sell_quote":large_sell,"large_buy_count":sum(1 for r in rows if not r.get("m",False) and float(r["p"])*float(r["q"])>=threshold),
        "large_sell_count":sum(1 for r in rows if r.get("m",False) and float(r["p"])*float(r["q"])>=threshold),
        "accumulation_score":score,"sample_note":"Останні до 1000 агрегованих угод; період залежить від активності пари."}

def fetch_futures(symbol):
    result={"funding":None,"oi":None}
    try:
        d=request_json(FUTURES+"/fapi/v1/premiumIndex?"+urllib.parse.urlencode({"symbol":symbol}))
        if d.get("lastFundingRate") is not None: result["funding"]=float(d["lastFundingRate"])
    except Exception as e:
        result["funding_error"]=str(e)
    try:
        d=request_json(FUTURES+"/fapi/v1/openInterest?"+urllib.parse.urlencode({"symbol":symbol}))
        if d.get("openInterest") is not None: result["oi"]=float(d["openInterest"])
    except Exception as e:
        result["oi_error"]=str(e)
    return result

def main():
    assets=[]; errors=[]
    btc_closes=None
    for sym in COINS:
        symbol=binance_symbol(sym)
        try:
            closes,highs,lows,volumes,timestamps=fetch_klines(symbol)
            ticker=fetch_24h(symbol)
            if not closes: raise RuntimeError("Binance не повернув закритих 4H-свічок")
            # Latest ticker price is live; indicators use only fully closed 4H candles.
            price=ticker["price"]
            vol_avg=sum(volumes[-21:-1])/len(volumes[-21:-1]) if len(volumes)>=21 else None
            vol_ratio=volumes[-1]/vol_avg if vol_avg else None
            support=min(lows[-20:]) if len(lows)>=20 else None
            resistance=max(highs[-20:]) if len(highs)>=20 else None
            futures=fetch_futures(symbol)
            try:
                flow=fetch_market_flow(symbol)
            except Exception as flow_error:
                flow={"provider":"Binance Spot aggTrades","accumulation_score":None,"error":str(flow_error)[:180]}
            if sym=="BTC": btc_closes=closes
            change20=pct(closes[-21],closes[-1]) if len(closes)>=21 else None
            spot={"provider":"Binance Spot","close":price,"price24h":price,
                "change24":ticker["change24"],"ma20":sma(closes,20),"ma50":sma(closes,50),
                "ma100":sma(closes,100),"ma200":sma(closes,200),"rsi":rsi(closes),
                "volume":ticker["volume24"],"vol_ratio":vol_ratio,"support":support,
                "resistance":resistance,"change20":change20,"closes":closes,
                "timestamps":timestamps,"history_points":len(closes),
                "candle_close":timestamps[-1] if timestamps else None,
                "candle_volume":volumes[-1]}
            assets.append({"symbol":sym,"spot":spot,"flow":flow,
                "futures":{"provider":"Binance USD-M Futures","funding":futures["funding"],"oi":futures["oi"],
                    "funding_error":futures.get("funding_error"),"oi_error":futures.get("oi_error")},
                "errors":[]})
        except Exception as e:
            errors.append(sym+": "+str(e))
            assets.append({"symbol":sym,"flow":{"provider":"Binance Spot aggTrades","accumulation_score":None,"error":"Spot-пара недоступна"},"spot":{"provider":"Binance Spot","close":None,
                "price24h":None,"change24":None,"ma20":None,"ma50":None,"ma100":None,
                "ma200":None,"rsi":None,"volume":None,"vol_ratio":None,"support":None,
                "resistance":None,"change20":None,"closes":[],"timestamps":[],"history_points":0,
                "candle_close":None},"futures":None,"errors":[str(e)]})

    btc_change20=pct(btc_closes[-21],btc_closes[-1]) if btc_closes and len(btc_closes)>=21 else None
    for a in assets:
        s=a["spot"]
        s["relative_btc_20"]=None if s.get("change20") is None or btc_change20 is None else s["change20"]-btc_change20

    output={"generatedAt":datetime.now(timezone.utc).isoformat(),"provider":"Binance Spot + Binance USD-M Futures",
        "globalProvider":"CoinMarketCap (ai-market.json)","assets":assets,"errors":errors}
    with open("scanner-data.json","w",encoding="utf-8") as f:json.dump(output,f,ensure_ascii=False,indent=2)
    def fmt(v,n=4):return "н/д" if v is None else f"{v:.{n}f}"
    lines=["# Звіт крипторинку — Binance · 4H","",
        "Оновлено: "+output["generatedAt"],
        "Ціни та 4H-свічки: Binance Spot. Індикатори рахуються за закритими 4H-свічками.",
        "Funding та Open Interest: Binance USD-M Futures. Глобальні показники ринку: CoinMarketCap (окремий файл ai-market.json).","",
        "| Актив | Ціна USDT | 24H | MA20 | MA50 | MA100 | MA200 | RSI | Обсяг 4H × | Підтримка | Опір | Funding | OI | Історія |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for a in assets:
        s=a["spot"]; fut=a.get("futures") or {}
        lines.append("| "+a["symbol"]+" | "+fmt(s.get("close"),6)+" | "+fmt(s.get("change24"),2)+"% | "+
            fmt(s.get("ma20"),5)+" | "+fmt(s.get("ma50"),5)+" | "+fmt(s.get("ma100"),5)+" | "+
            fmt(s.get("ma200"),5)+" | "+fmt(s.get("rsi"),1)+" | "+fmt(s.get("vol_ratio"),2)+"× | "+
            fmt(s.get("support"),6)+" | "+fmt(s.get("resistance"),6)+" | "+
            ("н/д" if fut.get("funding") is None else fmt(fut["funding"]*100,5)+"%")+
            " | "+fmt(fut.get("oi"),2)+" | "+str(s.get("history_points",0))+" свічок |")
    fut_errors=[]
    for a in assets:
        fut=a.get("futures") or {}
        if fut.get("funding_error"): fut_errors.append("Funding: "+fut["funding_error"])
        if fut.get("oi_error"): fut_errors.append("Open Interest: "+fut["oi_error"])
    if fut_errors:
        lines += ["","## Діагностика Binance Futures"] + ["- "+x for x in list(dict.fromkeys(fut_errors))[:4]]
    lines += ["","## Примітки","- Binance Spot використовується лише для читання ринкових даних; ордери не розміщуються.",
        "- Для LONG-фільтра застосовуються BTC-тренд, MA, RSI, відносна сила до BTC та співвідношення обсягу.",
        "- Потік покупок/продажів, CVD та великі угоди: останні до 1000 агрегованих угод Binance Spot; поріг великої угоди $25 000.",
        "- Оцінка накопичення 0–100 — евристика за CVD та дисбалансом великих угод, не доказ купівлі китами.",
        "- Funding та Open Interest показані лише там, де Binance Futures підтримує відповідну пару.",
        "- Дані не є торговою рекомендацією."]
    report="\n".join(lines)+"\n"
    with open("report.md","w",encoding="utf-8") as f:f.write(report)
    summary=os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary,"a",encoding="utf-8") as f:f.write(report)
    print(report)
    if not any(a["spot"].get("close") is not None for a in assets):
        print("ПОМИЛКА: Binance не повернув ціни. Перевірте доступність API та символи.",file=sys.stderr)
        sys.exit(1)
    if errors: print("Частина активів недоступна: "+"; ".join(errors),file=sys.stderr)

if __name__=="__main__":main()
