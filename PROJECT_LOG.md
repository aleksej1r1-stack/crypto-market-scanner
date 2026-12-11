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


### 2026-12-10 — expanded validation, chart and market UI audits
- PR #10 added complete Spot indicator validation (MA20/50/100/200, RSI, volume ratio, ATR, support/resistance and market metrics) plus regression tests. PR CI run `48585192399` passed; merged commit `433517f3a4ef3fbc630acf56f194629fa2b8c65f`.
- The first real runs after the stricter validator (runs `48586045642` and `48586245745`) correctly stopped publication because the validator incorrectly required the signed 24H percentage change to be non-negative. Real BTC data was `-6.11%`; this was a validator bug, not malformed market data.
- PR #14 corrected the signed percentage rule and added regression coverage; CI run `48586497919` passed. Merged commit `53ff00fcc071ee7872db62ed3df546faafaf1ece`.
- PR #15 added `validate_market_data.py` to the market workflow's push path filters so validator changes trigger a real scan/validation/deploy; CI run `48586683857` passed. Merged commit `93aabe17454520e0f6697bcb5c5a44baead7a34e`.
- Main run `48586820687` then passed real 16-asset generation, strict validation, market brief, artifact upload and Pages deploy.
- PR #11 added 4H score-boundary tests: exact 80/100 LONG and SHORT acceptance, rejection below threshold and maximum five candidates per side. CI run `48585599383` passed; merged commit `da7f01d60706e137d750b1a7a9e69c6bbb9839ee`.
- The boundary test confirmed an 80-point candidate may pass when the 20-point BTC-regime condition is false. No scoring behavior was changed. PR #12 corrected the overconfident signal reason text so it describes a weighted candidate rather than claiming every condition is confirmed; CI run `48585863426` passed; merged commit `a6ca45ba15016d0dff9825c1f99d5d30fd976ab2`.
- PR #13 fixed a text-label mismatch that colored medium global market-cap/volume movement red instead of yellow; CI run `48586138593` passed; merged commit `feeb82c22ec99787b4278d8032246211e4ca1d25`.
- PR #16 added a 30-day, 1,000-entry persistent translation cache for Ukrainian news headlines, with retry after failed translations and GitHub Actions cache storage outside the Pages artifact. CI run `48586969588` passed; merged commit `808b2921b6b6e91f553d999ca1d47dd667a77122`.
- Main CI run `48587121793` passed with 46 unit tests. Pages run `48587121853` passed end-to-end: 16-asset scan, strict validation, market brief, artifact upload and deploy. Its cache post-step saved `news-translation-cache-48587121853` successfully.
- Hourly cron remains `23 * * * *`. The latest distinct scheduled event in the checked history is still `48502404845` at 08:12 UTC; future scheduled events after the minute-23 change must still be observed before claiming stable hourly cadence.


### 2026-12-10 — global market display, deployment gate, news cache
- Fixed global market movement color mapping: the actual middle label `СЕРЕДНЯ ЗМІНА` now maps to yellow rather than falling through to red. Added a dashboard contract regression test. PR #13 merged; main market deploy run `48586820687` succeeded.
- Strengthened Spot market-data validation and corrected one legitimate edge case: 24H/20-period percentage changes may be negative. The validator now allows signed percentage changes while keeping price, MA, ATR, support/resistance and volume constraints strict. PR #14 merged; subsequent real market deployment run `48587121853` passed scan, strict 16-asset validation, market brief generation, artifact upload and Pages deploy.
- Added workflow path coverage so changes to `validate_market_data.py` trigger the market pipeline as well as unit tests. PR #15 merged; CI passed.
- Added persistent Ukrainian news headline translation cache: successful translations are retained in a 30-day, 1,000-entry cache between hourly Actions runs; failed translations are not cached. Regression tests cover persistence, reuse, expiry and failures. PR #17 merged to `d4f45c7af4d4be63c7c93df73c39e7a84841555c`; PR CI run `48587857403` passed. A Pages deployment for this exact merge SHA has not yet been observed, so verify the next main market run before claiming this version is live.
- Schedule monitoring remains inconclusive: GitHub API still shows only one Dec 10 scheduled event (created 08:12 UTC, attempt 2); manual reruns and push runs are not new cron events. The cron remains `23 * * * *`; do not claim reliable hourly cadence until distinct scheduled events appear.
- Remaining verification: real mobile/desktop browser interaction for chart panels, historical 4H backtest and score-boundary review, CMC/Gecko global metric provenance, and confirmation of the post-PR-17 deployment.

- Follow-up deployment verification: market run `48587121853` contains the news-cache implementation and completed all stages including Pages deploy. First cache run correctly reported a miss and saved cache key `news-translation-cache-48587121853`; the next hourly run must confirm restoration/reuse.
- PR #18 added chart contract tests for Log scale, RSI/MACD/ADX visibility, synchronized chart time ranges, latest-candle centering, and live candle/volume/indicator updates. Initial tests exposed two test expectation mismatches (the implementation groups MACD/ADX series and uses a target variable); tests were corrected to match the actual implementation. Final PR CI run `48588754165` passed and PR #18 merged to `b073ede643aa7138e5cc16f29726f1a3b4ffc7ab`. This is static regression coverage, not a manual browser test.


