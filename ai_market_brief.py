#!/usr/bin/env python3
"""Build a scheduled AI crypto-market brief. Secrets are read only from env."""
import concurrent.futures, datetime, json, os, re, sys, time, urllib.request, urllib.error, xml.etree.ElementTree as ET

COINS = ["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","IRYS","APE"]
UA = "CryptoMarketScanner/1.0"

def get_json(url, timeout=18):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def get_text(url, timeout=18):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept":"application/rss+xml, application/xml, text/xml"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def sma(vals, n):
    return sum(vals[-n:]) / n if len(vals) >= n else None

def rsi(vals, n=14):
    if len(vals) < n+1: return None
    diffs=[vals[i]-vals[i-1] for i in range(len(vals)-n,len(vals))]
    gains=sum(max(x,0) for x in diffs)/n
    losses=sum(max(-x,0) for x in diffs)/n
    if losses == 0: return 100 if gains else 50
    return round(100-100/(1+gains/losses),1)

def coin_snapshot(sym, tickers):
    symbol=sym+"USDT"
    try:
        candles=get_json("https://api.binance.com/api/v3/klines?symbol="+symbol+"&interval=4h&limit=210")
        now=int(time.time()*1000)
        closed=[c for c in candles if int(c[6]) < now]
        closes=[float(c[4]) for c in closed]
        vols=[float(c[5]) for c in closed]
        t=tickers.get(symbol,{})
        if len(closes)<200: raise RuntimeError("not enough 4h candles")
        last=closes[-1]
        avgv=sum(vols[-21:-1])/20 if len(vols)>=21 else 0
        return {"symbol":sym,"price":float(t.get("lastPrice",last)),"change24h":float(t.get("priceChangePercent",0)),
                "ma20":round(sma(closes,20),8),"ma50":round(sma(closes,50),8),
                "ma100":round(sma(closes,100),8),"ma200":round(sma(closes,200),8),
                "rsi14":rsi(closes),"last4hVolumeRatio":round(vols[-1]/avgv,2) if avgv else None,
                "aboveMA20":last>sma(closes,20),"aboveMA50":last>sma(closes,50)}
    except Exception as e:
        return {"symbol":sym,"error":str(e)[:160]}

def rss_news(url, source, limit=8):
    items=[]
    try:
        root=ET.fromstring(get_text(url))
        for node in root.findall(".//item")[:limit]:
            title=(node.findtext("title") or "").strip()
            link=(node.findtext("link") or "").strip()
            pub=(node.findtext("pubDate") or "").strip()
            desc=re.sub("<[^>]+>"," ",node.findtext("description") or "")
            desc=re.sub(r"\s+"," ",desc).strip()
            if title and link: items.append({"source":source,"title":title[:240],"url":link,"published":pub[:80],"summary":desc[:400]})
        if not items:
            ns={"a":"http://www.w3.org/2005/Atom"}
            for node in root.findall(".//a:entry",ns)[:limit]:
                title=(node.findtext("a:title",default="",namespaces=ns) or "").strip()
                linknode=node.find("a:link",ns)
                link=linknode.attrib.get("href","") if linknode is not None else ""
                if title and link: items.append({"source":source,"title":title[:240],"url":link,"published":"","summary":""})
    except Exception as e:
        print("RSS warning",source,str(e)[:120],file=sys.stderr)
    return items

