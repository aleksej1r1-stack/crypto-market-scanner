#!/usr/bin/env python3
from pathlib import Path
import json
from datetime import datetime, timezone

SUMMARY=Path("/tmp/task006_signal_display_summary.json")
REPORT=Path("research/SIGNAL_DISPLAY_RANKING_REPORT.md")
TASK=Path("tasks/TASK-006-signal-display-ranking-research.md")
def pct(x): return f"{x:.2f}%"

def main():
    if SUMMARY.exists():
        try: r=json.loads(SUMMARY.read_text(encoding="utf-8"))
        except Exception as e: r={"status":"FAILED","error":repr(e)}
    else: r={"status":"FAILED","error":"Summary JSON not produced"}
    status=r.get("status","FAILED")
    L=["# TASK-006 — Дослідження показу сигналів і ранжування","",f"**Статус:** {status}",""]
    L += ["## Метод і заморожене основне ранжування","",
      "Універсум: щоденний Binance Spot USDT top-100 за quote volume шести останніх повністю закритих 4H свічок; мінімум 5 000 000 USDT; мінімум 230 завершених денних свічок; виключення stablecoins / wrapped / bridged / leveraged та ACE з 2026-11-22 — як у дослідницькому двигуні TASK-004/005. Стратегія A не змінювалась; сигнали на закритих 4H, виконання на open наступної свічки. Комісія 0,1% на сторону; slippage 0/2/5 bps.",
      "",
      "Сирі свічки TASK-004/005 не зберігались як артефакт: попередні JSON містять агреговані метрики та угоди, але не OHLCV-масиви. Тому сирі дані не перевикористовувались; завантаження виконувалось заново з офіційного data-api.binance.vision, послідовно з паузою 0,25 с. При HTTP 429 запуск зупиняється. CoinGecko і Bybit не використовувались.",
      "",
      "Дослівна формула з research/binance_top30_top50_daily_backtest.py, функція build_events():",
      "",
      "    candidates.sort(key=lambda x:(-x[1],-x[2],x[3],-x[4],x[0]))",
      "",
      "Кортеж кандидата: (symbol, MA20/MA50 spread %, SMA200 30-day slope %, abs(RSI-55), 24h quote volume). Отже, це лексикографічний порядок: більший spread, більший slope, RSI ближче до 55, більший обсяг, потім алфавітний символ. Це не скалярна зважена формула.",
      "",
      "## Статус і дані",""];
    if(status!=="COMPLETED") L.push("Дослідження не завершилось. Помилка: "+(r.error||"невідома")+". Показники сигналів не заявляються.","");
    else {
      const d=r.download||{},t=r.timeline||{};
      L.push("- Binance symbols with data: "+(d.symbols_with_data??"n/a")+"; candidates: "+(d.candidate_symbols??"n/a")+".",
        "- 4H bars: "+(d.bars_received??"n/a")+"; kline requests: "+(d.klines_calls??"n/a")+"; HTTP 429: "+(d.rate_limited??false)+".",
        "- Timeline: "+(t.first_utc||"n/a")+" — "+(t.last_closed_4h_utc||"n/a")+"; bars: "+(t.bars||"n/a")+".","");
      const ds=r.display_stats||{};
      L.push("## Що бачив би користувач","","| Метрика | Весь період | Перша половина | Друга половина |","|---|---:|---:|---:|");
      const metrics=[["signals","Нові LONG сигнали"],["new_signals_per_day_mean","Сигналів/день, середнє"],["new_signals_per_day_median","Сигналів/день, медіана"],["new_signals_per_week_mean","Сигналів/тиждень, середнє"],["new_signals_per_week_median","Сигналів/тиждень, медіана"],["simultaneous_on_screen_mean","Одночасно на екрані, середнє"],["simultaneous_on_screen_median","Одночасно на екрані, медіана"],["simultaneous_on_screen_max","Одночасно на екрані, максимум"],["fraction_4h_bars_over_5_pct","4H барів з >5 сигналами, %"],["fraction_4h_bars_over_15_pct","4H барів з >15 сигналами, %"],["same_coin_repeat_signals","Повторні сигнали тієї самої монети"],["same_coin_consecutive_4h_repeats","Повтори на сусідніх 4H барах"]];
      for(const [k,label] of metrics){const vals=["full","first_half","second_half"].map(p=>ds[p]?.[k]??0);L.push("| "+label+" | "+vals.map(v=>Number(v).toFixed(2)).join(" | ")+" |");}
      L.push("","## Якість сигналів за основним рангом","","Результати окремих сигналів за правилами виходу Strategy A; не портфельна симуляція. Net return враховує комісію та slippage.","");
      for(const slip of ["0","2","5"]){L.push("### Slippage "+slip+" bps","","| Період | Ранг | Сигнали | Win rate | Середня угода | Медіана угоди | Середня тривалість, 4H bars |","|---|---:|---:|---:|---:|---:|---:|");
        for(const p of ["full","first_half","second_half"])for(const g of ["1-5","6-15","16+"]){const m=r.primary_rank_groups?.[slip]?.[p]?.[g]||{};L.push("| "+p+" | "+g+" | "+(m.signals??0)+" | "+pct(m.win_rate_pct??0)+" | "+pct(m.mean_trade_return_pct??0)+" | "+pct(m.median_trade_return_pct??0)+" | "+Number(m.mean_duration_bars??0).toFixed(2)+" |");}L.push("");}
      L.push("## Портфельні варіанти","","Усі варіанти: 5% equity на позицію, максимум 15 позицій, ті самі виходи, комісія 0,1% на сторону. Річні та половинні результати нижче — для 0 bps; таблиця сценаріїв охоплює 0/2/5 bps.","",
        "| Варіант | Slippage | Угоди | Return | Max DD | Win rate |","|---|---:|---:|---:|---:|---:|");
      for(const [name,b] of Object.entries(r.portfolios||{}))for(const [s,m] of Object.entries(b.scenarios||{}))L.push("| "+name+" | "+s+" bps | "+m.trade_count+" | "+pct(m.return_pct)+" | "+pct(m.max_drawdown_pct)+" | "+pct(m.win_rate_pct)+" |");
      for(const [name,b] of Object.entries(r.portfolios||{})){L.push("","### "+name+" — роки та половини, 0 bps","","| Період | Угоди | Return | Max DD | Win rate |","|---|---:|---:|---:|---:|");for(const m of [...(b.yearly_0bps||[]),...(b.halves_0bps||[])])L.push("| "+m.period+" | "+(m.trades??0)+" | "+pct(m.return_pct??0)+" | "+pct(m.max_drawdown_pct??0)+" | "+pct(m.win_rate_pct??0)+" |");}
      const a=r.auxiliary_score_rankings||{},h=a.hysteresis||{};
      L.push("","## Додатковий score 0–100 і гістерезис","","Ваги зафіксовані до результатів: якість монети 20, тренд 25, відносна сила до BTC 20, якість входу 20, волатильність 15.","",
        "| Шар | Вага | Метод |","|---|---:|---|",
        "| Якість монети | 20 | Обсяг/ліквідність 10; історія 5; відомі інциденти 5. Реєстр інцидентів неповний: закодовано лише відомий інцидент ACE. |",
        "| Тренд | 25 | Нахил SMA200 за 30 днів 15; відстань ціни від SMA200 10 (оптимум 10%, нуль на 20%). |",
        "| Відносна сила | 20 | Надлишкова до BTC дохідність за 30 і 90 днів, по 10; межа ±20 п.п. |",
        "| Якість входу | 20 | RSI близько 55 — 10; 24h volume близько 30d median — 10. |",
        "| Волатильність | 15 | Нижча 30d волатильність має вищий бал; нуль при 10% daily-scaled volatility. |",
        "",
        "- Оцінено сигналів: "+(a.signals_scored??0)+"; середній бал: "+Number(a.score_mean??0).toFixed(2)+".",
        "- Середня щоденна зміна простого top-30: "+Number(h.daily_simple_top30_turnover_mean??0).toFixed(2)+".",
        "- Середня щоденна зміна top-30 з гістерезисом: "+Number(h.daily_hysteresis_top30_turnover_mean??0).toFixed(2)+".",
        "- Скорочення змін списку: "+Number(h.turnover_reduction_pct??0).toFixed(2)+"%.",
        "- Гістерезис: входження в top-30; утримання до рангу 40; примусовий вихід при ціні не вище SMA200 або нахилі SMA200 не вище нуля.",
        "",
        "## Рішення за зафіксованим правилом","");
      const f=r.primary_rank_groups?.["0"]?.first_half||{},s=r.primary_rank_groups?.["0"]?.second_half||{};
      const pass=(f["1-5"]?.mean_trade_return_pct??-Infinity)>(f["16+"]?.mean_trade_return_pct??Infinity)&&(s["1-5"]?.mean_trade_return_pct??-Infinity)>(s["16+"]?.mean_trade_return_pct??Infinity);
      L.push("**"+(pass?"PASS":"FAIL")+"** — середній результат рангів 1–5 "+(pass?"вищий":"не є вищим")+" за 16+ в обох половинах періоду.");
      if(!pass)L.push("Не обіцяти користувачеві, що перші місця рангу є найсильнішими. Показувати всі сигнали без такої обіцянки або досліджувати іншу формулу окремо.");
      L.push("","## Обмеження","",
        "- Відбір за обсягом Binance, а не капіталізацією.",
        "- Survivorship bias: поточний список Binance Spot USDT плюс legacy fixed-14 не є повним історичним каталогом делістингів.",
        "- Немає повного реєстру інцидентів; score не є аудитом безпеки.",
        "- Додатковий score — прозора дослідницька модель з фіксованими нормалізаціями, а не production-формула.",
        "- Моделюються сигнали на закритих 4H свічках; частіше оновлення сторінки не моделюється.",
        "- Production, main, Pages і прототипи не змінювались.","");
    }
    REPORT.parent.mkdir(parents=True,exist_ok=True)
    REPORT.write_text("\n".join(L)+"\n",encoding="utf-8")
    if status=="COMPLETED" and TASK.exists():
        t=TASK.read_text(encoding="utf-8").replace("Статус: TODO","Статус: DONE")
        t += "\n\nЗвіт: [research/SIGNAL_DISPLAY_RANKING_REPORT.md](../research/SIGNAL_DISPLAY_RANKING_REPORT.md)\n"
        TASK.write_text(t,encoding="utf-8")
    print("Published TASK-006 report: "+status)

if __name__=="__main__": main()
