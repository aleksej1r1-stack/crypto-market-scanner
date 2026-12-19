#!/usr/bin/env python3
"""Isolated TASK-033 research. No production imports or writes."""
import argparse, csv, hashlib, json, time, urllib.error, urllib.parse, urllib.request
from bisect import bisect_right
from datetime import datetime, timezone
from pathlib import Path

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
INTERVALS = {"30m": 1_800_000, "1h": 3_600_000, "4h": 14_400_000}
TAKER, MAKER, SLIP = 0.001, 0.0002, 0.0005
CAPITAL, NOTIONAL = 10_000.0, 500.0
BASE = "https://data-api.binance.vision"
STRATEGIES = ["volume_breakout_30m_ma50", "donchian_55_20_30m_ma200",
              "volume_breakout_30m_ma200_rsi50_70", "volume_breakout_1h_control"]

def day_ms(s):
    return int(datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()*1000)

def fetch(symbol, interval, start, end):
    step, cursor, found = INTERVALS[interval], start, {}
    while cursor <= end:
        query = urllib.parse.urlencode({"symbol":symbol,"interval":interval,"startTime":cursor,"endTime":end,"limit":1000})
        req = urllib.request.Request(BASE+"/api/v3/klines?"+query, headers={"User-Agent":"TASK033-research/1.0"})
        payload = None
        for attempt in range(5):
            try:
                with urllib.request.urlopen(req, timeout=30) as response:
                    payload = json.loads(response.read().decode())
                break
            except urllib.error.HTTPError as exc:
                if exc.code not in (418,429,500,502,503,504) or attempt == 4:
                    raise RuntimeError(f"Binance HTTP {exc.code}: {symbol} {interval}") from exc
                time.sleep(2**attempt)
            except (TimeoutError, urllib.error.URLError) as exc:
                if attempt == 4: raise RuntimeError(f"Binance request failed: {symbol} {interval}: {exc}") from exc
                time.sleep(2**attempt)
        if not isinstance(payload, list): raise RuntimeError(f"Unexpected Binance response: {symbol} {interval}")
        if not payload: break
        for row in payload:
            ts, close_ts = int(row[0]), int(row[6])
            if start <= ts and close_ts < end:
                found[ts] = {"timestamp":ts,"open":float(row[1]),"high":float(row[2]),
                             "low":float(row[3]),"close":float(row[4]),"volume":float(row[5])}
        nxt = int(payload[-1][0]) + step
        if nxt <= cursor: raise RuntimeError(f"Pagination stalled: {symbol} {interval}")
        cursor = nxt
        if len(payload) < 1000: break
        time.sleep(.10)
    rows = [found[k] for k in sorted(found)]
    if not rows: raise RuntimeError(f"No Binance Spot {interval} history for {symbol}")
    for prev, cur in zip(rows, rows[1:]):
        if cur["timestamp"]-prev["timestamp"] != step:
            raise RuntimeError(f"History gap {symbol} {interval}: {(cur['timestamp']-prev['timestamp'])//step-1} candles")
    return rows

def sma(values, n):
    out, total = [None]*len(values), 0.0
    for i, value in enumerate(values):
        total += value
        if i >= n: total -= values[i-n]
        if i >= n-1: out[i] = total/n
    return out

def extremes(values, n, high=True):
    out = [None]*len(values)
    for i in range(n, len(values)):
        window = values[i-n:i]
        out[i] = max(window) if high else min(window)
    return out

def rsi_wilder(values, n=14):
    out = [None]*len(values)
    if len(values) <= n: return out
    gains, losses = [], []
    for i in range(1, n+1):
        change = values[i]-values[i-1]
        gains.append(max(change,0.0)); losses.append(max(-change,0.0))
    avg_gain, avg_loss = sum(gains)/n, sum(losses)/n
    out[n] = 100.0 if avg_loss == 0 else 100-100/(1+avg_gain/avg_loss)
    for i in range(n+1, len(values)):
        change = values[i]-values[i-1]
        avg_gain = (avg_gain*(n-1)+max(change,0.0))/n
        avg_loss = (avg_loss*(n-1)+max(-change,0.0))/n
        out[i] = 100.0 if avg_loss == 0 else 100-100/(1+avg_gain/avg_loss)
    return out

