# TASK-003: Дослідження топ-500 і відбір топ-15 сигналів

Статус: BLOCKED — data-api.binance.vision exchangeInfo reachable; REST klines pipeline execution not verified; CoinGecko not retried
Дата: 2026-12-14
Гілка: `research/top500-selection`

## Роль
Ти виконавець у репозиторії `aleksej1r1-stack/crypto-market-scanner`. Головний у проєкті Muse, власник Oleksii. Виконуєш тільки це завдання.

## Контекст
Рішення Oleksii 14.12.2026: замість фіксованих 15 монет дослідити динамічний відбір. Сканер дивиться топ-500 монет за капіталізацією, фільтрує за критеріями, рахує стратегію A, і в топ-15 потрапляють найсильніші сигнали.

Стратегія A заморожена, правила не міняти: MA20 вище MA50 на 4H; ціна була нижче MA20 на попередній закритій свічці і закрилася вище MA20 на сигнальній; RSI(14) 45–65; ціна вище денної SMA200 монети і SMA200 вища, ніж 30 днів тому; тільки закриті денні свічки, прив’язка за timestamp; вхід на відкритті наступної 4H-свічки; одна позиція на монету; розмір позиції 5% спільного капіталу; вихід за зворотним перетином MA20/MA50 вниз; без RSI > 80, без стопу, без трейлінгу, без фільтра BTC; комісія 0,1% на сторону, прослизання показати 0/2/5 bps.

База для порівняння: фіксовані 14 монет без ACE, 5 років, 256 угод, +37,08%, просадка 23,83%. Звіт `research/SMA200_NEW_ENTRY_VARIANTS_14_ASSETS_REPORT.md` у гілці `research/4h-v2-experiments`.

## Завдання
1. Сформулюй критерії фільтра топ-500 і запиши їх у звіт до початку розрахунків: виключити стейблкоїни і обгорнуті токени, мінімальний добовий обсяг, наявність споту на Binance, мінімальна історія торгів для SMA200, виключити монети з інцидентами на кшталт ACE 22.11.2026 за період після інциденту.
2. Сформулюй правило ранжування сигналів у топ-15 до початку розрахунків: які ознаки сили сигналу, як сортувати, що робити, якщо сигналів менше 15 або більше 15 одночасно, ліміт одночасних позицій у портфелі.
3. Бектест динамічного відбору за той самий 5-річний період, що й база. Список монет у кожен момент історії має бути таким, яким він був тоді, без підглядання в майбутнє. Якщо історичний склад топ-500 недоступний безкоштовно, чесно напиши про це у звіті і запропонуй найчеснішу доступну альтернативу, наприклад фільтр за обсягом і капіталізацією на момент сигналу з доступних даних, із явним застереженням про survivorship bias.
4. Порівняння з базою фіксованих 14 монет: угоди, прибуток, просадка, win rate, роки окремо, перша і друга половина, комісії, прослизання 5 bps.
5. Окремо: скільки монет реально проходило фільтр у середньому, скільки сигналів було одночасно, які монети найчастіше потрапляли в топ-15, внесок топ-3 монет у прибуток.

## Обмеження
- Тільки дослідження в гілці `research/top500-selection`. Робочий сканер, main, GitHub Pages і прототип сторінки сигналів не чіпати. Нічого не публікувати.
- Стратегію A не міняти і не підбирати параметри під результат. Критерії фільтра і ранжування зафіксувати у звіті до розрахунків.
- Дані тільки публічні, без ключів. Запити послідовно з паузами, при HTTP 429 зупинитися по джерелу і чесно звітувати. Bybit не чіпати, його 403 не обходити.
- Секретів у файли не писати.
- Якщо факт або дані недоступні, написати прямо, не вигадувати і не підставляти дані іншої біржі мовчки.

