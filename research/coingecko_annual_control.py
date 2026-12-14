#!/usr/bin/env python3
"""One-year CoinGecko historical market-cap/volume eligibility control; not a 4H Strategy A backtest."""
import argparse, json, time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import requests

BASE="https://api.coingecko.com/api/v3"
STABLE={"usdc","busd","fdusd","tusd","dai","usdp","usde","usds","pyusd","frax","usdd","ust","ustc","lusd","gusd","eur","eurt","eurc","eurs","xaut","paxg","usd1"}
WRAPPED={"wbtc","btcb","weth","wbnb","wbeth","beth","wsteth","renbtc","hbtc","tbtc"}
BASELINE={"btc","tao","fet","render","virtual","grt","eth","sol","inj","near","apt","sei","zec","ape"}
s=requests.Session()
def get(path,params=None):
    time.sleep(2.1)
    r=s.get(BASE+path,params=params,timeout=60)
    if r.status_code==429: raise RuntimeError("HTTP 429 from CoinGecko; stopped CoinGecko source immediately")
    r.raise_for_status()
    return r.json()
def day_key(ms): return datetime.fromtimestamp(ms/1000,timezone.utc).strftime("%Y-%m-%d")
def main():
    p=argparse.ArgumentParser(); p.add_argument("--output",required=True); a=p.parse_args()
    out=Path(a.output); result={"source":"CoinGecko public API, keyless","status":"STARTED","candidate_pool_limit":1000,
        "method":"Current top-1000 candidate pool; reconstruct historical top-500 by market cap within this pool; USD 5m daily total-volume floor; daily eligibility only."}
    try:
        coins=[]
        for page in range(1,5):
            batch=get("/coins/markets",{"vs_currency":"usd","order":"market_cap_desc","per_page":250,"page":page,"sparkline":"false"})
            coins.extend(batch)
        coins=coins[:1000]
        result["candidate_pool_count"]=len(coins)
        result["candidate_pool_current_rank_min"]=min((x.get("market_cap_rank") or 999999 for x in coins),default=None)
        result["candidate_pool_current_rank_max"]=max((x.get("market_cap_rank") or 0 for x in coins),default=None)
        by_day=defaultdict(list); coverage=[]; request_count=4; hourly=False
        for i,coin in enumerate(coins,1):
            try:
                chart=get(f"/coins/{coin['id']}/market_chart",{"vs_currency":"usd","days":"365"})
                request_count+=1
            except Exception as e:
                if "429" in str(e):
                    raise
                coverage.append({"id":coin["id"],"symbol":coin["symbol"],"status":"ERROR","error":str(e)})
                continue
            prices=chart.get("prices",[]); caps=chart.get("market_caps",[]); vols=chart.get("total_volumes",[])
            if len(prices)>1:
                deltas=[prices[j][0]-prices[j-1][0] for j in range(1,min(len(prices),30))]
                if deltas and sorted(deltas)[len(deltas)//2] < 2*60*60*1000: hourly=True
            cap_by_day={day_key(x[0]):x[1] for x in caps if len(x)>1}
            vol_by_day={day_key(x[0]):x[1] for x in vols if len(x)>1}
            price_by_day={day_key(x[0]):x[1] for x in prices if len(x)>1}
            days=sorted(set(cap_by_day)&set(vol_by_day)&set(price_by_day))
            for history_days,d in enumerate(days,1):
                by_day[d].append({"id":coin["id"],"symbol":coin["symbol"].lower(),"market_cap":cap_by_day[d],
                                  "volume":vol_by_day[d],"price":price_by_day[d],"history_days":history_days})
            coverage.append({"id":coin["id"],"symbol":coin["symbol"],"status":"OK","price_points":len(prices),
                             "market_cap_points":len(caps),"volume_points":len(vols),"common_daily_points":len(days)})
            if i%50==0: print(f"CoinGecko market_chart: {i}/{len(coins)}",flush=True)
        daily=[]
        for day,rows in sorted(by_day.items()):
            rankable=[x for x in rows if x["market_cap"] is not None]
            ranked=sorted(rankable,key=lambda x:(-float(x["market_cap"]),x["symbol"]))
            top=ranked[:500]
            eligible=[x for x in top if x["volume"] is not None and x["price"] is not None
                      and x["symbol"] not in STABLE and x["symbol"] not in WRAPPED
                      and x["history_days"]>=230 and float(x["volume"])>=5_000_000]
            daily.append({"date":day,"candidate_observations":len(rows),"after_history_and_type_filters":len(valid),
                          "historical_top500":len(top),"after_5m_usd_volume":len(eligible)})
        counts=[x["after_5m_usd_volume"] for x in daily]
        result.update({"status":"COMPLETED","requests":request_count,"assets_ok":sum(x["status"]=="OK" for x in coverage),
                       "assets_failed":sum(x["status"]!="OK" for x in coverage),"daily_timestamp_count":len(daily),
                       "first_day":daily[0]["date"] if daily else None,"last_day":daily[-1]["date"] if daily else None,
                       "observed_price_granularity_hourly":hourly,
                       "eligible_assets_mean":sum(counts)/len(counts) if counts else None,
                       "eligible_assets_median":sorted(counts)[len(counts)//2] if counts else None,
                       "eligible_assets_max":max(counts,default=None),"daily_counts":daily,"coverage":coverage,
                       "limitations":["Candidate pool is current top-1,000 only: survivor/selection bias; excludes delisted and assets now outside current top-1,000.",
                                      "CoinGecko market_chart price points are not OHLC bars; no valid 4H Strategy A backtest is performed.",
                                      "Daily eligibility check only; historical market-cap rank is relative to retrieved candidate pool, not all assets."]})
    except Exception as e:
        result["status"]="ABORTED_429" if "429" in str(e) else "FAILED"
        result["error"]=str(e)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k not in ("daily_counts","coverage")},ensure_ascii=False,indent=2),flush=True)
    if result["status"]!="COMPLETED": raise SystemExit(2)
if __name__=="__main__": main()
