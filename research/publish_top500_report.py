#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, timezone
root=Path(".")
report_path=root/"research/TOP500_SELECTION_REPORT.md"
report=report_path.read_text(encoding="utf-8")
parts=[]
for label,path in [("Binance five-year primary test",Path("/tmp/binance_top500_summary.json")),("CoinGecko one-year control",Path("/tmp/coingecko_top500_summary.json"))]:
    if not path.exists():
        fallback=root/"research/results"/path.name
        if fallback.exists(): path=fallback
    if not path.exists():
        parts.append("## "+label+"\\n\\nStatus: NOT RUN — summary file not produced.\\n")
        continue
    data=json.loads(path.read_text(encoding="utf-8"))
    parts.append(f"## {label}\n\nStatus: **{data.get('status','UNKNOWN')}**\n\n")
    if label.startswith("Binance"):
        parts.append(f"- Candidate symbols downloaded: {data.get('candidate_symbol_count','n/a')}\n- Evaluation timestamps: {data.get('timeline',{}).get('4h_timestamps','n/a')}\n- First / last: {data.get('timeline',{}).get('first_utc','n/a')} — {data.get('timeline',{}).get('last_utc','n/a')}\n- Requests: {data.get('download',{}).get('requests','n/a')}; monthly ZIPs: {data.get('download',{}).get('monthly_files_downloaded','n/a')}; daily ZIPs: {data.get('download',{}).get('daily_files_downloaded','n/a')}\n")
        if data.get("status")=="COMPLETED":
            dyn=data["dynamic_top500"]; fixed=data["fixed14_same_engine"]
            parts.append("\n### Binance dynamic top-500 results\n\n")
            for slip,metrics in dyn["scenarios"].items():
                parts.append(f"- Slippage {slip} bps/side: {metrics['trade_count']} trades; return {metrics['return_pct']:.2f}%; max DD {metrics['max_drawdown_pct']:.2f}%; win rate {metrics['win_rate_pct']:.2f}%; fees {metrics['fees_usdt']:.2f} USDT; max open positions {metrics['max_open_positions']}.\n")
            sel=dyn["selection"]
            parts.append(f"- Eligible assets after filters (mean/median/max): {sel['eligible_mean']:.1f} / {sel['eligible_median']:.0f} / {sel['eligible_max']}\n- Strategy A signals within top-500 (mean/median/max per 4H close): {sel['signals_mean']:.2f} / {sel['signals_median']:.0f} / {sel['signals_max']}\n- Accepted entries (mean/max per 4H close): {sel['accepted_mean']:.2f} / {sel['accepted_max']}\n- Top-3 net PnL: {dyn['top3_0bps']}\n- Yearly (0 bps): {dyn['yearly_0bps']}\n- Halves (0 bps): {dyn['halves_0bps']}\n")
            parts.append("\n### Fixed-14 re-run using the same engine and downloaded source\n\n")
            for slip,metrics in fixed["scenarios"].items():
                parts.append(f"- Slippage {slip} bps/side: {metrics['trade_count']} trades; return {metrics['return_pct']:.2f}%; max DD {metrics['max_drawdown_pct']:.2f}%; win rate {metrics['win_rate_pct']:.2f}%; fees {metrics['fees_usdt']:.2f} USDT.\n")
            parts.append(f"- Baseline reproduction matches archived reference: {data['baseline_reproduction_gate']['matches_reference']} (expected 256 trades, +37.08%, DD 23.83%).\n")
            parts.append(f"- Top-15 inclusion frequency: {dyn['top15_frequency'][:30]}\n")
            parts.append(f"- Missing fixed-14 assets: {data.get('fixed14_assets_missing',[])}\n")
        else:
            parts.append(f"- Error: {data.get('error','unknown')}\n- Download summary: {data.get('download',{})}\n")
    else:
        parts.append(f"- Candidate pool: {data.get('candidate_pool_count','n/a')} current top-1,000 IDs\n- Historical chart requests completed: {data.get('assets_ok','n/a')}; failed: {data.get('assets_failed','n/a')}\n- Daily observations: {data.get('daily_timestamp_count','n/a')}; first/last: {data.get('first_day','n/a')} — {data.get('last_day','n/a')}\n- Eligible assets after historical top-500 and $5m daily volume (mean/median/max): {data.get('eligible_assets_mean','n/a')} / {data.get('eligible_assets_median','n/a')} / {data.get('eligible_assets_max','n/a')}\n- Hourly observations detected: {data.get('observed_price_granularity_hourly','n/a')}\n- This is a daily eligibility control, not a 4H Strategy A backtest.\n- Limitations: {data.get('limitations',data.get('error','n/a'))}\n")
section="\n\n---\n\n# Owner-approved v2 results — " + datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC") + "\n\n" + "\n".join(parts)
if "# Owner-approved v2 results" in report:
    report=report.split("# Owner-approved v2 results")[0].rstrip()
report_path.write_text(report+section+"\n",encoding="utf-8")
