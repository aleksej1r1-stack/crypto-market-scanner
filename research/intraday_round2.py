#!/usr/bin/env python3
"""Frozen TASK-028 intraday strategy research on Binance Spot 1H candles."""
from __future__ import annotations
import argparse, concurrent.futures, datetime as dt, json, math, pathlib, sys, time
import pandas as pd
import requests

ASSETS = ["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","APE"]
SYMBOLS = {a: a + "USDT" for a in ASSETS}
FEE = 0.001
SLIPPAGE = 0.0005
ALLOCATION = 0.05
INITIAL_EQUITY = 10_000.0
HOUR_MS = 3_600_000
DAY_MS = 86_400_000
BASES = ["https://api.binance.com", "https://data-api.binance.vision"]

def get_klines(symbol, interval, start_ms, end_ms):
    rows, cursor, base_idx = [], start_ms, 0
    session = requests.Session()
    while cursor < end_ms:
        params = {"symbol": symbol, "interval": interval, "startTime": cursor,
                  "endTime": end_ms, "limit": 1000}
        last_error = None
        for attempt in range(6):
            base = BASES[(base_idx + attempt) % len(BASES)]
            try:
                response = session.get(base + "/api/v3/klines", params=params, timeout=30)
                if response.status_code in (418, 429):
                    time.sleep(min(2 ** attempt, 20))
                    continue
                response.raise_for_status()
                batch = response.json()
                if not isinstance(batch, list):
                    raise RuntimeError(f"Unexpected Binance response: {batch}")
                if not batch:
                    return rows
                rows.extend(batch)
                cursor = int(batch[-1][0]) + (HOUR_MS if interval == "1h" else DAY_MS)
                base_idx = BASES.index(base)
                last_error = None
                break
            except Exception as exc:
                last_error = exc
                time.sleep(min(2 ** attempt, 12))
        if last_error is not None:
            raise RuntimeError(f"{symbol} {interval} download failed: {last_error}")
        if len(batch) < 1000:
            break
    return rows

def frame(rows):
    if not rows:
        return pd.DataFrame(columns=["timestamp","open","high","low","close","volume"])
    df = pd.DataFrame(rows, columns=["timestamp","open","high","low","close","volume",
        "close_time","quote_volume","trades","taker_base","taker_quote","ignore"])
    df = df[["timestamp","open","high","low","close","volume"]].copy()
    df["timestamp"] = df.timestamp.astype("int64")
    for col in ["open","high","low","close","volume"]:
        df[col] = df[col].astype(float)
    return df.drop_duplicates("timestamp").sort_values("timestamp").reset_index(drop=True)

def rsi_wilder(close, period=14):
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/period, adjust=False, min_periods=period).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/period, adjust=False, min_periods=period).mean()
    rs = gain / loss.replace(0, float("nan"))
    result = 100 - 100 / (1 + rs)
    result = result.where(loss != 0, 100.0)
    return result

def attach_daily_sma(hourly, daily):
    d = daily.copy()
    d["day"] = pd.to_datetime(d.timestamp, unit="ms", utc=True).dt.floor("D")
    d["sma200"] = d.close.rolling(200, min_periods=200).mean()
    d["available_day"] = d.day + pd.Timedelta(days=1)
    h = hourly.copy()
    h["day"] = pd.to_datetime(h.timestamp, unit="ms", utc=True).dt.floor("D")
    h = h.merge(d[["available_day","sma200"]], left_on="day", right_on="available_day", how="left")
    return h.drop(columns=["day","available_day"])

