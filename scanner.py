#!/usr/bin/env python3
"""Read-only multi-source crypto market scanner: Binance, Bybit, OKX, Kraken fallback."""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

BINANCE = "https://api.binance.com"
BINANCE_FUTURES = "https://fapi.binance.com"
BINANCE_API_KEY = os.environ.get("BINANCE_API_KEY", "").strip()
BYBIT = "https://api.bybit.com"
OKX = "https://www.okx.com"
KRAKEN = "https://api.kraken.com"
KRAKEN_PAIRS = {"BTC":"XBTUSD"}
COINS = ["TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","IRYS","APE"]
INTERVAL_MS = 4 * 60 * 60 * 1000

def get_json(base, path, params=None, headers=None):
    url = base + path + ("?" + urllib.parse.urlencode(params or {}) if params else "")
    req_headers={"User-Agent":"crypto-market-scanner/2.1","Accept":"application/json"}
    if headers: req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=25) as response:
        data = json.loads(response.read().decode("utf-8"))
    if isinstance(data, dict):
        if "retCode" in data and data["retCode"] != 0:
            raise RuntimeError("API retCode " + str(data.get("retCode")) + ": " + str(data.get("retMsg")))
        if "code" in data and str(data["code"]) != "0":
            raise RuntimeError("API code " + str(data.get("code")) + ": " + str(data.get("msg")))
    return data

def sma(values, period):
    return sum(values[-period:]) / period if len(values) >= period else None

def rsi(values, period=14):
    if len(values) <= period: return None
    diffs = [values[i]-values[i-1] for i in range(1,len(values))]
    gains = [max(x,0) for x in diffs[-period:]]
    losses = [max(-x,0) for x in diffs[-period:]]
    ag, al = sum(gains)/period, sum(losses)/period
    if al == 0: return 100.0 if ag else 50.0
    return 100 - 100/(1+ag/al)

def fmt(v, n=4):
    return "н/д" if v is None else f"{v:.{n}f}"

def pct(old,new):
    return None if not old else (new/old-1)*100

def binance_klines(symbol):
    headers={"X-MBX-APIKEY":BINANCE_API_KEY} if BINANCE_API_KEY else None
    rows=get_json(BINANCE,"/api/v3/klines",{"symbol":symbol,"interval":"4h","limit":220},headers=headers)
    now=int(time.time()*1000)
    rows=sorted((r for r in rows if int(r[6]) < now),key=lambda r:int(r[0]))
    if len(rows)<201:
        raise RuntimeError("Binance: недостатньо закритих 4H свічок ("+str(len(rows))+")")
    return {"provider":"Binance","closes":[float(r[4]) for r in rows],
        "highs":[float(r[2]) for r in rows],"lows":[float(r[3]) for r in rows],
        "volumes":[float(r[5]) for r in rows],"close_ts":int(rows[-1][6])}

def bybit_klines(symbol):
    d = get_json(BYBIT, "/v5/market/kline", {"category":"spot","symbol":symbol,"interval":"240","limit":220})
    rows = d["result"]["list"]
    now = int(time.time()*1000)
    # Bybit rows: start, open, high, low, close, volume, turnover; newest first.
    rows = sorted((r for r in rows if int(r[0])+INTERVAL_MS <= now), key=lambda r:int(r[0]))
    if len(rows) < 201: raise RuntimeError("Bybit: недостатньо закритих 4H свічок ("+str(len(rows))+")")
    return {
        "provider":"Bybit","closes":[float(r[4]) for r in rows],
        "highs":[float(r[2]) for r in rows],"lows":[float(r[3]) for r in rows],
        "volumes":[float(r[5]) for r in rows],"close_ts":int(rows[-1][0])+INTERVAL_MS-1
    }

def okx_klines(symbol):
    inst = symbol[:-4] + "-USDT"
    d = get_json(OKX, "/api/v5/market/candles", {"instId":inst,"bar":"4H","limit":"220"})
    rows = sorted((r for r in d["data"] if r[8] == "1"), key=lambda r:int(r[0]))
    if len(rows) < 201: raise RuntimeError("OKX: недостатньо закритих 4H свічок ("+str(len(rows))+")")
    return {
        "provider":"OKX","closes":[float(r[4]) for r in rows],
        "highs":[float(r[2]) for r in rows],"lows":[float(r[3]) for r in rows],
        "volumes":[float(r[5]) for r in rows],"close_ts":int(rows[-1][0])+INTERVAL_MS-1
    }

