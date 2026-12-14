# TASK-008 — Топ-20 стратегій: попередня специфікація та статус дослідження

**Статус дослідження: IMPLEMENTED — очікує запуску GitHub Actions; метрики ще не обчислювалися.**  
**Гілка:** `research/top20-strategies`  
**Дата фіксації правил:** 2026-12-14  
**Порядок:** цей каталог правил зафіксовано до будь-якого розрахунку прибутковості. Жоден параметр не оптимізувався за результатом.

> Важливо: це попередньо зареєстрований протокол, а не завершений звіт про ефективність. У репозиторії на базовій гілці `main` модуль `backtest_core.py` містить примітиви валідації свічок і симуляції однієї угоди, але не реалізує point-in-time індикаторний replay, щоденний point-in-time universe top-100, спільний портфель із лімітом 15 позицій, одночасне ранжування сигналів, облік equity/cash та потрібні зрізи результатів. `BACKTEST_FOUNDATION.md` прямо вказує, що повний historical signal-replay backtest ще не реалізований. Наявність цих компонентів не можна підмінити вигаданими цифрами.

## 1. Передреєстрація 20 стратегій

Загальні правила для всіх кандидатів: тільки LONG, Binance Spot USDT, сигнал формується після закриття свічки, виконання — на open наступної свічки; комісія 0,1% на кожну сторону; окремі сценарії прослизання 0/2/5 bps. Для стратегій на денних/тижневих даних сигнал стає відомим після закриття відповідного денного/тижневого бару, а виконання — на першому доступному open наступного 4H бару. Ніякого look-ahead. Коли вихід не заданий індикатором, позиція закривається тільки за явно зазначеним правилом; примусові SL/trailing не додаються.

Скальпінгові стратегії на 15 хвилин і нижче не включені: попередні дослідження власника вже показали, що комісії та прослизання з'їдають їхню перевагу.

