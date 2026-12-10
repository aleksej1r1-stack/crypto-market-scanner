# Crypto Scanner Pro — журнал домовленостей і робіт

## Призначення
Цей файл є головним журналом рішень щодо Crypto Scanner Pro. Перед змінами потрібно звірятися з ним, а після кожного завершеного етапу оновлювати. Секрети, API-ключі, токени та приватні ідентифікатори сюди не записувати.

## Основні правила проєкту
- Спочатку стабілізувати й перевірити чинну функціональність; не додавати нові стратегії, доки не перевірена базова 4H-система.
- Не переписувати чинні сигнали без окремого погодження.
- Дані Spot/Futures мають показувати реальне джерело; резервні біржі не можна видавати за Binance.
- Торгові сигнали є інформаційними кандидатами, не гарантією результату. Автоматичне розміщення ордерів не входить у поточний обсяг.
- Працювати поетапно: зміна → CI → перевірка → лише тоді merge/deploy.
- Порядок майбутніх стратегій після аудиту: Scalping → Day Trading → Swing Trading → Position/Long-term.

## Поточна конфігурація
- Репозиторій: https://github.com/aleksej1r1-stack/crypto-market-scanner
- Live dashboard: https://aleksej1r1-stack.github.io/crypto-market-scanner/
- Монети: BTC, TAO, FET, RENDER, VIRTUAL, GRT, ETH, SOL, INJ, NEAR, APT, SEI, ACE, ZEC, IRYS, APE.
- Основні джерела Spot: Binance Spot; IRYS використовує OKX Spot.
- Funding/OI: Binance USD-M Futures із резервними джерелами Bybit, OKX та Bitget; джерело вказується окремо.
- Чинний сигнал: 4H, завершені свічки для індикаторів, live ticker для ціни входу.
- Strategy Engine поки ізольований каркас і не підключений до production scanner.

## Відомі межі й невирішені питання
- Потрібно перевірити кілька наступних погодинних запусків GitHub Pages. Після виправлення build/deploy separation останній перевірений push deploy успішний, але погодинний schedule після ранкового запуску ще не підтверджений.
- Потрібні ширші тести для Funding/OI fallback-нормалізації, JSON schema, усіх граничних випадків scoring та stop/target.
- Потрібен повний браузерний/mobile runtime-тест chart indicators, zoom, mobile layout та оновлення даних.
- Потрібно перевірити переклад новин і rate limiting/cache.
- Історія сигналів у dashboard наразі browser-local (localStorage), не серверна статистика.
- Whale Flow — це біржовий trade-flow proxy, не ончейн-відстеження гаманців.

## Журнал робіт

### 2026-12-10 — первинний аудит
- Перевірено структуру репозиторію, основний workflow, Python-скрипти та основні UI-функції.
- Виявлено періодичну помилку GitHub Pages deploy: upload artifact успішний, але deploy не знаходив artifact.
- Виявлено HTTP 429 у зовнішнього перекладача новин; при помилці скрипт зберігає оригінальний заголовок і продовжує роботу.
- Уточнено, що старий підпис «СЛАБКО» стосувався малої зміни глобальних метрик, а не торгового сигналу; його замінено на «НЕВЕЛИКА ЗМІНА» без зміни порогів.
- Виправлено README щодо джерел Spot/Futures.
- Створено `PROJECT_LOG.md`, `AUDIT.md`, `STRATEGY_ARCHITECTURE.md`.
- Додано ізольований `strategy_engine.py`; production 4H-сигнали не змінювалися.
- PR #1 злитий у main; початкові 12 тестів пройшли.
- PR #2 злитий у main: Pages build/upload та deploy розділені на незалежні jobs.
- Run `48578966398` завершився повністю успішно: build, artifact upload і Pages deploy пройшли.

