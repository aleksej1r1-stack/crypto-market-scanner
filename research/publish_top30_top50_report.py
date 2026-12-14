#!/usr/bin/env python3
"""Publish TASK-005 top-30/top-50 results; mark DONE only after measured completion."""
import json, os
from pathlib import Path
from datetime import datetime, timezone

ROOT=Path(".")
SUMMARY=Path("/tmp/binance_top30_top50_summary.json")
if not SUMMARY.exists():
    SUMMARY=ROOT/"research/results/binance_top30_top50_summary.json"
data=json.loads(SUMMARY.read_text(encoding="utf-8")) if SUMMARY.exists() else {"status":"NOT_RUN"}
status=data.get("status","UNKNOWN")
report=ROOT/"research/TOP30_TOP50_SELECTION_REPORT.md"
lines=[
"# TASK-005 — Binance Spot daily top-30 and top-50 selection research",
"",
f"Generated: {datetime.now(timezone.utc).isoformat()}",
"Branch: research/top30-top50-selection",
"",
"## Status",
"",
f"**{status}**",
"",
"## Frozen method",
"",
"- Binance Spot BASEUSDT, public REST data-api.binance.vision; evaluation 2022-01-01 through the latest completed 4H candle, warm-up from 2021-04-01.",
"- Daily UTC universe refresh, using the sum of the six latest fully closed 4H USDT quote-volume bars; 5,000,000 USDT rolling-volume floor.",
"- The only strategy parameter changed from TASK-004 is universe size: both top-30 and top-50 are calculated in the same run from the same prepared candle data. Strategy A, signal ranking, filters, ACE exclusion from 2026-11-22, 230 completed daily candles, max 15 positions, 5% shared equity per position, 0.1% fee each side, and 0/2/5 bps slippage remain unchanged.",
"- Initial 2022-01-01 universe uses the last fully closed 4H bar ending at the boundary; no same-day look-ahead.",
"- Sequential requests with 0.25-second pauses; HTTP 429 stops immediately. CoinGecko is not called; Bybit is not used.",
"",
"## TASK-004 data reuse decision",
"",
"- Reused TASK-003 and TASK-004 completed JSON result artifacts strictly for the historical comparison tables (their measured summary metrics, yearly/half-period summaries and top-3 contributions).",
"- TASK-004's stored summary contains aggregate metrics and trade records, but not the raw 4H OHLCV candle arrays needed to recompute top-30/top-50 membership and signals. Its runner's downloaded candle data was not persisted as a reusable artifact. Therefore the top-30/top-50 run obtains the candles again from the same official Binance REST host using the same sequential request/pacing method; it does not pretend the previous summary is candle data.",
"- The fresh run's exchangeInfo snapshot defines the candidate symbols for this run. As in TASK-003/004, this is current TRADING Spot USDT exchangeInfo plus the legacy fixed-14 symbols, not a complete historical delisted-market catalogue.",
"",
]
def pct(v): return f"{v:.2f}%"
def money(v): return f"{v:.2f}"
def metric_line(label,m):
    return f"- {label}: {m['trade_count']} trades; return {pct(m['return_pct'])}; max DD {pct(m['max_drawdown_pct'])}; win rate {pct(m['win_rate_pct'])}; fees {money(m['fees_usdt'])} USDT."
def append_variant(name,obj):
    lines.append(f"### {name}")
    for slip in ("0","2","5"):
        lines.append(metric_line(f"Slippage {slip} bps/side",obj["scenarios"][slip]))
    sel=obj["selection"]
    lines.extend([
        f"- Eligible assets mean/median/max: {sel['eligible_mean']:.2f}/{sel['eligible_median']:.0f}/{sel['eligible_max']}.",
        f"- Retained universe mean/median: {sel['retained_mean']:.2f}/{sel['retained_median']:.2f}.",
        f"- Strategy A signals mean/median/max per 4H close: {sel['signals_mean']:.4f}/{sel['signals_median']:.0f}/{sel['signals_max']}.",
        f"- Mean/median overlap with the available fixed-14 symbols: {sel['fixed14_intersection_mean']:.2f}/{sel['fixed14_intersection_median']:.0f} assets per 4H close.",
        f"- Daily universe refreshes: {sel['daily_universe_refreshes']}; initial eligible assets: {sel['initial_eligible_assets']}.",
        f"- Top-3 net PnL at 0 bps: {obj['top3_0bps']}.",
        "",
        "#### Yearly results (0 bps/side)",
        "",
    ])
    for x in obj["yearly_0bps"]:
        lines.append(f"- {x['period']}: {x.get('trades','n/a')} trades; return {pct(x.get('return_pct',0))}; max DD {pct(x.get('max_drawdown_pct',0))}; win rate {pct(x.get('win_rate_pct',0))}; fees {money(x.get('fees_usdt',0))} USDT.")
    lines.extend(["","#### First and second half (0 bps/side)",""])
    for x in obj["halves_0bps"]:
        lines.append(f"- {x['period']}: {x.get('trades','n/a')} trades; return {pct(x.get('return_pct',0))}; max DD {pct(x.get('max_drawdown_pct',0))}; win rate {pct(x.get('win_rate_pct',0))}; fees {money(x.get('fees_usdt',0))} USDT.")
    lines.append("")

