# Crypto Scanner Pro — актуальний технічний аудит

Дата й час зрізу: 10 грудня 2026 року, 16:01 UTC. Це поєднання статичного огляду коду та перевірок GitHub Actions. Це не повний історичний backtest і не замінює ручного тестування сайту на реальних телефонах.

## 1. Поточний стан

- Репозиторій: https://github.com/aleksej1r1-stack/crypto-market-scanner
- Live dashboard: https://aleksej1r1-stack.github.io/crypto-market-scanner/
- Активи: BTC + 15 погоджених альткоїнів.
- Основний workflow: `.github/workflows/ai_market.yml`; cron — `23 * * * *`.
- Останній повністю успішний Pages run: `48587121853`.
- Останній main CI run: `48587121793`, **46 unit-тестів успішні**.
- Strategy Engine залишається ізольованим каркасом і не підключений до production сигналів.

## 2. Що перевірено та виправлено

### Market data та Futures
- PR #7 додав тести Funding/OI fallback для Bybit, OKX і Bitget, а також перевірку OI history fields.
- PR #10 розширив валідатор Spot-полів: MA20/50/100/200, RSI, volume ratio, ATR, support/resistance, change24, volume та інші метрики. Перевіряються finite values, межі RSI, додатні цінові/ATR-рівні та невід'ємні обсяги.
- Перший runtime тест виявив помилку самого валідатора: він забороняв від'ємний `change24`, хоча це звичайна відсоткова зміна. PR #14 виправив правило; PR #15 додав запуск повного market workflow при змінах валідатора.
- Main run `48586820687` і наступний `48587121853` успішно згенерували 16 активів, пройшли strict validation, сформували market brief, завантажили Pages artifact і завершили deploy.
- Funding та OI мають окремі фактичні джерела; резервні біржі не маскуються під Binance.

### 4H LONG/SHORT
- Чинна система оцінює шість умов із вагами `20/20/15/20/15/10`, поріг кандидата — 80/100, максимум п'ять кандидатів на кожен напрямок.
- PR #11 додав граничні тести: exact 80 для LONG і SHORT, відхилення 75-бального LONG і ліміт п'яти кандидатів.
- Важливий висновок: 80 балів можуть набратися навіть без виконання одного критерію на 20 балів, включно з BTC regime. Production scoring не змінювався.
- PR #12 виправив пояснення сигналів: тепер воно повідомляє про зважену оцінку, а не стверджує, що всі фактори обов'язково підтвердили напрямок.
- Потрібен історичний backtest чинної 4H логіки перед будь-якою зміною порогів або запуском нових стратегій.

### Charts та mobile layout
- Статичний огляд підтвердив окремі RSI, MACD, ADX панелі, перемикачі видимості, синхронізацію часових шкал, логарифмічний режим, центрування останньої свічки та live updates.
- PR #8 виправив resize: тепер оновлюються ширина й висота панелей. CI та Pages deploy пройшли.
- Це статичне підтвердження плюс regression checks. Реальний ручний браузерний тест на Android/desktop, pinch zoom, перемикачі та IRYS через OKX ще не виконано.

### Global market metrics
- CMC є основним джерелом глобальної капіталізації, 24H volume та BTC/ETH dominance; CoinGecko використовується як fallback для відсутніх значень.
- PR #13 виправив колір середньої зміни: label `СЕРЕДНЯ ЗМІНА` раніше не збігався з умовою кольору, тому показувався червоним замість жовтого.
- Дані та пороги руху ринку не змінювалися.

### News translation
- Було зафіксовано HTTP 429 від Google Translate; до цього заголовки перекладалися повторно на кожному погодинному запуску.
- PR #16 додав кеш успішних перекладів на 30 днів, до 1 000 записів. Помилки перекладу не кешуються, тому наступний запуск може повторити спробу.
- У Pages run `48587121853` cache action успішно відновив/зберіг кеш; post-step підтвердив `Cache saved with key: news-translation-cache-48587121853`.

### Whale Flow
- Whale Flow — біржовий trade-flow proxy на основі Binance Spot aggTrades, а не ончейн-ідентифікація власників гаманців.
- Дані обмежені останніми угодами та доступною ліквідністю; рейтинг не доводить активність конкретного кита.

## 3. Невирішені ризики та наступні етапи

