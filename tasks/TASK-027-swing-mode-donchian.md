# TASK-027 — Ввімкнути режим Swing (Donchian 55/20)

## Підстава
TASK-025 і TASK-026: Donchian 55/20 пройшов відбір і незалежну перевірку (+219,97%, без лідерів +27,14%, OKX +71,72%, 10 bps +217,95%, 2 збиткові роки). Weekly Momentum теж пройшов, лишається кандидатом на другий Swing пізніше. Для режиму беремо Donchian: менше угод, нижча просадка, простіші правила.

## Завдання
1. Серверний розрахунок станів Swing для 15 монет на закритих денних свічках Binance: LONG коли закриття вище максимуму 55 днів і ціна вище SMA200; HOLD поки позиція відкрита за правилами; EXIT коли закриття нижче мінімуму 20 днів; інакше NEUTRAL. HOLD відновлювати хронологічно, як у стратегії A.
2. Результат у scanner-data.json під окремим ключем swing, браузер стратегію не перераховує.
3. Перемикач режимів: Swing доступний, Intraday і Scalping лишаються «готується». У режимі Swing групи LONG/HOLD/EXIT показують стани Swing, підпис «Сигнали 1D · лише закриті свічки», статистика Donchian чесно: +219,97% 2021–2026, просадка 29,08%, 109 угод, win rate 40,37%, з приміткою що минуле не гарантує майбутнього.
4. Classic 4H і стратегію A не міняти. Рівно один inline script, зовнішні script порожні, production workflow не чіпати, тимчасові workflow TASK-025/026 прибрати з main у цьому PR якщо ще є.
5. Тести SUCCESS. Гілка `feature/swing-mode`, PR до main, самому не зливати. Звіт `research/SWING_MODE_REPORT.md`, коміт і run id.

## Execution status

DONE — implemented on `feature/swing-mode`.

- Server-side Donchian 55/20 state calculation added and published under `scanner-data.json.swing`.
- Classic 4H remains the default. Strategy A calculations and rules are unchanged.
- Swing is selectable; Intraday and Scalping remain planned.
- GitHub Actions run ID: `49619823747` — SUCCESS, 236 tests passed.
- Tested commit: `b7827ff02fe61f5c7b667eef3b979e63a19c0e38`.
- Report: `research/SWING_MODE_REPORT.md`.
- Temporary TASK-025 and TASK-026 research workflows are deleted in this PR. Production workflows were not modified.
- PR #85 is open and intentionally unmerged.
