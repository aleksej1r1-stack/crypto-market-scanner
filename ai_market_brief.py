#!/usr/bin/env python3
"""Build a scheduled rule-based crypto-market brief. No API key required."""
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
    return rule_comment(payload), 'Автоматичний аналіз · без ШІ'

def rule_comment(p):
    assets=[x for x in p.get('assets',[]) if not x.get('error')]
    btc=next((x for x in assets if x.get('symbol')=='BTC'),None)
    alts=[x for x in assets if x.get('symbol') not in ('BTC','ETH')]
    up=sum(1 for x in alts if x.get('aboveMA20') and x.get('aboveMA50'))
    down=sum(1 for x in alts if not x.get('aboveMA20') and not x.get('aboveMA50'))
    lines=['ЗАГАЛЬНИЙ СТАН РИНКУ']
    if btc:
        if btc['aboveMA20'] and btc['aboveMA50']: lines.append('BTC вище MA20 і MA50 на 4H: короткострокова структура позитивна.')
        elif not btc['aboveMA20'] and not btc['aboveMA50']: lines.append('BTC нижче MA20 і MA50 на 4H: технічна структура слабка.')
        else: lines.append('BTC має змішаний сигнал відносно MA20/MA50.')
        rv=btc.get('rsi14')
        if rv is not None: lines.append('RSI BTC: '+str(rv)+(' — перекупленість.' if rv>=70 else ' — перепроданість.' if rv<=30 else ' — нейтральна зона.'))
        vr=btc.get('last4hVolumeRatio')
        if vr is not None: lines.append('Обсяг останньої 4H-свічки: '+str(vr)+'x від середнього за 20 свічок.')
    else: lines.append('Дані BTC 4H недоступні.')
    if alts: lines.append('Альткоїни: '+str(up)+' з '+str(len(alts))+' вище MA20 і MA50; '+str(down)+' нижче обох.')
    lines+=['','СТРАХ І ЖАДІБНІСТЬ']
    fg=p.get('fearGreed') or []
    if fg:
        v=fg[0]['value']; lines.append('Індекс: '+str(v)+'/100 — '+fg[0]['classification']+'.')
        lines.append('Крайній страх — не сигнал купівлі.' if v<=24 else 'Страх — учасники обережні.' if v<=44 else 'Настрій нейтральний.' if v<=55 else 'Жадібність — апетит до ризику підвищений.' if v<=74 else 'Крайня жадібність — ризик надмірного оптимізму.')
        if len(fg)>1: lines.append('Учора: '+str(fg[1]['value'])+'/100.')
    else: lines.append('Індекс тимчасово недоступний.')
    g=p.get('global') or {}; lines+=['','ГЛОБАЛЬНІ ПОКАЗНИКИ']
    if g.get('marketCapChange24hPct') is not None: lines.append('Зміна капіталізації за 24H: {:+.2f}%.'.format(g['marketCapChange24hPct']))
    if g.get('btcDominancePct') is not None: lines.append('Домінація BTC: {:.1f}%.'.format(g['btcDominancePct']))
    if g.get('totalMarketCapUsd'): lines.append('Капіталізація: ${:.2f} трлн.'.format(g['totalMarketCapUsd']/1e12))
    if g.get('totalVolume24hUsd'): lines.append('Обсяг за 24H: ${:.1f} млрд.'.format(g['totalVolume24hUsd']/1e9))
    lines+=['','ГОЛОВНІ НОВИНИ']
    news=p.get('news') or []
    for n in news[:5]: lines.append('• '+n['title']+' — '+n['source']+'.')
    if news: lines.append('Новини є можливими каталізаторами, але сам заголовок не доводить причину руху ціни.')
    else: lines.append('Новинні стрічки тимчасово недоступні.')
    lines+=['','ВИСНОВОК']
    if btc and alts and btc['aboveMA20'] and btc['aboveMA50'] and up>down: lines.append('Технічна картина схиляється до позитивної; потрібне підтвердження обсягами.')
    elif btc and not btc['aboveMA20'] and not btc['aboveMA50'] and down>=up: lines.append('Технічна картина слабка; ризик тиску на альткоїни підвищений.')
    else: lines.append('Картина змішана. Не роби висновок лише за одним індикатором.')
    lines.append('Це автоматичний коментар за правилами, не справжній ШІ та не торговий сигнал.')
    return '\n'.join(lines)

