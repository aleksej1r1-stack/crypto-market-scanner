#!/usr/bin/env python3
"""Build a scheduled rule-based crypto-market brief. No API key required."""
import concurrent.futures, datetime, difflib, email.utils, html as html_lib, json, os, re, sys, time, urllib.request, urllib.error, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
from security_utils import redact_secrets

COINS = ["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","APE"]
UA = "CryptoMarketScanner/1.0"

TRANSLATION_CACHE_PATH = Path.home() / ".cache" / "crypto-scanner" / "news-translation-cache.json"
TRANSLATION_CACHE_TTL_SECONDS = 30 * 24 * 60 * 60
TRANSLATION_CACHE_MAX_ENTRIES = 1000
TRANSLATION_CACHE = {}


def load_translation_cache():
    """Load recent headline translations from the persistent Actions cache."""
    TRANSLATION_CACHE.clear()
    try:
        raw = json.loads(TRANSLATION_CACHE_PATH.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return 0
        now = time.time()
        for key, item in raw.items():
            if not isinstance(key, str) or not isinstance(item, dict):
                continue
            try:
                cached_at = float(item.get("cachedAt", 0))
            except (TypeError, ValueError):
                continue
            translation = clean_headline(item.get("translation", ""))
            age = now - cached_at
            if translation and -300 <= age <= TRANSLATION_CACHE_TTL_SECONDS:
                TRANSLATION_CACHE[key] = {
                    "translation": translation,
                    "cachedAt": cached_at,
                }
    except FileNotFoundError:
        pass
    except Exception as error:
        print("News translation cache warning:", redact_secrets(error), file=sys.stderr)
    return len(TRANSLATION_CACHE)


def save_translation_cache():
    """Prune expired entries and atomically save the newest translations."""
    now = time.time()
    valid = {
        key: item for key, item in TRANSLATION_CACHE.items()
        if isinstance(item, dict)
        and isinstance(item.get("translation"), str)
        and item.get("translation")
        and -300 <= now - float(item.get("cachedAt", 0)) <= TRANSLATION_CACHE_TTL_SECONDS
    }
    newest = sorted(valid.items(), key=lambda pair: pair[1]["cachedAt"], reverse=True)
    saved = dict(newest[:TRANSLATION_CACHE_MAX_ENTRIES])
    TRANSLATION_CACHE.clear()
    TRANSLATION_CACHE.update(saved)
    TRANSLATION_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = TRANSLATION_CACHE_PATH.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(TRANSLATION_CACHE, ensure_ascii=False), encoding="utf-8")
    temporary.replace(TRANSLATION_CACHE_PATH)



def get_json(url, timeout=18):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def get_text(url, timeout=18):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept":"application/rss+xml, application/xml, text/xml"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def clean_headline(value):
    """Remove HTML, control characters and common encoding artifacts."""
    value = html_lib.unescape(re.sub(r"<[^>]*>", " ", str(value or "")))
    value = re.sub(r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\ufeff\ufffd]", "", value)
    value = re.sub(r"\s+", " ", value).strip()
    value = re.sub(r"[\s\-–—|·:;,]+$", "", value).strip()
    return value

def translate_to_ukrainian(text):
    """Translate a headline once, then reuse the cached Ukrainian result."""
    text = clean_headline(text)
    if not text:
        return text
    cache_key = text.casefold()
    cached = TRANSLATION_CACHE.get(cache_key)
    if cached:
        try:
            age = time.time() - float(cached.get("cachedAt", 0))
        except (TypeError, ValueError):
            age = TRANSLATION_CACHE_TTL_SECONDS + 1
        if -300 <= age <= TRANSLATION_CACHE_TTL_SECONDS:
            return cached["translation"]
    endpoints = (
        "https://translate.googleapis.com/translate_a/single",
        "https://translate.google.com/translate_a/single",
    )
    errors = []
    for endpoint in endpoints:
        try:
            query = urllib.parse.urlencode({
                "client": "gtx", "sl": "auto", "tl": "uk", "dt": "t", "q": text
            })
            data = get_json(endpoint + "?" + query, timeout=15)
            translated = clean_headline("".join(
                part[0] for part in data[0] if part and part[0]
            ))
            if translated and len(translated) >= max(5, int(len(text) * 0.25)):
                TRANSLATION_CACHE[cache_key] = {
                    "translation": translated,
                    "cachedAt": time.time(),
                }
                return translated
            errors.append(endpoint.split("/")[2] + ": empty/short translation")
        except Exception as e:
            errors.append(endpoint.split("/")[2] + ": " + redact_secrets(e, limit=100))
    print("Headline translation failed; keeping original:", "; ".join(errors), file=sys.stderr)
    return text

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
        return {"symbol":sym,"error":redact_secrets(e)}

