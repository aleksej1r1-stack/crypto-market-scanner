# TASK-056 — Звіт: видалення BUY/SELL flow arrows і ширина графіка

Дата: 2026-12-17
Гілка: `fix/remove-flow-arrows-056`
База main: `fd37c3bf187375f07060cc6d11d15853bacb0976`

## Зміни
- Повністю видалено генератор BUY/SELL % flow-маркерів і live updater, а також виклик оновлення цих маркерів із Binance WebSocket.
- Маркери графіка тепер складаються виключно з `chartSignalMarkers`; потік угод більше не може додавати стрілки.
- Стратегічні маркери LONG/EXIT/HOLD відображаються стрілками з ціною: LONG зелена знизу, EXIT червона зверху, HOLD жовта зверху. Для HOLD без окремої ціни використовується close відповідної свічки. Дублікати одного типу на одній свічці прибираються.
- Графік і його контейнер займають усю ширину рядка; адаптивна висота; спільний fit helper задає фактичні розміри, авто-масштаб ціни та видимий діапазон свічок. Це застосовується до Medium-term, Swing і Scalping, незалежно від вибраного інтервалу.
- Стратегічні правила, пороги, сигнальні розрахунки та джерела даних не змінювалися.

## Захищена поведінка
- Вкладки, Strategies 4, Intraday «готується», відсутність «4H»/«Стратегія A», індикатори, RSI, тап монети/свічки, таблиця та TradingView attribution збережені.
- Workflow-файли не змінювалися.
- `index.html` містить рівно один inline script.
- PR не зливається в main автоматично.

## Перевірки
- Додано `tests/test_task056_remove_buy_sell_flow_arrows.py`.
- GitHub Actions `Scanner tests`: **SUCCESS**, run #389, run id `50122186053`.
- Перевірений кодовий commit: `20b5bc5f72d1af57ef40a1993ba26be4f6bf2ea4`.
- Job `test`: 300 tests passed; dashboard JavaScript та Cloudflare Worker пройшли `node --check`; перевірено 132 DOM ID і YAML усіх workflow.
- Workflow-файли не змінювалися.

## Файли
- `index.html`
- `tests/test_task056_remove_buy_sell_flow_arrows.py`
- `research/REMOVE_FLOW_ARROWS_056_REPORT.md`
