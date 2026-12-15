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

## 2. Спільний двигун і фактичне виконання

- Статус: COMPLETED; усі 20 правил перевірені на одному наборі даних.
- TASK-004 engine: research/binance_top100_daily_backtest.py; TASK-006 reference: research/signal_display_ranking_research.py.
- Період: 2022-01-01T00:00:00+00:00 — 2026-12-15T00:00:00+00:00; 4H bars: 10854.
- Символів: 524; запитів Binance: 3465; свічок: 3205183; пауза: 0.25 s; HTTP 429: False.
- Тільки data-api.binance.vision; послідовні запити; без fallback.
- Портфель: 10 000 USDT; 5% equity/позиція; максимум 15; одна позиція/монета; Spot LONG-only; комісія 0,1% на сторону; slippage 0/2/5 bps; signal close, fill next 4H open.
- Одночасні сигнали: однаковий алфавітний tie-break для всіх стратегій; без ranking за результатами.
- Unit tests: PASS; див. research/results/task008_unit_tests.txt.

## 3. Результати 20 стратегій

| Стратегія | Угоди | Win rate | Return 0/2/5 bps | Max DD 5 bps | PF 0 bps | Half 1/2 at 5 bps | Без top-3 5 bps | Рішення |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| donchian20_sma200_4h | 2759 | 29.03% | -92.73% / -93.11% / -93.65% | 93.94% | 0.71 | -66.70% / -80.95% | -94.74% | FAIL |
| donchian55_daily | 456 | 22.59% | -94.77% / -94.82% / -94.88% | 95.60% | 0.52 | -39.78% / -91.50% | -97.28% | FAIL |
| golden_cross_50_200 | 153 | 22.22% | -70.54% / -70.62% / -70.74% | 75.00% | 0.45 | -28.08% / -59.32% | -78.21% | FAIL |
| ema20_50_daily_trend | 1508 | 20.62% | -76.57% / -77.26% / -78.26% | 78.45% | 0.71 | -36.01% / -66.02% | -82.94% | FAIL |
| supertrend_10_3 | 2765 | 29.40% | -88.35% / -88.97% / -89.84% | 90.91% | 0.76 | -62.53% / -72.88% | -91.28% | FAIL |
| weekly_momentum_1w | 1966 | 24.77% | -97.22% / -97.32% / -97.47% | 97.67% | 0.62 | -66.33% / -92.49% | -98.15% | FAIL |
| faber_sma200_timing | 963 | 10.28% | -97.74% / -97.77% / -97.82% | 98.04% | 0.27 | -75.14% / -91.25% | -98.32% | FAIL |
| rsi14_trend_pullback | 91 | 31.87% | -9.11% / -9.27% / -9.52% | 18.29% | 0.72 | 4.68% / -13.57% | -14.10% | FAIL |
| macd_12_26_9 | 9993 | 28.75% | -84.18% / -87.03% / -90.36% | 98.52% | 0.94 | -23.85% / -87.35% | -97.86% | FAIL |
| bollinger_breakout_20_2 | 7050 | 26.84% | -99.13% / -99.24% / -99.39% | 99.41% | 0.68 | -90.45% / -93.58% | -99.43% | FAIL |
| adx_di_14 | 4285 | 25.65% | -79.98% / -81.62% / -83.83% | 84.44% | 0.71 | -61.92% / -57.52% | -86.83% | FAIL |
| ichimoku_9_26_52 | 2884 | 32.87% | -68.70% / -70.44% / -72.86% | 75.25% | 0.84 | -38.25% / -56.05% | -89.10% | FAIL |
| parabolic_sar_02_02_20 | 10515 | 32.72% | -95.76% / -96.56% / -97.49% | 97.63% | 0.75 | -85.62% / -82.52% | -97.74% | FAIL |
| keltner_20_10_2 | 4750 | 27.81% | -96.21% / -96.55% / -97.01% | 97.10% | 0.75 | -75.15% / -87.95% | -97.51% | FAIL |
| roc12 | 3159 | 25.39% | -98.42% / -98.51% / -98.64% | 98.70% | 0.63 | -69.33% / -95.58% | -99.03% | FAIL |
| stochastic_14_3_3_pullback | 429 | 21.21% | -85.28% / -85.40% / -85.58% | 86.37% | 0.44 | -38.75% / -76.45% | -87.21% | FAIL |
| obv_sma20 | 2774 | 19.79% | -98.99% / -99.04% / -99.12% | 99.14% | 0.51 | -78.92% / -95.82% | -99.19% | FAIL |
| williams_r14_pullback | 897 | 36.23% | -88.68% / -88.88% / -89.17% | 89.54% | 0.56 | -52.71% / -77.09% | -91.11% | FAIL |
| connors_rsi2 | 1376 | 57.27% | -51.39% / -52.70% / -54.59% | 58.00% | 0.75 | -32.77% / -32.46% | -59.44% | FAIL |
| bollinger_reversal_20_2 | 9944 | 47.93% | -96.30% / -96.97% / -97.75% | 97.97% | 0.70 | -84.81% / -85.16% | -97.79% | FAIL |

