# TASK-030 — Intraday на найліквідніших 15 монетах

## Вибір власника
2026-12-15 Oleksii: Intraday перевірити на найліквідніших 15 монетах.

## Заморожений universe
Топ-15 Binance Spot USDT за середнім quote volume 30 останніх повністю закритих денних свічок на момент запуску; stablecoins, wrapped і leveraged assets виключені. Список і обсяги фіксуються до розрахунку результатів. Поточний universe створює survivorship bias; його не можна переносити назад як історичний доказ.

## Кандидати
1. Volume breakout 1H: close вище максимуму попередніх 20 годин, volume >2× середнього за попередні 20 годин, close вище daily SMA200; вихід close нижче MA20 1H.
2. Donchian 55/20 1H з daily SMA200.
3. Supertrend(10,3) 1H з daily SMA200.

## Умови
Останні 2 роки 1H; fee 0,1%/сторона; slippage 5 bps/сторона; позиція 5%; одна на монету; максимум 15; next open; Spot long-only; без стопів. Production не чіпати.

## Заморожене правило відбору
Позитивний net return в обох половинах, max DD <35%, PF >1,1, угод >=50. PASS потребує незалежної перевірки до будь-якого ввімкнення.

## Статус
IN PROGRESS — дослідницький запуск; звіт буде зафіксований після успішного отримання universe та backtest. Тимчасовий TASK-030-only workflow видаляється в цьому PR. Гілка research/intraday-liquid15; PR до main; не зливати автоматично.