### 2026-12-10 — runtime-перевірка 4H і Futures
- У build job run `48578966398` генерація даних для 16 активів завершилася успішно; валідація показала свіжість даних приблизно 16 секунд і наявність BTC spot price.
- У звіті присутні Spot ціни/індикатори для всіх 16 активів та Funding/OI; для окремих активів використовувалися OKX USDT Swap і Bitget USDT Futures. Фактичні джерела відображаються окремо.
- CMC global metrics були доступні; додатково завантажилися CoinGecko fallback metrics.
- Перевірено, що 4H індикатори рахуються за завершеними свічками, а поточна ціна використовується як live entry.
- Виявлено, що тестовий набір не покривав безпосередньо 4H LONG/SHORT, stop/target та OI history.

### 2026-12-10 — тести чинної 4H логіки
- Створено PR #3: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/3
- Додано `tests/test_signal_logic.py`: позитивні LONG/SHORT сценарії, напрямок stop/target, мінімальний R/R, відхилення надмірного відхилення live price від закриття сигнальної свічки, вимога BTC-контексту, розрахунок часових змін OI та відхилення застарілих OI-даних.
- CI run `48580385637` завершився успішно: 18 unit-тестів, Python compile, JavaScript syntax/80 DOM ID checks і YAML workflow validation пройшли.
- PR #3 злитий у main (squash commit `668335effee178ad2913e97a74382fe9622d6868`).
- Production scanner.py і пороги чинних сигналів не змінювалися. Зміни лише додають автоматизовані тести.
- Pages deploy після цього merge ще потрібно перевірити окремо; зміна тестового файлу не входить до Pages workflow paths, але запускає Scanner tests.

### 2026-12-10 — повернення IRYS у dashboard
- У статичному аудиті знайдено розбіжність: backend містив 16 активів, а frontend `COINS` — лише 15; IRYS не показувався в таблиці та selector.
- PR #4: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/4 — повернуто IRYS у список UI; backend і frontend watchlists тепер мають збігатися.
- Для IRYS додано окреме джерело live ticker OKX та свічки OKX REST/WebSocket; IRYS виключено з Binance exchangeInfo precision та Binance ticker stream.
- OKX chart WebSocket використовує актуальний `wss://ws.okx.com/ws/v5/business` без застарілого порту 8443. OKX не має 8H свічок; UI показує зрозуміле повідомлення для цього інтервалу.
- Виправлено відображення Spot provider: UI бере його з фактичного backend payload.
- PR #4 злитий у main commit `17167b08dae2c08e2acf0dd7f50828f0776061ca`; Pages run `48581158272` повністю успішний: build/upload/deploy.
- Додано `tests/test_dashboard_contract.py`: перевірка повного збігу frontend/backend списків монет. Разом із тестами 4H/OI тепер 20 unit-тестів.

### 2026-12-10 — точність candle flow для IRYS
- PR #6: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/6 — оскільки OKX Spot candles не дають per-candle taker-buy volume/trade count у форматі Binance, для IRYS ці значення тепер показуються як `н/д`, а не як фальшиві нулі/продажі.
- Додано regression assertion; PR CI run `48581485122` успішний: 20 unit-тестів, JavaScript syntax/80 DOM ID checks та YAML validation.
- PR #6 злитий у main commit `7dcc6d7b4e7f841ca0b4cd50c4fbb90306efea99`.
- Pages run `48581580575` після цього merge на момент запису ще виконував build; фінальний deploy потрібно підтвердити.
- Торгові сигнали 4H та їхні пороги не змінювалися.

### 2026-12-10 — Funding/OI fallback tests and strict data contract
- PR #7: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/7 — added mocked regression tests for Bybit, OKX and Bitget Funding/OI fallback parsing and provider-specific OI history fields.
- Added `validate_market_data.py`; workflow now validates the exact ordered 16-asset list, freshness, Spot provider labels, Funding values/status/source, OI base-coin units/source, OI USD estimates and OI history fields before upload.
- PR CI run `48582994288` passed: 32 unit tests, dashboard JavaScript syntax, 80 DOM IDs and workflow YAML validation.
- PR #7 merged to main commit `c7f8c755c08b80b2e9d0a5b06f9b833b78a6800b`. Push-triggered Pages run `48583086237` completed successfully: strict runtime data validation, artifact upload and Pages deploy all passed.
- No production signal scoring, thresholds, entry/stop/target logic, or exchange fallback priority changed.