## Формат відповіді
Звіт у `research/TOP500_SELECTION_REPORT.md`: критерії, правило ранжування, джерела даних і їх обмеження, результати, порівняння з базою, висновок чи динамічний відбір кращий, гірший чи рівний. Короткий підсумок у відповіді: файл, гілка, коміти, workflow і тести, головні цифри.

## Перевірка
Workflow Success, звіт і артефакт у гілці. Після завершення зміни статус цього файла на DONE і додай посилання на коміти. Muse перевірить гілку, workflow і звіт у GitHub самостійно.


## Виконання — 2026-12-14

- Зафіксовано до будь-якого performance-розрахунку критерії historical top-500: rank snapshot не старший 24 годин, Binance Spot USDT pair, виключення stablecoin/wrapped/bridged, мінімум 5 млн USDT rolling 24h quote volume, мінімум 230 закритих daily candles, датовані incident exclusions.
- Зафіксовано лексикографічне ранжування сигналів, правило top-15, максимум 15 відкритих позицій, 5% спільного equity на позицію та сценарії комісій/прослизання.
- Історичні market-cap rank snapshots/top-500 membership за п'ять років відсутні в доступних даних репозиторію. Безкоштовна історична market-chart доступність CoinGecko обмежена приблизно одним роком; Binance public archive надає OHLCV, але не історичний market-cap rank. Тому повний динамічний бектест не запускався, і performance-цифри не вигадувалися.
- Описано volume-and-listing proxy як окремий майбутній експеримент, але він не називається top-500 і потребує окремого погодження через survivorship bias.
- Базові цифри взято з існуючого звіту fixed 14: 256 trades, +37.08%, max DD 23.83%, win rate 29.69%, fees 315.03 USDT. 5 bps baseline не був у вихідному артефакті й не оцінювався.
- Додано `research/top500_selection.py`, unit-тести й окремий GitHub Actions workflow.
- Робочий сканер, main, GitHub Pages та TASK-002 prototype не змінювалися.

### Файли
- `research/TOP500_SELECTION_REPORT.md`
- `research/top500_selection.py`
- `research/tests/test_top500_selection.py`
- `.github/workflows/top500-selection-research.yml`
- Цей файл завдання.

### Коміти
- [5a12cee4f247749254094eff0b8dfddda45f760b](https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/5a12cee4f247749254094eff0b8dfddda45f760b) — звіт, критерії, ранжування, helper, tests і workflow.
- [53f46e2183de718e01619275505f4fe6a8a77e55](https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/53f46e2183de718e01619275505f4fe6a8a77e55) — статус DONE та журнал виконання.
- [933796ce778be18ef6ef9f327209123cd76d9fc9](https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/933796ce778be18ef6ef9f327209123cd76d9fc9) — виправлення граничного тесту incident-clear.

### Перевірка
- Workflow: `Top-500 selection research checks`.
- Перевіряються unit-тести відбору/ранжування, синтаксис helper та обов'язкові розділи звіту.
- Динамічний backtest status: NOT RUN — історичні top-500 membership snapshots недоступні.
- [Workflow run 49332193448](https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49332193448) — Success.
- 6 unit-тестів пройшли; py_compile helper пройшов; перевірка обов'язкових розділів звіту пройшла.
- Динамічний backtest status залишається NOT RUN через відсутність історичних top-500 snapshots.

## Перевірка
Статус: BLOCKED — historical performance not measured


## Owner-approved v2 execution — 2026-12-14

