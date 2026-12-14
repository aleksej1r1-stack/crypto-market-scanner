# TASK-005 — Binance Spot daily top-30 and top-50 selection research

Generated: 2026-12-14T20:03:26.109854+00:00
Branch: research/top30-top50-selection

## Status

**COMPLETED**

## Frozen method

- Binance Spot BASEUSDT, public REST data-api.binance.vision; evaluation 2022-01-01 through the latest completed 4H candle, warm-up from 2021-04-01.
- Daily UTC universe refresh, using the sum of the six latest fully closed 4H USDT quote-volume bars; 5,000,000 USDT rolling-volume floor.
- The only strategy parameter changed from TASK-004 is universe size: both top-30 and top-50 are calculated in the same run from the same prepared candle data. Strategy A, signal ranking, filters, ACE exclusion from 2026-11-22, 230 completed daily candles, max 15 positions, 5% shared equity per position, 0.1% fee each side, and 0/2/5 bps slippage remain unchanged.
- Initial 2022-01-01 universe uses the last fully closed 4H bar ending at the boundary; no same-day look-ahead.
- Sequential requests with 0.25-second pauses; HTTP 429 stops immediately. CoinGecko is not called; Bybit is not used.

## TASK-004 data reuse decision

- Reused TASK-003 and TASK-004 completed JSON result artifacts strictly for the historical comparison tables (their measured summary metrics, yearly/half-period summaries and top-3 contributions).
- TASK-004's stored summary contains aggregate metrics and trade records, but not the raw 4H OHLCV candle arrays needed to recompute top-30/top-50 membership and signals. Its runner's downloaded candle data was not persisted as a reusable artifact. Therefore the top-30/top-50 run obtains the candles again from the same official Binance REST host using the same sequential request/pacing method; it does not pretend the previous summary is candle data.
- The fresh run's exchangeInfo snapshot defines the candidate symbols for this run. As in TASK-003/004, this is current TRADING Spot USDT exchangeInfo plus the legacy fixed-14 symbols, not a complete historical delisted-market catalogue.

## Data coverage

- Source: https://data-api.binance.vision/api/v3; candidate symbols: 524; evaluation 4H timestamps: 10852.
- First/last 4H open: 2022-01-01T00:00:00+00:00 — 2026-12-14T12:00:00+00:00.
- Requests: 3464; klines calls: 3463; closed 4H bars: 3204135; request pause: 0.25s; HTTP 429: False.
- Candidate-pool limitation: Current TRADING Binance Spot USDT exchangeInfo symbols plus fixed-14 legacy symbols; not a complete historical symbol catalogue..

## Detailed top-30 and top-50 results

### Top-30 daily
- Slippage 0 bps/side: 984 trades; return -61.82%; max DD 64.98%; win rate 25.41%; fees 684.83 USDT.
- Slippage 2 bps/side: 984 trades; return -62.55%; max DD 65.35%; win rate 25.41%; fees 678.80 USDT.
- Slippage 5 bps/side: 984 trades; return -63.62%; max DD 65.91%; win rate 25.00%; fees 669.88 USDT.
- Eligible assets mean/median/max: 76.23/72/221.
- Retained universe mean/median: 29.97/30.00.
- Strategy A signals mean/median/max per 4H close: 0.0990/0/10.
- Mean/median overlap with the available fixed-14 symbols: 5.83/6 assets per 4H close.
- Daily universe refreshes: 1808; initial eligible assets: 83.
- Top-3 net PnL at 0 bps: [{'symbol': 'SOLUSDT', 'net_pnl_usdt': 672.08}, {'symbol': 'INJUSDT', 'net_pnl_usdt': 482.39}, {'symbol': 'ZECUSDT', 'net_pnl_usdt': 340.75}].

#### Yearly results (0 bps/side)

- 2022: 68 trades; return -16.56%; max DD 16.92%; win rate 19.12%; fees 59.29 USDT.
- 2023: 247 trades; return 0.54%; max DD 26.51%; win rate 29.55%; fees 187.04 USDT.
- 2024: 351 trades; return -18.80%; max DD 38.21%; win rate 28.21%; fees 282.90 USDT.
- 2025: 192 trades; return -32.87%; max DD 35.03%; win rate 20.31%; fees 102.78 USDT.
- 2026: 126 trades; return -16.50%; max DD 16.78%; win rate 20.63%; fees 52.82 USDT.

#### First and second half (0 bps/side)

- first_half: 553 trades; return -25.51%; max DD 35.06%; win rate 26.94%; fees 447.38 USDT.
- second_half: 431 trades; return -48.74%; max DD 55.67%; win rate 23.43%; fees 237.45 USDT.