def supertrend_direction(df, period=10, multiplier=3.0):
    high, low, close = df.high, df.low, df.close
    prev_close = close.shift(1)
    tr = pd.concat([high-low, (high-prev_close).abs(), (low-prev_close).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1/period, adjust=False, min_periods=period).mean()
    mid = (high + low) / 2
    basic_upper, basic_lower = mid + multiplier*atr, mid - multiplier*atr
    final_upper = [float("nan")] * len(df)
    final_lower = [float("nan")] * len(df)
    direction = [0] * len(df)
    for i in range(len(df)):
        if pd.isna(basic_upper.iloc[i]) or pd.isna(basic_lower.iloc[i]):
            continue
        if i == 0 or pd.isna(final_upper[i-1]):
            final_upper[i], final_lower[i], direction[i] = basic_upper.iloc[i], basic_lower.iloc[i], -1
            continue
        pc = close.iloc[i-1]
        bu, bl = basic_upper.iloc[i], basic_lower.iloc[i]
        final_upper[i] = bu if (bu < final_upper[i-1] or pc > final_upper[i-1]) else final_upper[i-1]
        final_lower[i] = bl if (bl > final_lower[i-1] or pc < final_lower[i-1]) else final_lower[i-1]
        prev_dir = direction[i-1]
        if prev_dir < 0 and close.iloc[i] > final_upper[i-1]:
            direction[i] = 1
        elif prev_dir > 0 and close.iloc[i] < final_lower[i-1]:
            direction[i] = -1
        else:
            direction[i] = prev_dir
    return pd.Series(direction, index=df.index)

def signals_for(df):
    c, h, l, v = df.close, df.high, df.low, df.volume
    ma20, ma50 = c.rolling(20).mean(), c.rolling(50).mean()
    rsi = rsi_wilder(c, 14)
    daily_ok = df.sma200.notna() & (c > df.sma200)
    # Candidate 1: the frozen 1H MA-reclaim / RSI-filtered control.
    ma_entry = (ma20 > ma50) & (c.shift(1) < ma20.shift(1)) & (c > ma20) & rsi.between(45,65) & daily_ok
    ma_exit = (ma20 < ma50) & (ma20.shift(1) >= ma50.shift(1))
    # Candidate 2: Supertrend(10,3) direction flip, daily SMA200 gate.
    st = supertrend_direction(df, 10, 3.0)
    st_entry = (st == 1) & (st.shift(1) == -1) & daily_ok
    st_exit = (st == -1) & (st.shift(1) == 1)
    # Candidate 3: Donchian 55/20; bands exclude the signal candle.
    prior_high55 = h.shift(1).rolling(55).max()
    prior_low20 = l.shift(1).rolling(20).min()
    don_entry = (c > prior_high55) & daily_ok
    don_exit = c < prior_low20
    # Candidate 4: volume-confirmed 20-hour breakout; exit below MA20.
    prior_high20 = h.shift(1).rolling(20).max()
    prior_vol20 = v.shift(1).rolling(20).mean()
    vol_entry = (c > prior_high20) & (v > 2.0*prior_vol20) & daily_ok
    vol_exit = c < ma20
    return {
        "MA20/50 reclaim + RSI14": (ma_entry.fillna(False).tolist(), ma_exit.fillna(False).tolist()),
        "Supertrend(10,3)": (st_entry.fillna(False).tolist(), st_exit.fillna(False).tolist()),
        "Donchian 55/20 (1H)": (don_entry.fillna(False).tolist(), don_exit.fillna(False).tolist()),
        "Volume breakout 20H": (vol_entry.fillna(False).tolist(), vol_exit.fillna(False).tolist()),
    }

def backtest(datasets, strategy_name, start_ms, end_ms):
    timeline = sorted({int(t) for d in datasets.values() for t in d.timestamp})
    by_asset = {}
    for asset, d in datasets.items():
        by_asset[asset] = {int(row.timestamp): (i,row) for i,row in d.iterrows()}
    sigs = {a: signals_for(d)[strategy_name] for a,d in datasets.items()}
    cash, positions, pending, trades = INITIAL_EQUITY, {}, {}, []
    max_open_positions = 0
    curve = []
    for timestamp in timeline:
        current = {a: by_asset[a][timestamp] for a in by_asset if timestamp in by_asset[a]}
        orders = pending.pop(timestamp, [])
        # Execute exits first at the next candle open.
        for asset, action in orders:
            if action == "EXIT" and asset in positions and asset in current:
                _, row = current[asset]
                p = positions.pop(asset)
                fill = float(row.open) * (1-SLIPPAGE)
                proceeds = p["qty"] * fill * (1-FEE)
                cash += proceeds
                pnl = proceeds - p["allocated"]
                trades.append({"asset":asset,"entry_timestamp":p["entry_ts"],"exit_timestamp":timestamp,
                    "net_pnl":pnl,"return_pct":100*pnl/p["allocated"]})
        entries = sorted({a for a,action in orders if action=="ENTRY" and a not in positions and a in current})
        entries = entries[:max(0,15-len(positions))]
        if entries and cash > 0:
            equity_open = cash
            for asset,p in positions.items():
                if asset in current:
                    equity_open += p["qty"] * float(current[asset][1].open) * (1-FEE)
            desired = equity_open * ALLOCATION
            alloc = min(desired, cash/len(entries))
            for asset in entries:
                row = current[asset][1]
                fill = float(row.open) * (1+SLIPPAGE)
                qty = alloc / (fill*(1+FEE))
                positions[asset] = {"qty":qty,"allocated":alloc,"entry_ts":timestamp}
                cash -= alloc
        max_open_positions = max(max_open_positions, len(positions))
        mark = cash
        for asset,p in positions.items():
            if asset in current:
                mark += p["qty"] * float(current[asset][1].close) * (1-SLIPPAGE) * (1-FEE)
        curve.append((timestamp,mark))
        # Signals at this closed candle can only fill at the next hour's open.
        next_ts = timestamp + HOUR_MS
        for asset,(i,row) in current.items():
            entries_sig, exits_sig = sigs[asset]
            if i+1 >= len(datasets[asset]):
                continue
            if asset not in positions and entries_sig[i]:
                pending.setdefault(next_ts,[]).append((asset,"ENTRY"))
            elif asset in positions and exits_sig[i]:
                pending.setdefault(next_ts,[]).append((asset,"EXIT"))
    # Liquidate open positions at final available close.
    if timeline:
        final_ts = timeline[-1]
        for asset,p in list(positions.items()):
            row = by_asset[asset][max(t for t in by_asset[asset] if t <= final_ts)][1]
            fill = float(row.close)*(1-SLIPPAGE)
            cash += p["qty"]*fill*(1-FEE)
            pnl = p["qty"]*fill*(1-FEE)-p["allocated"]
            trades.append({"asset":asset,"entry_timestamp":p["entry_ts"],"exit_timestamp":final_ts,
                "net_pnl":pnl,"return_pct":100*pnl/p["allocated"],"exit_reason":"END_OF_DATA"})
        positions.clear()
        if curve:
            curve[-1] = (curve[-1][0],cash)
    if not curve:
        raise RuntimeError("No portfolio candles")
    eq = pd.DataFrame(curve,columns=["timestamp","equity"]).drop_duplicates("timestamp").sort_values("timestamp")
    peak = eq.equity.cummax()
    dd = ((peak-eq.equity)/peak).max()*100
    pnl = [t["net_pnl"] for t in trades]
    wins, losses = sum(x for x in pnl if x>0), abs(sum(x for x in pnl if x<0))
    cut = start_ms + (end_ms-start_ms)//2
    mid = eq[eq.timestamp <= cut]
    first_end = float(mid.equity.iloc[-1]) if len(mid) else INITIAL_EQUITY
    first_start = float(eq.equity.iloc[0])
    second = eq[eq.timestamp > cut]
    second_start = first_end
    second_end = float(second.equity.iloc[-1]) if len(second) else first_end
    return {
        "net_return_pct":(cash/INITIAL_EQUITY-1)*100,
        "max_drawdown_pct":float(dd),
        "trades":len(trades),
        "win_rate_pct":100*sum(1 for x in pnl if x>0)/len(pnl) if pnl else 0.0,
        "profit_factor":wins/losses if losses else (None if wins==0 else "Infinity"),
        "half1_return_pct":(first_end/first_start-1)*100 if first_start else 0,
        "half2_return_pct":(second_end/second_start-1)*100 if second_start else 0,
        "ending_equity":cash,
        "trade_wins":sum(1 for x in pnl if x>0),
        "trade_losses":sum(1 for x in pnl if x<0),
        "max_positions_observed":max_open_positions,
    }

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output-dir",default="task028-output")
    args=parser.parse_args()
    out=pathlib.Path(args.output_dir); out.mkdir(parents=True,exist_ok=True)
    end_ms=int(time.time()*1000)
    start_ms=end_ms-730*DAY_MS
    daily_start=start_ms-260*DAY_MS
    downloaded={}
    def one(asset):
        sym=SYMBOLS[asset]
        h=frame(get_klines(sym,"1h",start_ms,end_ms))
        d=frame(get_klines(sym,"1d",daily_start,end_ms))
        if len(h)<100 or len(d)<200:
            return asset,None,{"symbol":sym,"hourly_bars":len(h),"daily_bars":len(d),"status":"INSUFFICIENT_HISTORY"}
        h=attach_daily_sma(h,d)
        h=h[(h.timestamp>=start_ms)&((h.timestamp+HOUR_MS)<=end_ms)].reset_index(drop=True)
        return asset,h,{"symbol":sym,"hourly_bars":len(h),"daily_bars":len(d),
            "start_utc":dt.datetime.fromtimestamp(h.timestamp.iloc[0]/1000,dt.timezone.utc).isoformat(),
            "end_utc":dt.datetime.fromtimestamp(h.timestamp.iloc[-1]/1000,dt.timezone.utc).isoformat(),
            "status":"OK"}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        for asset,data,meta in pool.map(one,ASSETS):
            downloaded[asset]=meta
            if data is not None:
                downloaded[asset]["_data"]=data
    datasets={a:m.pop("_data") for a,m in downloaded.items() if "_data" in m}
    if not datasets:
        raise RuntimeError("No assets have sufficient history")
    names=list(signals_for(next(iter(datasets.values()))))
    results={}
    for name in names:
        results[name]=backtest(datasets,name,start_ms,end_ms)
    half="Positive in both halves, max drawdown < 35%, profit factor > 1.1, and >= 50 trades."
    for name,r in results.items():
        pf=r["profit_factor"]
        passed=(r["half1_return_pct"]>0 and r["half2_return_pct"]>0 and
            r["max_drawdown_pct"]<35 and (pf=="Infinity" or (isinstance(pf,(int,float)) and pf>1.1)) and r["trades"]>=50)
        r["selection_rule_pass"]=bool(passed)
    report={
        "task":"TASK-028","venue":"Binance Spot","timeframe":"1H",
        "period_start_utc":dt.datetime.fromtimestamp(start_ms/1000,dt.timezone.utc).isoformat(),
        "period_end_utc":dt.datetime.fromtimestamp(end_ms/1000,dt.timezone.utc).isoformat(),
        "period_days":730,"assets_requested":ASSETS,"assets_with_data":list(datasets),
        "fees_per_side_pct":FEE*100,"slippage_bps_per_side":SLIPPAGE*10000,
        "allocation_pct":ALLOCATION*100,"initial_equity":INITIAL_EQUITY,
        "max_positions":15,"rule":half,"coverage":downloaded,"strategies":results,
        "methodology":{
            "entry_fill":"next 1H candle open, adverse 5 bps slippage",
            "exit_fill":"next 1H candle open, adverse 5 bps slippage; final open positions liquidated at final close",
            "fees":"0.1% per side",
            "allocation":"5% of portfolio equity per entry, shared cash, pro-rata scaling for simultaneous entries",
            "daily_sma200":"only prior completed UTC daily candle is used for each hourly signal",
            "long_only":"spot, no leverage, no stop loss, no trailing stop",
            "control":"Candidate 1 is the frozen 1H MA20/MA50 reclaim + RSI14 45-65 logic; not a new strategy.",
            "caveat":"Backtest is historical research, not live performance or a guarantee."
        }
    }
    (out/"results.json").write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
    lines=["# TASK-028 — Intraday round 2 results","",
        f"Period: {report['period_start_utc']} — {report['period_end_utc']} (730 days requested).",
        f"Universe: {len(datasets)}/{len(ASSETS)} assets with sufficient history: {', '.join(datasets)}.",
        "Binance Spot 1H; fee 0.1% each side; slippage 5 bps each side; 5% equity allocation; max 15 positions; next-open fills; no leverage/stops/trailing.",
        "Daily SMA200 uses only the prior completed UTC daily candle. All entry rules are evaluated on closed hourly candles.",
        "","## Frozen selection rule","Plus in both halves, max drawdown < 35%, profit factor > 1.1, and at least 50 trades. No thresholds were changed.",
        "","## Results","",
        "| Candidate | Net return | Max DD | Trades | Win rate | PF | First half | Second half | Verdict |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for name,r in results.items():
        pf=r["profit_factor"]
        pf_text=str(pf) if pf is not None else "n/a"
        lines.append(f"| {name} | {r['net_return_pct']:+.2f}% | {r['max_drawdown_pct']:.2f}% | {r['trades']} | {r['win_rate_pct']:.2f}% | {pf_text} | {r['half1_return_pct']:+.2f}% | {r['half2_return_pct']:+.2f}% | {'PASS' if r['selection_rule_pass'] else 'FAIL'} |")
    lines += ["","## Data coverage","", "| Asset | Symbol | 1H bars | 1D bars | Status |","|---|---|---:|---:|---|"]
    for a,m in downloaded.items():
        lines.append(f"| {a} | {m['symbol']} | {m['hourly_bars']} | {m['daily_bars']} | {m['status']} |")
    lines += ["","## Interpretation","",
        "Candidate 1 is a control for the already-tested 1H MA reclaim logic in TASK-024; it is not counted as a novel discovery.",
        "Only candidates that pass every frozen gate qualify for independent validation. If none pass, Intraday remains 'preparing'.",
        "Historical results are not a promise of future performance."]
    (out/"report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("\n".join(lines))
    print("RESULT_JSON="+str(out/"results.json"))

if __name__=="__main__":
    main()