- Перефіксовано метод: 5-річний Binance Spot rolling 24h USDT quote-volume top-500 proxy на кожному 4H close; окремо CoinGecko daily historical control приблизно за 365 днів. Критерії та ranking збережені у research/TOP500_SELECTION_PROTOCOL.md до спроби розрахунків.
- Binance archive HTML index не є XML S3 listing; початкова спроба парсингу завершилася parse error до завантаження свічок. Недокументований S3 listing не використовувався повторно.
- Спроба отримати офіційний Binance Spot exchangeInfo повернула HTTP 451 після 1 запиту. Binance джерело зупинено; не використовувалися інші Binance hostnames, інші біржі або обхід обмеження. 0 ZIP-файлів і 0 свічок.
- CoinGecko: отримано 1,000 поточних candidate IDs; перший historical market_chart виклик повернув HTTP 429 (4 успішні запити на список + 1 відхилений запит). CoinGecko зупинено без повтору; 0 historical chart points.
- Отже, 5-річний volume-universe бектест і 1-річний CoinGecko контроль НЕ ВИКОНАНІ. Не вигадувати й не вважати відсутні метрики нульовими.
- Baseline reference залишається попереднім fixed-14 звітом: 256 trades, +37.08%, max DD 23.83%, win rate 29.69%, fees 315.03 USDT; у цьому запуску fixed-14 не перераховувався.
- Unit-тести selection helper і py_compile усіх дослідницьких скриптів пройшли в workflow. Workflow: 49334373394 — Success; data step був continue-on-error і записав Binance status FAILED та CoinGecko status ABORTED_429. Це CI success, не backtest success.
- Production scanner, main, GitHub Pages та TASK-002 prototype не змінювалися.

### Ключові коміти
- b68f6a6cba23810c92968fc99ba65da8f03b96cb — початковий protocol freeze.
- 9d9fc3d7015545154117ab610cb611d974f4e796 — документований candidate-pool proxy і survivorship bias.
- 7d515fbde092725759f386a50ad306ddf8750d3b — Binance/CoinGecko research pipeline.
- 4ae63eea205987b05650627b8ce23e0fb9bbfcf7 — workflow запуску.
- 7afe806624dcb0a58b7301a52f35b140f45c4680 — фінальний звіт і summary JSON після виміряних спроб доступу.


## Owner-approved v3 continuation — 2026-12-14

- За вказівкою власника Binance source у `research/binance_volume_universe_backtest.py` змінено на офіційний public REST host `https://data-api.binance.vision/api/v3`; використовується `GET /api/v3/exchangeInfo` і `GET /api/v3/klines`, інтервал 4h, до 1 000 барів на запит, послідовно з паузою 0,25 с.
- GET `/api/v3/exchangeInfo?symbol=BTCUSDT` успішний; отримано BTCUSDT `TRADING`, Spot enabled.
- Web-клієнт не зміг відкрити `/api/v3/klines` і повернув `URL ... is not accessible via this tool`. Це не HTTP статус Binance, тому не записувати як 451/429.
- Workflow для data-api pipeline оновлено, але `fetch_commit_workflow_runs` на нових commit SHA повернув `workflow_runs=[]`; виконання job не підтверджено.
- Локальний контейнер не зміг клонувати приватний repo: `Could not resolve host: github.com`.
- Реально виконаних klines API-запитів скриптом: 0; отриманих 4H барів: 0; backtest: NOT RUN. Статус залишається BLOCKED, оскільки повний pipeline не вдалося запустити. Не стверджувати, що Binance data-api відхилив запит.
- CoinGecko не викликався повторно.
- Коміти продовження:
  - `2605c90bb1822011da35415e8382912bdc486cf1` — Binance source switched to data-api REST klines.
  - `e8e94496d0b28184fd72cedb754235703bc584d1` — publisher updated for REST metrics and no-retry CoinGecko status.
  - `b72cb7d5e9ac66fcb508e5dd0e102b46762fa011` — research workflow updated to run REST pipeline.
  - `4e60ab00034f54a388b4b2fddfbfc27cadc3137f` — CI compile validation extended to REST pipeline.
  - `777b47c6b7a2fe0aae4c5ba649708a517610b9bf` — report updated with measured access and execution limitations.
  - `244839e4c956b4c42c9fcd7fec6f8a65818175ab` — Binance summary JSON updated to separate the successful exchangeInfo probe from unverified klines execution.
