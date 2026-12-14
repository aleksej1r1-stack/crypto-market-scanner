#!/usr/bin/env python3
"""Publish measured TASK-003 source results without retrying any blocked source."""
import json
from pathlib import Path
from datetime import datetime, timezone

root=Path(".")
report_path=root/"research/TOP500_SELECTION_REPORT.md"
report=report_path.read_text(encoding="utf-8")
binance_path=Path("/tmp/binance_top500_summary.json")
if not binance_path.exists():
    binance_path=root/"research/results/binance_top500_summary.json"
if binance_path.exists():
    data=json.loads(binance_path.read_text(encoding="utf-8"))
    status=data.get("status","UNKNOWN")
    if status=="COMPLETED":
        status_line="Статус: MEASURED — Binance historical volume-universe experiment completed; inspect coverage and survivorship limitations below."
    elif status=="ABORTED_429":
        status_line="Статус: BLOCKED — data-api.binance.vision повернув HTTP 429; Binance джерело зупинено без повтору."
    elif status=="FAILED":
        status_line="Статус: FAILED — Binance backtest завершився помилкою; точний текст наведено в результатах запуску."
    else:
        status_line=f"Статус: BLOCKED — Binance data-api experiment status {status}; exact error recorded below."
    lines=report.splitlines()
    for i,line in enumerate(lines):
        if line.startswith("Статус:"):
            lines[i]=status_line
            break
    report="\n".join(lines)+"\n"

parts=[]
for label,path in [
    ("Binance five-year primary test",binance_path),
    ("CoinGecko one-year control",Path("/tmp/coingecko_top500_summary.json")),
]:
    if not path.exists():
        fallback=root/"research/results"/path.name
        if fallback.exists():
            path=fallback
    if not path.exists():
        parts.append("## "+label+"\n\nStatus: NOT RUN — summary file not produced.\n")
        continue
    data=json.loads(path.read_text(encoding="utf-8"))
    parts.append(f"## {label}\n\nStatus: **{data.get('status','UNKNOWN')}**\n\n")
    if label.startswith("Binance"):
        dl=data.get("download",{})
        parts.append(
            f"- Source: {dl.get('source',data.get('source','n/a'))}\n"
            f"- Candidate symbols with downloaded data: {data.get('candidate_symbol_count','n/a')}\n"
            f"- Evaluation timestamps: {data.get('timeline',{}).get('4h_timestamps','n/a')}\n"
            f"- First / last 4H open: {data.get('timeline',{}).get('first_utc','n/a')} — {data.get('timeline',{}).get('last_utc','n/a')}\n"
            f"- Total requests: {dl.get('requests','n/a')}; kline calls: {dl.get('klines_calls','n/a')}; closed 4H bars: {dl.get('bars_received','n/a')}\n"
            f"- Current exchangeInfo USDT symbols: {dl.get('current_exchange_info_usdt_symbols','n/a')}; candidate pool: {dl.get('candidate_symbols','n/a')}; symbols with data: {dl.get('symbols_with_data','n/a')}; symbols without data: {dl.get('symbols_without_data','n/a')}\n"
            f"- Request pacing: {dl.get('request_pause_seconds','n/a')} seconds between requests; kline limit: {dl.get('limit_per_request','n/a')}\n"
            f"- Candidate-pool limitation: {dl.get('candidate_pool_note','n/a')}\n"
        )
        if data.get("status")=="COMPLETED":
            dyn=data["dynamic_top500"]; fixed=data["fixed14_same_engine"]
            parts.append("\n### Binance dynamic rolling-volume top-500 proxy\n\n")
            for slip,metrics in dyn["scenarios"].items():
                parts.append(f"- Slippage {slip} bps/side: {metrics['trade_count']} trades; return {metrics['return_pct']:.2f}%; max DD {metrics['max_drawdown_pct']:.2f}%; win rate {metrics['win_rate_pct']:.2f}%; fees {metrics['fees_usdt']:.2f} USDT; max open positions {metrics['max_open_positions']}.\n")
            sel=dyn["selection"]
            parts.append(
                f"- Eligible assets after filters (mean/median/max): {sel['eligible_mean']:.1f} / {sel['eligible_median']:.0f} / {sel['eligible_max']}\n"
                f"- Retained top-500 assets per 4H close (mean): {sel['top500_mean']:.1f}\n"
                f"- Strategy A signals within top-500 (mean/median/max per 4H close): {sel['signals_mean']:.2f} / {sel['signals_median']:.0f} / {sel['signals_max']}\n"
                f"- Accepted entries (mean/max per 4H close): {sel['accepted_mean']:.2f} / {sel['accepted_max']}\n"
                f"- Top-3 net PnL: {dyn['top3_0bps']}\n"
                f"- Yearly results (0 bps): {dyn['yearly_0bps']}\n"
                f"- First/second half results (0 bps): {dyn['halves_0bps']}\n"
                f"- Top-15 inclusion frequency: {dyn['top15_frequency'][:30]}\n"
            )
            parts.append("\n### Fixed-14 re-run using the same engine and downloaded source\n\n")
            for slip,metrics in fixed["scenarios"].items():
                parts.append(f"- Slippage {slip} bps/side: {metrics['trade_count']} trades; return {metrics['return_pct']:.2f}%; max DD {metrics['max_drawdown_pct']:.2f}%; win rate {metrics['win_rate_pct']:.2f}%; fees {metrics['fees_usdt']:.2f} USDT.\n")
            parts.append(f"- Baseline reproduction matches archived reference: {data['baseline_reproduction_gate']['matches_reference']} (expected 256 trades, +37.08%, DD 23.83%).\n")
            parts.append(f"- Missing fixed-14 assets: {data.get('fixed14_assets_missing',[])}\n")
        else:
            parts.append(f"- Exact error: {data.get('error','unknown')}\n- Download summary: {dl}\n")
    else:
        parts.append(
            f"- Candidate pool: {data.get('candidate_pool_count','n/a')} current top-1,000 IDs\n"
            f"- API requests including HTTP 429: {data.get('requests','n/a')}; completed historical chart calls: {data.get('historical_chart_calls_completed',data.get('assets_ok','n/a'))}; rejected 429: {data.get('historical_chart_calls_rejected_429','n/a')}\n"
            f"- Historical chart calls failed: {data.get('assets_failed','n/a')}\n"
            f"- Daily observations: {data.get('daily_timestamp_count','n/a')}; first/last: {data.get('first_day','n/a')} — {data.get('last_day','n/a')}\n"
            f"- Eligible assets after historical top-500 and USD 5m daily volume (mean/median/max): {data.get('eligible_assets_mean','n/a')} / {data.get('eligible_assets_median','n/a')} / {data.get('eligible_assets_max','n/a')}\n"
            f"- Hourly observations detected: {data.get('observed_price_granularity_hourly','n/a')}\n"
            "- This is a daily eligibility control, not a 4H Strategy A backtest. CoinGecko was not called again in this continuation.\n"
            f"- Limitations: {data.get('limitations',data.get('error','n/a'))}\n"
        )
section="\n\n---\n\n# Owner-approved v3 results — "+datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")+"\n\n"+"\n".join(parts)
if "# Owner-approved v3 results" in report:
    report=report.split("# Owner-approved v3 results")[0].rstrip()
report_path.write_text(report+section+"\n",encoding="utf-8")