def openai_comment(api_key, payload):
    model=os.getenv("OPENAI_MODEL","gpt-6.2-sol")
    prompt = """Ти — незалежний аналітик крипторинку. Пиши українською, конкретно, без вигаданих фактів.
Проаналізуй наданий знімок ринку та заголовки новин. Поясни:
1) загальний режим ринку: risk-on/risk-off/нейтральний і чому;
2) BTC: тренд 4H, ключові сигнали MA/RSI/обсяг;
3) альткоїни: ширина ринку, сильні/слабкі групи та монети зі списку;
4) страх/жадібність і чи підтверджується індикатор ціновою поведінкою;
5) 3-5 новин, що потенційно рухають ринок, з джерелами/посиланнями і поясненням впливу. Не приписуй новині причинність, якщо це лише збіг;
6) сценарії на найближчі 24-72 години: позитивний, базовий, негативний; що підтвердить/скасує кожен;
7) висновок і ризики. Не давай категоричних наказів купувати/продавати.
Якщо даних бракує або вони суперечливі — прямо скажи. Розрізняй факти, припущення та невизначеність. Використовуй лише інформацію з JSON нижче. Форматуй короткими підзаголовками та маркованими пунктами, читабельно на телефоні.
JSON ДАНІ:
""" + json.dumps(payload,ensure_ascii=False)
    body=json.dumps({"model":model,"input":prompt,"max_output_tokens":1100}).encode()
    req=urllib.request.Request("https://api.openai.com/v1/responses",data=body,headers={
        "Authorization":"Bearer "+api_key,"Content-Type":"application/json","User-Agent":UA})
    with urllib.request.urlopen(req,timeout=90) as r: result=json.loads(r.read().decode())
    chunks=[]
    for out in result.get("output",[]):
        for c in out.get("content",[]):
            if c.get("type")=="output_text": chunks.append(c.get("text",""))
    text="\n".join(chunks).strip()
    if not text: raise RuntimeError("OpenAI response contained no output_text")
    return text, model

def main():
    key=os.getenv("OPENAI_API_KEY","").strip()
    if not key: raise RuntimeError("Missing OPENAI_API_KEY GitHub Secret")
    now=datetime.datetime.now(datetime.timezone.utc)
    tickers=get_json("https://api.binance.com/api/v3/ticker/24hr")
    ticker_map={x["symbol"]:x for x in tickers}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        assets=list(ex.map(lambda s:coin_snapshot(s,ticker_map),COINS))
    fear=None
    try:
        fg=get_json("https://api.alternative.me/fng/?limit=2&format=json")
        fear=[{"value":int(x["value"]),"classification":x["value_classification"],"timestamp":x.get("timestamp")} for x in fg.get("data",[])]
    except Exception as e: print("Fear greed warning",str(e)[:120],file=sys.stderr)
    global_data={}
    try:
        g=get_json("https://api.coingecko.com/api/v3/global")
        d=g.get("data",{})
        global_data={"totalMarketCapUsd":d.get("total_market_cap",{}).get("usd"),
                     "totalVolume24hUsd":d.get("total_volume",{}).get("usd"),
                     "marketCapChange24hPct":d.get("market_cap_change_percentage_24h_usd"),
                     "btcDominancePct":d.get("market_cap_percentage",{}).get("btc"),
                     "ethDominancePct":d.get("market_cap_percentage",{}).get("eth"),
                     "activeCryptocurrencies":d.get("active_cryptocurrencies")}
    except Exception as e: print("Global stats warning",str(e)[:120],file=sys.stderr)
    news=[]
    news += rss_news("https://www.coindesk.com/arc/outboundfeeds/rss/","CoinDesk",8)
    news += rss_news("https://cointelegraph.com/rss","Cointelegraph",8)
    # Deduplicate by URL and keep only the latest feed entries.
    seen=set(); unique=[]
    for n in news:
        if n["url"] not in seen: seen.add(n["url"]); unique.append(n)
    unique=unique[:12]
    payload={"generatedAt":now.isoformat(),"fearGreed":fear,"global":global_data,"assets":assets,"news":unique}
    comment,model=openai_comment(key,payload)
    output={"generatedAt":now.isoformat(),"model":model,"commentary":comment,
            "fearGreed":fear,"global":global_data,"news":unique,
            "assetSummary":assets}
    with open("ai-market.json","w",encoding="utf-8") as f: json.dump(output,f,ensure_ascii=False,indent=2)
    print("Wrote ai-market.json with",len(unique),"news items using",model)

if __name__=="__main__":
    try: main()
    except Exception as e:
        print("AI market brief failed:",str(e),file=sys.stderr); sys.exit(1)