def rss_news(url, source, limit=8):
    items=[]
    try:
        root=ET.fromstring(get_text(url))
        for node in root.findall(".//item")[:limit]:
            title=clean_headline(node.findtext("title") or "")
            link=(node.findtext("link") or "").strip()
            pub=(node.findtext("pubDate") or "").strip()
            desc=re.sub("<[^>]+>"," ",node.findtext("description") or "")
            desc=re.sub(r"\s+"," ",desc).strip()
            if title and link: items.append({"source":source,"title":title[:240],"url":link,"published":pub[:80],"summary":desc[:400]})
        if not items:
            ns={"a":"http://www.w3.org/2005/Atom"}
            for node in root.findall(".//a:entry",ns)[:limit]:
                title=clean_headline(node.findtext("a:title",default="",namespaces=ns) or "")
                linknode=node.find("a:link",ns)
                link=linknode.attrib.get("href","") if linknode is not None else ""
                if title and link: items.append({"source":source,"title":title[:240],"url":link,"published":"","summary":""})
    except Exception as e:
        print("RSS warning",source,redact_secrets(e),file=sys.stderr)
    return items

def scanner_data_age_seconds(scan, now=None, *, max_future_skew_seconds=300):
    """Return age of the scanner snapshot; reject missing, naive, or future timestamps."""
    stamp = scan.get("generatedAt") if isinstance(scan, dict) else None
    if not isinstance(stamp, str) or not stamp:
        raise ValueError("scanner-data.json has no generatedAt timestamp")
    generated = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    if generated.tzinfo is None:
        raise ValueError("scanner-data.json generatedAt must include a timezone")
    now = now or datetime.datetime.now(datetime.timezone.utc)
    age = (now - generated.astimezone(datetime.timezone.utc)).total_seconds()
    if age < -max_future_skew_seconds:
        raise ValueError("scanner-data.json timestamp is in the future")
    return max(0.0, age)


def scanner_assets_from_payload(scan):
    """Build AI commentary inputs using the last closed 4H close, never live spot for MA tests."""
    assets = []
    for item in scan.get("assets", []):
        spot = item.get("spot") if isinstance(item, dict) else None
        symbol = item.get("symbol", "") if isinstance(item, dict) else ""
        if not isinstance(spot, dict):
            assets.append({"symbol": symbol, "error": "Spot data unavailable"})
            continue
        signal_close = spot.get("signal_close")
        ma20, ma50 = spot.get("ma20"), spot.get("ma50")
        if signal_close is None:
            assets.append({"symbol": symbol, "error": "Closed 4H signal_close unavailable"})
            continue
        assets.append({
            "symbol": symbol, "price": spot.get("close"), "signalClose": signal_close,
            "ma20": ma20, "ma50": ma50, "ma100": spot.get("ma100"), "ma200": spot.get("ma200"),
            "rsi14": spot.get("rsi"), "last4hVolumeRatio": spot.get("vol_ratio"),
            "aboveMA20": ma20 is not None and signal_close > ma20,
            "aboveMA50": ma50 is not None and signal_close > ma50,
            "provider": spot.get("provider"),
        })
    return assets


def openai_comment(api_key, payload):
    return rule_comment(payload), 'Автоматичний аналіз'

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
        if rv is not None: lines.append('RSI BTC: {:.1f}'.format(rv)+(' — перекупленість.' if rv>=70 else ' — перепроданість.' if rv<=30 else ' — нейтральна зона.'))
        vr=btc.get('last4hVolumeRatio')
        if vr is not None: lines.append('Обсяг останньої 4H-свічки: {:.2f}x від середнього за 20 свічок.'.format(vr))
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
    lines+=['','ВИСНОВОК']
    if btc and alts and btc['aboveMA20'] and btc['aboveMA50'] and up>down: lines.append('Технічна картина схиляється до позитивної; потрібне підтвердження обсягами.')
    elif btc and not btc['aboveMA20'] and not btc['aboveMA50'] and down>=up: lines.append('Технічна картина слабка; ризик тиску на альткоїни підвищений.')
    else: lines.append('Картина змішана. Не роби висновок лише за одним індикатором.')
    lines.append('Це автоматичний коментар за правилами, не справжній ШІ та не торговий сигнал.')
    return '\n'.join(lines)