### Top-50 daily
- Slippage 0 bps/side: 1264 trades; return -64.33%; max DD 69.93%; win rate 25.95%; fees 839.47 USDT.
- Slippage 2 bps/side: 1264 trades; return -65.21%; max DD 70.35%; win rate 25.87%; fees 829.79 USDT.
- Slippage 5 bps/side: 1264 trades; return -66.49%; max DD 70.97%; win rate 25.40%; fees 815.56 USDT.
- Eligible assets mean/median/max: 76.23/72/221.
- Retained universe mean/median: 48.13/50.00.
- Strategy A signals mean/median/max per 4H close: 0.1568/0/15.
- Mean/median overlap with the available fixed-14 symbols: 7.78/8 assets per 4H close.
- Daily universe refreshes: 1808; initial eligible assets: 83.
- Top-3 net PnL at 0 bps: [{'symbol': 'JASMYUSDT', 'net_pnl_usdt': 1083.48}, {'symbol': 'PEOPLEUSDT', 'net_pnl_usdt': 862.68}, {'symbol': 'FETUSDT', 'net_pnl_usdt': 446.64}].

#### Yearly results (0 bps/side)

- 2022: 95 trades; return -26.76%; max DD 27.21%; win rate 16.84%; fees 76.52 USDT.
- 2023: 320 trades; return 2.24%; max DD 33.13%; win rate 31.87%; fees 208.90 USDT.
- 2024: 428 trades; return -1.76%; max DD 39.17%; win rate 29.21%; fees 350.85 USDT.
- 2025: 234 trades; return -37.00%; max DD 40.31%; win rate 20.09%; fees 127.09 USDT.
- 2026: 187 trades; return -23.06%; max DD 24.81%; win rate 20.32%; fees 76.11 USDT.

#### First and second half (0 bps/side)

- first_half: 710 trades; return -20.36%; max DD 45.89%; win rate 28.87%; fees 533.90 USDT.
- second_half: 554 trades; return -55.22%; max DD 62.99%; win rate 22.20%; fees 305.57 USDT.

## Five-variant comparison (0 bps/side)

| Variant | Trades | Return | Max DD | Win rate | Fees USDT |
|---|---:|---:|---:|---:|---:|
| Fixed-14, same-engine rerun | 271 | 31.46% | 24.10% | 29.15% | 323.96 |
| Top-30 daily | 984 | -61.82% | 64.98% | 25.41% | 684.83 |
| Top-50 daily | 1264 | -64.33% | 69.93% | 25.95% | 839.47 |
| Top-100 daily, TASK-004 | 1479 | -73.72% | 80.55% | 25.22% | 930.53 |
| Top-500 daily, TASK-003 | 1488 | -76.93% | 80.32% | 25.40% | 878.80 |

### Yearly and half-period comparison (0 bps/side)

For the five variants, each period lists trades closed, period return, maximum drawdown and fees. Earlier TASK-003/TASK-004 figures are carried over from their completed result artifacts.

**Fixed-14 same-engine**
- 2022: 10 trades; -1.92%; DD 3.55%; fees 9.64 USDT.
- 2023: 74 trades; 17.02%; DD 7.29%; fees 76.75 USDT.
- 2024: 103 trades; 3.67%; DD 18.47%; fees 131.73 USDT.
- 2025: 44 trades; 9.22%; DD 7.29%; fees 52.57 USDT.
- 2026: 40 trades; 1.15%; DD 6.89%; fees 53.27 USDT.
- first_half: 151 trades; 31.40%; DD 10.14%; fees 173.29 USDT.
- second_half: 120 trades; 0.04%; DD 16.47%; fees 150.67 USDT.
- Top-3 net PnL: [{'symbol': 'ZECUSDT', 'net_pnl_usdt': 2150.37}, {'symbol': 'FETUSDT', 'net_pnl_usdt': 1422.26}, {'symbol': 'SOLUSDT', 'net_pnl_usdt': 865.29}]

**Top-30 daily**
- 2022: 68 trades; -16.56%; DD 16.92%; fees 59.29 USDT.
- 2023: 247 trades; 0.54%; DD 26.51%; fees 187.04 USDT.
- 2024: 351 trades; -18.80%; DD 38.21%; fees 282.90 USDT.
- 2025: 192 trades; -32.87%; DD 35.03%; fees 102.78 USDT.
- 2026: 126 trades; -16.50%; DD 16.78%; fees 52.82 USDT.
- first_half: 553 trades; -25.51%; DD 35.06%; fees 447.38 USDT.
- second_half: 431 trades; -48.74%; DD 55.67%; fees 237.45 USDT.
- Top-3 net PnL: [{'symbol': 'SOLUSDT', 'net_pnl_usdt': 672.08}, {'symbol': 'INJUSDT', 'net_pnl_usdt': 482.39}, {'symbol': 'ZECUSDT', 'net_pnl_usdt': 340.75}]

