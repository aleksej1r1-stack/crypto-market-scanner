#!/usr/bin/env python3
"""Publish TASK-004 results and mark the task done only after a completed backtest."""
import json, os
from pathlib import Path
from datetime import datetime, timezone

root=Path(".")
report_path=root/"research/TOP100_SELECTION_REPORT.md"
summary=Path("/tmp/binance_top100_summary.json")
if not summary.exists():
    summary=root/"research/results/binance_top100_summary.json"
data=json.loads(summary.read_text(encoding="utf-8")) if summary.exists() else {"status":"NOT_RUN"}
status=data.get("status","UNKNOWN")
lines=[
"# TASK-004 — Binance Spot top-100 daily volume universe",
"",
"Date: 2026-12-14",
"Branch: research/top100-selection",
"",
"## Status",
"",
f"**{status}**",
"",
"## Frozen method",
"",
"- Binance Spot BASEUSDT; official public REST host data-api.binance.vision.",
"- Evaluation: 2022-01-01 through the latest completed 4H candle available to the run; warm-up from 2021-04-01.",
"- Candidate pool: current TRADING Spot USDT exchangeInfo symbols plus the same 14 legacy baseline symbols; not a complete historical delisted-symbol catalogue.",
"- Universe refresh: once per UTC daily close. At the close, rank by the sum of the six latest fully closed 4H USDT quote-volume bars, apply the unchanged 5,000,000 USDT floor and the same stablecoin, wrapped/bridged, leveraged-token, 230-daily-candle and ACE incident filters; top 100 is held for the following UTC day.",
"- Initial 2022-01-01 universe is seeded from the last fully closed 4H candle ending at that boundary, avoiding same-day look-ahead.",
"- Strategy A, signal ranking, max 15 positions, 5% shared equity per position, 0.1% fee each side, and 0/2/5 bps slippage are unchanged from TASK-003.",
"- Sequential requests with 0.25-second pauses; HTTP 429 stops immediately. CoinGecko is not called.",
"",
]
if status=="COMPLETED":
    dl=data["download"]
    dyn=data["dynamic_top100_daily"]
    fixed=data["fixed14_same_engine"]
    top500_path=root/"research/results/binance_top500_summary.json"
    top500_data=json.loads(top500_path.read_text(encoding="utf-8")) if top500_path.exists() else {}
    top500=top500_data.get("dynamic_top500",{})
    lines += [
        "## Data coverage",
        "",
        f"- Source: {dl.get('source')}",
        f"- Candidate symbols downloaded: {data.get('candidate_symbol_count')}; evaluation 4H timestamps: {data.get('timeline',{}).get('4h_timestamps')}",
        f"- First/last 4H open: {data.get('timeline',{}).get('first_utc')} — {data.get('timeline',{}).get('last_utc')}",
        f"- Requests: {dl.get('requests')}; klines calls: {dl.get('klines_calls')}; closed 4H bars: {dl.get('bars_received')}; request pause: {dl.get('request_pause_seconds')}s",
        f"- Candidate-pool limitation: {dl.get('candidate_pool_note')}",
        "",
        "## Top-100 daily selection results",
        "",
    ]
    for slip,m in dyn["scenarios"].items():
        lines.append(f"- Slippage {slip} bps/side: {m['trade_count']} trades; return {m['return_pct']:.2f}%; max DD {m['max_drawdown_pct']:.2f}%; win rate {m['win_rate_pct']:.2f}%; fees {m['fees_usdt']:.2f} USDT.")
    sel=dyn["selection"]
    lines += [
        f"- Eligible assets mean/median/max: {sel['eligible_mean']:.1f}/{sel['eligible_median']:.0f}/{sel['eligible_max']}.",
        f"- Top-100 retained per 4H close, mean: {sel['top100_mean']:.1f}; daily refreshes: {sel['daily_universe_refreshes']}.",
        f"- Strategy A signals mean/median/max per 4H close: {sel['signals_mean']:.2f}/{sel['signals_median']:.0f}/{sel['signals_max']}; accepted entries mean/max: {sel['accepted_mean']:.2f}/{sel['accepted_max']}.",
        f"- Top-3 net PnL: {dyn['top3_0bps']}.",
        "",
        "### Yearly results (0 bps)",
        "",
    ]
    for x in dyn["yearly_0bps"]:
        lines.append(f"- {x['period']}: {x.get('trades')} trades; return {x.get('return_pct',0):.2f}%; max DD {x.get('max_drawdown_pct',0):.2f}%; win rate {x.get('win_rate_pct',0):.2f}%; fees {x.get('fees_usdt',0):.2f} USDT.")
    lines += ["", "### First and second half (0 bps)", ""]
    for x in dyn["halves_0bps"]:
        lines.append(f"- {x['period']}: {x.get('trades')} trades; return {x.get('return_pct',0):.2f}%; max DD {x.get('max_drawdown_pct',0):.2f}%; win rate {x.get('win_rate_pct',0):.2f}%; fees {x.get('fees_usdt',0):.2f} USDT.")
    lines += [
        "",
        "## Three-way comparison (0 bps/side)",
        "",
        "| Variant | Trades | Return | Max DD | Win rate | Fees USDT |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    def row(label,m):
        return f"| {label} | {m.get('trade_count','n/a')} | {m.get('return_pct',0):.2f}% | {m.get('max_drawdown_pct',0):.2f}% | {m.get('win_rate_pct',0):.2f}% | {m.get('fees_usdt',0):.2f} |"
    fixed0=fixed["scenarios"]["0"]
    top100_0=dyn["scenarios"]["0"]
    top500_0=top500.get("scenarios",{}).get("0",{})
    lines += [row("Fixed-14, same-engine rerun",fixed0),row("Top-100 daily",top100_0),row("Top-500 daily, TASK-003",top500_0),"",
              "### Annual and half-period cross-variant comparison (0 bps)",
              "",
              "Each row reports trades closed in the period, period return, maximum drawdown and fees. TASK-003 figures are carried over from its completed result artifact.",
              ""]
    for label,obj in [("Fixed-14",fixed),("Top-100 daily",dyn),("Top-500",top500)]:
        lines.append(f"**{label}**")
        for x in obj.get("yearly_0bps",[]):
            lines.append(f"- {x['period']}: {x.get('trades','n/a')} trades; {x.get('return_pct',0):.2f}% return; {x.get('max_drawdown_pct',0):.2f}% DD; {x.get('fees_usdt',0):.2f} USDT fees.")
        for x in obj.get("halves_0bps",[]):
            lines.append(f"- {x['period']}: {x.get('trades','n/a')} trades; {x.get('return_pct',0):.2f}% return; {x.get('max_drawdown_pct',0):.2f}% DD; {x.get('fees_usdt',0):.2f} USDT fees.")
        lines.append(f"- Top-3 net PnL: {obj.get('top3_0bps',[])}")
        if "selection" in obj:
            ss=obj["selection"]
            lines.append(f"- Eligible assets mean: {ss.get('eligible_mean','n/a')}; Strategy A signals mean per 4H close: {ss.get('signals_mean','n/a')}.")
        lines.append("")
    t=top100_0
    f=fixed0
    if t["return_pct"]>f["return_pct"] and t["max_drawdown_pct"]<f["max_drawdown_pct"]:
        conclusion="Top-100 daily outperformed fixed-14 on both 0-bps return and maximum drawdown in this same-engine run."
    elif t["return_pct"]<f["return_pct"] and t["max_drawdown_pct"]>f["max_drawdown_pct"]:
        conclusion="Top-100 daily underperformed fixed-14 on both 0-bps return and maximum drawdown in this same-engine run."
    else:
        conclusion="Top-100 daily did not dominate fixed-14 on both 0-bps return and maximum drawdown; the result is mixed."
    lines += [
        "## Conclusion",
        "",
        conclusion,
        "Dynamic selection is not validated merely by a better headline return: the comparison retains current-catalogue survivorship bias, and TASK-003's archived fixed-14 baseline did not reproduce exactly (its 271-trade rerun differed from the 256-trade archived reference). Do not change the production universe based on this experiment alone.",
        "",
        "## Limitations",
        "",
        "- Current exchangeInfo plus legacy fixed-14 is not a full historical catalogue; delisted assets outside this pool are absent (survivorship bias).",
        "- Daily volume rank is exchange-specific rolling quote volume, not market capitalization.",
        "- No CoinGecko, Bybit, alternate exchange, or future data used.",
        "- 5 bps slippage is a sensitivity scenario, not an execution-cost forecast.",
    ]
else:
    lines += [
        "## Data coverage",
        "",
        f"- Exact error: {data.get('error','summary file not produced')}",
        f"- Download summary: {data.get('download',{})}",
        "",
        "No performance values are inferred or replaced with zero. The top-500 and fixed-14 reference numbers remain context only; this task's top-100 test is not measured.",
        "",
        "## Conclusion",
        "",
        "INCONCLUSIVE — data was not fully retrieved and the top-100 experiment was not completed.",
    ]
lines += ["", "## Reproducibility", "", f"- Generated: {datetime.now(timezone.utc).isoformat()}", "- Research script: research/binance_top100_daily_backtest.py", "- Raw market data was fetched sequentially from the public Binance REST endpoint; no API secrets are used.", ""]
report_path.write_text("\n".join(lines),encoding="utf-8")

if status=="COMPLETED":
    task_path=root/"tasks/TASK-004-top100-selection-research.md"
    if task_path.exists():
        task=task_path.read_text(encoding="utf-8")
        task=task.replace("Статус: TODO","Статус: DONE")
        sha=os.environ.get("GITHUB_SHA","")
        addition=f"\n\n## Виконання\n- Звіт: research/TOP100_SELECTION_REPORT.md\n- Гілка: research/top100-selection\n- Workflow source commit: https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/{sha}\n- Engine: https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/476d952d954903b04bed81818f4c6cb52c1e9527\n- Tests: https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/2e21487bf8dc131028fb924685daea3c13ecd396\n- Workflow: https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/7940d5358d710f214057b01ef4352c3e5dd91c02\n- Publisher: https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/74258804a8bd3e1803bed39bfd5b67a2898ac710\n"
        if "## Виконання" not in task:
            task += addition
        task_path.write_text(task,encoding="utf-8")
