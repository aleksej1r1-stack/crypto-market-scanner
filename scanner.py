#!/usr/bin/env python3
"""Read-only multi-source crypto scanner: Binance Spot/Futures + CMC global metrics."""
import concurrent.futures, json, os, re, sys, time, urllib.parse, urllib.request, urllib.error
from security_utils import redact_secrets
from strategy_a import calculate_strategy_a_state
from swing_donchian import calculate_swing_state
from scalping_donchian import calculate_scalping_state, SCALPING_SYMBOLS
from strategy_statistics import build_strategy_statistics
from signal_history import update_signal_history
from market_overview import build_market_overview
from datetime import datetime, timezone

COINS=["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","APE"]
BASE="https://data-api.binance.vision"
FUTURES="https://fapi.binance.com"
# Canonical CoinMarketCap IDs verified against live CMC map + quote responses.
# These tracked tickers have unrelated active assets sharing the same symbol.
CMC_CANONICAL_IDS={"BTC":1,"ETH":1027,"SOL":5426,"ZEC":1437,"APE":18876}

def request_json(url, timeout=20, retries=3):
    """Fetch JSON with bounded retries for rate limits and transient network/server errors."""
    req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"CryptoMarketScanner/3.0"})
    last_error=None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req,timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail=redact_secrets(e.read().decode("utf-8",errors="replace"),limit=500)
            last_error=RuntimeError(f"HTTP {e.code}: {detail[:500]}")
            if e.code not in (408,425,429,500,502,503,504) or attempt+1>=retries:
                raise last_error from e
            retry_after=e.headers.get("Retry-After")
            try:
                delay=float(retry_after) if retry_after else 2**attempt
            except (TypeError,ValueError):
                delay=2**attempt
            time.sleep(min(max(delay,1),12))
        except (urllib.error.URLError,TimeoutError) as e:
            last_error=e
            if attempt+1>=retries:
                raise RuntimeError(redact_secrets(f"Network request failed after {retries} attempts: {e}")) from e
            time.sleep(2**attempt)
    raise RuntimeError(f"JSON request failed: {last_error}")

def binance_symbol(sym):
    return sym+"USDT"

def sma(values,n):
    return sum(values[-n:])/n if len(values)>=n else None

def rsi(values,n=14):
    """Wilder RSI, matching the chart's RSI(14) calculation."""
    if len(values)<n+1:return None
    changes=[values[i]-values[i-1] for i in range(1,len(values))]
    avg_gain=sum(max(x,0.0) for x in changes[:n])/n
    avg_loss=sum(max(-x,0.0) for x in changes[:n])/n
    for change in changes[n:]:
        avg_gain=(avg_gain*(n-1)+max(change,0.0))/n
        avg_loss=(avg_loss*(n-1)+max(-change,0.0))/n
    if avg_loss==0:return 100.0 if avg_gain else 50.0
    return 100-100/(1+avg_gain/avg_loss)

def pct(a,b):
    return (b/a-1)*100 if a else None


def atr(highs, lows, closes, n=14):
    """Wilder ATR from completed candles only."""
    if len(closes)<n or len(highs)!=len(closes) or len(lows)!=len(closes):return None
    true_ranges=[]
    for i,(high,low) in enumerate(zip(highs,lows)):
        if i==0:true_ranges.append(high-low)
        else:true_ranges.append(max(high-low,abs(high-closes[i-1]),abs(low-closes[i-1])))
    value=sum(true_ranges[:n])/n
    for current in true_ranges[n:]:
        value=(value*(n-1)+current)/n
    return value

def fetch_klines(symbol):
    params=urllib.parse.urlencode({"symbol":symbol,"interval":"4h","limit":500})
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

def fetch_period_flow(symbol):
    """Measure taker buy/sell quote volume from completed 1H candles."""
    params=urllib.parse.urlencode({"symbol":symbol,"interval":"1h","limit":48})
    rows=request_json(BASE+"/api/v3/klines?"+params)
    now_ms=int(time.time()*1000)
    rows=[r for r in rows if int(r[6])<=now_ms]
    if len(rows)<24: raise RuntimeError("Недостатньо закритих 1H-свічок")
    windows={}
    for label,count in (("1h",1),("4h",4),("24h",24)):
        part=rows[-count:]
        quote=sum(float(r[7]) for r in part)
        taker_buy=sum(float(r[10]) for r in part)
        taker_sell=max(0.0,quote-taker_buy)
        first=float(part[0][1]); last=float(part[-1][4])
        windows[label]={"buy_quote":taker_buy,"sell_quote":taker_sell,
            "buy_share_pct":(taker_buy/quote*100) if quote else None,
            "sell_share_pct":(taker_sell/quote*100) if quote else None,
            "quote_volume":quote,"price_change_pct":pct(first,last)}
    prev=rows[-25:-1]
    avg_hour=sum(float(r[7]) for r in prev)/len(prev) if prev else 0
    last_volume=float(rows[-1][7])
    volume_ratio=last_volume/avg_hour if avg_hour else None
    four=windows["4h"]
    hidden=(four["buy_share_pct"] is not None and four["buy_share_pct"]>=53
        and four["price_change_pct"] is not None and -1.5<=four["price_change_pct"]<=1.5
        and volume_ratio is not None and volume_ratio>=1.2)
    return {"provider":"Binance Spot 1H klines · taker buy/sell",
        "windows":windows,"last_hour_volume_ratio":volume_ratio,
        "hidden_accumulation":bool(hidden),
        "hidden_accumulation_note":"Перевага taker-покупок + ціна майже без змін + підвищений обсяг за останню годину." if hidden else None}

def normalize_timestamp(value):
    """Normalize exchange timestamps (seconds, milliseconds, or numeric strings) to ms."""
    if value is None or value == "": return None
    try:
        stamp=int(float(value))
        return stamp*1000 if stamp < 100000000000 else stamp
    except (TypeError,ValueError):
        return None

def _oi_history_changes(rows, source, value_fields, timestamp_fields):
    """Calculate changes against timestamp-matched hourly observations."""
    points=[]
    for row in rows or []:
        stamp=None
        for key in timestamp_fields:
            stamp=normalize_timestamp(row.get(key))
            if stamp is not None: break
        value=None
        for key in value_fields:
            try:
                candidate=float(row.get(key))
                if candidate>0:
                    value=candidate
                    break
            except (TypeError,ValueError):
                pass
        if stamp is not None and value is not None: points.append((stamp,value))
    dedup={}
    for stamp,value in points: dedup[stamp]=value
    points=sorted(dedup.items())
    if len(points)<2:return None
    latest_ts,latest_value=points[-1]
    now_ms=int(time.time()*1000)
    if latest_ts>now_ms+5*60*1000 or now_ms-latest_ts>2*60*60*1000:return None
    result={}
    for label,hours,tolerance in (("1h",1,20),("4h",4,25),("24h",24,35)):
        target=latest_ts-hours*3600000
        match=min(points[:-1],key=lambda p:abs(p[0]-target))
        result[label]=pct(match[1],latest_value) if abs(match[0]-target)<=tolerance*60000 and match[1]>0 else None
    if not any(result.get(k) is not None for k in ("1h","4h","24h")):return None
    result.update({"source":source,"unit":"base_coin","as_of":latest_ts,"latest_value":latest_value})
    return result


def fetch_oi_history(symbol):
    """Return OI changes from timestamp-aligned 1h observations; base-coin units."""
    errors=[]
    try:
        p=urllib.parse.urlencode({"symbol":symbol,"period":"1h","limit":25})
        rows=request_json(FUTURES+"/futures/data/openInterestHist?"+p,timeout=15)
        result=_oi_history_changes(rows,"Binance USD-M Futures",("sumOpenInterest",),("timestamp",))
        if result:return result
        errors.append("Binance OI history: insufficient, stale, or irregular hourly data")
    except Exception as e:errors.append("Binance: "+str(e)[:120])
    try:
        p=urllib.parse.urlencode({"category":"linear","symbol":symbol,"intervalTime":"1h","limit":25})
        d=request_json("https://api.bybit.com/v5/market/open-interest?"+p,timeout=12)
        rows=((d.get("result") or {}).get("list") or []) if isinstance(d,dict) else []
        result=_oi_history_changes(rows,"Bybit Linear Perpetual",("openInterest",),("timestamp",))
        if result:return result
        errors.append("Bybit OI history: insufficient, stale, or irregular hourly data")
    except Exception as e:errors.append("Bybit: "+str(e)[:120])
    try:
        p=urllib.parse.urlencode({"symbol":symbol,"period":"1h"})
        d=request_json("https://api.bitget.com/api/v3/market/open-interest-history?"+p,timeout=12)
        data=d.get("data",{}) if isinstance(d,dict) else {}
        rows=data.get("list",[]) if isinstance(data,dict) else (data if isinstance(data,list) else [])
        result=_oi_history_changes(rows,"Bitget USDT Futures",("openInterest",),("timestamp","ts"))
        if result:return result
        errors.append("Bitget OI history: insufficient, stale, or irregular hourly data")
    except Exception as e:errors.append("Bitget: "+str(e)[:120])
    try:
        base=symbol[:-4] if symbol.endswith("USDT") else symbol
        p=urllib.parse.urlencode({"instId":base+"-USDT-SWAP","period":"1H","limit":25})
        d=request_json("https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history?"+p,timeout=12)
        rows=d.get("data",[]) if isinstance(d,dict) and d.get("code")=="0" else []
        result=_oi_history_changes(rows,"OKX USDT Swap",("oiCcy","oi"),("ts",))
        if result:return result
        errors.append("OKX OI history: insufficient, stale, or irregular hourly data")
    except Exception as e:errors.append("OKX: "+str(e)[:120])
    return {"error":"; ".join(errors)[:300]}
