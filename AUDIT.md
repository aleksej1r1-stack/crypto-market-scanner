# Crypto Scanner Pro — технічний аудит

Дата перевірки: 10 грудня 2026 року. Перевірка поєднує статичний аналіз коду та вибірковий runtime-аудит GitHub Actions. Це не повний backtest і не замінює ручне тестування кожної функції у браузері.

## 1. Стан репозиторію
- Репозиторій: `aleksej1r1-stack/crypto-market-scanner`, гілка `main`.
- Основні компоненти: `index.html`, `scanner.py`, `ai_market_brief.py`, `wallet_tracker.py`, `strategy_engine.py`.
- Основний workflow: `.github/workflows/ai_market.yml`; schedule заданий як `23 * * * *`.
- Останній перевірений Pages run `48578966398` завершився успішно з окремими jobs `build` та `deploy`.
- PR #3 додав 6 тестів чинної 4H логіки й OI history. PR #4 повернув IRYS у dashboard з OKX Spot chart/ticker adapter. PR #6 позначив недоступні для OKX Spot taker-поля як `н/д`. Після цих змін CI має 20 успішних unit-тестів.

## 2. Підтверджені проблеми та ризики

### P1 — стабільність погодинного Pages deploy ще не підтверджена
Раніше run `48578123110` завершився помилкою `No artifacts named "github-pages" were found`, хоча artifact був завантажений. Виправлення: build/upload та deploy розділено на окремі jobs. Run `48578966398` успішно знайшов artifact і опублікував Pages. Це підтверджує виправлення для одного запуску, але не доводить стабільність кожного погодинного запуску. У перевіреному списку runs після ранкового schedule не було наступних погодинних schedule runs; workflow активний, але регулярність потрібно перевірити повторно.

### P1 — переклад новин має rate limit
`ai_market_brief.py` перекладає заголовки через Google endpoints. Зафіксовано HTTP 429; скрипт залишає оригінал і продовжує роботу. Потрібні кешування, обмеження частоти та прозоре позначення мови. Переклад не повинен бути критичною залежністю.

### P2 — чинна 4H система має одну вбудовану логіку
`scanner.py::build_signals` формує LONG/SHORT за BTC regime, MA20/50, RSI, обсягом, відносною силою та ATR. Ваги критеріїв: 20/20/15/20/15/10; поріг кандидата 80/100; відбирається максимум 5 LONG і 5 SHORT. Strategy Engine поки не підключений. Чинні сигнали не змінювалися.

### P2 — часові контексти різних даних
Індикатори 4H обчислюються за завершеними 4H свічками; ціна входу береться з live ticker. Графік окремо завантажує свічки для вибраного користувачем таймфрейму. UI має чітко розрізняти час закриття сигнальної свічки, live-ціну та час оновлення.

### P2 — TOP-100 Whale Flow не є ончейн-даними
Рейтинг використовує CoinMarketCap Top-100 та до 1000 останніх Binance Spot aggTrades на USDT-пару; великі угоди визначаються порогом $25k. Це біржовий trade-flow proxy, а не ідентифікація китів чи відстеження адрес.

### P2 — Funding/OI fallback залежить від біржових контрактів
Funding/OI отримуються з Binance USD-M Futures з резервними джерелами Bybit, OKX та Bitget. Runtime-звіт run `48578966398` містив дані для 16 активів; джерела були змішаними й позначалися окремо. Для частини монет використовувалися OKX/Bitget, отже не можна трактувати всі значення як Binance. Потрібні окремі unit-тести нормалізації кожного API fallback і перевірка одиниць вимірювання на різних контрактах.

### P2 — відмінності Spot chart провайдерів
Frontend раніше не показував IRYS, хоча backend генерував для нього дані. PR #4 виправив список монет і додав OKX Spot REST/WebSocket адаптер. OKX не надає 8H свічок; цей інтервал для IRYS недоступний. OKX Spot candles не надають taker buy volume/trade count у форматі Binance; PR #6 позначає такі значення як `н/д`, не створюючи фальшивий sell flow.

### P2 — тестове покриття ще не повне
Після PR #6 наявні 20 unit-тестів:
- SMA, RSI, ATR, процентна зміна та timestamp normalization;
- Strategy Registry і валідація сигналу;
- LONG/SHORT кандидат, напрямки stop/target, R/R, live-price drift guard та BTC context;
- OI timestamp alignment і відхилення застарілих даних;
- відповідність списку монет frontend/backend та IRYS OKX source contract.
Ще не покриті повністю Funding API fallback parsing, різні одиниці OI у кожного провайдера, JSON schema всіх 16 активів, граничні випадки scoring, повний backtest сигналів та якість результатів на історичних даних.

### P2 — історія сигналів локальна
Dashboard зберігає історію сигналів у localStorage. Вона прив'язана до браузера/пристрою й не є надійною серверною статистикою. Для порівняння стратегій потрібен серверний журнал сигналів і результатів.

