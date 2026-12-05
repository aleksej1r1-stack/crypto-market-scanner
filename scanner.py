#!/usr/bin/env python3
"""CoinMarketCap-first read-only crypto scanner."""
import json, os, sys, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timezone

KEY=os.environ.get("CMC_API_KEY","").strip()
BASE="https://pro-api.coinmarketcap.com"
COINS=["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","IRYS","APE"]

def cmc(path, params):
    if not KEY: raise RuntimeError("Не задано GitHub Secret CMC_API_KEY")
    url=BASE+path+"?"+urllib.parse.urlencode(params)
    req=urllib.request.Request(url,headers={"X-CMC_PRO_API_KEY":KEY,"Accept":"application/json","User-Agent":"CryptoMarketScanner/2.0"})
    try:
        with urllib.request.urlopen(req,timeout=30) as r:
            data=json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail=e.read().decode("utf-8",errors="replace")
        raise RuntimeError(f"HTTP {e.code}: {detail[:1200]}") from e
    status=data.get("status",{})
    error_code=status.get("error_code")
    # CMC V3 returns error_code as the string "0" on successful requests.
    if error_code not in (None, 0, "0", ""):
        raise RuntimeError("CoinMarketCap "+str(error_code)+": "+str(status.get("error_message")))
    return data.get("data")

def sma(a,n): return sum(a[-n:])/n if len(a)>=n else None
def rsi(a,n=14):
    if len(a)<n+1:return None
    ds=[a[i]-a[i-1] for i in range(len(a)-n,len(a))]
    gains=sum(max(x,0) for x in ds)/n; losses=sum(max(-x,0) for x in ds)/n
    if losses==0:return 100.0 if gains else 50.0
    return 100-100/(1+gains/losses)
def pct(a,b): return (b/a-1)*100 if a else None

def main():
    errors=[]
    latest={}
    try:
        data=cmc("/v3/cryptocurrency/quotes/latest",{
            "symbol":",".join(COINS),"convert":"USD","skip_invalid":"true"
        })
        # V3 quotes/latest returns a list of coin objects (not a dict keyed by symbol).
        rows = data if isinstance(data, list) else [
            (items[0] if isinstance(items, list) and items else items)
            for items in data.values()
        ]
        for item in rows:
            if not isinstance(item, dict):
                continue
            sym=item.get("symbol")
            quote=item.get("quote",{})
            if isinstance(quote,list):
                q=next((x for x in quote if x.get("symbol")=="USD"), quote[0] if quote else {})
            else:
                q=quote.get("USD",{}) if isinstance(quote,dict) else {}
            if sym and q:
                latest[sym]={"price":q.get("price"),"change24":q.get("percent_change_24h"),
                    "market_cap":q.get("market_cap"),"volume24":q.get("volume_24h")}
    except Exception as e:
        errors.append("CMC quotes/latest: "+str(e))
    history={}
    try:
        # Basic plans may limit 4H history to roughly one month; ask for 200 and use only what the plan returns.
        data=cmc("/v3/cryptocurrency/quotes/historical",{"symbol":",".join(COINS),"convert":"USD","interval":"4h","count":180,"skip_invalid":"true"})
        for sym,items in data.items():
            item=items[0] if isinstance(items,list) else items
            quotes=item.get("quotes",[])
            closes=[]; timestamps=[]; volumes=[]
            for q in quotes:
                usd=q.get("quote",{}).get("USD",{})
                if usd.get("price") is not None:
                    closes.append(float(usd["price"])); timestamps.append(q.get("timestamp"))
                    volumes.append(usd.get("volume_24h"))
            history[sym]=(closes,timestamps,volumes)
    except Exception as e:
        errors.append("CMC quotes/historical 4h: "+str(e))
    for error in errors:
        print("DATA SOURCE ERROR: "+error, file=sys.stderr)
    assets=[]
    for sym in COINS:
        q=latest.get(sym,{})
        closes,timestamps,volumes=history.get(sym,([],[],[]))
        last=float(q["price"]) if q.get("price") is not None else (closes[-1] if closes else None)
        def ma(n): return sma(closes,n)
        vol_ratio=None # CMC historical quote volume_24h is rolling 24h, not 4H candle volume.
        assets.append({"symbol":sym,"spot":{"provider":"CoinMarketCap","close":last,
            "price24h":q.get("price"),"change24":q.get("change24"),"ma20":ma(20),"ma50":ma(50),
            "ma100":ma(100),"ma200":ma(200),"rsi":rsi(closes),"volume":q.get("volume24"),
            "vol_ratio":vol_ratio,"support":None,"resistance":None,
            "change20":pct(closes[-21],closes[-1]) if len(closes)>=21 else None,
            "closes":closes,"timestamps":timestamps,"history_points":len(closes),
            "candle_close":timestamps[-1] if timestamps else None},
            "futures":None,"errors":[] if last is not None else ["CoinMarketCap latest/history data unavailable"]})
    output={"generatedAt":datetime.now(timezone.utc).isoformat(),"provider":"CoinMarketCap",
        "assets":assets,"errors":errors}
    with open("scanner-data.json","w",encoding="utf-8") as f:json.dump(output,f,ensure_ascii=False,indent=2)
    lines=["# Звіт крипторинку — CoinMarketCap · 4H","",
        "Оновлено: "+output["generatedAt"],
        "Єдине джерело ринкових даних: CoinMarketCap API. Історичні котирування 4H доступні лише в межах тарифу API.",
        "MA та RSI обчислюються з історії CMC, якщо API повернув достатньо точок. MA200 потребує 200 точок.",
        "Обсяг 4H, технічні рівні high/low, Funding та Open Interest не підміняються даними інших джерел і позначаються н/д.","",
        "| Актив | Ціна USD | 24H | MA20 | MA50 | MA100 | MA200 | RSI | 4H обсяг | Підтримка | Опір | Funding | OI | Історія |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    def fmt(v,n=4):return "н/д" if v is None else f"{v:.{n}f}"
    for a in assets:
        s=a["spot"]
        lines.append("| "+a["symbol"]+" | "+fmt(s["close"],6)+" | "+fmt(s["change24"],2)+"% | "+
            fmt(s["ma20"],5)+" | "+fmt(s["ma50"],5)+" | "+fmt(s["ma100"],5)+" | "+fmt(s["ma200"],5)+" | "+
            fmt(s["rsi"],1)+" | н/д | н/д | н/д | н/д | н/д | "+str(s["history_points"])+" точок |")
    lines += ["","## Обмеження даних","- CoinMarketCap — єдине джерело цього звіту.",
        "- Обсяг 4H та підтримка/опір потребують OHLCV-свічок, яких доступний тариф може не надавати.",
        "- Funding та Open Interest — деривативні біржові метрики, у цьому CMC-звіті не доступні.",
        "- LONG-фільтр не розраховується, якщо немає повного набору MA/обсягу/рівнів.",
        "- Це аналітика, не торговий сигнал. Сканер не має доступу до акаунта й не розміщує ордери."]
    report="\n".join(lines)+"\n"
    open("report.md","w",encoding="utf-8").write(report)
    summary=os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary,"a",encoding="utf-8") as f:f.write(report)
    print(report)
    if not any(a["spot"]["close"] is not None for a in assets):
        print("ПОПЕРЕДЖЕННЯ: CoinMarketCap не повернув котирувань. Перевірте GitHub Secret CMC_API_KEY та доступність API.")

if __name__=="__main__":main()