def kraken_klines(symbol):
    coin=symbol[:-4]
    pair=KRAKEN_PAIRS.get(coin,coin+"USD")
    d=get_json(KRAKEN,"/0/public/OHLC",{"pair":pair,"interval":"240"})
    if d.get("error"):
        raise RuntimeError("Kraken: "+", ".join(d["error"]))
    result=d.get("result",{})
    rows=next((v for k,v in result.items() if k!="last"),[])
    now=int(time.time())
    rows=sorted((r for r in rows if int(r[0])+4*60*60 <= now),key=lambda r:int(r[0]))
    if len(rows)<201:
        raise RuntimeError("Kraken: недостатньо закритих 4H свічок ("+str(len(rows))+")")
    return {"provider":"Kraken","closes":[float(r[4]) for r in rows],"highs":[float(r[2]) for r in rows],"lows":[float(r[3]) for r in rows],"volumes":[float(r[6]) for r in rows],"close_ts":(int(rows[-1][0])+4*60*60)*1000}

def candles(symbol):
    errors=[]
    for fn in (binance_klines, bybit_klines, okx_klines, kraken_klines):
        try: return fn(symbol), errors
        except Exception as e: errors.append(fn.__name__+": "+str(e))
    raise RuntimeError(" | ".join(errors))

def futures_binance(symbol):
    headers={"X-MBX-APIKEY":BINANCE_API_KEY} if BINANCE_API_KEY else None
    ticker=get_json(BINANCE_FUTURES,"/fapi/v1/premiumIndex",{"symbol":symbol},headers=headers)
    oi=get_json(BINANCE_FUTURES,"/fapi/v1/openInterest",{"symbol":symbol},headers=headers)
    return {"provider":"Binance Futures",
        "funding":float(ticker["lastFundingRate"]) if ticker.get("lastFundingRate") is not None else None,
        "oi":float(oi["openInterest"]) if oi.get("openInterest") is not None else None}

def futures_bybit(symbol):
    t = get_json(BYBIT,"/v5/market/tickers",{"category":"linear","symbol":symbol})["result"]["list"]
    if not t: raise RuntimeError("Bybit linear ticker not found")
    ticker=t[0]
    oi_data=get_json(BYBIT,"/v5/market/open-interest",{"category":"linear","symbol":symbol,"intervalTime":"4h","limit":1})["result"]["list"]
    return {
        "provider":"Bybit",
        "funding":float(ticker["fundingRate"]) if ticker.get("fundingRate") else None,
        "oi":float(oi_data[0]["openInterest"]) if oi_data else (float(ticker["openInterest"]) if ticker.get("openInterest") else None)
    }

def futures_okx(symbol):
    coin=symbol[:-4]
    inst=coin+"-USDT-SWAP"
    fr=get_json(OKX,"/api/v5/public/funding-rate",{"instId":inst})["data"]
    oi=get_json(OKX,"/api/v5/public/open-interest",{"instType":"SWAP","instId":inst})["data"]
    if not fr and not oi: raise RuntimeError("OKX swap data not found")
    return {"provider":"OKX","funding":float(fr[0]["fundingRate"]) if fr else None,
            "oi":float(oi[0]["oi"]) if oi else None}

