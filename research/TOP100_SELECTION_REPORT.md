# TASK-004 — Binance Spot top-100 daily volume universe

Date: 2026-12-14
Branch: research/top100-selection

## Status

**COMPLETED**

## Frozen method

- Binance Spot BASEUSDT; official public REST host data-api.binance.vision.
- Evaluation: 2022-01-01 through the latest completed 4H candle available to the run; warm-up from 2021-04-01.
- Candidate pool: current TRADING Spot USDT exchangeInfo symbols plus the same 14 legacy baseline symbols; not a complete historical delisted-symbol catalogue.
- Universe refresh: once per UTC daily close. At the close, rank by the sum of the six latest fully closed 4H USDT quote-volume bars, apply the unchanged 5,000,000 USDT floor and the same stablecoin, wrapped/bridged, leveraged-token, 230-daily-candle and ACE incident filters; top 100 is held for the following UTC day.
- Initial 2022-01-01 universe is seeded from the last fully closed 4H candle ending at that boundary, avoiding same-day look-ahead.
- Strategy A, signal ranking, max 15 positions, 5% shared equity per position, 0.1% fee each side, and 0/2/5 bps slippage are unchanged from TASK-003.
- Sequential requests with 0.25-second pauses; HTTP 429 stops immediately. CoinGecko is not called.

## Data coverage

- Source: https://data-api.binance.vision/api/v3
- Candidate symbols downloaded: 524; evaluation 4H timestamps: 10852
- First/last 4H open: 2022-01-01T00:00:00+00:00 — 2026-12-14T12:00:00+00:00
- Requests: 3464; klines calls: 3463; closed 4H bars: 3204135; request pause: 0.25s
- Candidate-pool limitation: Current TRADING Binance Spot USDT exchangeInfo symbols plus fixed-14 legacy symbols; not a complete historical symbol catalogue.

## Top-100 daily selection results

- Slippage 0 bps/side: 1479 trades; return -73.72%; max DD 80.55%; win rate 25.22%; fees 930.53 USDT.
- Slippage 2 bps/side: 1479 trades; return -74.48%; max DD 80.87%; win rate 25.08%; fees 918.38 USDT.
- Slippage 5 bps/side: 1479 trades; return -75.57%; max DD 81.35%; win rate 24.81%; fees 900.57 USDT.
- Eligible assets mean/median/max: 76.2/72/221.
- Top-100 retained per 4H close, mean: 71.2; daily refreshes: 1808.
- Strategy A signals mean/median/max per 4H close: 0.27/0/27; accepted entries mean/max: 0.14/10.
- Top-3 net PnL: [{'symbol': 'JASMYUSDT', 'net_pnl_usdt': 1284.12}, {'symbol': 'PEOPLEUSDT', 'net_pnl_usdt': 948.0}, {'symbol': 'THETAUSDT', 'net_pnl_usdt': 477.31}].

### Yearly results (0 bps)

- 2022: 114 trades; return -32.07%; max DD 33.42%; win rate 15.79%; fees 88.28 USDT.
- 2023: 363 trades; return 9.73%; max DD 32.48%; win rate 32.78%; fees 228.36 USDT.
- 2024: 495 trades; return -7.40%; max DD 50.39%; win rate 26.46%; fees 406.01 USDT.
- 2025: 289 trades; return -46.66%; max DD 49.01%; win rate 19.72%; fees 137.37 USDT.
- 2026: 218 trades; return -28.63%; max DD 30.22%; win rate 22.02%; fees 70.50 USDT.

### First and second half (0 bps)

- first_half: 825 trades; return -23.28%; max DD 48.60%; win rate 28.12%; fees 615.49 USDT.
- second_half: 654 trades; return -65.75%; max DD 72.09%; win rate 21.56%; fees 315.04 USDT.

## Three-way comparison (0 bps/side)

| Variant | Trades | Return | Max DD | Win rate | Fees USDT |
|---|---:|---:|---:|---:|---:|
| Fixed-14, same-engine rerun | 271 | 31.46% | 24.10% | 29.15% | 323.96 |
| Top-100 daily | 1479 | -73.72% | 80.55% | 25.22% | 930.53 |
| Top-500 daily, TASK-003 | 1488 | -76.93% | 80.32% | 25.40% | 878.80 |

### Annual and half-period cross-variant comparison (0 bps)