def build_signals(bars, h4, interval, strategy):
    closes = [b["close"] for b in bars]
    highs = [b["high"] for b in bars]
    volumes = [b["volume"] for b in bars]
    ma20 = sma(closes,20)
    vol20 = sma(volumes,20)
    ma50_4h = sma([b["close"] for b in h4],50)
    ma200_4h = sma([b["close"] for b in h4],200)
    h4_close_times = [b["timestamp"]+INTERVALS["4h"] for b in h4]
    rsi = rsi_wilder(closes,14)
    high20 = extremes(highs,20,True)
    high55 = extremes(highs,55,True)
    low20 = extremes([b["low"] for b in bars],20,False)
    entries, exits = [False]*len(bars), [False]*len(bars)
    for i, bar in enumerate(bars):
        hidx = bisect_right(h4_close_times, bar["timestamp"]+INTERVALS[interval])-1
        hma50 = ma50_4h[hidx] if hidx >= 0 else None
        hma200 = ma200_4h[hidx] if hidx >= 0 else None
        if strategy == "donchian_55_20_30m_ma200":
            entries[i] = high55[i] is not None and hma200 is not None and bar["close"] > high55[i] and bar["close"] > hma200
            exits[i] = low20[i] is not None and bar["close"] < low20[i]
        else:
            breakout = i > 0 and high20[i] is not None and vol20[i-1] is not None and bar["close"] > high20[i] and bar["volume"] > 2.0*vol20[i-1]
            if strategy == "volume_breakout_30m_ma50":
                entries[i] = breakout and hma50 is not None and bar["close"] > hma50
            elif strategy == "volume_breakout_30m_ma200_rsi50_70":
                entries[i] = breakout and hma200 is not None and bar["close"] > hma200 and rsi[i] is not None and 50 <= rsi[i] <= 70
            elif strategy == "volume_breakout_1h_control":
                entries[i] = breakout and hma50 is not None and bar["close"] > hma50
            exits[i] = ma20[i] is not None and bar["close"] < ma20[i]
    return {"entry":entries,"exit":exits}

def finish_trade(position, symbol, strategy, ts, raw_exit, fee_rate, scenario, exit_type):
    qty = position["qty"]
    fill_exit = raw_exit*(1-SLIP)
    fee_out = fill_exit*qty*fee_rate
    gross = (raw_exit-position["raw_entry"])*qty
    slippage = (position["fill_entry"]-position["raw_entry"])*qty + (raw_exit-fill_exit)*qty
    fees = position["fee_in"]+fee_out
    net = gross-slippage-fees
    return {**position,"symbol":symbol,"strategy":strategy,"scenario":scenario,
            "exit_timestamp":ts,"raw_exit":raw_exit,"fill_exit":fill_exit,
            "gross_pnl":gross,"slippage_cost":slippage,"fees":fees,
            "net_pnl":net,"exit_type":exit_type}

