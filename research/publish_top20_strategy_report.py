#!/usr/bin/env python3
"""Publish measured TASK-008 results; DONE is gated on complete run and tests."""
from __future__ import annotations
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RESULT=ROOT/"research/results/task008_top20_strategies_summary.json"
REPORT=ROOT/"research/TOP20_STRATEGIES_REPORT.md"
TASK=ROOT/"tasks/TASK-008-top20-strategies-research.md"
TESTS=ROOT/"research/results/task008_unit_tests.txt"
MARK="## 2. Стан виконання backtest"
def pct(x): return "n/a" if x is None else f"{float(x):.2f}%"
def pf(x): return "n/a" if x is None else f"{float(x):.2f}"
def main():
    if not RESULT.exists():
        print("No result artifact; status remains BLOCKED."); return
    data=json.loads(RESULT.read_text(encoding="utf-8"))
    test_text=TESTS.read_text(encoding="utf-8") if TESTS.exists() else ""
    tests_passed=("OK" in test_text and "Ran " in test_text)
    data["unit_tests"]={"status":"PASS" if tests_passed else "NOT_CONFIRMED","log_path":"research/results/task008_unit_tests.txt" if TESTS.exists() else None}
    completed=data.get("status")=="COMPLETED" and tests_passed
    if data.get("status")=="COMPLETED":
        decisions={}
        for name,item in data.get("strategies",{}).items():
            five=item["scenarios"]["5"]; halves=item["halves_5bps"]
            checks={"full_period_return_gt_zero":five["return_pct"]>0,
                    "both_halves_positive":len(halves)==2 and all(h.get("return_pct",0)>0 for h in halves),
                    "max_drawdown_lte_35":five["max_drawdown_pct"]<=35,
                    "return_without_top3_gte_minus10":item["return_without_top3_best_symbols_5bps_pct"]>=-10}
            decisions[name]={"checks":checks,"passed":all(checks.values())}
        data["selection_decisions"]=decisions
        data["passed_strategies"]=[k for k,v in decisions.items() if v["passed"]]
        data["failed_strategies"]=[k for k,v in decisions.items() if not v["passed"]]
        data["status"]="COMPLETED" if completed else "COMPLETED_TEST_GATE_FAILED"
    RESULT.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    original=REPORT.read_text(encoding="utf-8")
    prereg=original.split(MARK)[0].rstrip()
    if data.get("status")!="COMPLETED":
        status=data.get("status","UNKNOWN")
        report=prereg+f"""

## 2. Виконання TASK-008 — {status}

Повний прогін не підтверджено. Статус завдання залишається BLOCKED, DONE не виставляється.
- Backtest status: {status}
- Unit tests: {"PASS" if tests_passed else "NOT_CONFIRMED"}
- Binance download: {json.dumps(data.get("download",{}),ensure_ascii=False)}
- Error: {data.get("error","none")}
При HTTP 429 джерело Binance зупинено; повторні запити/обхід ліміту не виконуються.
"""
        REPORT.write_text(report+"\n",encoding="utf-8")
        task=TASK.read_text(encoding="utf-8").replace(
          "**Статус:** BLOCKED — передреєстрація правил збережена; backtest та unit-тести не виконані через відсутність повного portfolio replay engine.",
          f"**Статус:** BLOCKED — прогін не завершено ({status}); unit tests: {'PASS' if tests_passed else 'NOT_CONFIRMED'}.")
        TASK.write_text(task,encoding="utf-8")
        print(f"TASK-008 remains BLOCKED ({status})."); return

    strategies=data["strategies"]
    table=["| Стратегія | Угоди | Win rate | Return 0/2/5 bps | Max DD 5 bps | PF 0 bps | Half 1/2 at 5 bps | Без top-3 5 bps | Рішення |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    annual=[]
    for name,item in strategies.items():
        s=item["scenarios"]; five=s["5"]; halves=item["halves_5bps"]; t0=s["0"]; t2=s["2"]
        passed=data["selection_decisions"][name]["passed"]
        table.append(f"| {name} | {t0['trade_count']} | {pct(t0['win_rate_pct'])} | {pct(t0['return_pct'])} / {pct(t2['return_pct'])} / {pct(five['return_pct'])} | {pct(five['max_drawdown_pct'])} | {pf(t0['profit_factor'])} | {pct(halves[0].get('return_pct'))} / {pct(halves[1].get('return_pct'))} | {pct(item['return_without_top3_best_symbols_5bps_pct'])} | {'PASS' if passed else 'FAIL'} |")
        y0={x["period"]:x for x in item["yearly_0bps"]}; y5={x["period"]:x for x in item["yearly_5bps"]}
        annual.extend([f"### {name}","","| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |","|---|---:|---:|---:|---:|"])
        for year in y0:
            annual.append(f"| {year} | {pct(y0[year].get('return_pct'))} | {pct(y5.get(year,{}).get('return_pct'))} | {pct(y0[year].get('max_drawdown_pct'))} | {pct(y5.get(year,{}).get('max_drawdown_pct'))} |")
        annual.append("")
    controls=data["controls"]; ctl=[]
    for label,control in (("Strategy A top-100",controls["strategy_A_top100"]),("Strategy A fixed-14",controls["strategy_A_fixed14"])):
        ctl.append(f"| {label} | {control['scenarios']['0']['trade_count']} | {pct(control['scenarios']['0']['return_pct'])} | {pct(control['scenarios']['5']['return_pct'])} | {pct(control['scenarios']['5']['max_drawdown_pct'])} |")
    btc=controls["btc_buy_hold"]
    if btc.get("scenarios"): ctl.append(f"| BTC buy-hold 100% | 1 | {pct(btc['scenarios']['0']['return_pct'])} | {pct(btc['scenarios']['5']['return_pct'])} | n/a |")
    passed=data.get("passed_strategies",[]); failed=data.get("failed_strategies",[])
    dl=data.get("download",{}); timeline=data.get("timeline",{})
    lines=[prereg,"","## 2. Спільний двигун і фактичне виконання","",
      "- Статус: COMPLETED; усі 20 правил перевірені на одному наборі даних.",
      "- TASK-004 engine: research/binance_top100_daily_backtest.py; TASK-006 reference: research/signal_display_ranking_research.py.",
      f"- Період: {timeline.get('first_open_utc','n/a')} — {timeline.get('last_close_utc','n/a')}; 4H bars: {timeline.get('bars_4h','n/a')}.",
      f"- Символів: {timeline.get('symbols_with_data','n/a')}; запитів Binance: {dl.get('requests','n/a')}; свічок: {dl.get('bars_received','n/a')}; пауза: {dl.get('request_pause_seconds','n/a')} s; HTTP 429: {dl.get('rate_limited','n/a')}.",
      "- Тільки data-api.binance.vision; послідовні запити; без fallback.",
      "- Портфель: 10 000 USDT; 5% equity/позиція; максимум 15; одна позиція/монета; Spot LONG-only; комісія 0,1% на сторону; slippage 0/2/5 bps; signal close, fill next 4H open.",
      "- Одночасні сигнали: однаковий алфавітний tie-break для всіх стратегій; без ranking за результатами.",
      "- Unit tests: PASS; див. research/results/task008_unit_tests.txt.","",
      "## 3. Результати 20 стратегій","",*table,"",
      "### Річні результати (0 і 5 bps)","",*annual,
      "### Контрольні порівняння","",
      "| Контроль | Угоди | Return 0 bps | Return 5 bps | Max DD 5 bps |","|---|---:|---:|---:|---:|",*ctl,"",
      "Fixed-14 reference у TASK-006: +31.46%, DD 24.10%; поруч наведено фактичну повторну оцінку. BTC buy-hold має 100% експозицію й не є risk-adjusted аналогом.","",
      "## 4. Рішення за наперед зафіксованим правилом","",
      "Критерії на 5 bps: повний return >0; обидві половини >0; max DD ≤35%; return без трьох найкращих монет ≥−10%.","",
      f"Пройшли ({len(passed)}/20):"]
    lines.extend([f"- {x}" for x in passed] or ["- Жодна стратегія не пройшла всі критерії."])
    lines.extend(["",f"Не пройшли ({len(failed)}/20):"])
    for name in failed:
        reasons=", ".join(k for k,v in data["selection_decisions"][name]["checks"].items() if not v)
        lines.append(f"- {name}: {reasons}.")
    lines.extend(["","На сайт або в наступний етап допускаються тільки PASS стратегії.","",
      "## 5. Рекомендація каталогу","",
      "- Середньострокові: лише PASS серед 4H стратегій.",
      "- Довгострокові: лише PASS серед денних/тижневих стратегій.",
      "- Обережні: лише PASS з найнижчою виміряною просадкою; це не гарантія безпеки.",
      "- Період 2019–2021, інші біржі та live/paper перевірка — тільки для PASS.","",
      "## 6. Обмеження та відтворюваність","",
      "- Survivorship bias: поточний каталог Binance TRADING Spot USDT плюс legacy baseline не є повним історичним реєстром делістингів.",
      "- Top-100 за rolling quote volume, а не за market cap.",
      "- Для відсутніх барів ціни не підмінялися іншим джерелом; портфельний mark використовує останню відому ціну.",
      "- BTC buy-hold має 100% експозицію; стратегії — максимум 15 позицій по 5%.",
      "- 5 bps — модельний сценарій, не прогноз фактичного прослизання.",
      "- Правила та параметри не оптимізувалися.",
      "- JSON: research/results/task008_top20_strategies_summary.json.",
      "- Код: research/top20_strategy_backtest.py; спільний engine: research/binance_top100_daily_backtest.py; TASK-006: research/signal_display_ranking_research.py.",
      "- HTTP 429 зупиняє Binance source негайно; обходу немає."])
    REPORT.write_text("\n".join(lines)+"\n",encoding="utf-8")
    task=TASK.read_text(encoding="utf-8").replace(
      "**Статус:** BLOCKED — передреєстрація правил збережена; backtest та unit-тести не виконані через відсутність повного portfolio replay engine.",
      "**Статус:** DONE — 20 стратегій протестовано спільним TASK-004/TASK-006 top-100 двигуном; unit-тести пройшли; результати й рішення збережені у звіті та JSON.")
    TASK.write_text(task,encoding="utf-8")
    print(f"TASK-008 DONE; {len(passed)} passed, {len(failed)} failed.")
if __name__=="__main__": main()
