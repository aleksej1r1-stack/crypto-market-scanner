# TASK-003 — динамічний відбір top-500 за обсягом Binance та контроль CoinGecko

Дата оновлення: 2026-12-14  
Гілка: research/top500-selection  
Статус: BLOCKED — Binance data-api REST kline run not executed; exchangeInfo is reachable, but kline retrieval and full pipeline execution remain unverified. CoinGecko is not retried.

## Рішення та межі

За погодженням власника основний тест використовує rolling 24h USDT quote volume Binance Spot на кожному закритті 4H. Це не historical market-cap top-500. Candidate pool обмежений поточними TRADING Spot USDT символами з Binance exchangeInfo плюс 14 baseline legacy symbols, оскільки історичний каталог delisted markets не вдалося отримати через підтримуваний спосіб. Отже, результати є rolling-volume proxy з survivorship bias, а не повною реконструкцією всього історичного Binance universe.

Окремий CoinGecko контроль має candidate pool із поточного top-1,000, а історичний top-500 відновлюється всередині цього пулу за daily market cap. Це також має survivor/selection bias. Keyless CoinGecko запит повернув HTTP 429 на першому історичному market_chart запиті після отримання списку кандидатів. За правилом власника джерело зупинено і повторно не викликається; історичний контроль позначається NOT RUN.

## КРИТЕРІЇ ЗАФІКСОВАНО ДО РОЗРАХУНКІВ

Повні незмінні правила: research/TOP500_SELECTION_PROTOCOL.md.

- Binance: rolling quote volume шести повністю закритих 4H свічок; мінімум 5 000 000 USDT; top-500 за обсягом на кожному timestamp; Binance Spot BASEUSDT.
- Виключення stablecoins, wrapped/bridged і leveraged tokens; мінімум 230 завершених daily candles; ACE виключається з 2026-11-22, якщо немає документованого clear timestamp.
- Strategy A без змін: MA20>MA50, pullback/reclaim MA20, RSI14 45–65, ціна вище daily SMA200, SMA200 вище значення 30 закритих днів тому; вхід на наступному 4H open; вихід на наступному 4H open після bearish MA20/MA50 cross.
- Ранжування сигналів: spread MA20/MA50, нахил daily SMA200, відстань RSI14 до 55, rolling 24h volume, ticker.
- Максимум 15 позицій, 5% спільного equity на позицію, комісія 0,1% на сторону; slippage 0/2/5 bps на сторону.
- Жодного підбору параметрів після перегляду performance.

## Джерела

- Binance public market-data REST: https://data-api.binance.vision/api/v3 — офіційно підтримує `GET /api/v3/exchangeInfo` і `GET /api/v3/klines` без API-ключа. TASK-003 pipeline переведено на послідовне отримання 4H klines пакетами до 1 000 барів із паузою 0,25 с і негайною зупинкою на HTTP 429. Поточний exchangeInfo не трактують як історичний каталог.
- CoinGecko API: https://www.coingecko.com/en/api — keyless current market list отримано, але перший історичний chart викликав HTTP 429. Запити до CoinGecko в межах цього завдання зупинені; повтору не буде.
- Binance archive index: спроба прочитати HTML index як S3 XML завершилася parse error до завантаження свічок. Цей недокументований index listing не використовується повторно; далі застосовуються тільки офіційно описані прямі archive file URLs.

## Baseline fixed-14 reference

Існуючий звіт у research/4h-v2-experiments, варіант A_pullback: 256 trades, win rate 29,69%, return +37,08%, max drawdown 23,83%, fees 315,03 USDT. Це контрольне значення для перевірки відтворення на тому самому Binance archive data. Якщо fixed-14 re-run не відтворить ці метрики в межах зафіксованого допуску, порівняння з історичним baseline позначається non-comparable; фактичний same-engine re-run усе одно буде наведено окремо.

## Виміряні результати

### Фактичний підсумок спроби

- Binance Spot: один публічний запит до офіційного endpoint exchangeInfo повернув HTTP 451 Client Error. Джерело зупинено; альтернативні Binance hostnames, інші біржі та геообхід не використовувалися. Завантажено 0 ZIP-файлів, 0 4H свічок, не сформовано кандидатний список. П'ятирічний volume-universe бектест НЕ ВИКОНАНО.
- CoinGecko: отримано current top-1,000 candidate IDs за 4 успішні запити. Перший історичний market_chart запит повернув HTTP 429; загалом 5 запитів з урахуванням відхиленого. За правилом власника CoinGecko зупинено без повтору. Історичних chart points отримано 0; однорічний контроль НЕ ВИКОНАНО.
- Тому кількість eligible assets, одночасних сигналів, угод, PnL, win rate, drawdown, top-15 частоти, top-3 внеску, fees і slippage для volume-universe не виміряна. Це не нулі.
- Єдиний наявний baseline — попередній архівний fixed-14 звіт: 256 угод, +37,08%, max DD 23,83%, win rate 29,69%, fees 315,03 USDT. У цьому виконанні він не перераховувався.
- CI перевірки протоколу, unit-тести й синтаксис дослідницьких скриптів пройшли. Workflow Success означає, що перевірки, публікація статусу та збереження summary завершилися; він НЕ означає, що бектест виконано.