if status=="COMPLETED":
    d30=data["dynamic_top30_daily"]
    d50=data["dynamic_top50_daily"]
    fixed=data["fixed14_same_engine"]
    t100_path=ROOT/"research/results/binance_top100_summary.json"
    t500_path=ROOT/"research/results/binance_top500_summary.json"
    t100_data=json.loads(t100_path.read_text(encoding="utf-8")) if t100_path.exists() else {}
    t500_data=json.loads(t500_path.read_text(encoding="utf-8")) if t500_path.exists() else {}
    t100=t100_data.get("dynamic_top100_daily",{})
    t500=t500_data.get("dynamic_top500",{})
    dl=data["download"]
    tl=data["timeline"]
    lines += [
        "## Data coverage",
        "",
        f"- Source: {dl.get('source')}; candidate symbols: {data.get('candidate_symbol_count')}; evaluation 4H timestamps: {tl.get('4h_timestamps')}.",
        f"- First/last 4H open: {tl.get('first_utc')} — {tl.get('last_utc')}.",
        f"- Requests: {dl.get('requests')}; klines calls: {dl.get('klines_calls')}; closed 4H bars: {dl.get('bars_received')}; request pause: {dl.get('request_pause_seconds')}s; HTTP 429: {dl.get('rate_limited')}.",
        f"- Candidate-pool limitation: {dl.get('candidate_pool_note')}.",
        "",
        "## Detailed top-30 and top-50 results",
        "",
    ]
    append_variant("Top-30 daily",d30)
    append_variant("Top-50 daily",d50)
    lines += [
        "## Five-variant comparison (0 bps/side)",
        "",
        "| Variant | Trades | Return | Max DD | Win rate | Fees USDT |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    variants=[
        ("Fixed-14, same-engine rerun",fixed["scenarios"]["0"]),
        ("Top-30 daily",d30["scenarios"]["0"]),
        ("Top-50 daily",d50["scenarios"]["0"]),
        ("Top-100 daily, TASK-004",t100.get("scenarios",{}).get("0",{})),
        ("Top-500 daily, TASK-003",t500.get("scenarios",{}).get("0",{})),
    ]
    for name,m in variants:
        if m: lines.append(f"| {name} | {m.get('trade_count','n/a')} | {pct(m.get('return_pct',0))} | {pct(m.get('max_drawdown_pct',0))} | {pct(m.get('win_rate_pct',0))} | {money(m.get('fees_usdt',0))} |")
        else: lines.append(f"| {name} | n/a | n/a | n/a | n/a | n/a |")
    lines += ["","### Yearly and half-period comparison (0 bps/side)","","For the five variants, each period lists trades closed, period return, maximum drawdown and fees. Earlier TASK-003/TASK-004 figures are carried over from their completed result artifacts.",""]
    def append_periods(name,obj):
        lines.append(f"**{name}**")
        if not obj:
            lines.append("- Prior result artifact unavailable.")
            return
        for x in obj.get("yearly_0bps",[]):
            lines.append(f"- {x['period']}: {x.get('trades','n/a')} trades; {pct(x.get('return_pct',0))}; DD {pct(x.get('max_drawdown_pct',0))}; fees {money(x.get('fees_usdt',0))} USDT.")
        for x in obj.get("halves_0bps",[]):
            lines.append(f"- {x['period']}: {x.get('trades','n/a')} trades; {pct(x.get('return_pct',0))}; DD {pct(x.get('max_drawdown_pct',0))}; fees {money(x.get('fees_usdt',0))} USDT.")
        lines.append(f"- Top-3 net PnL: {obj.get('top3_0bps',[])}")
        lines.append("")
    append_periods("Fixed-14 same-engine",fixed)
    append_periods("Top-30 daily",d30)
    append_periods("Top-50 daily",d50)
    append_periods("Top-100 daily",t100)
    append_periods("Top-500 daily",t500)
    f0=fixed["scenarios"]["0"]
    dd_limit=f0["max_drawdown_pct"]+10.0
    checks=[]
    for name,obj in [("Top-30",d30),("Top-50",d50)]:
        total=obj["scenarios"]["0"]
        halves=obj["halves_0bps"]
        checks.append({
            "name":name,
            "positive_total":total["return_pct"]>0,
            "positive_first_half":len(halves)>0 and halves[0].get("return_pct",-1)>0,
            "positive_second_half":len(halves)>1 and halves[1].get("return_pct",-1)>0,
            "drawdown_ok":total["max_drawdown_pct"]<=dd_limit,
            "return":total["return_pct"],
            "dd":total["max_drawdown_pct"],
            "halves":[x.get("return_pct") for x in halves],
        })
    for c in checks:
        c["passes"]=c["positive_total"] and c["positive_first_half"] and c["positive_second_half"] and c["drawdown_ok"]
    winners=[x["name"] for x in checks if x["passes"]]
    lines += [
        "## Pre-registered decision rule",
        "",
        f"- Drawdown ceiling: fixed-14 same-engine maximum DD + 10 percentage points = {pct(dd_limit)} (fixed-14 DD: {pct(f0['max_drawdown_pct'])}).",
        "- A dynamic universe qualifies only if total-period return is positive, both half-period returns are positive, and total-period maximum drawdown is no more than that ceiling.",
        "",
    ]
    for c in checks:
        lines.append(f"- {c['name']}: total return {pct(c['return'])}; half-period returns {', '.join(pct(v) for v in c['halves'])}; max DD {pct(c['dd'])}; checks total+={c['positive_total']}, first_half+={c['positive_first_half']}, second_half+={c['positive_second_half']}, DD_ok={c['drawdown_ok']}; PASS={c['passes']}.")
    lines += ["","## Decision",""]
    if winners:
        lines.append("Candidate for a separately reviewed next research stage: "+", ".join(winners)+". This does not authorize any production-universe change; owner and Muse approval remain required.")
    else:
        lines.append("Neither top-30 nor top-50 meets all three pre-registered conditions. Close dynamic volume-based selection for this Strategy A research path; build the scanner around fixed coins. Production still changes only after a separate explicit decision by Oleksii and Muse.")
    lines += [
        "",
        "## Limitations",
        "",
        "- Survivorship bias: current Binance exchangeInfo does not reconstruct all historical delisted pairs; legacy fixed-14 additions are not a full historical market catalogue.",
        "- Binance rolling quote volume is exchange-specific trading activity, not market capitalization.",
        "- TASK-003/TASK-004 comparison rows come from their existing completed artifacts, while top-30/top-50 and fixed-14 are rerun in this same TASK-005 execution. The fresh candidate exchangeInfo snapshot can differ from previous runs.",
        "- No CoinGecko, Bybit, alternate exchange, or future data was used.",
        "- 5 bps slippage is a sensitivity scenario, not an execution-cost forecast.",
        "",
        "## Reproducibility",
        "",
        "- Engine: research/binance_top30_top50_daily_backtest.py.",
        "- Result artifact: research/results/binance_top30_top50_summary.json.",
        "- Raw candles fetched sequentially from the public Binance Spot REST API; no secrets.",
        "",
    ]
