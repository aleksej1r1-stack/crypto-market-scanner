# TASK-003 — динамічний відбір top-500 за обсягом Binance та контроль CoinGecko

Дата оновлення: 2026-12-14  
Гілка: research/top500-selection  
Статус: MEASURED — Binance historical volume-universe experiment completed; inspect coverage and survivorship limitations below.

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


---

# Owner-approved v3 results — 2026-12-14 17:51 UTC

## Binance five-year primary test

Status: **COMPLETED**


- Source: https://data-api.binance.vision/api/v3
- Candidate symbols with downloaded data: 524
- Evaluation timestamps: 10852
- First / last 4H open: 2022-01-01T00:00:00+00:00 — 2026-12-14T12:00:00+00:00
- Total requests: 3464; kline calls: 3463; closed 4H bars: 3204135
- Current exchangeInfo USDT symbols: 524; candidate pool: 524; symbols with data: 524; symbols without data: 0
- Request pacing: 0.25 seconds between requests; kline limit: 1000
- Candidate-pool limitation: Current TRADING Binance Spot USDT exchangeInfo symbols plus fixed-14 legacy symbols; not a complete historical symbol catalogue.


### Binance dynamic rolling-volume top-500 proxy


- Slippage 0 bps/side: 1488 trades; return -76.93%; max DD 80.32%; win rate 25.40%; fees 878.80 USDT; max open positions 15.

- Slippage 2 bps/side: 1488 trades; return -77.60%; max DD 80.65%; win rate 25.27%; fees 867.58 USDT; max open positions 15.

- Slippage 5 bps/side: 1488 trades; return -78.56%; max DD 81.14%; win rate 25.07%; fees 851.11 USDT; max open positions 15.