Each row reports trades closed in the period, period return, maximum drawdown and fees. TASK-003 figures are carried over from its completed result artifact.

**Fixed-14**
- 2022: 10 trades; -1.92% return; 3.55% DD; 9.64 USDT fees.
- 2023: 74 trades; 17.02% return; 7.29% DD; 76.75 USDT fees.
- 2024: 103 trades; 3.67% return; 18.47% DD; 131.73 USDT fees.
- 2025: 44 trades; 9.22% return; 7.29% DD; 52.57 USDT fees.
- 2026: 40 trades; 1.15% return; 6.89% DD; 53.27 USDT fees.
- first_half: 151 trades; 31.40% return; 10.14% DD; 173.29 USDT fees.
- second_half: 120 trades; 0.04% return; 16.47% DD; 150.67 USDT fees.
- Top-3 net PnL: [{'symbol': 'ZECUSDT', 'net_pnl_usdt': 2150.37}, {'symbol': 'FETUSDT', 'net_pnl_usdt': 1422.26}, {'symbol': 'SOLUSDT', 'net_pnl_usdt': 865.29}]
- Eligible assets mean: n/a; Strategy A signals mean per 4H close: n/a.

**Top-100 daily**
- 2022: 114 trades; -32.07% return; 33.42% DD; 88.28 USDT fees.
- 2023: 363 trades; 9.73% return; 32.48% DD; 228.36 USDT fees.
- 2024: 495 trades; -7.40% return; 50.39% DD; 406.01 USDT fees.
- 2025: 289 trades; -46.66% return; 49.01% DD; 137.37 USDT fees.
- 2026: 218 trades; -28.63% return; 30.22% DD; 70.50 USDT fees.
- first_half: 825 trades; -23.28% return; 48.60% DD; 615.49 USDT fees.
- second_half: 654 trades; -65.75% return; 72.09% DD; 315.04 USDT fees.
- Top-3 net PnL: [{'symbol': 'JASMYUSDT', 'net_pnl_usdt': 1284.12}, {'symbol': 'PEOPLEUSDT', 'net_pnl_usdt': 948.0}, {'symbol': 'THETAUSDT', 'net_pnl_usdt': 477.31}]
- Eligible assets mean: 76.22880575009215; Strategy A signals mean per 4H close: 0.27469590858827864.

**Top-500**
- 2022: 115 trades; -32.16% return; 33.51% DD; 88.97 USDT fees.
- 2023: 359 trades; 12.34% return; 29.02% DD; 224.55 USDT fees.
- 2024: 505 trades; -18.76% return; 48.08% DD; 381.67 USDT fees.
- 2025: 292 trades; -47.80% return; 50.10% DD; 123.07 USDT fees.
- 2026: 217 trades; -28.62% return; 30.20% DD; 60.55 USDT fees.
- first_half: 824 trades; -31.18% return; 48.47% DD; 592.90 USDT fees.
- second_half: 664 trades; -66.48% return; 73.74% DD; 285.90 USDT fees.
- Top-3 net PnL: [{'symbol': 'PEOPLEUSDT', 'net_pnl_usdt': 794.53}, {'symbol': 'THETAUSDT', 'net_pnl_usdt': 463.58}, {'symbol': 'XRPUSDT', 'net_pnl_usdt': 357.79}]
- Eligible assets mean: 76.22880575009215; Strategy A signals mean per 4H close: 0.32934021378547734.

## Conclusion

Top-100 daily underperformed fixed-14 on both 0-bps return and maximum drawdown in this same-engine run.
Dynamic selection is not validated merely by a better headline return: the comparison retains current-catalogue survivorship bias, and TASK-003's archived fixed-14 baseline did not reproduce exactly (its 271-trade rerun differed from the 256-trade archived reference). Do not change the production universe based on this experiment alone.

## Limitations

- Current exchangeInfo plus legacy fixed-14 is not a full historical catalogue; delisted assets outside this pool are absent (survivorship bias).
- Daily volume rank is exchange-specific rolling quote volume, not market capitalization.
- No CoinGecko, Bybit, alternate exchange, or future data used.
- 5 bps slippage is a sensitivity scenario, not an execution-cost forecast.

## Reproducibility

- Generated: 2026-12-14T18:34:08.393821+00:00
- Research script: research/binance_top100_daily_backtest.py
- Raw market data was fetched sequentially from the public Binance REST endpoint; no API secrets are used.