### 2026-12-10 — hourly schedule monitoring finding
- Workflow `.github/workflows/ai_market.yml` is active and declares cron `7 * * * *`.
- GitHub Actions filtered history returned 12 schedule-triggered runs since Dec 5, with large gaps rather than an hourly series. Latest scheduled trigger is run `48502404845`, created at 08:12 UTC on Dec 10; attempt 1 failed at deploy, then attempt 2 was manually rerun at 15:07 UTC and succeeded. The 15:07 run is a rerun of the 08:12 trigger, not a new hourly schedule event. No later distinct scheduled trigger was present in the checked history.
- Push-triggered builds/deploys are working, but hourly automatic execution is not yet demonstrated. Investigate schedule delivery before treating the dashboard as reliably hourly refreshed.

### 2026-12-10 — responsive chart height
- Статичний аудит виявив, що ResizeObserver змінював лише ширину Lightweight Charts, хоча CSS зменшує висоту графіків на вузьких екранах. Це могло залишати canvas завеликим і обрізаним на мобільному.
- PR #8: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/8 — resize handler тепер відстежує ширину й висоту та оновлює обидва параметри.
- PR CI run `48583903032` успішний: 33 unit-тести, JS syntax, 80 DOM IDs і YAML validation.
- PR #8 злитий у main commit `bb4e729d5803000ebcbdde3af9852366adfa99c5`. Pages run `48583985141` завершився успішно: build, строгий data validation, upload та deploy пройшли.
- Це статичне виправлення responsive sizing; ручний browser/mobile runtime test на реальних пристроях ще не виконаний.

### 2026-12-10 — schedule minute offset
- GitHub's official Actions troubleshooting guidance says scheduled events may be delayed or dropped during high load around the start of each hour and recommends choosing another minute.
- PR #9: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/9 moved the hourly cron from minute 7 to minute 23; cadence remains once per hour.
- PR CI run `48584201121` passed with 33 unit tests, dashboard JavaScript syntax, 80 DOM IDs and YAML validation.
- PR #9 merged to main commit `c9743a6ee86d43b8fe1402370bde163943e92482`. Main workflow run `48584283249` queued to publish the cron update.
- This offset is a mitigation, not proof of hourly delivery; verify distinct schedule-triggered runs after the next scheduled time.


### 2026-12-10 — complete Spot indicator data validation
- Static chart review confirmed separate RSI, MACD and ADX panels, indicator visibility controls, synchronized time scales, latest-candle centering, live candle updates and responsive width/height resizing. This is source-code inspection only; real browser/mobile runtime verification remains open.
- 4H scoring review confirmed six weighted checks (20/20/15/20/15/10), an 80/100 candidate threshold, closed-candle indicators, live-price entry, ATR-based stop/target and minimum R/R 1.5. No production scoring or risk calculation was changed. Boundary-score coverage and historical backtest are still outstanding.
- Found that the strict payload validator checked Funding/OI thoroughly but did not fully validate the Spot indicator fields used by 4H scoring. A malformed/missing MA, RSI, volume ratio, ATR or support/resistance value could therefore pass the pre-deploy gate.
- PR #10: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/10 adds required finite-value and range checks for successful Spot payloads, plus regression tests for missing fields, NaN RSI, out-of-range RSI, inverted levels and negative ATR/volume.
- PR CI run `48585192399` passed. PR #10 merged to main commit `433517f3a4ef3fbc630acf56f194629fa2b8c65f`. No production signal behavior or thresholds changed.
- The hourly cron remains `23 * * * *`; successful push deployment is confirmed by run `48584283249`, but distinct future `schedule` events still need monitoring before claiming stable hourly updates.
