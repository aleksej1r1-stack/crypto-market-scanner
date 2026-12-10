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