| # | Стратегія / родина | Джерело | Передреєстровані правила (без оптимізації) | TF / горизонт |
|---:|---|---|---|---|
| 1 | Donchian 20 + SMA200 / пробій | Richard Donchian; Curtis Faith, *Way of the Turtle* (2007); [Turtle rules](https://www.tradingblox.com/originalturtles/originalturtlerules.pdf) | 4H close перетинає вгору максимум попередніх 20 завершених 4H барів; денний close вище SMA200. Вихід: close нижче мінімуму попередніх 10 завершених 4H барів. | 4H + 1D / середньострокова |
| 2 | Donchian 55 / пробій | Faith (2007), Turtle System 2 | Денний close перетинає вгору максимум попередніх 55 завершених денних барів. Вихід: денний close нижче мінімуму попередніх 20 денних барів. | 1D / довгострокова |
| 3 | Golden Cross SMA50/200 / тренд | Brock, Lakonishok & LeBaron (1992), *Simple Technical Trading Rules and the Stochastic Properties of Stock Returns*; [DOI](https://doi.org/10.1111/j.1540-6261.1992.tb04681.x) | Денний SMA50 перетинає вище SMA200 — вхід; SMA50 перетинає нижче SMA200 — вихід. | 1D / довгострокова |
| 4 | EMA20/50 crossover + денний тренд / тренд | Murphy, *Technical Analysis of the Financial Markets* (1999) | 4H EMA20 перетинає вище EMA50, і останній завершений денний close вище денного SMA200. Вихід при перетині EMA20 нижче EMA50 або втраті денного SMA200 (перша умова). | 4H + 1D / середньострокова |
| 5 | Supertrend (10, 3) / тренд і волатильність | TradingView, Supertrend; ATR за Wilder, *New Concepts in Technical Trading Systems* (1978) | 4H Supertrend з ATR length=10 та factor=3: вхід при переході лінії з bearish у bullish і close над лінією; вихід при переході в bearish. | 4H / середньострокова |
| 6 | Weekly crypto momentum / momentum | Liu, Tsyvinski & Wu, *Common Risk Factors in Cryptocurrency* (2022); [NBER Working Paper 25882](https://www.nber.org/papers/w25882) | На завершенні тижня позитивний минулий 1-тижневий простий return (close/close[-1]−1 > 0) дає LONG; негативний/нульовий — перебування в cash. Перерахунок раз на тиждень, без використання поточного незакритого тижня. Це time-series momentum proxy; не видається за точне відтворення всіх cross-sectional факторів статті. | 1W / довгострокова |
| 7 | 200-day SMA timing / тренд-фільтр | Mebane Faber, *A Quantitative Approach to Tactical Asset Allocation* (2007); [авторська публікація](https://mebfaber.com/2007/04/01/a-quantitative-approach-to-tactical-asset-allocation/) | Денний close вище SMA200 — LONG; close нижче SMA200 — cash. Перевірка раз на день; виконання на наступному доступному 4H open. | 1D / довгострокова |
| 8 | RSI(14) pullback у тренді / відкат у тренді | Wilder (1978); RSI визначення та стандартний період 14 | Фільтр: денний close вище SMA200. Вхід, коли денний RSI14 перетинає вгору 30 після перебування нижче 30. Вихід, коли RSI14 перетинає вгору 50 (відновлення імпульсу) або денний close падає нижче SMA200. | 1D / середньострокова |
| 9 | MACD signal cross (12,26,9) / momentum | Gerald Appel, MACD; стандартні параметри 12/26/9 | 4H MACD line (EMA12−EMA26) перетинає вище signal EMA9 — LONG; перетинає нижче — вихід. | 4H / середньострокова |
| 10 | Bollinger Bands breakout (20,2) / волатильність і пробій | John Bollinger, *Bollinger on Bollinger Bands* (2001) | 4H close перетинає вище верхньої смуги SMA20 ± 2 стандартні відхилення (population window 20); вихід при close нижче середньої SMA20. | 4H / середньострокова |
| 11 | ADX + Directional Movement / тренд | Wilder (1978) | 4H ADX14 > 25 і +DI перетинає вище −DI — LONG; вихід при −DI перетині вище +DI або ADX14 < 20. | 4H / середньострокова |
| 12 | Ichimoku Cloud / тренд | Goichi Hosoda; *Ichimoku Kinko Hyo*; стандартні 9/26/52 | Денний close вище хмари (вище обох Senkou Span A/B, зіставлених за їхнім фактичним time-shift), Tenkan-sen(9) > Kijun-sen(26) — LONG; вихід при close нижче Kijun або Tenkan нижче Kijun. | 1D / довгострокова |
| 13 | Parabolic SAR / тренд | Wilder (1978) | 4H перехід SAR з положення над ціною в положення під ціною — LONG; вихід при SAR над ціною. Стандартні acceleration 0,02, step 0,02, max 0,20. | 4H / середньострокова |
| 14 | Keltner Channel breakout / волатильність і пробій | Chester Keltner, *How to Make Money in Commodities* (1960); сучасна EMA/ATR-версія широко документована | 4H close перетинає вище EMA20 + 2×ATR10 — LONG; вихід при close нижче EMA20. EMA20, ATR10, множник 2 фіксуються наперед. | 4H / середньострокова |
| 15 | ROC(12) momentum / momentum | Martin Pring, *Technical Analysis Explained* (1980); стандартний ROC | Денний ROC12 = close/close[-12]−1. Перетин ROC через 0 вгору — LONG; перетин через 0 вниз — вихід. | 1D / середньострокова |
| 16 | Stochastic pullback / відкат у тренді | George Lane; стандартний Stochastic 14,3,3 | Фільтр: денний close вище SMA200. Вхід, коли %K перетинає %D вгору, обидва нижче 20; вихід, коли %K перетинає %D вниз вище 80 або close нижче SMA200. | 1D / середньострокова |
| 17 | OBV trend confirmation / обсяг | Joseph Granville, *Granville's New Key to Stock Market Profits* (1963) | Денний OBV перетинає вище своєї SMA20 — LONG; OBV перетинає нижче SMA20 — вихід. OBV додає денний volume на up-close, віднімає на down-close, без нормалізації майбутніми даними. | 1D / середньострокова |
| 18 | Williams %R pullback / відкат у тренді | Larry Williams, *How I Made One Million Dollars Last Year Trading Commodities* (1973) | Фільтр: денний close вище SMA200. Вхід, коли Williams %R(14) перетинає вгору −80; вихід при перетині вниз −20 або close нижче SMA200. | 1D / середньострокова |
| 19 | Connors RSI-2 / mean reversion | Connors & Alvarez, *Short Term Trading Strategies That Work* (2008) | Денний close вище SMA200 та RSI(2) < 10 — LONG; вихід, коли close вище SMA5. LONG-only адаптація класичного правила; жодних шортів. | 1D / коротко-/середньострокова |
| 20 | Bollinger lower-band reversal / mean reversion | Bollinger (2001) | 4H close нижче нижньої смуги SMA20−2σ, а наступний завершений 4H close повертається вище нижньої смуги — LONG; вихід на дотику/перетині середньої SMA20 зверху або при close нижче нижньої смуги після входу. Stop-loss не додається. | 4H / середньострокова |

### Джерела та уточнення

- Крипторинковий контекст: Corbet et al. (2019), *The Effectiveness of Technical Trading Rules in Cryptocurrency Markets*, [DOI 10.1016/j.frl.2019.04.027](https://doi.org/10.1016/j.frl.2019.04.027); Hudson & Urquhart (2021), *Technical trading and cryptocurrencies*, [DOI 10.1007/s10479-019-03357-1](https://doi.org/10.1007/s10479-019-03357-1); Liu, Tsyvinski & Wu (2022), [NBER 25882](https://www.nber.org/papers/w25882).
- Класичні правила та параметри: Wilder (1978), Appel (MACD), Bollinger (2001), Murphy (1999), Faith (2007), Faber (2007), Connors & Alvarez (2008). Посилання на першоджерела вказані в таблиці, де доступні.
- У стратегіях, де конкретне правило є операціоналізацією загальної ідеї автора, це прямо зазначено; назва автора не означає, що автор тестував саме цю реалізацію на Binance Spot top-100.

## 2. Повторне використання готового двигуна

Замість написання нового портфельного двигуна використано наявну реалізацію TASK-004/TASK-006:

- TASK-004 top-100 engine: research/binance_top100_daily_backtest.py — перенесено в цю гілку з research/signal-display-ranking.
- TASK-006 signal replay reference: research/signal_display_ranking_research.py — перенесено з тієї самої дослідницької гілки.
- Нові правила 20 стратегій: research/top20_strategy_backtest.py.
- Unit-тести: research/tests/test_top20_strategy_backtest.py.
- GitHub Actions workflow: .github/workflows/task008-top20-strategies.yml.
- Автоматичне формування звіту й контроль статусу: research/publish_top20_strategy_report.py.

Усі 20 стратегій використовують один щоденний top-100, спільний портфель 10 000 USDT, позицію 5%, максимум 15 позицій, одну позицію на монету, LONG-only Spot, комісію 0,1% на сторону та сценарії slippage 0/2/5 bps. Сигнал підтверджується на закритті свічки й виконується на наступному 4H open. Одночасні сигнали мають один детермінований алфавітний tie-break; рейтинг не оптимізується під результати.

## 3. Статус виконання

| Етап | Статус |
|---|---|
| Передреєстрація 20 стратегій | DONE |
| Перенесення TASK-004 top-100 engine | DONE |
| Перенесення TASK-006 reference | DONE |
| Реалізація 20 наборів правил | DONE |
| Unit-тести написані | DONE |
| Unit-тести виконані | NOT RUN |
| Workflow GitHub Actions створено й активний | DONE |
| П'ятирічне завантаження Binance | NOT RUN |
| Backtest усіх 20 стратегій | NOT RUN |
| Порівняння зі Strategy A, fixed-14 та BTC | NOT RUN |
| Selection PASS/FAIL | NOT EVALUATED |

GitHub Actions workflow активний, але після push коміту workflow run не з'явився: API повернув нуль запусків. Наявне підключення GitHub дозволяє змінювати файли та читати Actions, але не надає дії для ручного workflow_dispatch. Тому не можна стверджувати, що unit-тести або п'ятирічний прогін відбулися.

## 4. Чому статус ще не DONE

У гілці підготовлено код і workflow. Але вимоги TASK-008 включають реальний запуск unit-тестів, п'ятирічне отримання Binance OHLCV і фактичні результати всіх стратегій. До запуску workflow не можна публікувати вигадані вимірювання або відмічати стратегії PASS/FAIL.

Після запуску workflow він:
1. запускає unit-тести та перевірку синтаксису;
2. послідовно завантажує Binance Spot 4H дані з паузами 0,25 секунди;
3. негайно зупиняється при HTTP 429 без fallback;
4. тестує 20 стратегій та контрольні варіанти одним двигуном;
5. формує результати, JSON, звіт і змінює статус TASK на DONE лише за успішного прогону й тестів.

Поки що статус завдання: **BLOCKED — очікує запуску GitHub Actions**. Немає підстав для відбору будь-якої стратегії в каталог.

## 5. Межі змін

Усі зміни виконані тільки в research/top20-strategies. main, production scanner, GitHub Pages і TASK-002 prototype не змінювалися.

## 2. Виконання TASK-008 — AWAITING_GITHUB_ACTIONS_RUN

Повний прогін не підтверджено. Статус завдання залишається BLOCKED, DONE не виставляється.
- Backtest status: AWAITING_GITHUB_ACTIONS_RUN
- Unit tests: PASS
- Binance download: {}
- Error: none
При HTTP 429 джерело Binance зупинено; повторні запити/обхід ліміту не виконуються.

## 2. Виконання TASK-008 — FAILED

Повний прогін не підтверджено. Статус завдання залишається BLOCKED, DONE не виставляється.
- Backtest status: FAILED
- Unit tests: PASS
- Binance download: {"source": "https://data-api.binance.vision/api/v3", "current_exchange_info_usdt_symbols": 524, "baseline_legacy_symbols_added": 0, "candidate_symbols": 524, "klines_calls": 3464, "bars_received": 3204659, "symbols_with_data": 524, "symbols_without_data": 0, "requests": 3465, "rate_limited": false, "request_pause_seconds": 0.25, "interval": "4h", "limit_per_request": 1000, "candidate_pool_note": "Current TRADING Binance Spot USDT exchangeInfo symbols plus fixed-14 legacy symbols; not a complete historical symbol catalogue."}
- Error: KeyError(0)
При HTTP 429 джерело Binance зупинено; повторні запити/обхід ліміту не виконуються.