else:
    lines += [
        "## Data coverage",
        "",
        f"- Exact error: {data.get('error','summary file not produced')}",
        f"- Download status: {data.get('download',{})}",
        "",
        "Top-30/top-50 performance is NOT MEASURED. No zero values or estimates are substituted.",
        "",
        "## Conclusion",
        "",
        "INCONCLUSIVE — the historical data pipeline did not complete. Do not infer a production decision from this run.",
        "",
        "## Limitations",
        "",
        "- Candidate pool remains subject to historical delisting survivorship bias.",
        "- Binance rolling quote volume is not market capitalization.",
        "",
    ]
report.write_text("\n".join(lines),encoding="utf-8")

if status=="COMPLETED":
    task=ROOT/"tasks/TASK-005-top30-top50-selection-research.md"
    if task.exists():
        t=task.read_text(encoding="utf-8").replace("Статус: TODO","Статус: DONE")
        sha=os.environ.get("GITHUB_SHA","")
        addition=(
            "\n\n## Виконання\n"
            "- Звіт: research/TOP30_TOP50_SELECTION_REPORT.md\n"
            "- Гілка: research/top30-top50-selection\n"
            "- Engine commit: https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/2b0f1092f9cb1ff4ef01ce83b0cdc3cc4053c4b6\n"
            "- Tests commit: https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/c58f5065602975efc53efb7eb2d3e18f466501c4\n"
            "- Workflow commit: https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/28033c452245432fa2b861dfda5d1f89c29c971f\n"
            f"- Publisher commit: https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/{sha}\n"
        )
        if "## Виконання" not in t: t+=addition
        task.write_text(t,encoding="utf-8")