### 2026-12-10 — isolated backtest foundation (PR #19, draft)
- Added `BACKTEST_FOUNDATION.md` defining the no-look-ahead, next-bar execution, cost, portfolio, walk-forward and independent-strategy readiness requirements.
- Added `backtest_core.py` outside the production scanner import path: strict OHLCV validation, next-bar-open entry, directional fees/slippage, gap-through-stop handling, conservative stop-first treatment when both SL and TP are touched in one OHLC candle, and basic net trade/equity metrics.
- Added `historical_data.py`: strict CSV loader, SHA-256 dataset provenance and paginated Binance Spot 4H kline retrieval (up to 1000 rows per request). Unsupported markets/API errors are not silently replaced with another source.
- Added tests for timestamp gaps/order, malformed OHLCV, CSV schema, Binance response normalization, next-bar entry, stop/target ambiguity, stop gaps, fees/slippage and portfolio drawdown.
- CI run `48591613053` passed: 68 unit tests, Python/dashboard JavaScript contract validation and workflow checks.
- PR #19 remains draft and unmerged. No production scanner logic, scoring, signal thresholds, scheduled workflow, dashboard, Telegram alerts or order execution were changed.
- Remaining work before any performance claims: confirm historical coverage for all 16 assets (IRYS source must be handled explicitly), implement point-in-time indicator/signal replay and look-ahead tests, then portfolio/walk-forward simulation. This is not yet a completed 4H backtest.

- Follow-up hardening: the 4H candle validator now also rejects timestamps shifted off the UTC interval boundary; portfolio drawdown is calculated from explicit starting equity. Latest CI run `48591900182` passed all 69 tests.

- Extended historical coverage tooling: added a full 16-asset audit that writes per-asset CSVs and a JSON manifest, records unsupported markets explicitly, and uses an explicit OKX Spot 4H history adapter for IRYS-USDT. Added OKX history pagination tests and source-override tests. CI run `48592365386` passed 72 tests, dashboard JavaScript/80 DOM IDs and workflow YAML validation.

- Added manual GitHub Actions workflow `.github/workflows/historical_coverage.yml`: on-demand full-history audit from 2020-01-01 to current UTC, per-asset CSV + JSON coverage manifest artifact (7-day retention), and explicit failure when any asset is unavailable. The workflow is isolated from the hourly production market scan. CI run `48592613281` passed all 72 tests and validated all workflow YAML files.


### 2026-12-10 — затверджено багатостратегійний розвиток Crypto Scanner Pro
- Затверджено ціль: перетворити поточний інформаційний сканер на багатостратегійний аналітичний інструмент із незалежними модулями.
- Порядок реалізації: Scalping → Day Trading → Swing Trading → Position Trading.
- Затверджено два окремі режими аналізу: SPOT і FUTURES. Для них не змішувати сигнали, налаштування та статистику.
- Спільні шари: нормалізація ринкових даних, індикатори, реєстр стратегій, валідація сигналів і ризику, історія сигналів, dashboard/alerts.
- Обов'язкові етапи перевірки кожної стратегії: unit-тести, backtest без look-ahead bias із комісіями та прослизанням, out-of-sample і paper trading.
- Спочатку стабілізувати поточні ринкові дані й автоматичне оновлення; нові стратегії підключати послідовно, по одній.
- Автоматичне виконання ордерів не затверджувалося. Програма залишається read-only та формує аналітичні сигнали.
- Таймфрейми й точні правила кожної стратегії будуть визначені окремо під час її реалізації.


### 2026-12-10 — Strategy Engine: явне розділення SPOT і FUTURES
- Додано market_mode до MarketContext і SignalCandidate; допустимі значення — SPOT та FUTURES.
- Кожна стратегія тепер зобов'язана декларувати підтримувані режими. Registry пропускає непідтримуваний режим і відхиляє кандидата з режимом, що не збігається з контекстом.
- Додано regression tests для незалежного оцінювання SPOT/FUTURES, невідомого режиму, відсутньої декларації та перехресного сигналу.
- Зміни ізольовані в strategy_engine.py і тестах; production scanner та чинні сигнали не змінюються.


### 2026-12-10 — Strategy Engine: спільна перевірка ризику
- Додано assess_candidate_risk: gross/net R/R, stop distance, round-trip cost estimate, явні пороги та причини відхилення.
- Додано calculate_position_size на основі явно переданого risk budget і risk per unit; передбачено optional cap кількості.
- Додано regression tests для LONG/SHORT, комісійних витрат, порушення лімітів, некоректної геометрії та position sizing.
- Не моделюються funding, leverage/liquidation, spread dynamics, market impact і біржові лотні обмеження; це позначено як окремі вимоги для futures execution simulation.
- Production scanner не змінено; модуль Strategy Engine залишається ізольованим.


## 2026-12-11 — Етап 2: архітектурний каркас Strategy Engine
- Створено гілку `stage-2-strategy-architecture`; production `main` не змінювався напряму.
- Додано каталог `strategy-catalog.json` і валідатор `strategy_catalog.py`.
- Dashboard показує перемикач: Classic 4H — єдина активна стратегія; Scalping, Intraday та Swing — заплановані й заблоковані.
- Production pipeline не підключався до нового реєстру; чинні сигнали й автоматизація не змінені.
- Додано тести каталогу та CI-перевірки нового Python-модуля.
- Фактичний результат CI та PR зафіксувати після перевірки.

- PR #43 успішно злито в `main` (merge commit `6c3c460265ab4208ebc8500fa0f74b542fdd1d6c`). PR CI та main push CI завершилися успішно: Python compile, unit-тести, JavaScript syntax/DOM IDs і YAML validation. Pages deploy run `48786891767` на момент запису ще виконував генерацію 4H market data; production deployment не оголошується завершеним до його успішного завершення.