## 3. Що підтверджено runtime-логами
- Run `48578966398`: build job і deploy job завершилися успішно.
- Згенеровано 16 активів; JSON перевірено; вік даних на момент перевірки — близько 16 секунд; BTC spot price присутня.
- У звіті є Spot дані/індикатори, Funding та OI; джерела Funding/OI вказані для кожного активу окремо.
- CMC global metrics завантажилися; також був доступний CoinGecko fallback.
- Python compile, JavaScript syntax check і перевірка 80 DOM ID references пройшли.
- PR #3 CI: 18 unit-тестів пройшли; YAML workflow validation пройшла.
- PR #4: виправлено frontend watchlist, який пропускав IRYS; додано OKX REST candle data, OKX public ticker WebSocket і OKX business candle WebSocket. Run `48581158272` завершився успішним Pages deploy.
- PR #6: OKX Spot candle не має Binance-подібних taker buy/trade count; UI для IRYS показує ці поля як `н/д`, а не як нульові/помилкові продажі. CI run `48581485122` пройшов із 20 тестами. PR злитий commit `7dcc6d7b4e7f841ca0b4cd50c4fbb90306efea99`; Pages run `48581580575` ще виконувався на момент цього аудиту.

## 4. Наступний план
1. Перевірити найближчі погодинні schedule runs та Pages deploy після останніх merge.
2. Додати unit-тести для Funding API fallback parsing і перевірки одиниць OI.
3. Додати повну JSON schema validation для кожного активу, а не лише загальну кількість 16 і BTC price.
4. Перевірити scoring на граничних значеннях і додати backtest на історичних даних до зміни порогів.
5. Провести browser/mobile runtime-аудит графіка, індикаторів, масштабування та оновлення. Окремо вручну перевірити IRYS chart через OKX; 8H candle interval OKX не підтримує.
6. Дослідити кешування/429 перекладу новин.
7. Лише після стабілізації базової 4H системи починати інтеграцію Strategy Engine.

## 5. Межі аудиту
Не виконано повний історичний backtest, повне тестування всіх біржових API fallback у кожному ринковому стані, ручну перевірку UI на різних реальних телефонах/браузерах або security review налаштувань GitHub account. Не робити висновок про прибутковість сигналів лише з успішних unit-тестів.


### P1 — hourly schedule cadence not demonstrated
The workflow is active and its YAML declares `23 * * * *`, but GitHub Actions filtered history returned only 12 schedule-triggered runs since Dec 5, with large gaps rather than an hourly series. Latest scheduled trigger `48502404845` was created at 08:12 UTC on Dec 10; attempt 1 failed at deploy, then attempt 2 was manually rerun at 15:07 UTC and succeeded. That rerun is not a new hourly trigger. Push-triggered builds/deploys work. This is not proof that cron is disabled, but hourly freshness must not be assumed. Investigate schedule delivery and verify distinct future scheduled triggers.

### P2 — strict generated-data contract and fallback regression coverage
PR #7 added mocked tests for Bybit, OKX and Bitget Funding/OI parsing, plus OI history field variants. It also added `validate_market_data.py`, which checks the exact ordered 16-asset list, freshness, source labels, funding rates/statuses, OI units/sources and finite numeric values before Pages upload. PR CI run `48582994288` passed with 32 unit tests, JS syntax, 80 DOM ID checks and YAML validation. Main Pages run `48583086237` also passed the strict validator against the real generated payload, uploaded the artifact and deployed Pages successfully.


### P2 — responsive chart sizing
Статичний огляд виявив, що ResizeObserver оновлював лише ширину Lightweight Charts, хоча CSS змінює висоту price/RSI/MACD/ADX панелей на вузьких екранах. PR #8 оновлює ширину та висоту разом і додає regression check. PR CI run `48583903032` пройшов із 33 тестами, JS syntax, 80 DOM IDs та YAML validation. Main Pages run `48583985141` успішно завершив build, strict data validation, upload та deploy. Реальна ручна перевірка в мобільному браузері залишається потрібною.


### P1 — hourly schedule mitigation applied
PR #9 moved cron from minute 7 to minute 23, following GitHub's official guidance to avoid schedule peaks at the start of each hour. PR CI run `48584201121` passed with 33 tests, JS syntax, 80 DOM IDs and YAML validation. Merged commit `c9743a6ee86d43b8fe1402370bde163943e92482`; Pages workflow run `48584283249` queued. This is only a mitigation; monitor future distinct `schedule` event runs to prove hourly cadence.


### P2 — Spot indicator payload validation strengthened
PR #10 found and closed a gap in the strict market-data validator: when Spot price existed, MA20/50/100/200, RSI, volume ratio, ATR, support/resistance and key market metrics were not all checked for presence, finite values and valid ranges. Added checks and regression tests; CI run `48585192399` passed and PR #10 merged to main commit `433517f3a4ef3fbc630acf56f194629fa2b8c65f`. Production signal scoring and stop/target logic were not changed.

### P2 — static chart and 4H logic review
Static source inspection confirms separate RSI/MACD/ADX panels, visibility toggles, synchronized time scales, latest-candle centering, live updates and responsive width/height resizing. This does not prove browser runtime behavior; mobile and desktop manual tests remain open. The 4H engine uses six weighted conditions (20/20/15/20/15/10), threshold 80/100, closed-candle indicators, live entry price and minimum R/R 1.5. Boundary-score tests and historical backtesting remain outstanding; no production thresholds were changed.