### Річні результати (0 і 5 bps)

### donchian20_sma200_4h

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -35.32% | -36.14% | 37.53% | 38.25% |
| 2023 | -25.24% | -27.79% | 47.49% | 48.57% |
| 2024 | -12.98% | -16.23% | 49.91% | 51.05% |
| 2025 | -55.15% | -56.36% | 58.97% | 60.00% |
| 2026 | -61.47% | -62.36% | 67.67% | 68.33% |

### donchian55_daily

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -53.72% | -53.86% | 57.57% | 57.66% |
| 2023 | 45.19% | 44.51% | 44.60% | 44.77% |
| 2024 | -12.93% | -13.28% | 62.24% | 62.34% |
| 2025 | -61.96% | -62.13% | 65.46% | 65.61% |
| 2026 | -76.52% | -76.63% | 77.64% | 77.74% |

### golden_cross_50_200

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -50.01% | -50.07% | 54.74% | 54.77% |
| 2023 | 61.67% | 61.32% | 40.40% | 40.42% |
| 2024 | 7.71% | 7.61% | 47.06% | 47.09% |
| 2025 | -37.56% | -37.63% | 45.49% | 45.54% |
| 2026 | -45.81% | -45.89% | 48.72% | 48.78% |

### ema20_50_daily_trend

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -23.42% | -23.90% | 23.94% | 24.38% |
| 2023 | 16.77% | 14.71% | 41.68% | 42.38% |
| 2024 | -21.54% | -23.27% | 38.12% | 38.73% |
| 2025 | -53.80% | -54.55% | 57.36% | 58.04% |
| 2026 | -27.74% | -28.57% | 37.60% | 37.93% |

### supertrend_10_3

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -59.16% | -60.27% | 63.38% | 64.15% |
| 2023 | 41.86% | 38.24% | 46.41% | 47.28% |
| 2024 | 7.01% | 4.13% | 44.93% | 45.64% |
| 2025 | -64.76% | -65.78% | 68.54% | 69.43% |
| 2026 | -46.67% | -48.08% | 53.44% | 54.61% |

### weekly_momentum_1w

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -69.30% | -69.83% | 71.64% | 72.06% |
| 2023 | 3.60% | 1.82% | 61.13% | 61.55% |
| 2024 | 15.72% | 13.51% | 54.85% | 55.44% |
| 2025 | -65.13% | -65.86% | 68.35% | 69.01% |
| 2026 | -78.31% | -78.77% | 80.68% | 81.06% |

### faber_sma200_timing

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -79.50% | -79.75% | 80.06% | 80.29% |
| 2023 | 108.17% | 106.82% | 51.34% | 51.53% |
| 2024 | -42.91% | -43.36% | 69.55% | 69.78% |
| 2025 | -74.81% | -75.04% | 78.26% | 78.45% |
| 2026 | -63.11% | -63.26% | 70.32% | 70.42% |