- Eligible assets after filters (mean/median/max): 76.2 / 72 / 221
- Retained top-500 assets per 4H close (mean): 76.2
- Strategy A signals within top-500 (mean/median/max per 4H close): 0.33 / 0 / 37
- Accepted entries (mean/max per 4H close): 0.14 / 9
- Top-3 net PnL: [{'symbol': 'PEOPLEUSDT', 'net_pnl_usdt': 794.53}, {'symbol': 'THETAUSDT', 'net_pnl_usdt': 463.58}, {'symbol': 'XRPUSDT', 'net_pnl_usdt': 357.79}]
- Yearly results (0 bps): [{'period': '2022', 'trades': 115, 'win_rate_pct': 15.65217391304348, 'start_equity_usdt': 10000.0, 'end_equity_usdt': 6783.503463552194, 'return_pct': -32.16496536447806, 'max_drawdown_pct': 33.51289006774525, 'fees_usdt': 88.96624589504877}, {'period': '2023', 'trades': 359, 'win_rate_pct': 33.98328690807799, 'start_equity_usdt': 6783.503463552194, 'end_equity_usdt': 7620.639385026128, 'return_pct': 12.340760581488164, 'max_drawdown_pct': 29.021757294941146, 'fees_usdt': 224.54757882527926}, {'period': '2024', 'trades': 505, 'win_rate_pct': 27.12871287128713, 'start_equity_usdt': 7620.639385026128, 'end_equity_usdt': 6190.652470787429, 'return_pct': -18.764657950466667, 'max_drawdown_pct': 48.077340185673215, 'fees_usdt': 381.6733012009579}, {'period': '2025', 'trades': 292, 'win_rate_pct': 18.835616438356166, 'start_equity_usdt': 6190.652470787429, 'end_equity_usdt': 3231.646593165987, 'return_pct': -47.79796461817969, 'max_drawdown_pct': 50.10410029122644, 'fees_usdt': 123.06513136618969}, {'period': '2026', 'trades': 217, 'win_rate_pct': 21.19815668202765, 'start_equity_usdt': 3231.646593165987, 'end_equity_usdt': 2306.8928380556054, 'return_pct': -28.61555954373144, 'max_drawdown_pct': 30.201729422676483, 'fees_usdt': 60.55143103454579}]
- First/second half results (0 bps): [{'period': 'first_half', 'trades': 824, 'win_rate_pct': 28.883495145631066, 'start_equity_usdt': 10000.0, 'end_equity_usdt': 6881.873711275254, 'return_pct': -31.181262887247463, 'max_drawdown_pct': 48.465648427714854, 'fees_usdt': 592.8988667716038}, {'period': 'second_half', 'trades': 664, 'win_rate_pct': 21.084337349397593, 'start_equity_usdt': 6881.873711275254, 'end_equity_usdt': 2306.8928380556054, 'return_pct': -66.47871008914339, 'max_drawdown_pct': 73.74150450980068, 'fees_usdt': 285.90482155041764}]
- Top-15 inclusion frequency: [{'symbol': 'TRXUSDT', 'accepted_entries': 52}, {'symbol': 'BNBUSDT', 'accepted_entries': 38}, {'symbol': 'BCHUSDT', 'accepted_entries': 33}, {'symbol': 'XRPUSDT', 'accepted_entries': 30}, {'symbol': 'ETHUSDT', 'accepted_entries': 29}, {'symbol': 'BTCUSDT', 'accepted_entries': 28}, {'symbol': 'LTCUSDT', 'accepted_entries': 26}, {'symbol': 'AAVEUSDT', 'accepted_entries': 23}, {'symbol': 'NEARUSDT', 'accepted_entries': 23}, {'symbol': 'SOLUSDT', 'accepted_entries': 23}, {'symbol': 'ZECUSDT', 'accepted_entries': 22}, {'symbol': 'XUSDUSDT', 'accepted_entries': 21}, {'symbol': 'INJUSDT', 'accepted_entries': 20}, {'symbol': 'DASHUSDT', 'accepted_entries': 18}, {'symbol': 'PEPEUSDT', 'accepted_entries': 18}, {'symbol': 'CAKEUSDT', 'accepted_entries': 16}, {'symbol': 'ENSUSDT', 'accepted_entries': 16}, {'symbol': 'FETUSDT', 'accepted_entries': 16}, {'symbol': 'CRVUSDT', 'accepted_entries': 15}, {'symbol': 'LDOUSDT', 'accepted_entries': 15}, {'symbol': 'RAYUSDT', 'accepted_entries': 15}, {'symbol': 'ARPAUSDT', 'accepted_entries': 14}, {'symbol': 'QNTUSDT', 'accepted_entries': 14}, {'symbol': 'SUIUSDT', 'accepted_entries': 14}, {'symbol': 'DOGEUSDT', 'accepted_entries': 13}, {'symbol': 'HBARUSDT', 'accepted_entries': 13}, {'symbol': 'LINKUSDT', 'accepted_entries': 13}, {'symbol': 'UNIUSDT', 'accepted_entries': 13}, {'symbol': 'XLMUSDT', 'accepted_entries': 13}, {'symbol': 'ACHUSDT', 'accepted_entries': 12}]


### Fixed-14 re-run using the same engine and downloaded source


- Slippage 0 bps/side: 271 trades; return 31.46%; max DD 24.10%; win rate 29.15%; fees 323.96 USDT.

- Slippage 2 bps/side: 271 trades; return 30.74%; max DD 24.24%; win rate 29.15%; fees 322.96 USDT.

- Slippage 5 bps/side: 271 trades; return 29.67%; max DD 24.45%; win rate 27.68%; fees 321.47 USDT.

- Baseline reproduction matches archived reference: False (expected 256 trades, +37.08%, DD 23.83%).

- Missing fixed-14 assets: []

## CoinGecko one-year control

Status: **ABORTED_429**


- Candidate pool: 1000 current top-1,000 IDs
- API requests including HTTP 429: 5; completed historical chart calls: 0; rejected 429: 1
- Historical chart calls failed: 1
- Daily observations: 0; first/last: None — None
- Eligible assets after historical top-500 and USD 5m daily volume (mean/median/max): None / None / None
- Hourly observations detected: n/a
- This is a daily eligibility control, not a 4H Strategy A backtest. CoinGecko was not called again in this continuation.
- Limitations: HTTP 429 from CoinGecko; stopped CoinGecko source immediately