def main():
    cached_count = load_translation_cache()
    print("Loaded cached news translations:", cached_count)
    now=datetime.datetime.now(datetime.timezone.utc)
    # All market price/technical data comes from the CoinMarketCap scanner artifact.
    assets=[]
    # Prefer the same multi-source 4H scan used by the detailed report.
    try:
        with open("scanner-data.json",encoding="utf-8") as scan_file:
            scan=json.load(scan_file)
        scan_age = scanner_data_age_seconds(scan, now)
        if scan_age > 15 * 60:
            raise ValueError(f"scanner-data.json is stale ({scan_age:.0f}s); refusing stale AI commentary")
        scan_assets = scanner_assets_from_payload(scan)
        if scan_assets:
            assets = scan_assets
            print("Using fresh scanner snapshot and closed 4H signal_close for market commentary")
    except Exception as e:
        print("Scanner data not available; using direct market snapshot:",str(e)[:120],file=sys.stderr)
    # Fear & Greed is provided by Alternative.me (separate from CoinMarketCap).
    fear=None
    try:
        fg=get_json("https://api.alternative.me/fng/?limit=2")
        raw=fg.get("data",[])
        fear=[{"value":int(x["value"]),
               "classification":x.get("value_classification","Unknown"),
               "timestamp":int(x["timestamp"])} for x in raw if x.get("value") is not None]
        if not fear:
            raise RuntimeError("API returned no index values")
        print("Fear & Greed index loaded from Alternative.me:",fear[0]["value"])
    except Exception as e:
        print("Fear & Greed warning:",str(e)[:160],file=sys.stderr)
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
                         "volumeChange24hPct":usd.get("total_volume_24h_yesterday_percentage_change"),
                         "btcDominancePct":d.get("btc_dominance"),
                         "ethDominancePct":d.get("eth_dominance"),
                         "activeCryptocurrencies":d.get("active_cryptocurrencies"),
                         "provider":"CoinMarketCap"}
            print("Global market metrics loaded from CoinMarketCap")
        except Exception as e:
            print("CoinMarketCap warning; trying public fallback:",str(e)[:160],file=sys.stderr)
    # CoinGecko public global endpoint is a fallback if CMC is missing or incomplete.
    cmc_volume_available = bool(global_data.get("totalVolume24hUsd"))
    if (not global_data.get("totalVolume24hUsd")
            or not global_data.get("totalMarketCapUsd")
            or global_data.get("marketCapChange24hPct") is None
            or global_data.get("btcDominancePct") is None):
        try:
            cg=get_json("https://api.coingecko.com/api/v3/global")
            cgdata=cg.get("data",{})
            cgcap=(cgdata.get("total_market_cap") or {}).get("usd")
            cgvol=(cgdata.get("total_volume") or {}).get("usd")
            cgchange=cgdata.get("market_cap_change_percentage_24h")
            cgdom=cgdata.get("market_cap_percentage") or {}
            if cgcap is not None and global_data.get("totalMarketCapUsd") is None: global_data["totalMarketCapUsd"]=cgcap
            if cgvol is not None and global_data.get("totalVolume24hUsd") is None: global_data["totalVolume24hUsd"]=cgvol
            if cgchange is not None and global_data.get("marketCapChange24hPct") is None: global_data["marketCapChange24hPct"]=cgchange
            if cgdom.get("btc") is not None and global_data.get("btcDominancePct") is None: global_data["btcDominancePct"]=cgdom["btc"]
            if cgdom.get("eth") is not None and global_data.get("ethDominancePct") is None: global_data["ethDominancePct"]=cgdom["eth"]
            if cgcap is not None or cgvol is not None:
                global_data["provider"] = "CoinMarketCap + CoinGecko" if global_data.get("provider") else "CoinGecko · резерв"
                global_data["volumeProvider"] = "CoinMarketCap" if cmc_volume_available else "CoinGecko"
                print("Global market metrics loaded from CoinGecko fallback")
        except Exception as e:
            print("CoinGecko global fallback warning:",str(e)[:160],file=sys.stderr)
    print("Global metrics availability:",
          "market_cap=" + ("yes" if global_data.get("totalMarketCapUsd") is not None else "no"),
          "volume24h=" + ("yes" if global_data.get("totalVolume24hUsd") is not None else "no"),
          "btc_dominance=" + ("yes" if global_data.get("btcDominancePct") is not None else "no"),
          "eth_dominance=" + ("yes" if global_data.get("ethDominancePct") is not None else "no"))
    news=[]
    news += rss_news("https://www.coindesk.com/arc/outboundfeeds/rss/","CoinDesk",8)
    news += rss_news("https://cointelegraph.com/rss","Cointelegraph",8)
    # Deduplicate syndicated stories by canonical URL and normalized headline.
    def canonical_url(value):
        try:
            u=urllib.parse.urlsplit(value)
            host=(u.netloc or "").lower().removeprefix("www.")
            path=re.sub(r"/+$","",u.path)
            path=re.sub(r"/amp$","",path,flags=re.I)
            return host+path
        except Exception:
            return (value or "").split("?")[0].split("#")[0].lower()
    def headline_key(value):
        value=clean_headline(value).lower()
        value=re.sub(r"[^a-zа-яіїєґ0-9]+"," ",value,flags=re.I)
        return re.sub(r"\s+"," ",value).strip()
    def near_duplicate(a,b):
        if not a or not b: return False
        if a==b: return True
        if difflib.SequenceMatcher(None,a,b).ratio()>=0.76: return True
        wa=set(a.split()); wb=set(b.split())
        return len(wa & wb)/max(1,len(wa | wb))>=0.68
    unique=[]; seen_urls=set(); seen_titles=[]
    for n in news:
        url_key=canonical_url(n.get("url",""))
        title_key=headline_key(n.get("originalTitle") or n.get("title",""))
        if not title_key or (url_key and url_key in seen_urls):
            continue
        if any(near_duplicate(title_key,old) for old in seen_titles):
            continue
        if url_key: seen_urls.add(url_key)
        seen_titles.append(title_key)
        n["title"]=clean_headline(n.get("title",""))
        unique.append(n)
    def news_date(item):
        try:
            dt=email.utils.parsedate_to_datetime(item.get("published",""))
            if dt.tzinfo is None: dt=dt.replace(tzinfo=datetime.timezone.utc)
            return dt.timestamp()
        except Exception:
            return 0
    unique.sort(key=news_date,reverse=True)
    unique=unique[:10]
    # Translate headlines to Ukrainian; retain clean source headline and URL.
    for item in unique:
        original=clean_headline(item.get("title",""))
        item["originalTitle"]=original
        item["title"]=translate_to_ukrainian(original)
        item["titleLanguage"]="uk" if item["title"] != original else "original"
    try:
        save_translation_cache()
    except Exception as error:
        print("Could not save news translation cache:", str(error)[:120], file=sys.stderr)
    payload={"generatedAt":now.isoformat(),"fearGreed":fear,"global":global_data,"assets":assets,"news":unique}
    comment,model=openai_comment('',payload)
    ai_status = "healthy" if isinstance(comment, str) and comment.strip() else "unavailable"
    news_status = "healthy" if unique else "unavailable"
    health_status = "healthy" if ai_status == "healthy" and news_status == "healthy" else ("unavailable" if ai_status == "unavailable" and news_status == "unavailable" else "partial")
    output={"generatedAt":now.isoformat(),"model":model,"commentary":comment,
            "fearGreed":fear,"global":global_data,"news":unique,
            "assetSummary":assets,
            "health":{"status":health_status,"ai_status":ai_status,"news_status":news_status,
                      "news_count":len(unique),"expected_news":10}}
    with open("ai-market.json","w",encoding="utf-8") as f: json.dump(output,f,ensure_ascii=False,indent=2)
    print("Wrote ai-market.json with",len(unique),"news items using",model)

if __name__=="__main__":
    try: main()
    except Exception as e:
        print("AI market brief failed:",str(e),file=sys.stderr); sys.exit(1)
