# SMA200 without RSI>80 exit — stability by year and coin concentration

**Strategy frozen:** Daily close > SMA200 entry filter; v1 entry unchanged; exit only on SMA20 cross below SMA50; RSI>80 exit disabled.
**Universe:** BTC, TAO, FET, RENDER, VIRTUAL, GRT, ETH, SOL, INJ, NEAR, APT, SEI, ZEC, APE (ACE excluded). **Inputs:** exact existing archived 4H CSVs, SHA-256 checked; no Binance re-download.
**Each period:** independent 10,000 USDT starting capital; 5% target position; fee 10 bps per side; 0 additional slippage; shared-capital portfolio.

## Full-period reference check

- Trades: 336; win rate: 30.65%; ending equity: 12746.72 USDT; return: 27.47%; max DD: 25.35%; fees: 437.24 USDT.

## Calendar-year results (fresh 10,000 USDT at each year's start)

| Year | Trades | Win rate | Ending equity | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 1 | 0.00% | 9979.45 | -0.21% | 0.38% | 0.98 |
| 2023 | 79 | 41.77% | 13607.86 | 36.08% | 7.94% | 95.57 |
| 2024 | 122 | 30.33% | 9923.57 | -0.76% | 15.77% | 124.27 |
| 2025 | 76 | 23.68% | 10097.88 | 0.98% | 18.20% | 70.83 |
| 2026 | 58 | 24.14% | 9356.60 | -6.43% | 11.07% | 56.00 |

## First and second half (equal elapsed time)

| Half | Exact interval | Trades | Win rate | Ending equity | Return | Max DD |
|---|---|---:|---:|---:|---:|---:|
| first_half | 2022-01-01T00:00:00Z — 2024-06-22T12:00:00Z | 157 | 36.31% | 13941.47 | 39.41% | 11.47% |
| second_half | 2024-06-22T12:00:00Z — 2026-12-13T00:00:00Z | 179 | 25.70% | 9182.94 | -8.17% | 23.53% |

## Contribution of ZEC, INJ and NEAR

Contribution is each coin's net realized PnL in the full shared-capital portfolio divided by the portfolio's total net profit. A contribution above 100% means other coins offset part of the gains.

- Combined ZEC + INJ + NEAR net PnL: **4035.16 USDT**.
- Share of total portfolio net profit: **146.91%**.

| Asset | Trades | Net PnL | Share of total net profit | Wins | Losses |
|---|---:|---:|---:|---:|---:|
| BTC | 40 | -283.35 | -10.32% | 11 | 29 |
| TAO | 16 | -589.56 | -21.46% | 3 | 13 |
| FET | 21 | 455.74 | 16.59% | 5 | 16 |
| RENDER | 5 | -232.75 | -8.47% | 1 | 4 |
| VIRTUAL | 4 | -242.97 | -8.85% | 1 | 3 |
| GRT | 22 | 402.44 | 14.65% | 7 | 15 |
| ETH | 43 | -44.10 | -1.61% | 16 | 27 |
| SOL | 34 | 186.92 | 6.81% | 11 | 23 |
| INJ | 40 | 929.42 | 33.84% | 13 | 27 |
| NEAR | 30 | 1007.47 | 36.68% | 12 | 18 |
| APT | 19 | -427.09 | -15.55% | 5 | 14 |
| SEI | 10 | -80.66 | -2.94% | 3 | 7 |
| ZEC | 32 | 2098.28 | 76.39% | 10 | 22 |
| APE | 20 | -433.07 | -15.77% | 5 | 15 |

## Same strategy with ZEC, INJ and NEAR removed

| Assets | Trades | Win rate | Ending equity | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| Remaining 11 coins | 234 | 29.06% | 9258.97 | -7.41% | 25.93% | 255.23 |

## Method and limitations

- The 2022-2026 yearly windows each start with a flat 10,000 USDT portfolio. Full historical candles before each window are used only to warm up indicators and daily SMA200.
- Each window is run independently. Any open position is liquidated at the last available candle close in that window.
- First/second half split is by equal elapsed time from 2022-01-01 to the final available candle close; the exact midpoint is reported above.
- 2026 is partial through the last available candle. It must not be compared to a full calendar year without that caveat.
- No parameters or strategy rules were changed; ACE remains excluded; no production files or live scanner behavior changed.