def analyze(symbol):
    result={"symbol":symbol,"spot":None,"futures":None,"errors":[]}
    try:
        c, errs=candles(symbol)
        closes, highs, lows, vols=c["closes"],c["highs"],c["lows"],c["volumes"]
        avg=sum(vols[-21:-1])/20
        result["spot"]={"provider":c["provider"],"close":closes[-1],
            "ma20":sma(closes,20),"ma50":sma(closes,50),"ma100":sma(closes,100),"ma200":sma(closes,200),
            "rsi":rsi(closes),"volume":vols[-1],"vol_ratio":vols[-1]/avg if avg else None,
            "support":min(lows[-20:]),"resistance":max(highs[-20:]),
            "change20":pct(closes[-21],closes[-1]),
            "candle_close":datetime.fromtimestamp(c["close_ts"]/1000,timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}
        result["errors"].extend(errs)
    except Exception as e: result["errors"].append("Spot: "+str(e))
    for fn in (futures_binance,futures_bybit,futures_okx):
        try:
            result["futures"]=fn(symbol); break
        except Exception as e: result["errors"].append(fn.__name__+": "+str(e))
    return result

def main():
    results=[]
    for sym in ["BTCUSDT"]+[c+"USDT" for c in COINS]:
        results.append(analyze(sym)); time.sleep(0.18)
    btc=results[0]["spot"]
    btc_change=btc["change20"] if btc else None
    btc_filter=bool(btc and btc["close"]>btc["ma20"] and btc["close"]>btc["ma50"])
    lines=["# Звіт крипторинку — Binance / Bybit / OKX / Kraken 4H","",
        "Оновлено: "+datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "Джерело Spot: Binance → Bybit → OKX → Kraken. Ключ Binance використовується лише як заголовок X-MBX-APIKEY для читання; публічні свічки не потребують ключа. MA та RSI розраховуються сканером із закритих 4H свічок.",
        "Funding та Open Interest: Binance Futures → Bybit → OKX. Kraken використовується лише для Spot-свічок.","",
        "| Актив | Ціна | MA20 | MA50 | MA100 | MA200 | RSI | Обсяг/сер.20 | Підтримка | Опір | Δ20 | Сила до BTC | Funding | OI | Spot джерело | Futures джерело | LONG-фільтр |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|"]
    for x in results:
        s,f=x["spot"],x["futures"]
        if not s:
            lines.append("| "+x["symbol"]+" | н/д | — | — | — | — | — | — | — | — | — | — | н/д | н/д | н/д | н/д | Дані недоступні |")
            continue
        rel=None
        if x["symbol"]!="BTCUSDT" and btc_change is not None: rel=s["change20"]-btc_change
        candidate=(x["symbol"]!="BTCUSDT" and btc_filter and s["close"]>s["ma20"] and s["close"]>s["ma50"]
            and s["rsi"] is not None and 50<=s["rsi"]<=70 and s["vol_ratio"] is not None and s["vol_ratio"]>=1.2
            and rel is not None and rel>0)
        lines.append("| "+x["symbol"]+" | "+fmt(s["close"],6)+" | "+fmt(s["ma20"],5)+" | "+fmt(s["ma50"],5)+" | "+
            fmt(s["ma100"],5)+" | "+fmt(s["ma200"],5)+" | "+fmt(s["rsi"],1)+" | "+fmt(s["vol_ratio"],2)+"x | "+
            fmt(s["support"],5)+" | "+fmt(s["resistance"],5)+" | "+fmt(s["change20"],2)+"% | "+
            ("—" if rel is None else f"{rel:+.2f}%")+" | "+(fmt(f["funding"],6) if f and f.get("funding") is not None else "н/д")+" | "+
            (fmt(f["oi"],2) if f and f.get("oi") is not None else "н/д")+" | "+s["provider"]+" | "+
            (f["provider"] if f else "н/д")+" | "+("Кандидат" if candidate else "Немає підтвердження")+" |")
        for err in x["errors"]:
            lines.append("> "+x["symbol"]+": "+err)
    lines += ["","## Фільтр BTC",
        "- BTC вище MA20 і MA50: **"+("так" if btc_filter else "ні / дані відсутні")+"**.",
        "- LONG-фільтр: BTC вище MA20/MA50; монета вище MA20/MA50; RSI 50–70; обсяг ≥1.2× середнього за 20 свічок; відносна сила до BTC позитивна.",
        "- Це технічний фільтр, а не наказ відкривати угоду. Сканер не має доступу до акаунтів і не розміщує ордери.",
        "- Важливо: якщо Spot джерела різні, порівняння відносної сили є орієнтовним; у звіті вказано джерело кожного активу."]
    report="\n".join(lines)+"\n"
    with open("scanner-data.json","w",encoding="utf-8") as data_file: json.dump({"generatedAt":datetime.now(timezone.utc).isoformat(),"assets":results},data_file,ensure_ascii=False,indent=2)
    with open("report.md","w",encoding="utf-8") as f: f.write(report)
    summary=os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary,"a",encoding="utf-8") as f: f.write(report)
    print(report)
    if not any(x["spot"] for x in results): sys.exit("Жодне джерело не повернуло Spot-дані.")

if __name__=="__main__": main()