def fetch_futures(symbol):
    """Read funding and OI from Binance first, then labelled public fallbacks."""
    result={"funding":None,"funding_status":"unavailable","funding_source":None,
        "funding_time":None,"next_funding_time":None,"funding_interval_hours":None,
        "oi":None,"oi_unit":"base_coin","oi_usd":None,"oi_change":fetch_oi_history(symbol)}
    params=urllib.parse.urlencode({"symbol":symbol}); funding_errors=[]
    # Binance: nextFundingTime is the next settlement; default interval is 8h.
    for host in ("https://fapi.binance.com","https://fapi1.binance.com","https://fapi2.binance.com","https://fapi3.binance.com"):
        try:
            d=request_json(host+"/fapi/v1/premiumIndex?"+params,timeout=12)
            if isinstance(d,dict) and d.get("lastFundingRate") is not None:
                interval_hours=None
                try:
                    info_rows=request_json(host+"/fapi/v1/fundingInfo",timeout=8)
                    if isinstance(info_rows,list):
                        adjusted=next((x for x in info_rows if x.get("symbol")==symbol),None)
                        interval_hours=float(adjusted.get("fundingIntervalHours",8)) if adjusted else 8.0
                except Exception:
                    interval_hours=None
                result.update({"funding":float(d["lastFundingRate"]),"funding_source":"Binance USD-M Futures",
                    "funding_status":"live","funding_time":normalize_timestamp(d.get("time")),
                    "next_funding_time":normalize_timestamp(d.get("nextFundingTime")),"funding_interval_hours":interval_hours})
                break
            if isinstance(d,dict) and d.get("code") is not None:funding_errors.append(str(d.get("msg") or d.get("code")))
        except Exception as e:funding_errors.append("Binance: "+str(e)[:150])
    # Bybit linear perpetual ticker.
    if result["funding"] is None:
        try:
            d=request_json("https://api.bybit.com/v5/market/tickers?"+urllib.parse.urlencode({"category":"linear","symbol":symbol}),timeout=12)
            rows=((d.get("result") or {}).get("list") or []) if isinstance(d,dict) else []
            if rows and rows[0].get("fundingRate") is not None:
                row=rows[0]; interval=row.get("fundingIntervalHour")
                result.update({"funding":float(row["fundingRate"]),"funding_source":"Bybit Linear Perpetual",
                    "funding_status":"fallback_live","next_funding_time":normalize_timestamp(row.get("nextFundingTime")),
                    "funding_interval_hours":float(interval) if interval not in (None,"") else None})
        except Exception as e:funding_errors.append("Bybit: "+str(e)[:150])
    # OKX fundingTime is the immediate upcoming settlement; nextFundingTime is the following one.
    if result["funding"] is None:
        try:
            base=symbol[:-4] if symbol.endswith("USDT") else symbol; inst_id=base+"-USDT-SWAP"
            d=request_json("https://www.okx.com/api/v5/public/funding-rate?"+urllib.parse.urlencode({"instId":inst_id}),timeout=7)
            rows=d.get("data",[]) if isinstance(d,dict) else []
            if isinstance(d,dict) and d.get("code")=="0" and rows and rows[0].get("fundingRate") is not None:
                row=rows[0]; rate=float(row["fundingRate"])
                if rate==rate and abs(rate)<1:
                    upcoming=normalize_timestamp(row.get("fundingTime")); following=normalize_timestamp(row.get("nextFundingTime"))
                    interval=(following-upcoming)/3600000 if upcoming and following and following>upcoming else None
                    result.update({"funding":rate,"funding_source":"OKX USDT Swap","funding_status":"fallback_live",
                        "funding_time":upcoming,"next_funding_time":upcoming,"funding_interval_hours":interval})
        except Exception as e:funding_errors.append("OKX: "+str(e)[:150])
    # Bitget funding includes the actual interval and next settlement timestamp.
    if result["funding"] is None:
        try:
            d=request_json("https://api.bitget.com/api/v2/mix/market/current-fund-rate?"+
                urllib.parse.urlencode({"symbol":symbol,"productType":"USDT-FUTURES"}),timeout=7)
            rows=d.get("data",[]) if isinstance(d,dict) else []
            if isinstance(d,dict) and d.get("code")=="00000" and rows and rows[0].get("fundingRate") is not None:
                row=rows[0]; rate=float(row["fundingRate"])
                if rate==rate and abs(rate)<1:
                    interval=row.get("fundingRateInterval")
                    result.update({"funding":rate,"funding_source":"Bitget USDT Futures","funding_status":"fallback_live",
                        "next_funding_time":normalize_timestamp(row.get("nextUpdate")),
                        "funding_interval_hours":float(interval) if interval not in (None,"") else None})
        except Exception as e:funding_errors.append("Bitget: "+str(e)[:150])
    if result["funding"] is None:
        result["funding_error"]="; ".join(funding_errors[-6:]) or "Публічні Futures API не повернули funding"
        result["funding_status"]="no_contract" if any("-1121" in e or "Invalid symbol" in e or "symbol not exist" in e.lower() for e in funding_errors) else "api_error"
    # Binance current OI (base-coin units).
    try:
        d=request_json(FUTURES+"/fapi/v1/openInterest?"+params,timeout=15)
        if d.get("openInterest") is not None:result["oi"]=float(d["openInterest"]); result["oi_source"]="Binance USD-M Futures"
    except Exception as e:result["oi_error"]="Binance: "+str(e)[:140]
    # Bybit ticker returns base OI and quote-currency value.
    if result["oi"] is None:
        try:
            d=request_json("https://api.bybit.com/v5/market/tickers?"+urllib.parse.urlencode({"category":"linear","symbol":symbol}),timeout=10)
            rows=((d.get("result") or {}).get("list") or []) if isinstance(d,dict) else []
            if rows and rows[0].get("openInterest") is not None:
                row=rows[0]; result["oi"]=float(row["openInterest"])
                result["oi_usd"]=float(row["openInterestValue"]) if row.get("openInterestValue") not in (None,"") else None
                result["oi_source"]="Bybit Linear Perpetual"; result.pop("oi_error",None)
        except Exception as e:result["oi_error"]=(result.get("oi_error","")+"; Bybit: "+str(e)[:120])[:240]
    # Bitget current OI v3 endpoint; documented in base-coin units.
    if result["oi"] is None:
        try:
            d=request_json("https://api.bitget.com/api/v3/market/open-interest?"+
                urllib.parse.urlencode({"symbol":symbol,"category":"USDT-FUTURES"}),timeout=10)
            data=d.get("data",{}) if isinstance(d,dict) else {}; rows=data.get("list",[]) if isinstance(data,dict) else []
            if isinstance(d,dict) and d.get("code")=="00000" and rows and rows[0].get("openInterest") is not None:
                result["oi"]=float(rows[0]["openInterest"]); result["oi_source"]="Bitget USDT Futures"; result.pop("oi_error",None)
            elif isinstance(d,dict):result["oi_error"]=(result.get("oi_error","")+"; Bitget: "+str(d.get("msg") or d.get("code") or "порожня відповідь"))[:240]
        except Exception as e:result["oi_error"]=(result.get("oi_error","")+"; Bitget: "+str(e)[:120])[:240]
    # Legacy Bitget endpoint fallback.
    if result["oi"] is None:
        try:
            d=request_json("https://api.bitget.com/api/v2/mix/market/open-interest?"+
                urllib.parse.urlencode({"symbol":symbol,"productType":"USDT-FUTURES"}),timeout=10)
            data=d.get("data",{}) if isinstance(d,dict) else {}; rows=data.get("openInterestList",[]) if isinstance(data,dict) else []
            if isinstance(d,dict) and d.get("code")=="00000" and rows and rows[0].get("size") is not None:
                result["oi"]=float(rows[0]["size"]); result["oi_source"]="Bitget USDT Futures"; result.pop("oi_error",None)
            elif isinstance(d,dict):result["oi_error"]=(result.get("oi_error","")+"; Bitget v2: "+str(d.get("msg") or d.get("code") or "порожня відповідь"))[:240]
        except Exception as e:result["oi_error"]=(result.get("oi_error","")+"; Bitget v2: "+str(e)[:120])[:240]
    # OKX current OI fallback; oiCcy is base currency and oiUsd is quote value when returned.
    if result["oi"] is None:
        try:
            base=symbol[:-4] if symbol.endswith("USDT") else symbol
            d=request_json("https://www.okx.com/api/v5/public/open-interest?"+
                urllib.parse.urlencode({"instType":"SWAP","instId":base+"-USDT-SWAP"}),timeout=10)
            rows=d.get("data",[]) if isinstance(d,dict) and d.get("code")=="0" else []
            if rows:
                row=rows[0]; value=row.get("oiCcy") or row.get("oi")
                if value is not None:
                    result["oi"]=float(value); result["oi_usd"]=float(row["oiUsd"]) if row.get("oiUsd") not in (None,"") else None
                    result["oi_source"]="OKX USDT Swap"; result.pop("oi_error",None)
        except Exception as e:result["oi_error"]=(result.get("oi_error","")+"; OKX: "+str(e)[:120])[:240]
    return result
def _cmc_unique_active_ids(map_rows, symbols, canonical_ids=None):
    """Resolve unique tickers, preferring verified canonical CMC IDs for known collisions."""
    requested={str(symbol).upper() for symbol in symbols if symbol}
    matches={symbol:[] for symbol in requested}
    for coin in map_rows or []:
        symbol=str(coin.get("symbol","")).upper()
        if symbol not in matches or coin.get("is_active") not in (1, True):
            continue
        coin_id=coin.get("id")
        if coin_id is not None:
            matches[symbol].append(int(coin_id))
    canonical_ids=canonical_ids or {}
    resolved={}
    for symbol,ids in matches.items():
        canonical=canonical_ids.get(symbol)
        if canonical is not None:
            if int(canonical) in ids:
                resolved[symbol]=int(canonical)
        elif len(ids)==1:
            resolved[symbol]=ids[0]
    return resolved