**Висновок:** немає доказів, щоб оцінити динамічний volume-based відбір як кращий, гірший або рівний fixed-14. Production universe не змінювати. Для продовження потрібен дозволений Binance data-access шлях або локальний архів даних; CoinGecko у межах цього завдання повторно не викликати.

## Застереження

- Survivorship bias: поточний Binance exchangeInfo не містить усі історичні delisted pairs. 14 legacy symbols додаються лише як часткове доповнення, не повний архів.
- CoinGecko candidate-pool bias: поточний top-1,000 не включає активи, які зникли або впали нижче рейтингу до моменту збору.
- Volume rank — це ранжування за біржовим rolling quote volume, а не за market cap. Не називати його historical market-cap top-500.
- Відсутні свічки не заповнюються майбутніми значеннями; індикатори використовують тільки завершені бари.
- 5 bps slippage — окремий сценарій, не прогноз фактичного execution cost.
- Дослідження не змінює production scanner, main, GitHub Pages або TASK-002 prototype.


---

# Owner-approved v2 results — 2026-12-14 16:24 UTC

## Binance five-year primary test

Status: **FAILED**


- Candidate symbols with downloaded data: n/a
- Evaluation timestamps: n/a
- First / last 4H open: n/a — n/a
- Requests: 1; monthly ZIPs: n/a; daily ZIPs: n/a; 404: n/a; invalid ZIP: n/a
- Current exchangeInfo USDT symbols: n/a; candidate pool: n/a
- Candidate-pool limitation: n/a

- Error: HTTPError('451 Client Error:  for url: https://api.binance.com/api/v3/exchangeInfo')
- Download summary: {'requests': 1, 'rate_limited': False}

## CoinGecko one-year control

Status: **ABORTED_429**


- Candidate pool: 1000 current top-1,000 IDs
- API requests including HTTP 429: 5; completed historical chart calls: 0; rejected 429: 1
- Historical chart calls failed: 1
- Daily observations: 0; first/last: None — None
- Eligible assets after historical top-500 and USD 5m daily volume (mean/median/max): None / None / None
- Hourly observations detected: n/a
- This is a daily eligibility control, not a 4H Strategy A backtest.
- Limitations: HTTP 429 from CoinGecko; stopped CoinGecko source immediately



---

# Owner-approved v3 continuation — 2026-12-14

## Source migration

- `research/binance_volume_universe_backtest.py` переведено з `api.binance.com` / ZIP-архівного маршруту на офіційний REST-хост `https://data-api.binance.vision/api/v3`.
- Перший контрольний GET `/api/v3/exchangeInfo?symbol=BTCUSDT` успішний: endpoint повернув BTCUSDT зі статусом `TRADING` і `isSpotTradingAllowed=true`. Це підтверджує доступність host та exchangeInfo у момент перевірки.
- Пряме відкриття `/api/v3/klines` через веб-клієнт завершилося повідомленням `URL ... is not accessible via this tool`. Це помилка доступу інструмента, не HTTP-відповідь Binance; код відповіді Binance невідомий.
- GitHub Actions workflow оновлено для запуску дослідницького скрипта при зміні самого скрипта/публікатора. Однак перевірка запусків за новими commit SHA повернула порожній список (`workflow_runs=[]`), тому немає підтвердженого виконання job або його логів.
- Локальний контейнер не зміг отримати GitHub репозиторій: `fatal: unable to access 'https://github.com/...': Could not resolve host: github.com`. Отже, повний pipeline тут не запущено.
- Фактичні klines запити з дослідницького скрипта: 0; отримані 4H бари: 0; dynamic backtest: NOT RUN. Це не свідчить про HTTP 451/429 від `data-api.binance.vision` — такого статусу не отримано.
- CoinGecko не викликався повторно. Попередній HTTP 429 і правило зупинки залишаються чинними.

## Status

**BLOCKED — REST klines pipeline execution is not yet verified.** Не робити висновок, що `data-api.binance.vision` недоступний: exchangeInfo контроль успішний, але реальний klines download не підтверджено. Не вигадувати результати або нульові performance-метрики.