1. **Hourly schedule:** cron перенесено з хвилини 7 на хвилину 23, але це лише mitigation. Останній підтверджений schedule event у перевіреній історії — `48502404845` о 08:12 UTC. Потрібно побачити кілька нових окремих `event=schedule` runs; ручні reruns не рахуються.
2. **Browser/mobile runtime:** вручну перевірити графік, RSI/MACD/ADX toggles, zoom, latest-candle positioning, вузький екран і IRYS OKX.
3. **4H backtest:** побудувати історичний тест із комісіями, slippage, funding де застосовно, stop/target і статистикою за різними ринковими режимами. Не змінювати scoring до результатів.
4. **Global metrics:** перевірити кілька послідовних запусків CMC і CoinGecko fallback, особливо джерело/доступність volume-change.
5. **Translation cache:** перевірити повторне використання кешу в наступному погодинному запуску та фактичну частоту 429.
6. **History:** dashboard history зараз browser-local у localStorage; для коректної оцінки стратегій потрібен серверний журнал сигналів і результатів.
7. **Strategy Engine:** після стабілізації та backtest базової 4H системи — Scalping → Day Trading → Swing Trading → Position/Long-term.

## 4. Межі аудиту

Успішні unit-тести та CI підтверджують коректність перевірених контрактів і сценаріїв, але не доводять прибутковість сигналів. Не виконано повний backtest, ручне тестування всіх UI-елементів на різних пристроях, повну security review GitHub account або незалежну перевірку всіх біржових API під час екстремального навантаження.


### P2 — Global market movement label/color
PR #13 corrected the medium-movement color comparison so `СЕРЕДНЯ ЗМІНА` is yellow, matching the UI's three-level scale. Regression test added; main deployment run `48586820687` succeeded.

### P1 — Spot percentage-change validation edge case
PR #14 corrected an over-restrictive validator: signed percentage changes such as -6.11% are legitimate. They remain finite-number checked but may be negative. Positive price/MA/ATR/level constraints and non-negative volume constraints remain. Main run `48587121853` successfully completed the 16-asset validation and Pages deployment.

### P2 — News translation request reduction
PR #17 adds persistent Actions cache for successful Ukrainian headline translations (30-day TTL, 1,000-entry cap), reuses cached values and leaves failed/original translations uncached. PR CI `48587857403` passed and PR merged to main `d4f45c7af4d4be63c7c93df73c39e7a84841555c`. Confirm a main deployment for this SHA before treating the cache as live.

### P1 — Hourly schedule reliability remains unverified
Cron is `23 * * * *`. The schedule event history still has only one Dec 10 scheduled event; run attempts, manual reruns and push-triggered workflows are not separate schedule events. Continue monitoring future scheduled triggers.

### Open validation work
- Manual desktop/mobile browser test of RSI/MACD/ADX panel visibility, resize, time-scale sync, log scale, volume and latest-candle placement.
- Historical 4H signal backtest and edge-case review; production score weights/threshold remain unchanged.
- Verify global metric fallback/provenance and current output freshness.

- News cache deployment confirmed by market run `48587121853`: cache action ran and saved key `news-translation-cache-48587121853` after a first-run miss; verify that the next hourly run restores it.
- PR #18 chart contract tests passed in run `48588754165` and were merged to main `b073ede643aa7138e5cc16f29726f1a3b4ffc7ab`. Covers Log, indicator visibility, synchronized scales, latest-candle centering, and live series update wiring. Browser/mobile runtime testing remains open.


## Historical backtest foundation status — 2026-12-10

- Draft PR #19 introduces isolated historical data/execution primitives. It is intentionally not connected to production scanning.
- CI run 48591613053 passed 68 tests.
- Implemented: strict OHLCV/CSV validation, Binance Spot 4H paginated retrieval, SHA-256 dataset metadata, next-bar entry, fee/slippage, gap handling and conservative same-candle stop/target resolution.
- Not implemented yet: verified coverage for all 16 assets, point-in-time replay of production 4H indicators/signals, look-ahead regression tests, portfolio constraints, Futures funding simulation, walk-forward/out-of-sample reports.
- No profitability claim is justified at this stage. Do not activate Scalping or other strategy modules until the baseline research and paper-trading gates are passed.