### rsi14_trend_pullback

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | 3.09% | 3.01% | 6.41% | 6.41% |
| 2023 | 2.88% | 2.81% | 1.79% | 1.80% |
| 2024 | -0.20% | -0.36% | 8.26% | 8.26% |
| 2025 | -4.77% | -4.84% | 7.45% | 7.48% |
| 2026 | -9.83% | -9.89% | 10.52% | 10.55% |

### macd_12_26_9

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | 27.58% | 16.21% | 81.39% | 82.35% |
| 2023 | 8.55% | -1.75% | 47.22% | 50.26% |
| 2024 | -23.54% | -31.60% | 49.52% | 52.88% |
| 2025 | -61.58% | -65.09% | 67.51% | 70.36% |
| 2026 | -61.12% | -64.65% | 66.43% | 69.31% |

### bollinger_breakout_20_2

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -72.59% | -74.33% | 73.47% | 75.12% |
| 2023 | -24.51% | -29.82% | 51.90% | 54.06% |
| 2024 | -43.12% | -47.34% | 53.38% | 56.30% |
| 2025 | -67.52% | -69.57% | 69.66% | 71.55% |
| 2026 | -77.25% | -78.75% | 79.27% | 80.62% |

### adx_di_14

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -52.16% | -54.32% | 53.52% | 55.50% |
| 2023 | 6.56% | 2.64% | 32.04% | 33.18% |
| 2024 | 0.96% | -4.01% | 37.90% | 39.96% |
| 2025 | -45.66% | -48.08% | 48.03% | 50.34% |
| 2026 | -28.42% | -30.78% | 40.60% | 42.07% |

### ichimoku_9_26_52

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -56.38% | -57.24% | 57.04% | 57.85% |
| 2023 | 60.90% | 56.29% | 45.36% | 46.49% |
| 2024 | -1.40% | -4.62% | 51.84% | 52.52% |
| 2025 | -32.70% | -34.70% | 41.45% | 41.73% |
| 2026 | -32.80% | -34.81% | 40.46% | 41.60% |

### parabolic_sar_02_02_20

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -78.25% | -80.52% | 79.70% | 81.78% |
| 2023 | 6.61% | -3.40% | 46.83% | 49.63% |
| 2024 | -31.21% | -38.71% | 52.61% | 56.15% |
| 2025 | -54.51% | -59.03% | 59.66% | 63.47% |
| 2026 | -41.54% | -46.81% | 50.20% | 53.61% |

### keltner_20_10_2

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -58.33% | -60.00% | 59.64% | 61.16% |
| 2023 | -14.03% | -18.16% | 51.52% | 52.90% |
| 2024 | -8.62% | -13.36% | 43.70% | 45.32% |
| 2025 | -63.26% | -64.96% | 65.43% | 66.99% |
| 2026 | -68.52% | -69.88% | 70.70% | 71.93% |

### roc12

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -71.39% | -72.25% | 71.60% | 72.42% |
| 2023 | 21.79% | 18.33% | 47.97% | 48.85% |
| 2024 | 13.31% | 9.84% | 49.91% | 50.76% |
| 2025 | -77.27% | -78.02% | 78.63% | 79.33% |
| 2026 | -82.34% | -82.90% | 84.30% | 84.79% |

### stochastic_14_3_3_pullback

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -35.33% | -35.49% | 38.31% | 38.41% |
| 2023 | 2.48% | 1.92% | 33.20% | 33.31% |
| 2024 | -17.85% | -18.23% | 39.62% | 39.79% |
| 2025 | -49.52% | -49.72% | 55.66% | 55.84% |
| 2026 | -46.45% | -46.65% | 50.17% | 50.34% |

### obv_sma20

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -77.57% | -78.26% | 77.89% | 78.54% |
| 2023 | 13.75% | 10.95% | 56.78% | 57.62% |
| 2024 | -9.49% | -11.91% | 51.99% | 52.74% |
| 2025 | -75.05% | -75.75% | 77.01% | 77.63% |
| 2026 | -82.46% | -82.89% | 83.78% | 84.18% |

### williams_r14_pullback

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -33.31% | -33.66% | 36.16% | 36.38% |
| 2023 | -6.51% | -7.48% | 35.06% | 35.31% |
| 2024 | -32.06% | -32.73% | 39.79% | 40.07% |
| 2025 | -47.18% | -47.66% | 53.23% | 53.65% |
| 2026 | -49.43% | -49.87% | 53.39% | 53.78% |