def main():
    now=datetime.datetime.now(datetime.timezone.utc)
    # Binance may return HTTP 451 from GitHub Actions. This data is optional for the market overview.
    try:
        tickers=get_json("https://api.binance.com/api/v3/ticker/24hr")
        ticker_map={x["symbol"]:x for x in tickers}
    except Exception as e:
        print("Binance ticker warning (continuing with other sources):",str(e)[:160],file=sys.stderr)
        ticker_map={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        assets=list(ex.map(lambda s:coin_snapshot(s,ticker_map),COINS))
    # Prefer the same multi-source 4H scan used by the detailed report.
    try:
        with open("scanner-data.json",encoding="utf-8") as scan_file:
            scan=json.load(scan_file)
        scan_assets=[]
        for item in scan.get("assets",[]):
            sp=item.get("spot")
            symbol=item.get("symbol","").replace("USDT","")
            if sp:
                scan_assets.append({"symbol":symbol,"price":sp.get("close"),
                    "ma20":sp.get("ma20"),"ma50":sp.get("ma50"),"ma100":sp.get("ma100"),"ma200":sp.get("ma200"),
                    "rsi14":sp.get("rsi"),"last4hVolumeRatio":sp.get("vol_ratio"),
                    "aboveMA20":sp.get("close",0)>sp.get("ma20",float("inf")),
                    "aboveMA50":sp.get("close",0)>sp.get("ma50",float("inf")),
                    "provider":sp.get("provider")})
            else:
                scan_assets.append({"symbol":symbol,"error":"; ".join(item.get("errors",[]))[:160]})
        if scan_assets:
            assets=scan_assets
            print("Using multi-source 4H scanner data for market commentary")
    except Exception as e:
        print("Scanner data not available; using direct market snapshot:",str(e)[:120],file=sys.stderr)
    fear=None
    try:
        fg=get_json("https://api.alternative.me/fng/?limit=2&format=json")
        fear=[{"value":int(x["value"]),"classification":x["value_classification"],"timestamp":x.get("timestamp")} for x in fg.get("data",[])]
    except Exception as e: print("Fear greed warning",str(e)[:120],file=sys.stderr)
    global_data={}
    cmc_key=os.environ.get("CMC_API_KEY","").strip()
    if cmc_key:
        try:
            req=urllib.request.Request("https://pro-api.coinmarketcap.com/v1/global-metrics/quotes/latest?convert=USD",headers={"X-CMC_PRO_API_KEY":cmc_key,"Accept":"application/json","User-Agent":UA})
            with urllib.request.urlopen(req,timeout=18) as response:
                cmc=json.loads(response.read().decode("utf-8"))
            d=cmc.get("data",{})
            usd=d.get("quote",{}).get("USD",{})
            global_data={"totalMarketCapUsd":usd.get("total_market_cap"),
                         "totalVolume24hUsd":usd.get("volume_24h"),
                         "marketCapChange24hPct":usd.get("total_market_cap_yesterday_percentage_change"),
                         "btcDominancePct":d.get("btc_dominance"),
                         "ethDominancePct":d.get("eth_dominance"),
                         "activeCryptocurrencies":d.get("active_cryptocurrencies"),
                         "provider":"CoinMarketCap"}
            print("Global market metrics loaded from CoinMarketCap")
        except Exception as e:
            print("CoinMarketCap warning; trying public fallback:",str(e)[:160],file=sys.stderr)
    if not global_data:
      try:
        g=get_json("https://api.coingecko.com/api/v3/global")
        d=g.get("data",{})
        global_data={"totalMarketCapUsd":d.get("total_market_cap",{}).get("usd"),
                     "totalVolume24hUsd":d.get("total_volume",{}).get("usd"),
                     "marketCapChange24hPct":d.get("market_cap_change_percentage_24h_usd"),
                     "btcDominancePct":d.get("market_cap_percentage",{}).get("btc"),
                     "ethDominancePct":d.get("market_cap_percentage",{}).get("eth"),
                     "activeCryptocurrencies":d.get("active_cryptocurrencies"),
                     "provider":"CoinGecko"}
      except Exception as e:
        print("CoinGecko global warning",str(e)[:120],file=sys.stderr)
        try:
            d=get_json("https://api.coinpaprika.com/v1/global")
            global_data={"totalMarketCapUsd":d.get("market_cap_usd"),
                         "totalVolume24hUsd":d.get("volume_24h_usd"),
                         "marketCapChange24hPct":d.get("market_cap_change_24h"),
                         "btcDominancePct":d.get("bitcoin_dominance_percentage"),
                         "ethDominancePct":d.get("ethereum_dominance_percentage"),
                         "activeCryptocurrencies":d.get("cryptocurrencies_number"),
                         "provider":"CoinPaprika"}
        except Exception as e2:
            print("CoinPaprika global warning",str(e2)[:120],file=sys.stderr)
    news=[]
    news += rss_news("https://www.coindesk.com/arc/outboundfeeds/rss/","CoinDesk",8)
    news += rss_news("https://cointelegraph.com/rss","Cointelegraph",8)
    # Deduplicate by URL and keep only the latest feed entries.
    seen=set(); unique=[]
    for n in news:
        if n["url"] not in seen: seen.add(n["url"]); unique.append(n)
    unique=unique[:12]
    payload={"generatedAt":now.isoformat(),"fearGreed":fear,"global":global_data,"assets":assets,"news":unique}
    comment,model=openai_comment('',payload)
    output={"generatedAt":now.isoformat(),"model":model,"commentary":comment,
            "fearGreed":fear,"global":global_data,"news":unique,
            "assetSummary":assets}
    with open("ai-market.json","w",encoding="utf-8") as f: json.dump(output,f,ensure_ascii=False,indent=2)
    print("Wrote ai-market.json with",len(unique),"news items using",model)

if __name__=="__main__":
    try: main()
    except Exception as e:
        print("AI market brief failed:",str(e),file=sys.stderr); sys.exit(1)
