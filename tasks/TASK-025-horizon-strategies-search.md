# TASK-025 — Пошук стратегій для Swing, Intraday, Scalping

## Вибір власника
2026-12-15 Oleksii: режими потрібні, шукати стратегії для них. TASK-024 показав: та сама логіка A на 1H −25,38%, на денних +14,72% слабко. Шукаємо інші відомі стратегії, правила заморожені до тесту, під результат не підганяти.

## Спільні умови
15 монет, Binance Spot, комісія 0,1%/сторона, прослизання 5 bps окремо, позиція 5%, одна на монету, максимум 15, вхід next open, без стопів/трейлінгу, тільки спот LONG/HOLD/EXIT. Production не чіпати.

## Кандидати Swing, денні, 2021—сьогодні + 2019–2021 окремо
1. Donchian 55: вхід закриття вище максимуму 55 днів, вихід закриття нижче мінімуму 20 днів, фільтр ціна вище SMA200.
2. Golden Cross: MA50 перетинає MA200 вгору вхід, вниз вихід.
3. Тижневий momentum: вхід, коли дохідність 4 тижні > 0 і ціна вище SMA200, вихід, коли дохідність 4 тижні < 0. Перевірка тільки на закритті тижня.

## Кандидати Intraday, 1H, останні 2 роки
1. EMA9/21: перетин вгору вхід за ціни вище денної SMA200, перетин вниз вихід.
2. Donchian 20 на 1H: закриття вище максимуму 20 годин вхід, нижче мінімуму 10 годин вихід, фільтр денна SMA200.
3. RSI2 intraday: RSI2 < 10 і ціна вище MA50 1H і вище денної SMA200 вхід, RSI2 > 90 вихід.

## Кандидати Scalping, 15m, останній 1 рік, тільки дослідження
1. EMA9/21 на 15m з фільтром ціна вище MA50 1H.
2. Donchian 20 на 15m з тим самим фільтром.
Чесно порахувати комісії: скільки угод, скільки з’їли комісії і прослизання у відсотках капіталу.

## Правило відбору, заморожене
Режим вмикаємо тільки якщо стратегія: прибуток > 0 в обох половинах періоду, просадка < 35%, угод >= 50 (Swing >= 30), profit factor > 1,1. Інакше режим лишається «готується».

## Звіт
`research/HORIZON_STRATEGIES_REPORT.md`: таблиця всіх 8 кандидатів, угоди, прибуток, просадка, win rate, половини, комісії для scalping, вердикт по кожному режиму. Гілка `research/horizon-strategies`, PR до main, самому не зливати, workflow не чіпати. Тести SUCCESS, коміт і run id.

## Execution status

DONE — frozen research executed on 2026-12-15.

- Research branch: `research/horizon-strategies`.
- Report: `research/HORIZON_STRATEGIES_REPORT.md`.
- Machine-readable metrics and 45 dataset hashes: `research/results/task025_horizon_summary.json`.
- Successful GitHub Actions run: 49611153332.
- Tested run head: 69a0b3fcb31d2f652c29236afd28345979d9d935.
- Data: 985 successful Binance Spot HTTP requests; 45 validated datasets; 963176 candles.
- Tests: 7/7 passed.
- Result: SW-DON55 and SW-WMOM4 pass the frozen primary-period selection rule; all Intraday and Scalping candidates fail. Passing strategies remain research-only.
- Temporary TASK-025 workflow is removed from this branch in the same PR. No production workflow or production code was changed.
- PR is left open and unmerged.