def fetch_cmc_market_data(symbols):
    """Fetch market metrics by unambiguous CMC asset ID; never choose the first ticker match."""
    key=os.environ.get("CMC_API_KEY","").strip()
    if not key:
        return {}
    unique=list(dict.fromkeys(str(x).upper() for x in symbols if x))
    if not unique:
        return {}
    headers={"X-CMC_PRO_API_KEY":key,"Accept":"application/json","User-Agent":"CryptoMarketScanner/3.0"}
    try:
        map_url="https://pro-api.coinmarketcap.com/v1/cryptocurrency/map?"+urllib.parse.urlencode(
            {"symbol":",".join(unique),"listing_status":"active","aux":"is_active"})
        map_req=urllib.request.Request(map_url,headers=headers)
        with urllib.request.urlopen(map_req,timeout=18) as response:
            mapping=json.loads(response.read().decode("utf-8"))
        ids_by_symbol=_cmc_unique_active_ids(mapping.get("data") or [],unique,CMC_CANONICAL_IDS)
        if not ids_by_symbol:
            return {}
        id_to_symbol={str(coin_id):symbol for symbol,coin_id in ids_by_symbol.items()}
        quote_url="https://pro-api.coinmarketcap.com/v2/cryptocurrency/quotes/latest?"+urllib.parse.urlencode(
            {"id":",".join(str(x) for x in ids_by_symbol.values()),"convert":"USD"})
        quote_req=urllib.request.Request(quote_url,headers=headers)
        with urllib.request.urlopen(quote_req,timeout=18) as response:
            payload=json.loads(response.read().decode("utf-8"))
        result={}
        for coin_id,coin_data in (payload.get("data") or {}).items():
            symbol=id_to_symbol.get(str(coin_id))
            coin=coin_data[0] if isinstance(coin_data,list) and coin_data else coin_data
            if not symbol or not isinstance(coin,dict):
                continue
            if int(coin.get("id") or 0)!=ids_by_symbol[symbol] or str(coin.get("symbol","")).upper()!=symbol:
                continue
            usd=((coin.get("quote") or {}).get("USD") or {})
            result[symbol]={"market_cap":usd.get("market_cap"),"volume_24h":usd.get("volume_24h"),"cmc_rank":coin.get("cmc_rank")}
        return result
    except Exception as e:
        print("CMC per-coin market data warning:",redact_secrets(e))
        return {}



# Exclude dollar-pegged and wrapped representations from directional whale rankings.
STABLE_OR_WRAPPED_SYMBOLS = {
    "USDT", "USDC", "DAI", "FDUSD", "USDE", "TUSD", "USDD", "PYUSD",
    "USDS", "USDP", "USD1", "BUSD", "USTC", "EURC", "EURT", "XAUT",
    "PAXG", "RLUSD", "USDC.E", "USDT.E", "USDBC", "USDCET", "USDE.E",
    "WBTC", "WETH", "STETH", "WSTETH", "RETH", "CBETH", "CBBTC",
    "BTCB", "RENBTC", "HBTC", "SBTC", "TBTC", "WEETH", "EBETH",
    "WBETH", "BETH", "METH", "WMATIC", "WAVAX", "WBNB", "WSOL",
}


def is_stable_or_wrapped_asset(coin):
    """Use CMC metadata where available, with a conservative symbol denylist fallback."""
    if not isinstance(coin, dict):
        return False
    symbol = str(coin.get("symbol") or "").upper()
    if symbol in STABLE_OR_WRAPPED_SYMBOLS:
        return True
    category = str(coin.get("category") or "").lower().replace("_", "-")
    if category in {"stablecoin", "wrapped-token", "wrapped-tokens", "wrapped-asset", "wrapped-assets"}:
        return True
    tags = coin.get("tags") or []
    for tag in tags:
        if isinstance(tag, dict):
            values = (tag.get("slug"), tag.get("name"))
        else:
            values = (tag,)
        for value in values:
            normalized = str(value or "").lower().replace("_", "-").replace(" ", "-")
            if normalized in {"stablecoin", "stable-coins", "wrapped-token", "wrapped-tokens", "wrapped-assets"}:
                return True
    return False


def recent_whale_rows(rows, now, *, window_seconds=6 * 60 * 60):
    """Return only parseable snapshots within the rolling window (allow 5m clock skew)."""
    cutoff = now.timestamp() - window_seconds
    latest_allowed = now.timestamp() + 5 * 60
    recent = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict):
            continue
        try:
            stamp = datetime.fromisoformat(str(row.get("time") or "").replace("Z", "+00:00"))
            if stamp.tzinfo is None:
                continue
            timestamp = stamp.timestamp()
        except (TypeError, ValueError, OverflowError):
            continue
        if cutoff <= timestamp <= latest_allowed:
            recent.append(row)
    return sorted(recent, key=lambda row: row["time"])


def latest_whale_snapshot_is_fresh(rows, now, *, max_age_seconds=90 * 60):
    """Require the newest valid snapshot to be within the allowed freshness window."""
    recent = recent_whale_rows(rows, now)
    if not recent:
        return False
    latest = datetime.fromisoformat(str(recent[-1].get("time") or "").replace("Z", "+00:00"))
    age = (now - latest).total_seconds()
    return 0 <= age <= max_age_seconds

def fetch_top100_flow():
    """Rank top 100 CMC assets; analyze Binance USDT spot trades where a pair exists."""
    key=os.environ.get("CMC_API_KEY","").strip()
    if not key:
        return {"source":"CoinMarketCap Top 100 + Binance Spot","updatedAt":datetime.now(timezone.utc).isoformat(),"assets":[],"error":"CMC_API_KEY не налаштований"}
    req=urllib.request.Request(
        "https://pro-api.coinmarketcap.com/v1/cryptocurrency/listings/latest?"+urllib.parse.urlencode({"start":1,"limit":100,"convert":"USD","sort":"market_cap","sort_dir":"desc"}),
        headers={"X-CMC_PRO_API_KEY":key,"Accept":"application/json","User-Agent":"CryptoMarketScanner/3.0"})
    try:
        with urllib.request.urlopen(req,timeout=25) as response:
            listing=json.loads(response.read().decode("utf-8"))
        coins=listing.get("data",[])
        exchange=request_json(BASE+"/api/v3/exchangeInfo",timeout=25)
        symbols={x["symbol"]:x for x in exchange.get("symbols",[]) if x.get("status")=="TRADING" and x.get("isSpotTradingAllowed") and x.get("quoteAsset")=="USDT"}
        tickers=request_json(BASE+"/api/v3/ticker/24hr",timeout=25)
        ticker_map={x["symbol"]:x for x in tickers}
    except Exception as e:
        return {"source":"CoinMarketCap Top 100 + Binance Spot","updatedAt":datetime.now(timezone.utc).isoformat(),"assets":[],"error":str(e)[:220]}
    candidates=[]
    results=[]
    seen=set()
    duplicate_symbols=[]
    stable_excluded=0
    for coin in coins:
        sym=str(coin.get("symbol","")).upper()
        if not sym: continue
        if is_stable_or_wrapped_asset(coin):
            stable_excluded+=1
            continue
        if sym in seen:
            duplicate_symbols.append(sym)
            continue
        seen.add(sym)
        pair=sym+"USDT"
        if pair not in symbols:
            results.append({"rank":coin.get("cmc_rank"),"name":coin.get("name"),"symbol":coin.get("symbol"),
                "pair":None,"accumulation_score":None,"error":"Немає відповідної Binance Spot USDT пари",
                "provider":"Binance Spot aggTrades"})
            continue
        candidates.append((coin,pair))
    def analyze(item):
        coin,pair=item
        try:
            rows=request_json(BASE+"/api/v3/aggTrades?"+urllib.parse.urlencode({"symbol":pair,"limit":1000}),timeout=18)
            buy=sell=large_buy=large_sell=0.0
            large_buy_count=large_sell_count=0
            large_trades=[]
            for row in rows:
                value=float(row["p"])*float(row["q"])
                is_sell=bool(row.get("m",False))
                if value>=25000:
                    large_trades.append({"id":str(row.get("a")),"time":int(row.get("T") or 0),
                        "quote":round(value,8),"side":"SELL" if is_sell else "BUY"})
                if is_sell:
                    sell+=value
                    if value>=25000: large_sell+=value; large_sell_count+=1
                else:
                    buy+=value
                    if value>=25000: large_buy+=value; large_buy_count+=1
            total=buy+sell
            if not rows or total<=0: raise RuntimeError("Немає даних угод")
            ticker=ticker_map.get(pair,{})
            try:
                period_flow=fetch_period_flow(pair)
            except Exception as period_error:
                period_flow={"error":str(period_error)[:140]}
            change=float(ticker.get("priceChangePercent",0))
            cvd_ratio=(buy-sell)/total
            large_total=large_buy+large_sell
            large_ratio=(large_buy-large_sell)/large_total if large_total else 0.0
            price_component=max(-1.0,min(1.0,change/5.0))
            score=max(0,min(100,round(50+30*cvd_ratio+15*large_ratio+5*price_component)))
            buy_score=score
            sell_score=100-score
            return {"rank":coin.get("cmc_rank"),"name":coin.get("name"),"symbol":coin.get("symbol"),"pair":pair,"period_flow":period_flow,
                "market_cap":(coin.get("quote",{}).get("USD",{}).get("market_cap")),
                "price":float(ticker.get("lastPrice",0)) or None,"change24":change,
                "volume24_quote":float(ticker.get("quoteVolume",0)),
                "buy_quote":buy,"sell_quote":sell,"cvd_quote":buy-sell,
                "buy_share_pct":buy/total*100,"sell_share_pct":sell/total*100,
                "large_buy_quote":large_buy,"large_sell_quote":large_sell,
                "large_buy_count":large_buy_count,"large_sell_count":large_sell_count,
                "large_trades":large_trades,
                "sample_trades":len(rows),"accumulation_score":buy_score,
                "buy_score":buy_score,"sell_score":sell_score,
                "whale_bias":"BUY" if buy_score>=60 else ("SELL" if sell_score>=60 else "NEUTRAL"),
                "provider":"Binance Spot aggTrades",
                "note":"Оцінка великих угод/потоку, не ідентифікація конкретних китів."}
        except Exception as e:
            return {"rank":coin.get("cmc_rank"),"name":coin.get("name"),"symbol":coin.get("symbol"),"pair":pair,
                "accumulation_score":None,"error":str(e)[:160],"provider":"Binance Spot aggTrades"}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for result in pool.map(analyze,candidates):
            results.append(result)
    results.sort(key=lambda x:(x.get("accumulation_score") is not None,x.get("accumulation_score") or -1),reverse=True)
    eligible=[x for x in results if x.get("buy_score") is not None and x.get("sample_trades",0)>=100]
    top_buy=sorted(eligible,key=lambda x:x["buy_score"],reverse=True)[:5]
    top_sell=sorted(eligible,key=lambda x:x["sell_score"],reverse=True)[:5]
    return {"source":"CoinMarketCap Top 100 + Binance Spot","updatedAt":datetime.now(timezone.utc).isoformat(),
        "ranked_count":len(coins),"scanned_assets":len(results),"supported_pairs":len(candidates),
        "stablecoins_excluded":stable_excluded,"duplicate_symbols_skipped":len(duplicate_symbols),
        "assets":results,"top10_buy":top_buy,"top10_sell":top_sell,
        "method":"TOP-100 CMC, Binance Spot aggTrades: до 1000 останніх угод на пару. Рейтинг BUY/SELL — проксі за CVD, дисбалансом великих угод ≥$25k та зміною ціни 24H. Мінімум 100 угод для рейтингу. Це не ончейн-ідентифікація китів; вікно вибірки залежить від ліквідності."}