def backtest(data, sigs, start, end, strategy, fee_rate, scenario):
    indexes = {s:{b["timestamp"]:i for i,b in enumerate(rows)} for s,rows in data.items()}
    timeline = sorted({b["timestamp"] for rows in data.values() for b in rows})
    interval = "1h" if strategy.endswith("_1h_control") else "30m"
    step = INTERVALS[interval]
    midpoint = (start+end)//2
    positions, pending_entry, pending_exit, last_close = {}, set(), set(), {}
    trades, realized, peak, max_dd, max_positions = [], 0.0, CAPITAL, 0.0, 0
    for ts in timeline:
        current = {}
        for symbol, rows in data.items():
            i = indexes[symbol].get(ts)
            if i is None: continue
            bar = rows[i]; current[symbol] = (i,bar)
            if symbol in pending_exit and symbol in positions:
                trade = finish_trade(positions.pop(symbol),symbol,strategy,ts,bar["open"],fee_rate,scenario,"SIGNAL")
                trades.append(trade); realized += trade["net_pnl"]; pending_exit.discard(symbol)
            if symbol in pending_entry and symbol not in positions:
                raw = bar["open"]; fill = raw*(1+SLIP); qty = NOTIONAL/fill
                positions[symbol] = {"entry_timestamp":ts,"raw_entry":raw,"fill_entry":fill,
                                     "qty":qty,"fee_in":fill*qty*fee_rate,"notional":NOTIONAL}
                pending_entry.discard(symbol)
            last_close[symbol] = bar["close"]
        max_positions = max(max_positions,len(positions))
        unrealized = 0.0
        for symbol,p in positions.items():
            mark = last_close[symbol]*(1-SLIP)
            unrealized += (mark-p["fill_entry"])*p["qty"]-p["fee_in"]-mark*p["qty"]*fee_rate
        equity = CAPITAL+realized+unrealized
        peak = max(peak,equity)
        if peak > 0: max_dd = max(max_dd,(peak-equity)/peak*100)
        for symbol,(i,bar) in current.items():
            if symbol in positions:
                if sigs[symbol]["exit"][i]: pending_exit.add(symbol)
            elif sigs[symbol]["entry"][i] and i+1 < len(data[symbol]):
                pending_entry.add(symbol)
            if i == len(data[symbol])-1 and symbol in positions:
                trade = finish_trade(positions.pop(symbol),symbol,strategy,ts,bar["close"],fee_rate,scenario,"DATA_END")
                trades.append(trade); realized += trade["net_pnl"]; pending_exit.discard(symbol)
    wins = sum(t["net_pnl"] for t in trades if t["net_pnl"]>0)
    losses = abs(sum(t["net_pnl"] for t in trades if t["net_pnl"]<0))
    first = sum(t["net_pnl"] for t in trades if t["exit_timestamp"] < midpoint)
    second = sum(t["net_pnl"] for t in trades if t["exit_timestamp"] >= midpoint)
    fees = sum(t["fees"] for t in trades); slip = sum(t["slippage_cost"] for t in trades)
    result = {"strategy":strategy,"scenario":scenario,"fee_rate_per_side":fee_rate,
              "trade_count":len(trades),"win_rate_pct":100*sum(t["net_pnl"]>0 for t in trades)/len(trades) if trades else 0,
              "profit_factor":wins/losses if losses else (1e9 if wins else 0),
              "gross_pnl_usdt":sum(t["gross_pnl"] for t in trades),
              "net_pnl_usdt":sum(t["net_pnl"] for t in trades),"net_return_pct":100*sum(t["net_pnl"] for t in trades)/CAPITAL,
              "max_drawdown_pct":max_dd,"first_half_net_usdt":first,"first_half_return_pct":100*first/CAPITAL,
              "second_half_net_usdt":second,"second_half_return_pct":100*second/CAPITAL,
              "fees_usdt":fees,"fees_pct_of_initial_capital":100*fees/CAPITAL,
              "slippage_usdt":slip,"slippage_pct_of_initial_capital":100*slip/CAPITAL,
              "friction_usdt":fees+slip,"friction_pct_of_initial_capital":100*(fees+slip)/CAPITAL,
              "max_concurrent_positions":max_positions,"trades":trades}
    gates = {"positive_both_halves":first>0 and second>0,"drawdown_below_35pct":max_dd<35,
             "profit_factor_above_1_1":result["profit_factor"]>1.1,"at_least_50_trades":len(trades)>=50}
    result["gates"] = gates
    result["passed"] = all(gates.values())
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--start",default="2025-12-15")
    parser.add_argument("--end")
    parser.add_argument("--output-dir",default="task033-output")
    args=parser.parse_args()
    start=day_ms(args.start)
    end=day_ms(args.end)+86_400_000-1 if args.end else int(datetime.now(timezone.utc).timestamp()*1000)
    out=Path(args.output_dir);out.mkdir(parents=True,exist_ok=True)
    raw={}
    for symbol in SYMBOLS:
        raw[symbol]={}
        for interval in ("30m","1h","4h"):
            rows=fetch(symbol,interval,start,end)
            raw[symbol][interval]=rows
            path=out/f"{symbol}_{interval}.csv"
            with path.open("w",newline="",encoding="utf-8") as handle:
                writer=csv.DictWriter(handle,fieldnames=["timestamp","open","high","low","close","volume"])
                writer.writeheader();writer.writerows(rows)
    coverage=[]
    for symbol,frames in raw.items():
        coverage.append({"symbol":symbol,**{f"bars_{iv}":len(rows) for iv,rows in frames.items()},
                         "first_30m_utc":datetime.fromtimestamp(frames["30m"][0]["timestamp"]/1000,timezone.utc).isoformat(),
                         "last_30m_utc":datetime.fromtimestamp(frames["30m"][-1]["timestamp"]/1000,timezone.utc).isoformat(),
                         "first_1h_utc":datetime.fromtimestamp(frames["1h"][0]["timestamp"]/1000,timezone.utc).isoformat()})
    definitions={
      "volume_breakout_30m_ma50":{"interval":"30m","entry":"Close above prior 20 completed 30m highs AND current volume >2x prior 20-bar average AND close above latest fully closed 4h SMA50.","exit":"Close below current 20-bar SMA."},
      "donchian_55_20_30m_ma200":{"interval":"30m","entry":"Close above prior 55 completed 30m highs AND close above latest fully closed 4h SMA200.","exit":"Close below prior 20 completed 30m lows."},
      "volume_breakout_30m_ma200_rsi50_70":{"interval":"30m","entry":"Volume breakout as defined above AND close above latest fully closed 4h SMA200 AND RSI14 between 50 and 70 inclusive.","exit":"Close below current 20-bar SMA."},
      "volume_breakout_1h_control":{"interval":"1h","entry":"Same volume breakout (prior 20 highs, volume >2x prior 20 average) on 1h AND close above latest fully closed 4h SMA50.","exit":"Close below current 20-bar SMA on 1h."}}
    all_results={}
    for strategy in STRATEGIES:
        iv=definitions[strategy]["interval"]
        signals={s:build_signals(raw[s][iv],raw[s]["4h"],iv,strategy) for s in SYMBOLS}
        for scenario,rate in (("taker_0.10pct",TAKER),("maker_hypothetical_0.02pct",MAKER)):
            result=backtest({s:raw[s][iv] for s in SYMBOLS},signals,start,end,strategy,rate,scenario)
            all_results[f"{strategy}__{scenario}"]=result
            print(strategy,scenario,json.dumps({k:v for k,v in result.items() if k not in ("trades","gates")}|{"gates":result["gates"]}),flush=True)
    ledger=[t for result in all_results.values() for t in result.pop("trades")]
    fields=["strategy","scenario","symbol","entry_timestamp","exit_timestamp","raw_entry","fill_entry","raw_exit","fill_exit","qty","notional","gross_pnl","slippage_cost","fees","net_pnl","exit_type"]
    with (out/"trades.csv").open("w",newline="",encoding="utf-8") as handle:
        writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader()
        for trade in ledger:writer.writerow({k:trade.get(k,"") for k in fields})
    hashes={}
    for path in sorted(out.glob("*.csv")):
        hashes[path.name]={"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"rows":sum(1 for _ in path.open(encoding="utf-8"))-1}
    payload={"task":"TASK-033","period_start_utc":datetime.fromtimestamp(start/1000,timezone.utc).isoformat(),
             "period_end_utc":datetime.fromtimestamp(end/1000,timezone.utc).isoformat(),
             "split_midpoint_utc":datetime.fromtimestamp((start+end)//2/1000,timezone.utc).isoformat(),
             "universe":SYMBOLS,"coverage":coverage,"capital_usdt":CAPITAL,"notional_per_symbol_usdt":NOTIONAL,
             "max_positions":len(SYMBOLS),"slippage_per_side_bps":5,
             "commission_scenarios":{"taker_0.10pct":TAKER,"maker_hypothetical_0.02pct":MAKER},
             "maker_warning":"Maker scenario is hypothetical: same next-open fill assumption with lower maker fee; actual limit-order execution is not guaranteed and may be partial or missed.",
             "definitions":definitions,"results":all_results,"dataset_hashes":hashes,"ledger_rows":len(ledger),
             "selection_rule":"Taker only: net PnL >0 in both halves, max DD <35%, PF >1.1, at least 50 completed trades; all required."}
    (out/"results.json").write_text(json.dumps(payload,indent=2,allow_nan=False),encoding="utf-8")
    lines=["# TASK-033 — Scalping round 2","",f"- Period: {payload['period_start_utc']} — {payload['period_end_utc']}",
           "- Source: Binance Spot public klines only; BTC, ETH, SOL.",
           "- Capital: 10,000 USDT; fixed notional 500 USDT per symbol; one position per symbol; max 3 concurrent.",
           "- Execution: signal at completed candle close, entry/exit at next candle open; Spot LONG only; no stops.",
           "- Slippage: adverse 5 bps on entry and 5 bps on exit in both fee scenarios.",
           "- Taker fee: 0.10% per side. Maker fee: hypothetical 0.02% per side; limit fill is not guaranteed.",
           "", "## Data coverage","", "| Symbol | 30m candles | 1h candles | 4h candles | 30m start | 30m end |","|---|---:|---:|---:|---|---|"]
    for row in coverage:lines.append(f"| {row['symbol']} | {row['bars_30m']} | {row['bars_1h']} | {row['bars_4h']} | {row['first_30m_utc']} | {row['last_30m_utc']} |")
    lines += ["","## Results — taker and maker","",
      "| Candidate | Fee scenario | Trades | Net PnL USDT | Net % | Max DD | PF | H1 | H2 | Fees USDT (% capital) | Slippage USDT | Selection (taker only) |",
      "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for key,r in all_results.items():
        pf="∞" if r["profit_factor"]>=1e8 else f"{r['profit_factor']:.3f}"
        verdict=("PASS" if r["passed"] else "FAIL") if r["scenario"]=="taker_0.10pct" else "INFO ONLY"
        lines.append(f"| {r['strategy']} | {r['scenario']} | {r['trade_count']} | {r['net_pnl_usdt']:.2f} | {r['net_return_pct']:.2f}% | {r['max_drawdown_pct']:.2f}% | {pf} | {r['first_half_return_pct']:.2f}% | {r['second_half_return_pct']:.2f}% | {r['fees_usdt']:.2f} ({r['fees_pct_of_initial_capital']:.3f}%) | {r['slippage_usdt']:.2f} | {verdict} |")
    lines += ["","## Frozen selection rule","",
      "Taker only: net PnL must be positive in both halves, max drawdown <35%, PF >1.1 and at least 50 completed trades. All four conditions are mandatory. Maker scenario is informational only and cannot activate Scalping.",
      "","## Candidate definitions",""]
    for name,definition in definitions.items():lines.append(f"- **{name} ({definition['interval']}):** Entry: {definition['entry']} Exit: {definition['exit']}")
    lines += ["","## Methodology and limitations","",
      "- Binance Spot public klines; no derivatives, leverage, short positions or cross-exchange fallback.",
      "- 4h moving averages use only the latest fully closed 4h candle to avoid look-ahead.",
      "- Both fee scenarios use identical next-open fills and adverse 5 bps per side. Maker is an optimistic fee-only sensitivity, not a realistic queue/fill simulation.",
      "- 30m/1h signal calculated on candle close and executed at next candle open. Positions remaining at each symbol's final candle close are liquidated at that close.",
      "- Fixed universe of BTC/ETH/SOL; historical survivorship and exchange listing history limitations remain.",
      "- Split attribution is based on trade exit timestamp relative to midpoint of requested UTC window.",
      "","## Dataset SHA-256","", "| File | Rows | SHA-256 |","|---|---:|---|"]
    for name,meta in hashes.items():lines.append(f"| {name} | {meta['rows']} | {meta['sha256']} |")
    lines += ["",f"Full trade ledger: {len(ledger)} rows in trades.csv; machine-readable metrics in results.json.",""]
    (out/"SCALPING_ROUND2_REPORT.md").write_text("\n".join(lines),encoding="utf-8")
    print("FINAL SUMMARY",json.dumps({k:{a:b for a,b in v.items() if a not in ("trades",)} for k,v in all_results.items()},indent=2),flush=True)

if __name__=="__main__": main()
