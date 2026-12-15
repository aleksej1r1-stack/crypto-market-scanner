# TASK-007 — актуальний звіт виправлень аудиту

- Гілка: `fix/site-audit-2026-12-14`.
- Межі: Classic, його пороги/ваги та список 15 монет не змінювалися. Зміни не зливаються в `main`.
- Перевірка: workflow `TASK-007 regression tests` запускається на кожен push у цю гілку. Після останніх виправлень потрібен повний SUCCESS актуального набору.

| № | Стан | Реалізація / перевірка |
|---:|---|---|
| 1 | Виправлено | Python записує Classic LONG/SHORT score у JSON; UI використовує його як джерело істини. Обсяг: 20 балів лише за `vol_ratio >= 1.2`. Classic формула та пороги не змінювалися. |
| 2 | Виправлено | Whale history обмежена останніми 6 годинами; останній snapshot має бути не старший 90 хвилин; актив має бути в поточному TOP-100. |
| 3 | Виправлено | Stablecoin/wrapped-активи, зокрема RLUSD, виключені за curated symbols та CMC category/tags. |
| 4 | Виправлено | LONG/SHORT candidate panels показують тільки `key === 'candidate'`; слабші монети залишаються у повній таблиці. |
| 5 | Виправлено | Detail panel показує LONG і SHORT плани окремо; для BTC торговий план не створюється. |
| 6 | Виправлено | Browser notifications сповіщають про нові Classic 4H LONG/SHORT candidates; localStorage дедуплікує повтори. |
| 7 | Виправлено | Локальну win-rate метрику позначено як експериментальну, не як backtest чи статистику стратегії; її обмеження пояснено в UI. |
| 8 | Виправлено | Відсутність BTC не зупиняє рендеринг доступних монет; Classic сигнали без BTC context вимикаються. |
| 9 | Виправлено | Validator перевіряє свіжість і 4H крок закритих свічок, gaps/duplicates/order, candle_close, сигнали, TOP-100, CMC marketData та AI brief. |
| 10 | Виправлено | Додано агрегований health для Spot, Futures, TOP-100, CMC та AI/news; TOP-100 errors включаються в загальні помилки. |
| 11 | Виправлено | Refresh об'єднано в один шлях з busy guard та одним періодичним таймером. |
| 12 | Виправлено | `loadBinancePricePrecision()` запускається під час ініціалізації, а не при кліку по звуку. |
| 13 | Виправлено | Вік даних оновлюється окремим 30-секундним таймером незалежно від мережевого refresh. |
| 14 | Виправлено | AI brief використовує `signal_close`; scanner snapshot старший 15 хвилин або з некоректним timestamp не використовується для технічного коментаря. |
| 15 | Виправлено | Заголовок показує 15 монет; початковий лічильник — 0/15, динамічний — за `COINS.length`. |
| 16 | Виправлено | Зовнішні значення каталогу, помилок і localStorage історії екрануються або вставляються через `textContent`. |
| 17 | Виправлено | URL новин приймаються лише з HTTP/HTTPS; інші значення показуються як текст. |
| 18 | Виправлено в коді | `index.html` підключає pinned jsDelivr Lightweight Charts 4.2.2 з `integrity` і `crossorigin="anonymous"`. SHA-384 `qQnpH1Chlwm0r93GZ6NgZoEehIelWkhwbBtJMWh0P5wPqySGEt8UjETGKMF0GUdn` отримано з реального CI-завантаження точного CDN-файлу через OpenSSL; workflow повторно обчислює digest і звіряє його з HTML. |
| 19 | Виправлено | `security_utils.redact_secrets()` застосовано до діагностики scanner, AI brief та watchdog; маскуються відомі env secrets і загальні token/api_key/bearer значення. |

## Регресійні перевірки

Додано тести для notifications, degraded BTC mode, validator, health summary, refresh/precision/freshness, AI brief, market count, external content та secret redaction. Workflow перевіряє Python compile, синтаксис inline JavaScript через Node і повний `python -m unittest discover -v`.

## Поточний результат перевірки

- Раніше успішні прогони: `49477600644` (117 tests), `49477882707` (119), `49477981360` (122).
- Run `49479595306` виконав 148 тестів, але завершився FAILURE через три застарілі тестові очікування; ці очікування виправлено.
- CI run `49480270437` завантажив точний CDN-файл і вивів SHA-384, але завершився FAILURE через один застарілий тестовий маркер (`updatePrices()` вже видалений під час об'єднання refresh). Тест виправлено у commit `f82f8bce0593f98f058d75bfa6f617be4e50921a`.
- Новий run `49480355428` проходить після цього виправлення; на момент оновлення звіту Python compile та CDN download/hash завершилися SUCCESS, JavaScript syntax check ще виконувався, unit tests очікувалися.
- Після додавання SRI у HTML і CI-перевірки збігу digest потрібен ще один повний run на актуальному HEAD. Не позначати TASK-007 DONE до його SUCCESS.