def build_signals(assets, btc_change20):
    """Create 4H candidates from closed candles; use live price only for entry."""
    btc=next((a for a in assets if a.get("symbol")=="BTC"),None)
    if not btc:return []
    b=btc.get("spot") or {}
    if any(b.get(k) is None for k in ("close","signal_close","ma20","ma50")):return []
    btc_price=float(b["close"])
    btc_signal=float(b["signal_close"])
    btc_ma20=float(b["ma20"]);btc_ma50=float(b["ma50"])
    btc_bull=btc_signal>btc_ma20 and btc_signal>btc_ma50 and btc_price>btc_ma20 and btc_price>btc_ma50
    btc_bear=btc_signal<btc_ma20 and btc_signal<btc_ma50 and btc_price<btc_ma20 and btc_price<btc_ma50
    signals=[]
    weights=[20,20,15,20,15,10]
    for asset in assets:
        if asset.get("symbol")=="BTC":continue
        s=asset.get("spot") or {}
        required=("close","signal_close","ma20","ma50","rsi","vol_ratio","atr14")
        if any(s.get(k) is None for k in required):continue
        price=float(s["close"]);signal_price=float(s["signal_close"])
        ma20=float(s["ma20"]);ma50=float(s["ma50"])
        rsi_value=float(s["rsi"]);volume_ratio=float(s["vol_ratio"]);atr_value=float(s["atr14"])
        if min(price,signal_price,ma20,atr_value)<=0:continue
        drift=abs(price/signal_price-1)*100
        atr_pct=atr_value/signal_price*100
        max_drift=min(2.0,max(0.75,atr_pct*0.5))
        distance=(signal_price/ma20-1)*100
        relative=s.get("relative_btc_20")
        if relative is None:continue
        support=s.get("support");resistance=s.get("resistance")
        long_checks=[btc_bull,
            signal_price>ma20 and signal_price>ma50 and price>ma20 and price>ma50,
            50<=rsi_value<=68,volume_ratio>=1.2,
            float(relative)>0,distance<=2.5]
        long_score=sum(w for w,ok in zip(weights,long_checks) if ok)
        if distance<=3 and rsi_value<72 and long_score>=80:
            stops=[float(x)-0.25*atr_value for x in (support,ma50) if x is not None and 0<float(x)<price]
            stops.append(price-1.5*atr_value)
            stops=[x for x in stops if 0<x<price]
            if not stops:continue
            stop=max(stops)
            stop=min(stop,price-0.75*atr_value)
            risk=price-stop
            if resistance is not None and float(resistance)>price:
                target=float(resistance)-0.15*atr_value
            else:
                target=price+2*risk
            rr=(target-price)/risk if risk>0 else 0
            if target>price and rr>=1.5:
                signals.append({"symbol":asset["symbol"],"side":"LONG","score":long_score,
                    "entry":price,"signal_close":signal_price,"entry_drift_pct":drift,
                    "atr14":atr_value,"stop":stop,"target":target,"rr":rr,
                    "reason":"Кандидат за зваженою оцінкою 4H (80/100+): враховано BTC-контекст, MA20/50, RSI, обсяг, відносну силу та відстань від MA20."})
        short_checks=[btc_bear,
            signal_price<ma20 and signal_price<ma50 and price<ma20 and price<ma50,
            28<=rsi_value<=50,volume_ratio>=1.2,
            float(relative)<0,distance>=-3]
        short_score=sum(w for w,ok in zip(weights,short_checks) if ok)
        # Publish the authoritative Classic scores with the same JSON snapshot as the market data.
        s["classic_long_score"]=long_score
        s["classic_short_score"]=short_score
        if drift>max_drift:
            continue
        if distance>=-3 and rsi_value>25 and short_score>=80:
            stops=[float(x)+0.25*atr_value for x in (resistance,ma50) if x is not None and float(x)>price]
            stops.append(price+1.5*atr_value)
            stop=min(x for x in stops if x>price)
            stop=max(stop,price+0.75*atr_value)
            risk=stop-price
            if support is not None and float(support)<price:
                target=float(support)+0.15*atr_value
            else:
                target=price-2*risk
            rr=(price-target)/risk if risk>0 else 0
            if 0<target<price and rr>=1.5:
                signals.append({"symbol":asset["symbol"],"side":"SHORT","score":short_score,
                    "entry":price,"signal_close":signal_price,"entry_drift_pct":drift,
                    "atr14":atr_value,"stop":stop,"target":target,"rr":rr,
                    "reason":"Кандидат за зваженою оцінкою 4H (80/100+): враховано BTC-контекст, MA20/50, RSI, обсяг, відносну силу та відстань від MA20."})
    ranked=sorted(signals,key=lambda x:x["score"],reverse=True)
    longs=[x for x in ranked if x["side"]=="LONG"][:5]
    shorts=[x for x in ranked if x["side"]=="SHORT"][:5]
    return sorted(longs+shorts,key=lambda x:x["score"],reverse=True)

def notify_telegram(signals):
    """Send only newly appeared candidates; keep deduplication state in the repo."""
    token=os.environ.get("TELEGRAM_BOT_TOKEN","").strip()
    chat_id=os.environ.get("TELEGRAM_CHAT_ID","").strip()
    if not token or not chat_id:
        print("Telegram alerts disabled: add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID secrets to enable.")
        return
    state_path="signal-state.json"
    try:
        with open(state_path,encoding="utf-8") as f:
            previous=json.load(f)
        if not isinstance(previous,dict):previous={}
    except Exception:
        previous={}
    active={}
    for signal in signals:
        key=signal["symbol"]+":"+signal["side"]
        if key in previous:
            active[key]=previous[key]
            continue
        arrow="🟢" if signal["side"]=="LONG" else "🔴"
        message=(f"{arrow} НОВИЙ {signal['side']} КАНДИДАТ · {signal['symbol']}/USDT\\n"
            f"Оцінка: {signal['score']}/100 · R/R: {signal['rr']:.2f}R\\n"
            f"Вхід: {signal['entry']:.8g}\\nStop Loss: {signal['stop']:.8g}\\n"
            f"Take Profit: {signal['target']:.8g}\\n{signal['reason']}\\n"
            "Це автоматичний технічний сигнал, не гарантія результату.")
        payload=json.dumps({"chat_id":chat_id,"text":message,"disable_web_page_preview":True}).encode("utf-8")
        request=urllib.request.Request("https://api.telegram.org/bot"+token+"/sendMessage",data=payload,
            headers={"Content-Type":"application/json","Accept":"application/json"})
        try:
            with urllib.request.urlopen(request,timeout=15) as response:
                result=json.loads(response.read().decode("utf-8"))
            if result.get("ok"):
                active[key]={"first_seen":datetime.now(timezone.utc).isoformat(),"score":signal["score"]}
                print("Telegram alert sent:",signal["symbol"],signal["side"])
            else:
                print("Telegram alert was not accepted for",signal["symbol"])
        except urllib.error.HTTPError as e:
            print("Telegram API HTTP error:",e.code)
        except Exception as e:
            print("Telegram alert warning:",type(e).__name__)
    with open(state_path,"w",encoding="utf-8") as f:
        json.dump(active,f,ensure_ascii=False,indent=2)