**Top-50 daily**
- 2022: 95 trades; -26.76%; DD 27.21%; fees 76.52 USDT.
- 2023: 320 trades; 2.24%; DD 33.13%; fees 208.90 USDT.
- 2024: 428 trades; -1.76%; DD 39.17%; fees 350.85 USDT.
- 2025: 234 trades; -37.00%; DD 40.31%; fees 127.09 USDT.
- 2026: 187 trades; -23.06%; DD 24.81%; fees 76.11 USDT.
- first_half: 710 trades; -20.36%; DD 45.89%; fees 533.90 USDT.
- second_half: 554 trades; -55.22%; DD 62.99%; fees 305.57 USDT.
- Top-3 net PnL: [{'symbol': 'JASMYUSDT', 'net_pnl_usdt': 1083.48}, {'symbol': 'PEOPLEUSDT', 'net_pnl_usdt': 862.68}, {'symbol': 'FETUSDT', 'net_pnl_usdt': 446.64}]

**Top-100 daily**
- 2022: 114 trades; -32.07%; DD 33.42%; fees 88.28 USDT.
- 2023: 363 trades; 9.73%; DD 32.48%; fees 228.36 USDT.
- 2024: 495 trades; -7.40%; DD 50.39%; fees 406.01 USDT.
- 2025: 289 trades; -46.66%; DD 49.01%; fees 137.37 USDT.
- 2026: 218 trades; -28.63%; DD 30.22%; fees 70.50 USDT.
- first_half: 825 trades; -23.28%; DD 48.60%; fees 615.49 USDT.
- second_half: 654 trades; -65.75%; DD 72.09%; fees 315.04 USDT.
- Top-3 net PnL: [{'symbol': 'JASMYUSDT', 'net_pnl_usdt': 1284.12}, {'symbol': 'PEOPLEUSDT', 'net_pnl_usdt': 948.0}, {'symbol': 'THETAUSDT', 'net_pnl_usdt': 477.31}]

**Top-500 daily**
- 2022: 115 trades; -32.16%; DD 33.51%; fees 88.97 USDT.
- 2023: 359 trades; 12.34%; DD 29.02%; fees 224.55 USDT.
- 2024: 505 trades; -18.76%; DD 48.08%; fees 381.67 USDT.
- 2025: 292 trades; -47.80%; DD 50.10%; fees 123.07 USDT.
- 2026: 217 trades; -28.62%; DD 30.20%; fees 60.55 USDT.
- first_half: 824 trades; -31.18%; DD 48.47%; fees 592.90 USDT.
- second_half: 664 trades; -66.48%; DD 73.74%; fees 285.90 USDT.
- Top-3 net PnL: [{'symbol': 'PEOPLEUSDT', 'net_pnl_usdt': 794.53}, {'symbol': 'THETAUSDT', 'net_pnl_usdt': 463.58}, {'symbol': 'XRPUSDT', 'net_pnl_usdt': 357.79}]

## Pre-registered decision rule

- Drawdown ceiling: fixed-14 same-engine maximum DD + 10 percentage points = 34.10% (fixed-14 DD: 24.10%).
- A dynamic universe qualifies only if total-period return is positive, both half-period returns are positive, and total-period maximum drawdown is no more than that ceiling.

- Top-30: total return -61.82%; half-period returns -25.51%, -48.74%; max DD 64.98%; checks total+=False, first_half+=False, second_half+=False, DD_ok=False; PASS=False.
- Top-50: total return -64.33%; half-period returns -20.36%, -55.22%; max DD 69.93%; checks total+=False, first_half+=False, second_half+=False, DD_ok=False; PASS=False.

## Decision

Neither top-30 nor top-50 meets all three pre-registered conditions. Close dynamic volume-based selection for this Strategy A research path; build the scanner around fixed coins. Production still changes only after a separate explicit decision by Oleksii and Muse.

## Limitations

- Survivorship bias: current Binance exchangeInfo does not reconstruct all historical delisted pairs; legacy fixed-14 additions are not a full historical market catalogue.
- Binance rolling quote volume is exchange-specific trading activity, not market capitalization.
- TASK-003/TASK-004 comparison rows come from their existing completed artifacts, while top-30/top-50 and fixed-14 are rerun in this same TASK-005 execution. The fresh candidate exchangeInfo snapshot can differ from previous runs.
- No CoinGecko, Bybit, alternate exchange, or future data was used.
- 5 bps slippage is a sensitivity scenario, not an execution-cost forecast.

## Reproducibility

- Engine: research/binance_top30_top50_daily_backtest.py.
- Result artifact: research/results/binance_top30_top50_summary.json.
- Raw candles fetched sequentially from the public Binance Spot REST API; no secrets.
