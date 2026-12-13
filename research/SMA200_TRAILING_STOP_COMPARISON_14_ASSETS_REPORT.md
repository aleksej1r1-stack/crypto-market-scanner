# Trailing-stop test — SMA200 without RSI>80 exit

## Rules

Trailing activates only after a PREVIOUS completed 4H candle high has reached entry * 1.10. On each candle, trail level uses highest high through the previous candle only. If current open <= level, fill at open; else if current low <= level, fill at level. Current candle high updates peak only after stop check. Fees 10 bps per side; extra slippage 0 bps.

## No-trailing baseline

- 336 trades; win rate 30.65%; ending equity 12746.72; return 27.47%; max DD 25.35%; fees 437.24; second-half -8.17%.

## Full five-year results

| Trail | Trades | Win rate | Ending equity | Return | Max DD | Fees | Trail exits |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 10% | 336 | 39.29% | 9727.85 | -2.72% | 22.23% | 374.32 | 117 |
| 15% | 336 | 31.55% | 10013.56 | 0.14% | 23.57% | 380.46 | 90 |
| 20% | 336 | 30.06% | 10127.54 | 1.28% | 27.38% | 390.17 | 57 |

## Trail 10% — yearly results

| Year | Trades | Win rate | Ending equity | Return | Max DD | Fees | Trail exits |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 1 | 0.00% | 9979.45 | -0.21% | 0.38% | 0.98 | 0 |
| 2023 | 79 | 44.30% | 12057.24 | 20.57% | 3.90% | 89.25 | 33 |
| 2024 | 122 | 40.16% | 9527.45 | -4.73% | 8.56% | 119.42 | 44 |
| 2025 | 76 | 36.84% | 9112.33 | -8.88% | 13.82% | 71.06 | 23 |
| 2026 | 58 | 32.76% | 9295.04 | -7.05% | 9.66% | 56.16 | 17 |

## Trail 10% — halves

| Half | Trades | Win rate | Ending equity | Return | Max DD | Fees | Trail exits |
|---|---:|---:|---:|---:|---:|---:|---:|
| first_half | 157 | 42.04% | 11788.17 | 17.88% | 8.09% | 181.72 | 58 |
| second_half | 179 | 36.31% | 8209.63 | -17.90% | 19.11% | 162.49 | 58 |

### ZEC / INJ / NEAR audit — trail 10%

| Coin | Base trades | Trail exits | Baseline later profitable after stop | Stopped before base exit | Base net PnL | Trail net PnL |
|---|---:|---:|---:|---:|---:|---:|
| ZEC | 32 | 14 | 9 | 14 | 2098.28 | 29.14 |
| INJ | 40 | 18 | 12 | 18 | 929.42 | 109.00 |
| NEAR | 30 | 13 | 11 | 13 | 1007.47 | 195.24 |

## Trail 15% — yearly results

| Year | Trades | Win rate | Ending equity | Return | Max DD | Fees | Trail exits |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 1 | 0.00% | 9979.45 | -0.21% | 0.38% | 0.98 | 0 |
| 2023 | 79 | 41.77% | 12706.52 | 27.07% | 4.97% | 93.26 | 25 |
| 2024 | 122 | 29.51% | 8985.84 | -10.14% | 10.79% | 114.67 | 34 |
| 2025 | 76 | 26.32% | 9360.58 | -6.39% | 16.63% | 70.30 | 17 |
| 2026 | 58 | 27.59% | 9377.81 | -6.22% | 10.36% | 56.73 | 14 |

## Trail 15% — halves

| Half | Trades | Win rate | Ending equity | Return | Max DD | Fees | Trail exits |
|---|---:|---:|---:|---:|---:|---:|---:|
| first_half | 157 | 35.03% | 11811.46 | 18.11% | 10.02% | 187.62 | 44 |
| second_half | 179 | 28.49% | 8458.95 | -15.41% | 17.20% | 162.89 | 45 |

### ZEC / INJ / NEAR audit — trail 15%

| Coin | Base trades | Trail exits | Baseline later profitable after stop | Stopped before base exit | Base net PnL | Trail net PnL |
|---|---:|---:|---:|---:|---:|---:|
| ZEC | 32 | 10 | 6 | 10 | 2098.28 | 490.85 |
| INJ | 40 | 14 | 8 | 14 | 929.42 | 870.97 |
| NEAR | 30 | 12 | 10 | 12 | 1007.47 | 261.47 |

## Trail 20% — yearly results

| Year | Trades | Win rate | Ending equity | Return | Max DD | Fees | Trail exits |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 1 | 0.00% | 9979.45 | -0.21% | 0.38% | 0.98 | 0 |
| 2023 | 79 | 40.51% | 13157.91 | 31.58% | 5.67% | 94.78 | 15 |
| 2024 | 122 | 28.69% | 9094.88 | -9.05% | 13.11% | 115.25 | 22 |
| 2025 | 76 | 23.68% | 9027.72 | -9.72% | 18.39% | 68.67 | 13 |
| 2026 | 58 | 25.86% | 9383.04 | -6.17% | 11.70% | 56.44 | 7 |

## Trail 20% — halves

| Half | Trades | Win rate | Ending equity | Return | Max DD | Fees | Trail exits |
|---|---:|---:|---:|---:|---:|---:|---:|
| first_half | 157 | 35.03% | 12282.60 | 22.83% | 12.61% | 192.95 | 27 |
| second_half | 179 | 25.70% | 8251.54 | -17.48% | 22.04% | 160.70 | 29 |

### ZEC / INJ / NEAR audit — trail 20%

| Coin | Base trades | Trail exits | Baseline later profitable after stop | Stopped before base exit | Base net PnL | Trail net PnL |
|---|---:|---:|---:|---:|---:|---:|
| ZEC | 32 | 7 | 3 | 7 | 2098.28 | 388.86 |
| INJ | 40 | 11 | 5 | 11 | 929.42 | 838.07 |
| NEAR | 30 | 7 | 6 | 7 | 1007.47 | 435.36 |

2026 is partial through the last available candle. No entry parameters changed; no fixed stop-loss added; ACE excluded; production scanner untouched.