def update_whale_history(flow):
    """Persist hourly snapshots and score whale-like flow using independent evidence."""
    path = "whale-history.json"
    try:
        with open(path, encoding="utf-8") as f:
            history = json.load(f)
        if not isinstance(history, dict):
            history = {}
    except Exception:
        history = {}
    now = datetime.now(timezone.utc)
    stamp = now.isoformat()
    current_symbols = {str(asset.get("symbol") or "").upper() for asset in flow.get("assets", [])
                       if isinstance(asset, dict) and asset.get("symbol")}
    for asset in flow.get("assets", []):
        sym = str(asset.get("symbol") or "").upper()
        if not sym or asset.get("buy_score") is None or int(asset.get("sample_trades") or 0) < 100:
            continue
        period = asset.get("period_flow") or {}
        windows = period.get("windows") or {}
        w1, w4, w24 = windows.get("1h") or {}, windows.get("4h") or {}, windows.get("24h") or {}
        rows = history.setdefault(sym, [])
        sample = {
            "time": stamp, "buy_score": asset.get("buy_score"), "sell_score": asset.get("sell_score"),
            "buy_share_pct": asset.get("buy_share_pct"), "sell_share_pct": asset.get("sell_share_pct"),
            "large_buy_quote": asset.get("large_buy_quote"), "large_sell_quote": asset.get("large_sell_quote"),
            "large_buy_count": asset.get("large_buy_count"), "large_sell_count": asset.get("large_sell_count"),
            "large_trades": asset.get("large_trades") or [],
            "sample_trades": asset.get("sample_trades"), "price": asset.get("price"), "change24": asset.get("change24"),
            "buy_share_1h": w1.get("buy_share_pct"), "buy_share_4h": w4.get("buy_share_pct"),
            "buy_share_24h": w24.get("buy_share_pct"), "price_change_1h": w1.get("price_change_pct"),
            "price_change_4h": w4.get("price_change_pct"), "price_change_24h": w24.get("price_change_pct"),
            "volume_ratio_1h": period.get("last_hour_volume_ratio"),
            "quote_volume_1h": w1.get("quote_volume"), "quote_volume_4h": w4.get("quote_volume"),
            "quote_volume_24h": w24.get("quote_volume")
        }
        hour = now.strftime("%Y-%m-%dT%H")
        if rows and str(rows[-1].get("time", ""))[:13] == hour:
            previous_trades = rows[-1].get("large_trades") or []
            merged_trades = {str(t.get("id")): t for t in previous_trades if t.get("id") not in (None, "None")}
            for trade in sample["large_trades"]:
                if trade.get("id") not in (None, "None"):
                    merged_trades[str(trade["id"])] = trade
            cutoff_ms = int(now.timestamp() * 1000) - 6 * 60 * 60 * 1000
            sample["large_trades"] = [t for t in merged_trades.values() if int(t.get("time") or 0) >= cutoff_ms]
            rows[-1] = sample
        else:
            rows.append(sample)
        history[sym] = rows[-72:]

    def number(row, key):
        try:
            value = float(row.get(key))
            return value if value == value and abs(value) != float("inf") else None
        except (TypeError, ValueError):
            return None

    def clamp(value):
        return max(0.0, min(1.0, value))

    signals = []
    for sym, rows in history.items():
        # A historical symbol must still belong to the current CMC TOP-100 scan.
        if sym not in current_symbols:
            continue
        recent_window = recent_whale_rows(rows, now)
        # Do not publish stale symbols; the latest sample must be no older than 90 minutes.
        if not latest_whale_snapshot_is_fresh(rows, now):
            continue
        recent = [row for row in recent_window[-6:] if number(row, "buy_score") is not None]
        if not recent:
            continue
        latest = recent[-1]
        avg_buy_share = sum(number(row, "buy_share_pct") or 50 for row in recent) / len(recent)
        avg_sell_share = 100 - avg_buy_share
        # Deduplicate Binance aggregate-trade IDs across hourly snapshots.
        # These are observed records from polling samples, not guaranteed full 6h coverage.
        cutoff_ms = int(now.timestamp() * 1000) - 6 * 60 * 60 * 1000
        recent_rows = [row for row in recent_window if row.get("large_trades") is not None]
        unique_large_trades = {}
        for row in recent_rows:
            for trade in row.get("large_trades") or []:
                trade_id = trade.get("id")
                trade_time = int(trade.get("time") or 0)
                if trade_id not in (None, "None") and trade_time >= cutoff_ms:
                    unique_large_trades[str(trade_id)] = trade
        observed_hours = sorted({str(row.get("time", ""))[:13] for row in recent_rows})
        coverage_hours = len(observed_hours)
        coverage_status = "complete" if coverage_hours >= 5 else ("partial" if coverage_hours >= 2 else "insufficient")
        large_buy = sum(float(t.get("quote") or 0) for t in unique_large_trades.values() if t.get("side") == "BUY")
        large_sell = sum(float(t.get("quote") or 0) for t in unique_large_trades.values() if t.get("side") == "SELL")
        large_total = large_buy + large_sell
        large_buy_count = sum(1 for t in unique_large_trades.values() if t.get("side") == "BUY")
        large_sell_count = sum(1 for t in unique_large_trades.values() if t.get("side") == "SELL")
        large_count = large_buy_count + large_sell_count
        large_buy_ratio = large_buy / large_total if large_total else None

        def side_metrics(is_buy):
            share_key = "buy_share_pct" if is_buy else "sell_share_pct"
            score_key = "buy_score" if is_buy else "sell_score"
            avg_share = avg_buy_share if is_buy else avg_sell_share
            p1, p4, p24 = (number(latest, key) for key in ("buy_share_1h", "buy_share_4h", "buy_share_24h"))
            if not is_buy:
                p1 = None if p1 is None else 100 - p1
                p4 = None if p4 is None else 100 - p4
                p24 = None if p24 is None else 100 - p24
            def side_period(row):
                value = number(row, "buy_share_4h")
                return None if value is None else (value if is_buy else 100 - value)
            hits = sum(1 for row in recent if (number(row, score_key) or 0) >= 60
                and (number(row, share_key) or 50) >= 53 and (side_period(row) or 0) >= 51)
            persistence = round(hits / 6 * 20)
            pressure = round(clamp((avg_share - 50) / 15) * 15 + clamp(((p4 if p4 is not None else 50) - 50) / 15) * 10)
            large_ratio = large_buy_ratio if is_buy else (None if large_buy_ratio is None else 1 - large_buy_ratio)
            large_points = round(clamp(((large_ratio or 0.5) - 0.5) / 0.25) * 20) if large_count else 0
            window_points = sum(5 for value in (p1, p4, p24) if value is not None and value >= 53)
            volume_ratio = number(latest, "volume_ratio_1h")
            volume_points = 10 if volume_ratio is not None and volume_ratio >= 1.5 else 6 if volume_ratio is not None and volume_ratio >= 1 else 3 if volume_ratio is not None and volume_ratio >= 0.75 else 0
            price4 = number(latest, "price_change_4h")
            price_aligned = price4 is not None and (price4 > 0.3 if is_buy else price4 < -0.3)
            price_flat = price4 is not None and abs(price4) <= 0.5 and volume_ratio is not None and volume_ratio >= 1.2
            price_points = 10 if price_aligned else 6 if price_flat and avg_share >= 55 else 0
            parts = [
                {"label": "Стійкість за 6 годин", "points": persistence, "max": 20, "reason": f"{hits} із {len(recent)} доступних свіжих погодинних знімків підтверджують цей бік потоку"},
                {"label": "Перевага taker-потоку", "points": pressure, "max": 25, "reason": f"Середня частка {avg_share:.1f}% · 4H зараз {p4:.1f}%" if p4 is not None else f"Середня частка {avg_share:.1f}% · 4H недоступний"},
                {"label": "Унікальні агреговані угоди ≥ $25k", "points": large_points, "max": 20, "reason": f"У вибірках за 6 год: покупки ${large_buy:,.0f} · продажі ${large_sell:,.0f} · {large_count} унікальних записів; покриття періоду не гарантоване"},
                {"label": "Узгодженість 1H / 4H / 24H", "points": window_points, "max": 15, "reason": "Періоди: " + " · ".join(f"{label} {value:.1f}%" if value is not None else f"{label} н/д" for label, value in (("1H", p1), ("4H", p4), ("24H", p24)))},
                {"label": "Підтвердження обсягом", "points": volume_points, "max": 10, "reason": f"Остання 1H: {volume_ratio:.2f}× від середньої" if volume_ratio is not None else "Обсяг 1H недоступний"},
                {"label": "Реакція ціни за 4H", "points": price_points, "max": 10, "reason": f"Зміна ціни 4H {price4:+.2f}%" if price4 is not None else "Зміна ціни 4H недоступна"}
            ]
            score = sum(part["points"] for part in parts)
            coverage_fields = [len(recent) >= 4, p1 is not None, p4 is not None, p24 is not None, large_count > 0, volume_ratio is not None, price4 is not None]
            coverage = round(sum(coverage_fields) / len(coverage_fields) * 100)
            return {"score": score, "hits": hits, "avg_share": avg_share, "p1": p1, "p4": p4, "p24": p24,
                "price4": price4, "price24": number(latest, "price_change_24h"), "volume_ratio": volume_ratio,
                "large_ratio": large_ratio, "large_count": large_count, "parts": parts, "coverage": coverage,
                "absorption": bool(price_flat and avg_share >= 55 and volume_ratio is not None and volume_ratio >= 1.2)}

        buy, sell = side_metrics(True), side_metrics(False)
        is_buy = buy["score"] >= sell["score"]
        chosen = buy if is_buy else sell
        if chosen["score"] < 42:
            continue
        status = "BUYING" if is_buy else "SELLING"
        current_share, price4 = chosen["p4"], chosen["price4"]
        large_confirm = chosen["large_ratio"] is not None and chosen["large_ratio"] >= 0.52
        if is_buy:
            sustained = chosen["hits"] >= 4 and chosen["avg_share"] >= 53 and current_share is not None and current_share >= 52 and large_confirm and (price4 is None or price4 > -0.8)
        else:
            sustained = chosen["hits"] >= 4 and chosen["avg_share"] >= 53 and current_share is not None and current_share >= 52 and large_confirm and (price4 is None or price4 < 0.8)
        if sustained and chosen["score"] >= 65:
            status = "ACCUMULATION" if is_buy else "DISTRIBUTION"
        warning = None
        if chosen["absorption"]:
            warning = "Можливе поглинання: сильний потік, але ціна майже не рухається. Це не доказ накопичення."
        elif chosen["p4"] is not None and price4 is not None:
            if (is_buy and chosen["p4"] >= 53 and price4 < -0.8) or (not is_buy and chosen["p4"] >= 53 and price4 > 0.8):
                warning = "Розбіжність потоку й ціни: великий зустрічний попит/пропозиція може поглинати агресивні угоди."
        signals.append({
            "symbol": sym, "status": status, "side": "BUY" if is_buy else "SELL", "score": chosen["score"],
            "confidence": chosen["coverage"], "samples": len(recent), "hits": chosen["hits"],
            "buy_share_pct": round(avg_buy_share, 1), "sell_share_pct": round(avg_sell_share, 1),
            "large_buy_quote": number(latest, "large_buy_quote") or 0, "large_sell_quote": number(latest, "large_sell_quote") or 0,
            "large_buy_count": int(number(latest, "large_buy_count") or 0), "large_sell_count": int(number(latest, "large_sell_count") or 0),
            "large_buy_6h": round(large_buy, 2), "large_sell_6h": round(large_sell, 2), "large_count_6h": large_count,
            "large_trade_coverage": coverage_status, "large_trade_hours": coverage_hours,
            "sample_trades": int(number(latest, "sample_trades") or 0),
            "side_share_1h": chosen["p1"], "side_share_4h": chosen["p4"], "side_share_24h": chosen["p24"],
            "price_change_4h": chosen["price4"], "price_change_24h": chosen["price24"],
            "volume_ratio_1h": chosen["volume_ratio"], "warning": warning, "points": chosen["parts"], "last_seen": latest.get("time")
        })
    with open(path, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, separators=(",", ":"))
    order = {"ACCUMULATION": 0, "DISTRIBUTION": 1, "BUYING": 2, "SELLING": 3}
    signals.sort(key=lambda item: (-item.get("score", 0), order.get(item.get("status"), 9)))
    flow["whale_activity"] = signals[:12]
    flow["history_updatedAt"] = stamp
    flow["whale_method"] = "Оцінка за погодинною історією Binance Spot aggTrades, унікальними записами великих агрегованих угод ≥$25k (ID дедупліковані між опитуваннями), taker-потоком 1H/4H/24H, обсягом і реакцією ціни. Вибірка великих угод може не покривати весь 6H період; це не ідентифікація гаманців і не доказ власника."
    return flow