### connors_rsi2

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -32.28% | -32.68% | 33.24% | 33.57% |
| 2023 | 15.89% | 13.92% | 22.13% | 22.81% |
| 2024 | -19.33% | -20.94% | 44.00% | 44.53% |
| 2025 | -8.53% | -9.77% | 21.90% | 22.79% |
| 2026 | -16.06% | -16.99% | 20.81% | 21.64% |

### bollinger_reversal_20_2

| Рік | Return 0 bps | Return 5 bps | Max DD 0 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| 2022 | -70.45% | -73.27% | 71.04% | 73.79% |
| 2023 | -12.63% | -20.28% | 38.98% | 42.60% |
| 2024 | -57.40% | -61.86% | 62.78% | 66.47% |
| 2025 | -28.70% | -35.29% | 31.13% | 37.00% |
| 2026 | -52.84% | -57.13% | 57.64% | 61.40% |

### Контрольні порівняння

| Контроль | Угоди | Return 0 bps | Return 5 bps | Max DD 5 bps |
|---|---:|---:|---:|---:|
| Strategy A top-100 | 1479 | -73.89% | -75.72% | 81.35% |
| Strategy A fixed-14 | 271 | 31.46% | 29.67% | 24.45% |
| BTC buy-hold 100% | 1 | -1.23% | -1.33% | n/a |

Fixed-14 reference у TASK-006: +31.46%, DD 24.10%; поруч наведено фактичну повторну оцінку. BTC buy-hold має 100% експозицію й не є risk-adjusted аналогом.

## 4. Рішення за наперед зафіксованим правилом

Критерії на 5 bps: повний return >0; обидві половини >0; max DD ≤35%; return без трьох найкращих монет ≥−10%.

Пройшли (0/20):
- Жодна стратегія не пройшла всі критерії.

Не пройшли (20/20):
- donchian20_sma200_4h: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- donchian55_daily: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- golden_cross_50_200: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- ema20_50_daily_trend: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- supertrend_10_3: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- weekly_momentum_1w: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- faber_sma200_timing: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- rsi14_trend_pullback: full_period_return_gt_zero, both_halves_positive, return_without_top3_gte_minus10.
- macd_12_26_9: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- bollinger_breakout_20_2: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- adx_di_14: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- ichimoku_9_26_52: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- parabolic_sar_02_02_20: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- keltner_20_10_2: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- roc12: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- stochastic_14_3_3_pullback: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- obv_sma20: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- williams_r14_pullback: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- connors_rsi2: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.
- bollinger_reversal_20_2: full_period_return_gt_zero, both_halves_positive, max_drawdown_lte_35, return_without_top3_gte_minus10.

На сайт або в наступний етап допускаються тільки PASS стратегії.

## 5. Рекомендація каталогу

- Середньострокові: лише PASS серед 4H стратегій.
- Довгострокові: лише PASS серед денних/тижневих стратегій.
- Обережні: лише PASS з найнижчою виміряною просадкою; це не гарантія безпеки.
- Період 2019–2021, інші біржі та live/paper перевірка — тільки для PASS.

## 6. Обмеження та відтворюваність

- Survivorship bias: поточний каталог Binance TRADING Spot USDT плюс legacy baseline не є повним історичним реєстром делістингів.
- Top-100 за rolling quote volume, а не за market cap.
- Для відсутніх барів ціни не підмінялися іншим джерелом; портфельний mark використовує останню відому ціну.
- BTC buy-hold має 100% експозицію; стратегії — максимум 15 позицій по 5%.
- 5 bps — модельний сценарій, не прогноз фактичного прослизання.
- Правила та параметри не оптимізувалися.
- JSON: research/results/task008_top20_strategies_summary.json.
- Код: research/top20_strategy_backtest.py; спільний engine: research/binance_top100_daily_backtest.py; TASK-006: research/signal_display_ranking_research.py.
- HTTP 429 зупиняє Binance source негайно; обходу немає.
