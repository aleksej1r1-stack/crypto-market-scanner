#!/usr/bin/env python3
from pathlib import Path
import json

SUMMARY = Path("/tmp/task006_signal_display_summary.json")
REPORT = Path("research/SIGNAL_DISPLAY_RANKING_REPORT.md")
TASK = Path("tasks/TASK-006-signal-display-ranking-research.md")

def get(obj, *keys, default=0):
    for key in keys:
        if not isinstance(obj, dict) or key not in obj:
            return default
        obj = obj[key]
    return obj

def pct(x):
    return "{:.2f}%".format(float(x or 0))

def main():
    if SUMMARY.exists():
        try:
            result = json.loads(SUMMARY.read_text(encoding="utf-8"))
        except Exception as exc:
            result = {"status": "FAILED", "error": repr(exc)}
    else:
        result = {"status": "FAILED", "error": "Summary JSON not produced"}
    status = result.get("status", "FAILED")
    lines = [
        "# TASK-006 — Дослідження показу сигналів і ранжування", "",
        "**Статус:** " + status, "",
        "## Метод і заморожене основне ранжування", "",
        "Універсум: щоденний Binance Spot USDT top-100 за quote volume шести останніх повністю закритих 4H свічок; мінімум 5 000 000 USDT; мінімум 230 завершених денних свічок; виключення stablecoins / wrapped / bridged / leveraged та ACE з 2026-11-22 — як у дослідницькому двигуні TASK-004/005. Стратегія A не змінювалась; сигнали на закритих 4H, виконання на open наступної свічки. Комісія 0,1% на сторону; slippage 0/2/5 bps.",
        "Для статистики показу кожен закритий 4H сигнал враховується незалежно від того, чи є відкрита портфельна позиція в цій монеті; це вимірює саме список сигналів на екрані. Портфельні варіанти окремо застосовують обмеження відкритих позицій і повторного входу.", "",
        "Сирі свічки TASK-004/005 не зберігались як артефакт: попередні JSON містять агреговані метрики та угоди, але не OHLCV-масиви. Тому сирі дані не перевикористовувались; завантаження виконувалось заново з офіційного data-api.binance.vision, послідовно з паузою 0,25 с. При HTTP 429 запуск зупиняється. CoinGecko і Bybit не використовувались.", "",
        "Дослівна формула з research/binance_top30_top50_daily_backtest.py, функція build_events():", "",
        "    candidates.sort(key=lambda x:(-x[1],-x[2],x[3],-x[4],x[0]))", "",
        "Кортеж кандидата: (symbol, MA20/MA50 spread %, SMA200 30-day slope %, abs(RSI-55), 24h quote volume). Отже, це лексикографічний порядок: більший spread, більший slope, RSI ближче до 55, більший обсяг, потім алфавітний символ. Це не скалярна зважена формула.", "",
        "## Статус і дані", ""
    ]
    if status != "COMPLETED":
        lines += ["Дослідження не завершилось. Помилка: " + str(result.get("error", "невідома")) + ". Показники сигналів не заявляються.", ""]
    else:
        d = result.get("download", {})
        t = result.get("timeline", {})
        lines += [
            "- Binance symbols with data: {}; candidates: {}.".format(d.get("symbols_with_data", "n/a"), d.get("candidate_symbols", "n/a")),
            "- 4H bars: {}; kline requests: {}; HTTP 429: {}.".format(d.get("bars_received", "n/a"), d.get("klines_calls", "n/a"), d.get("rate_limited", False)),
            "- Timeline: {} — {}; bars: {}.".format(t.get("first_utc", "n/a"), t.get("last_closed_4h_utc", "n/a"), t.get("bars", "n/a")), "",
            "## Що бачив би користувач", "",
            "| Метрика | Весь період | Перша половина | Друга половина |",
            "|---|---:|---:|---:|"
        ]
        ds = result.get("display_stats", {})
        metrics = [
            ("signals", "Нові LONG сигнали"),
            ("new_signals_per_day_mean", "Сигналів/день, середнє"),
            ("new_signals_per_day_median", "Сигналів/день, медіана"),
            ("new_signals_per_week_mean", "Сигналів/тиждень, середнє"),
            ("new_signals_per_week_median", "Сигналів/тиждень, медіана"),
            ("simultaneous_on_screen_mean", "Одночасно на екрані, середнє"),
            ("simultaneous_on_screen_median", "Одночасно на екрані, медіана"),
            ("simultaneous_on_screen_max", "Одночасно на екрані, максимум"),
            ("fraction_4h_bars_over_5_pct", "4H барів з >5 сигналами, %"),
            ("fraction_4h_bars_over_15_pct", "4H барів з >15 сигналами, %"),
            ("same_coin_repeat_signals", "Повторні сигнали тієї самої монети"),
            ("same_coin_consecutive_4h_repeats", "Повтори на сусідніх 4H барах")
        ]
        for key, label in metrics:
            vals = [get(ds, period, key, default=0) for period in ("full", "first_half", "second_half")]
            lines.append("| {} | {} | {} | {} |".format(label, *["{:.2f}".format(float(v)) for v in vals]))
        lines += ["", "## Якість сигналів за основним рангом", "",
            "Результати окремих сигналів за правилами виходу Strategy A; не портфельна симуляція. Повторні сигнали однієї монети оцінюються незалежно й можуть мати перекриття в часі. Net return враховує комісію та slippage.", ""]
        groups = result.get("primary_rank_groups", {})
        for slip in ("0", "2", "5"):
            lines += ["### Slippage {} bps".format(slip), "",
                "| Період | Ранг | Сигнали | Оцінено угод | Win rate | Середня угода | Медіана угоди | Середня тривалість, 4H bars |",
                "|---|---:|---:|---:|---:|---:|---:|---:|"]
            for period in ("full", "first_half", "second_half"):
                for group in ("1-5", "6-15", "16+"):
                    m = get(groups, slip, period, group, default={})
                    lines.append("| {} | {} | {} | {} | {} | {} | {} | {:.2f} |".format(
                        period, group, m.get("signals", 0), m.get("trades_evaluated", 0), pct(m.get("win_rate_pct", 0)),
                        pct(m.get("mean_trade_return_pct", 0)), pct(m.get("median_trade_return_pct", 0)),
                        float(m.get("mean_duration_bars", 0))))
            lines.append("")
        lines += ["## Портфельні варіанти", "",
            "Усі варіанти: 5% equity на позицію, максимум 15 позицій, ті самі виходи, комісія 0,1% на сторону. Річні та половинні результати — для 0 bps; таблиця сценаріїв охоплює 0/2/5 bps.", "",
            "| Варіант | Slippage | Угоди | Return | Max DD | Win rate |", "|---|---:|---:|---:|---:|---:|"]
        portfolios = result.get("portfolios", {})
        for name, block in portfolios.items():
            for slip, m in block.get("scenarios", {}).items():
                lines.append("| {} | {} bps | {} | {} | {} | {} |".format(
                    name, slip, m.get("trade_count", 0), pct(m.get("return_pct", 0)),
                    pct(m.get("max_drawdown_pct", 0)), pct(m.get("win_rate_pct", 0))))
        for name, block in portfolios.items():
            lines += ["", "### {} — роки та половини, 0 bps".format(name), "",
                "| Період | Угоди | Return | Max DD | Win rate |", "|---|---:|---:|---:|---:|"]
            for m in block.get("yearly_0bps", []) + block.get("halves_0bps", []):
                lines.append("| {} | {} | {} | {} | {} |".format(
                    m.get("period", ""), m.get("trades", 0), pct(m.get("return_pct", 0)),
                    pct(m.get("max_drawdown_pct", 0)), pct(m.get("win_rate_pct", 0))))
        aux = result.get("auxiliary_score_rankings", {})
        h = aux.get("hysteresis", {})
        lines += ["", "## Додатковий score 0–100 і гістерезис", "",
            "Ваги зафіксовані до результатів: якість монети 20, тренд 25, відносна сила до BTC 20, якість входу 20, волатильність 15.",
            "Оскільки повного реєстру інцидентів немає, 5 балів за incident-free не нараховуються нікому; фактична максимальна сума доступних компонентів — 95/100.", "",
            "| Шар | Вага | Метод |", "|---|---:|---|",
            "| Якість монети | 20 | Обсяг/ліквідність 10; історія 5; 5 балів за відсутність інцидентів не нараховуються нікому, бо повного реєстру інцидентів немає. |",
            "| Тренд | 25 | Нахил SMA200 за 30 днів 15; відстань ціни від SMA200 10 (оптимум 10%, нуль на 20%). |",
            "| Відносна сила | 20 | Надлишкова до BTC дохідність за 30 і 90 днів, по 10; межа ±20 п.п. |",
            "| Якість входу | 20 | RSI близько 55 — 10; 24h volume близько 30d median — 10. |",
            "| Волатильність | 15 | Нижча 30d волатильність має вищий бал; нуль при 10% daily-scaled volatility. |", "",
            "- Оцінено сигналів: {}; середній бал: {:.2f}.".format(aux.get("signals_scored", 0), aux.get("score_mean", 0)),
            "- Середня щоденна зміна простого top-30: {:.2f}.".format(h.get("daily_simple_top30_turnover_mean", 0)),
            "- Середня щоденна зміна top-30 з гістерезисом: {:.2f}.".format(h.get("daily_hysteresis_top30_turnover_mean", 0)),
            "- Скорочення змін списку: {:.2f}%.".format(h.get("turnover_reduction_pct", 0)),
            "- Для близьких балів (однакове округлення до 0,1 бала) tie-break: більший 24h обсяг → сильніша надлишкова дохідність до BTC за 90 днів → нижча 30d волатильність → довше утримання у гістерезисному списку → алфавітний символ.",
            "- Гістерезис: входження в top-30; утримання до рангу 40; примусовий вихід при ціні не вище SMA200 або нахилі SMA200 не вище нуля.",
            "", "### Auxiliary-score ranks at signal time", "",
            "| Rank | Signals | Mean score |", "|---|---:|---:|"]
        for rank, metrics in aux.get("aux_rank_groups", {}).items():
            lines.append("| {} | {} | {:.2f} |".format(rank, metrics.get("signals", 0), metrics.get("mean_score", 0)))
        lines += ["", "## Рішення за зафіксованим правилом", ""]
        first = get(groups, "0", "first_half", default={})
        second = get(groups, "0", "second_half", default={})
        first5 = get(first, "1-5", default={})
        first16 = get(first, "16+", default={})
        second5 = get(second, "1-5", default={})
        second16 = get(second, "16+", default={})
        enough_data = all(m.get("trades_evaluated", 0) > 0 for m in (first5, first16, second5, second16))
        passed = (enough_data
                  and first5.get("mean_trade_return_pct", float("-inf")) > first16.get("mean_trade_return_pct", float("inf"))
                  and second5.get("mean_trade_return_pct", float("-inf")) > second16.get("mean_trade_return_pct", float("inf")))
        lines.append("**{}** — середній результат рангів 1–5 {} за 16+ в обох половинах періоду.".format(
            "PASS" if passed else "FAIL", "вищий" if passed else "не є вищим"))
        if not passed:
            lines.append("Не обіцяти користувачеві, що перші місця рангу є найсильнішими. Показувати всі сигнали без такої обіцянки або досліджувати іншу формулу окремо.")
        lines += ["", "## Обмеження", "",
            "- Відбір за обсягом Binance, а не капіталізацією.",
            "- Survivorship bias: поточний список Binance Spot USDT плюс legacy fixed-14 не є повним історичним каталогом делістингів.",
            "- Немає повного реєстру інцидентів; score не є аудитом безпеки.",
            "- Додатковий score — прозора дослідницька модель з фіксованими нормалізаціями, а не production-формула.",
            "- Моделюються сигнали на закритих 4H свічках; частіше оновлення сторінки не моделюється.",
            "- Production, main, Pages і прототипи не змінювались.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if TASK.exists():
        task_text = TASK.read_text(encoding="utf-8")
        if status == "COMPLETED":
            task_text = task_text.replace("Статус: TODO", "Статус: DONE")
            report_link = "Звіт: [research/SIGNAL_DISPLAY_RANKING_REPORT.md](../research/SIGNAL_DISPLAY_RANKING_REPORT.md)"
            if report_link not in task_text:
                task_text += "\n\n" + report_link + "\n"
        else:
            task_text = task_text.replace("Статус: DONE", "Статус: TODO")
        TASK.write_text(task_text, encoding="utf-8")
    print("Published TASK-006 report: " + status)

if __name__ == "__main__":
    main()