def build_data_health(assets, top100_flow, market_data, scanner_errors=None):
    """Summarize independent feed health and surface partial failures in the published JSON."""
    assets = assets if isinstance(assets, list) else []
    scanner_errors = list(scanner_errors or [])
    total = len(assets)
    spot_ok = sum(1 for item in assets if (item.get("spot") or {}).get("close") is not None)
    futures_ok = sum(1 for item in assets if isinstance(item.get("futures"), dict) and any(
        item["futures"].get(key) is not None for key in ("funding", "oi")))
    flow_assets = (top100_flow or {}).get("assets") or []
    flow_errors = [item for item in flow_assets if isinstance(item, dict) and item.get("error")]
    cmc_ok = sum(1 for value in (market_data or {}).values() if isinstance(value, dict) and any(
        value.get(key) is not None for key in ("market_cap", "volume_24h", "price")))

    def status(available, expected):
        if expected == 0 or available == 0:
            return "unavailable"
        return "healthy" if available == expected else "partial"

    blocks = {
        "spot": {"status": status(spot_ok, total), "available": spot_ok, "expected": total},
        "futures": {"status": status(futures_ok, total), "available": futures_ok, "expected": total},
        "top100": {"status": "error" if (top100_flow or {}).get("error") else status(len(flow_assets) - len(flow_errors), len(flow_assets)),
                   "available": len(flow_assets) - len(flow_errors), "expected": len(flow_assets), "errors": len(flow_errors)},
        "cmc": {"status": status(cmc_ok, total), "available": cmc_ok, "expected": total},
        "ai_news": {"status": "unknown", "note": "AI/news feed is published separately in ai-market.json and is not part of the scanner process."},
    }
    errors = list(scanner_errors)
    if spot_ok < total:
        errors.append(f"Spot: {total - spot_ok}/{total} assets unavailable")
    if futures_ok < total:
        errors.append(f"Futures: {total - futures_ok}/{total} assets without funding/OI")
    if flow_errors:
        errors.append(f"TOP-100: {len(flow_errors)}/{len(flow_assets)} assets returned errors")
    if (top100_flow or {}).get("error"):
        errors.append("TOP-100: " + str(top100_flow["error"])[:180])
    if cmc_ok < total:
        errors.append(f"CMC: {total - cmc_ok}/{total} assets without market metrics")
    return {"status": "healthy" if not errors else "partial", "blocks": blocks, "errors": errors}

def fetch_strategy_a_history(symbol, interval, lookback_days):
    """Fetch paginated, closed Binance candles for Strategy A reconstruction."""
    now_ms=int(time.time()*1000)
    start_ms=now_ms-lookback_days*24*60*60*1000
    rows=[]
    while start_ms<now_ms:
        params=urllib.parse.urlencode({"symbol":symbol,"interval":interval,"limit":1000,"startTime":start_ms,"endTime":now_ms})
        batch=request_json(BASE+"/api/v3/klines?"+params)
        if not isinstance(batch,list) or not batch:
            break
        rows.extend(row for row in batch if int(row[6])<=now_ms)
        last_open=int(batch[-1][0])
        next_start=last_open+1
        if next_start<=start_ms or len(batch)<1000:
            break
        start_ms=next_start
    unique={int(row[0]):row for row in rows}
    return [{"open_time":int(row[0]),"close_time":int(row[6]),"open":float(row[1]),
        "high":float(row[2]),"low":float(row[3]),"close":float(row[4])}
        for _,row in sorted(unique.items()) if int(row[6])<=now_ms]


def fetch_strategy_a_history_for_asset(asset):
    """Fetch Strategy A history without deciding state at a per-symbol timestamp."""
    symbol=asset["symbol"]
    try:
        pair=binance_symbol(symbol)
        four_hour=fetch_strategy_a_history(pair,"4h",5*365+2)
        daily=fetch_strategy_a_history(pair,"1d",6*365)
        return {"symbol":symbol,"four_hour":four_hour,"daily":daily,"error":None}
    except Exception as exc:
        return {"symbol":symbol,"four_hour":[],"daily":[],
            "error":redact_secrets(str(exc),limit=180)}


def calculate_strategy_a_for_asset(history, common_close_ms):
    """Calculate every symbol at one shared, latest-available 4H close."""
    symbol=history["symbol"]
    if history.get("error"):
        return {"symbol":symbol,"status":"NEUTRAL","available":False,
            "reason":"Дані Strategy A тимчасово недоступні: "+history["error"],
            "last_closed_at":None,"history_4h":0,"history_1d":0}
    four_hour=history.get("four_hour") or []
    daily=history.get("daily") or []
    result=calculate_strategy_a_state(four_hour,daily,now_ms=common_close_ms)
    if four_hour:
        result["history_4h_start_at"]=datetime.fromtimestamp(
            four_hour[0]["close_time"]/1000,timezone.utc).isoformat()
        result["history_4h_end_at"]=datetime.fromtimestamp(
            four_hour[-1]["close_time"]/1000,timezone.utc).isoformat()
    if daily:
        result["history_1d_start_at"]=datetime.fromtimestamp(
            daily[0]["close_time"]/1000,timezone.utc).isoformat()
        result["history_1d_end_at"]=datetime.fromtimestamp(
            daily[-1]["close_time"]/1000,timezone.utc).isoformat()
    for event in result.get("signal_history", []):
        event["time"] = datetime.fromtimestamp(event["time"]/1000,timezone.utc).isoformat()
    if result.get("last_closed_at")!=common_close_ms:
        result.update({"status":"NEUTRAL","available":False,
            "reason":"Немає закритої 4H-свічки для спільного часу розрахунку.",
            "explanation":None})
    if result.get("explanation") and result["explanation"].get("candle_close_time") is not None:
        result["explanation"]["candle_close_time"]=datetime.fromtimestamp(
            result["explanation"]["candle_close_time"]/1000,timezone.utc).isoformat()
    if result.get("last_closed_at"):
        result["last_closed_at"]=datetime.fromtimestamp(
            result["last_closed_at"]/1000,timezone.utc).isoformat()
    return {"symbol":symbol,**result}


def calculate_swing_for_asset(history, common_close_ms):
    """Calculate Donchian Swing independently from Classic and Strategy A."""
    symbol=history["symbol"]
    if history.get("error") or not history.get("daily"):
        return {"symbol":symbol,"status":"NEUTRAL","available":False,
            "reason":"Денні дані Binance Spot тимчасово недоступні.",
            "last_closed_at":None,"history_1d":0}
    daily=[row for row in history["daily"] if row["close_time"]<=common_close_ms]
    result=calculate_swing_state(daily,now_ms=common_close_ms)
    if daily:
        result["history_1d_start_at"]=datetime.fromtimestamp(
            daily[0]["close_time"]/1000,timezone.utc).isoformat()
        result["history_1d_end_at"]=datetime.fromtimestamp(
            daily[-1]["close_time"]/1000,timezone.utc).isoformat()
    for event in result.get("signal_history", []):
        event["time"] = datetime.fromtimestamp(event["time"]/1000,timezone.utc).isoformat()
    if result.get("last_closed_at")!=common_close_ms:
        result.update({"status":"NEUTRAL","available":False,
            "reason":"Немає денної закритої свічки для спільного часу розрахунку.",
            "explanation":None})
    if result.get("explanation") and result["explanation"].get("candle_close_time") is not None:
        result["explanation"]["candle_close_time"]=datetime.fromtimestamp(
            result["explanation"]["candle_close_time"]/1000,timezone.utc).isoformat()
    if result.get("last_closed_at"):
        result["last_closed_at"]=datetime.fromtimestamp(
            result["last_closed_at"]/1000,timezone.utc).isoformat()
    return {"symbol":symbol,**result}



SCALPING_LOOKBACK_DAYS=3*365+1


def fetch_scalping_history(symbol, lookback_days=SCALPING_LOOKBACK_DAYS):
    """Fetch complete, closed 30m OHLCV bars for BTC/ETH/SOL."""
    now_ms=int(time.time()*1000)
    start_ms=now_ms-lookback_days*24*60*60*1000
    rows=[]
    while start_ms<now_ms:
        params=urllib.parse.urlencode({"symbol":symbol,"interval":"30m","limit":1000,"startTime":start_ms,"endTime":now_ms})
        batch=request_json(BASE+"/api/v3/klines?"+params)
        if not isinstance(batch,list) or not batch: break
        rows.extend(row for row in batch if int(row[6])<=now_ms)
        next_start=int(batch[-1][0])+1
        if next_start<=start_ms or len(batch)<1000: break
        start_ms=next_start
    unique={int(row[0]):row for row in rows}
    return [{"open_time":int(row[0]),"close_time":int(row[6]),"open":float(row[1]),
        "high":float(row[2]),"low":float(row[3]),"close":float(row[4]),"volume":float(row[5])}
        for _,row in sorted(unique.items()) if int(row[6])<=now_ms]


def fetch_scalping_history_for_symbol(symbol):
    try:
        return {"symbol":symbol,"candles":fetch_scalping_history(binance_symbol(symbol)),"error":None}
    except Exception as exc:
        return {"symbol":symbol,"candles":[],"error":redact_secrets(str(exc),limit=180)}


def calculate_scalping_for_asset(history, four_hour, common_close_ms, current_price):
    symbol=history["symbol"]
    if history.get("error"):
        return {"symbol":symbol,"status":"NEUTRAL","available":False,
            "reason":"Дані Binance Spot 30m тимчасово недоступні.","last_closed_at":None,
            "history_30m":0,"history_4h":len(four_hour or []),"signal_price":None,
            "signal_time":None,"signal_type":None,"current_price":current_price,
            "breakout_level":None,"exit_level":None,"ma200_4h":None,
            "chart_candles":[],"signal_marker":None,"error":history["error"]}
    candles=[row for row in history.get("candles",[]) if row["close_time"]<=common_close_ms]
    four=[row for row in four_hour or [] if row["close_time"]<=common_close_ms]
    result=calculate_scalping_state(candles,four,current_price=current_price,now_ms=common_close_ms)
    if result.get("last_closed_at")!=common_close_ms:
        result.update({"status":"NEUTRAL","available":False,
            "reason":"Немає 30m закритої свічки для спільного часу розрахунку.",
            "signal_price":None,"signal_time":None,"signal_type":None,
            "explanation":None})
    if result.get("explanation") and result["explanation"].get("candle_close_time") is not None:
        result["explanation"]["candle_close_time"]=datetime.fromtimestamp(
            result["explanation"]["candle_close_time"]/1000,timezone.utc).isoformat()
    for key in ("last_closed_at","signal_time"):
        if result.get(key) is not None:
            result[key]=datetime.fromtimestamp(result[key]/1000,timezone.utc).isoformat()
    for event in result.get("signal_history", []):
        event["time"] = datetime.fromtimestamp(event["time"]/1000,timezone.utc).isoformat()
    if candles:
        result["history_30m_start_at"]=datetime.fromtimestamp(
            candles[0]["open_time"]/1000,timezone.utc).isoformat()
        result["history_30m_end_at"]=datetime.fromtimestamp(
            candles[-1]["close_time"]/1000,timezone.utc).isoformat()
    return {"symbol":symbol,**result}


def main():
    assets=[]; errors=[]
    btc_closes=None
    for sym in COINS:
        symbol=binance_symbol(sym)
        try:
            closes,highs,lows,volumes,timestamps=fetch_klines(symbol)
            ticker=fetch_24h(symbol)
            spot_provider="Binance Spot"
            if not closes: raise RuntimeError(spot_provider+" не повернув закритих 4H-свічок")
            # Latest ticker price is live; indicators use only fully closed 4H candles.
            price=ticker["price"]
            vol_avg=sum(volumes[-21:-1])/len(volumes[-21:-1]) if len(volumes)>=21 else None
            vol_ratio=volumes[-1]/vol_avg if vol_avg else None
            support=min(lows[-20:]) if len(lows)>=20 else None
            resistance=max(highs[-20:]) if len(highs)>=20 else None
            try:
                flow=fetch_market_flow(symbol)
            except Exception as flow_error:
                flow={"provider":"Binance Spot aggTrades","accumulation_score":None,"error":str(flow_error)[:180]}
            try:
                flow["period_flow"]=fetch_period_flow(symbol)
            except Exception as period_error:
                flow["period_flow_error"]=str(period_error)[:160]
            if sym=="BTC": btc_closes=closes
            change20=pct(closes[-21],closes[-1]) if len(closes)>=21 else None
            spot={"provider":spot_provider,"close":price,"price24h":price,
                "change24":ticker["change24"],"signal_close":closes[-1],"atr14":atr(highs,lows,closes),"ma20":sma(closes,20),"ma50":sma(closes,50),
                "ma100":sma(closes,100),"ma200":sma(closes,200),"rsi":rsi(closes),
                "volume":ticker["volume24"],"quote_volume24":ticker["volume24"],"vol_ratio":vol_ratio,"support":support,
                "resistance":resistance,"change20":change20,"closes":closes,
                "timestamps":timestamps,"history_points":len(closes),
                "candle_close":timestamps[-1] if timestamps else None,
                "candle_volume":volumes[-1]}
            assets.append({"symbol":sym,"spot":spot,"flow":flow,"futures":None,"errors":[]})
        except Exception as e:
            errors.append(sym+": "+str(e))
            assets.append({"symbol":sym,"flow":{"provider":"Binance Spot aggTrades","accumulation_score":None,"error":"Spot-пара недоступна"},"spot":{"provider":"Binance Spot","close":None,
                "price24h":None,"change24":None,"ma20":None,"ma50":None,"ma100":None,
                "ma200":None,"rsi":None,"volume":None,"quote_volume24":None,"vol_ratio":None,"support":None,
                "resistance":None,"change20":None,"closes":[],"timestamps":[],"history_points":0,
                "candle_close":None},"futures":None,"errors":[str(e)]})

    # Fetch Futures metrics concurrently after Spot collection. Serial API fallbacks
    # multiplied request timeouts by 16 assets and delayed every dashboard deployment.
    def attach_futures(asset):
        if asset.get("spot",{}).get("close") is None:
            return asset
        try:
            f=fetch_futures(binance_symbol(asset["symbol"]))
            spot_price=asset.get("spot",{}).get("close")
            oi_usd=f.get("oi_usd")
            if oi_usd is None and f.get("oi") is not None and spot_price is not None:oi_usd=float(f["oi"])*float(spot_price)
            asset["futures"]={"provider":f.get("funding_source") or "Multi-exchange Futures",
                "funding":f.get("funding"),"funding_status":f.get("funding_status"),
                "funding_source":f.get("funding_source"),"funding_time":normalize_timestamp(f.get("funding_time")),
                "next_funding_time":normalize_timestamp(f.get("next_funding_time")),
                "funding_interval_hours":f.get("funding_interval_hours"),"funding_error":f.get("funding_error"),
                "oi":f.get("oi"),"oi_unit":"base_coin","oi_usd_approx":oi_usd,
                "oi_usd_method":"exchange_value" if f.get("oi_usd") is not None else "base_coin_x_spot_price",
                "oi_source":f.get("oi_source"),"oi_change":f.get("oi_change",{}),"oi_error":f.get("oi_error")}
        except Exception as e:
            asset["futures"]={"funding":None,"funding_status":"api_error",
                "funding_error":str(e)[:200],"oi":None,"oi_change":{}}
        return asset
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        assets=list(pool.map(attach_futures,assets))

    # Strategy A is calculated server-side from fully closed 4H candles only.
    # It is independent of Classic and has no BTC, stop-loss, trailing, or
    # additional exit/filter logic.
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        strategy_a_history=list(pool.map(fetch_strategy_a_history_for_asset,assets))
    common_close_candidates=[item["four_hour"][-1]["close_time"]
        for item in strategy_a_history if item.get("four_hour")]
    strategy_a_common_close_ms=min(common_close_candidates) if common_close_candidates else None
    strategy_a_states=(
        [calculate_strategy_a_for_asset(item,strategy_a_common_close_ms)
            for item in strategy_a_history]
        if strategy_a_common_close_ms is not None else
        [{"symbol":item["symbol"],"status":"NEUTRAL","available":False,
          "reason":"Немає спільної закритої 4H-свічки для розрахунку.",
          "last_closed_at":None,"history_4h":0,"history_1d":0}
         for item in strategy_a_history]
    )
    strategy_a_by_symbol={item["symbol"]:item for item in strategy_a_states}
    strategy_a_common_close=(datetime.fromtimestamp(strategy_a_common_close_ms/1000,timezone.utc).isoformat()
        if strategy_a_common_close_ms is not None else None)

    # Swing uses the same fetched daily OHLC history but its own frozen rules and
    # a shared latest fully closed daily candle. Strategy A calculations stay untouched.
    swing_close_candidates=[item["daily"][-1]["close_time"]
        for item in strategy_a_history if item.get("daily")]
    swing_common_close_ms=min(swing_close_candidates) if swing_close_candidates else None
    swing_states=(
        [calculate_swing_for_asset(item,swing_common_close_ms) for item in strategy_a_history]
        if swing_common_close_ms is not None else
        [{"symbol":item["symbol"],"status":"NEUTRAL","available":False,
          "reason":"Немає спільної закритої денної свічки для розрахунку.","last_closed_at":None,"history_1d":0}
         for item in strategy_a_history]
    )
    swing_by_symbol={item["symbol"]:item for item in swing_states}
    swing_common_close=(datetime.fromtimestamp(swing_common_close_ms/1000,timezone.utc).isoformat()
        if swing_common_close_ms is not None else None)


    # Experimental Scalping is isolated to BTC/ETH/SOL and does not feed Strategy A or Swing.
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        scalping_history=list(pool.map(fetch_scalping_history_for_symbol,SCALPING_SYMBOLS))
    scalping_close_candidates=[item["candles"][-1]["close_time"] for item in scalping_history if item.get("candles")]
    scalping_common_close_ms=min(scalping_close_candidates) if scalping_close_candidates else None
    four_hour_by_symbol={item["symbol"]:item.get("four_hour",[]) for item in strategy_a_history}
    spot_price_by_symbol={item["symbol"]:(item.get("spot") or {}).get("close") for item in assets}
    if scalping_common_close_ms is not None:
        scalping_by_symbol={item["symbol"]:calculate_scalping_for_asset(
            item,four_hour_by_symbol.get(item["symbol"],[]),scalping_common_close_ms,
            spot_price_by_symbol.get(item["symbol"])) for item in scalping_history}
    else:
        scalping_by_symbol={symbol:{"symbol":symbol,"status":"NEUTRAL","available":False,
            "reason":"Немає спільної закритої 30m свічки для розрахунку.","last_closed_at":None,
            "history_30m":0,"history_4h":0,"signal_price":None,"signal_time":None,
            "signal_type":None,"current_price":spot_price_by_symbol.get(symbol),
            "breakout_level":None,"exit_level":None,"ma200_4h":None,
            "chart_candles":[],"signal_marker":None} for symbol in SCALPING_SYMBOLS}
    scalping_common_close=(datetime.fromtimestamp(scalping_common_close_ms/1000,timezone.utc).isoformat()
        if scalping_common_close_ms is not None else None)

    medium_term_statistics = (
        build_strategy_statistics(
            "medium_term",
            {item["symbol"]: item.get("four_hour", []) for item in strategy_a_history},
            strategy_a_by_symbol,
            as_of_ms=strategy_a_common_close_ms,
            strategy_version="medium-term-current",
            interval="4h",
        ) if strategy_a_common_close_ms is not None else None
    )
    swing_statistics = (
        build_strategy_statistics(
            "swing",
            {item["symbol"]: item.get("daily", []) for item in strategy_a_history},
            swing_by_symbol,
            as_of_ms=swing_common_close_ms,
            strategy_version="donchian-55-20-sma200-v1",
            interval="1d",
        ) if swing_common_close_ms is not None else None
    )
    scalping_statistics = (
        build_strategy_statistics(
            "scalping",
            {item["symbol"]: item.get("candles", []) for item in scalping_history},
            scalping_by_symbol,
            as_of_ms=scalping_common_close_ms,
            strategy_version="experimental-donchian-55-20-sma200-4h-v1",
            interval="30m",
        ) if scalping_common_close_ms is not None else None
    )

    btc_change20=pct(btc_closes[-21],btc_closes[-1]) if btc_closes and len(btc_closes)>=21 else None
    for a in assets:
        s=a["spot"]
        s["relative_btc_20"]=None if s.get("change20") is None or btc_change20 is None else s["change20"]-btc_change20

    errors=[redact_secrets(item) for item in errors]
    market_data=fetch_cmc_market_data([a.get("symbol") for a in assets])
    signals=build_signals(assets,btc_change20)
    notify_telegram(signals)
    # Publish core coin data before the slower optional TOP-100 whale-flow scan.
    # This keeps the dashboard usable even if an external market-flow API is slow.
    output={"generatedAt":datetime.now(timezone.utc).isoformat(),"provider":"Binance Spot + multi-exchange Futures",
        "top100Flow":{"assets":[],"loading":True},
        "globalProvider":"CoinMarketCap (ai-market.json)","marketData":market_data,"assets":assets,"signals":signals,"errors":errors,
        "strategyA":{"calculated_at":datetime.now(timezone.utc).isoformat(),
            "last_closed_at":strategy_a_common_close,"states":strategy_a_by_symbol,
            "statistics":medium_term_statistics},
        "swing":{"calculated_at":datetime.now(timezone.utc).isoformat(),
            "provider":"Binance Spot","timeframe":"1d","last_closed_at":swing_common_close,
            "states":swing_by_symbol,"statistics":swing_statistics},
        "scalping":{"calculated_at":datetime.now(timezone.utc).isoformat(),
            "provider":"Binance Spot","timeframe":"30m","last_closed_at":scalping_common_close,
            "universe":list(SCALPING_SYMBOLS),"lookback_days":SCALPING_LOOKBACK_DAYS,
            "strategy":"Donchian 55/20 + 4h SMA200","experimental":True,
            "states":scalping_by_symbol,"statistics":scalping_statistics}}
    update_signal_history(output)
    output["marketOverview"]=build_market_overview(assets,output["signalHistory"],output["generatedAt"])
    with open("scanner-data.json","w",encoding="utf-8") as f:json.dump(output,f,ensure_ascii=False,indent=2)
    top100_flow=update_whale_history(fetch_top100_flow())
    output["top100Flow"]=top100_flow
    output["health"]=build_data_health(assets,top100_flow,market_data,errors)
    output["errors"]=output["health"]["errors"]
    with open("scanner-data.json","w",encoding="utf-8") as f:json.dump(output,f,ensure_ascii=False,indent=2)
    def fmt(v,n=4):return "н/д" if v is None else f"{v:.{n}f}"
    lines=["# Звіт крипторинку — Binance Spot · 4H","",
        "Оновлено: "+output["generatedAt"],
        "Ціни та 4H-свічки: Binance Spot. Індикатори рахуються за закритими 4H-свічками.",
        "Funding та Open Interest: Binance USD-M Futures із резервними джерелами Bybit, Bitget та OKX; фактичне джерело вказане для кожної монети.","",
        "| Актив | Ціна USDT | 24H | MA20 | MA50 | MA100 | MA200 | RSI | Обсяг 4H × | Підтримка | Опір | Funding | Інтервал | Наступний Funding UTC | OI (монета) | OI ≈ USD | Джерело Funding / OI | OI зміна 1H/4H/24H |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|---|"]
    for a in assets:
        s=a["spot"]; fut=a.get("futures") or {}; ch=fut.get("oi_change") or {}; nt=fut.get("next_funding_time")
        next_text=datetime.fromtimestamp(nt/1000,timezone.utc).strftime("%Y-%m-%d %H:%M") if nt else "н/д"
        interval=str(fut.get("funding_interval_hours"))+"h" if fut.get("funding_interval_hours") else "н/д"
        funding="н/д" if fut.get("funding") is None else fmt(fut["funding"]*100,5)+"%"
        oi_base="н/д" if fut.get("oi") is None else fmt(fut["oi"],6)+" "+a["symbol"]
        oi_usd="н/д" if fut.get("oi_usd_approx") is None else "$"+fmt(fut["oi_usd_approx"],0)
        changes=" / ".join("н/д" if ch.get(k) is None else fmt(ch[k],2)+"%" for k in ("1h","4h","24h"))
        src=str(fut.get("funding_source") or "н/д")+" / "+str(fut.get("oi_source") or "н/д")
        lines.append("| "+a["symbol"]+" | "+fmt(s.get("close"),6)+" | "+fmt(s.get("change24"),2)+"% | "+
            fmt(s.get("ma20"),5)+" | "+fmt(s.get("ma50"),5)+" | "+fmt(s.get("ma100"),5)+" | "+
            fmt(s.get("ma200"),5)+" | "+fmt(s.get("rsi"),1)+" | "+fmt(s.get("vol_ratio"),2)+"× | "+
            fmt(s.get("support"),6)+" | "+fmt(s.get("resistance"),6)+" | "+funding+" | "+interval+" | "+next_text+" | "+
            oi_base+" | "+oi_usd+" | "+src+" | "+changes+" |")
    fut_errors=[]
    for a in assets:
        fut=a.get("futures") or {}
        if fut.get("funding_error"): fut_errors.append("Funding: "+fut["funding_error"])
        if fut.get("oi_error"): fut_errors.append("Open Interest: "+fut["oi_error"])
    if fut_errors:
        lines += ["","## Діагностика Futures API"] + ["- "+x for x in list(dict.fromkeys(fut_errors))[:4]]
    lines += ["","## Примітки","- Binance Spot використовується лише для читання ринкових даних; ордери не розміщуються.",
        "- Funding показаний як ставка за один інтервал конкретної біржі; інтервал і найближчий час розрахунку вказані окремо.",
        "- Для OKX найближчий розрахунок береться з fundingTime; nextFundingTime — наступний після нього розрахунок. Інтервал — різниця між цими мітками.",
        "- Open Interest показаний у базовій монеті; USD-еквівалент позначений як приблизний, якщо біржа не повернула quote value безпосередньо.",
        "- OI change 1H/4H/24H порівнює точки з відповідними часовими мітками; застаріла або нерегулярна історія не використовується.",
        "- Для кожної монети джерела Funding та OI вказані окремо; резервні біржі не маскуються під Binance.",
        "- CVD та великі угоди: останні до 1000 агрегованих угод Binance Spot; поріг великої угоди $25 000. Окремий taker buy/sell потік рахується за закритими 1H-свічками за вікна 1H/4H/24H.",
        "- Оцінка накопичення 0–100 — евристика за CVD та дисбалансом великих угод, не доказ купівлі китами.",
        "- Дані не є торговою рекомендацією."]
    whale=top100_flow
    lines += ["","","## WHALE FLOW — TOP-100"]
    if whale.get("error"):
        lines.append("- Дані TOP-100 недоступні: "+str(whale.get("error")))
    else:
        lines.append("- Binance Spot: останні до 1000 агрегованих угод на пару. Це проксі потоку великих угод, не ончейн-ідентифікація китів.")
        lines += ["","### TOP-5 LONG (BUY FLOW)","| Ранг CMC | Актив | Оцінка | Купівлі % | Великі покупки $ | 24H |","|---:|---|---:|---:|---:|---:|"]
        for x in whale.get("top10_buy",[]):
            lines.append("| "+str(x.get("rank"))+" | "+str(x.get("symbol"))+" | "+str(x.get("buy_score"))+"/100 | "+fmt(x.get("buy_share_pct"),1)+"% | "+fmt(x.get("large_buy_quote"),0)+" | "+fmt(x.get("change24"),2)+"% |")
        lines += ["","### TOP-5 SHORT (SELL FLOW)","| Ранг CMC | Актив | Оцінка | Продажі % | Великі продажі $ | 24H |","|---:|---|---:|---:|---:|---:|"]
        for x in whale.get("top10_sell",[]):
            lines.append("| "+str(x.get("rank"))+" | "+str(x.get("symbol"))+" | "+str(x.get("sell_score"))+"/100 | "+fmt(x.get("sell_share_pct"),1)+"% | "+fmt(x.get("large_sell_quote"),0)+" | "+fmt(x.get("change24"),2)+"% |")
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
