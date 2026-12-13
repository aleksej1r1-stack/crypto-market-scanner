# Daily SMA200 slope filter — 14 assets, no RSI>80 exit

## Baseline reproduction gate
- Full period: 336 trades; 27.47% return; max DD 25.35%; fees 437.24 USDT.
- Second half: -8.17%. All four mandatory checks passed.

## Full five-year results

| Variant | Trades | Win rate | Ending USDT | Return | Max DD | Fees | Signals removed |
|---|---:|---:|---:|---:|---:|---:|---:|
| SMA200 rising vs 10d ago | 259 | 30.50% | 12236.65 | 22.37% | 22.48% | 308.50 | 77 (22.92%) |
| SMA200 rising vs 30d ago | 245 | 28.98% | 12307.91 | 23.08% | 22.48% | 288.17 | 91 (27.08%) |

## 10-day slope — yearly results (each year starts at 10,000 USDT)

| Year | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 0 | 0.00% | 10000.00 | 0.00% | 0.00% | 0.00 |
| 2023 | 62 | 40.32% | 12220.30 | 22.20% | 5.62% | 67.52 |
| 2024 | 106 | 28.30% | 9592.58 | -4.07% | 16.70% | 106.94 |
| 2025 | 49 | 26.53% | 10800.96 | 8.01% | 10.66% | 48.68 |
| 2026 | 42 | 23.81% | 9653.77 | -3.46% | 10.05% | 41.78 |

## 10-day slope — first and second halves

| Half | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| first_half | 136 | 35.29% | 12501.16 | 25.01% | 10.35% | 160.09 |
| second_half | 123 | 25.20% | 9831.15 | -1.69% | 16.28% | 119.27 |

## 10-day slope — ZEC, INJ, NEAR contribution

| Coin | Trades | Net PnL USDT | Baseline trades | Baseline net PnL |
|---|---:|---:|---:|---:|
| ZEC | 27 | 1921.86 | 32 | 2098.28 |
| INJ | 28 | 1085.96 | 40 | 929.42 |
| NEAR | 22 | 992.68 | 30 | 1007.47 |
- **Baseline without three leaders:** 234 trades; -7.41% return; ending 9258.97 USDT; max DD 25.93%; fees 255.23 USDT.
- **Slope variant without three leaders:** 182 trades; -13.17% return; ending 8683.03 USDT; max DD 22.21%; fees 179.37 USDT.

## 10-day slope — daily SMA slope availability by asset

| Asset | Rising % of valid time | Valid 4H bars | First valid slope close |
|---|---:|---:|---|
| BTC | 64.72% | 9697 | 2022-07-11T00:00:00Z |
| TAO | 30.02% | 4597 | 2024-11-07T00:00:00Z |
| FET | 36.01% | 9697 | 2022-07-11T00:00:00Z |
| RENDER | 15.30% | 3961 | 2025-02-21T00:00:00Z |
| VIRTUAL | 17.95% | 2407 | 2025-11-07T00:00:00Z |
| GRT | 30.88% | 9697 | 2022-07-11T00:00:00Z |
| ETH | 51.85% | 9697 | 2022-07-11T00:00:00Z |
| SOL | 46.59% | 9697 | 2022-07-11T00:00:00Z |
| INJ | 46.85% | 9697 | 2022-07-11T00:00:00Z |
| NEAR | 33.73% | 9697 | 2022-07-11T00:00:00Z |
| APT | 27.49% | 7837 | 2023-05-17T00:00:00Z |
| SEI | 28.52% | 6037 | 2024-03-12T00:00:00Z |
| ZEC | 49.57% | 9697 | 2022-07-11T00:00:00Z |
| APE | 19.18% | 9133 | 2022-10-13T00:00:00Z |

## 30-day slope — yearly results (each year starts at 10,000 USDT)

| Year | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 0 | 0.00% | 10000.00 | 0.00% | 0.00% | 0.00 |
| 2023 | 60 | 35.00% | 11993.53 | 19.94% | 5.41% | 64.52 |
| 2024 | 102 | 27.45% | 9630.55 | -3.69% | 14.94% | 102.94 |
| 2025 | 44 | 27.27% | 10887.45 | 8.87% | 11.13% | 43.88 |
| 2026 | 39 | 23.08% | 9776.28 | -2.24% | 10.39% | 39.12 |

## 30-day slope — first and second halves

| Half | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| first_half | 134 | 32.84% | 12269.17 | 22.69% | 10.35% | 155.37 |
| second_half | 111 | 24.32% | 10075.37 | 0.75% | 14.01% | 108.74 |

## 30-day slope — ZEC, INJ, NEAR contribution

| Coin | Trades | Net PnL USDT | Baseline trades | Baseline net PnL |
|---|---:|---:|---:|---:|
| ZEC | 25 | 1926.05 | 32 | 2098.28 |
| INJ | 29 | 1026.23 | 40 | 929.42 |
| NEAR | 20 | 860.40 | 30 | 1007.47 |
- **Baseline without three leaders:** 234 trades; -7.41% return; ending 9258.97 USDT; max DD 25.93%; fees 255.23 USDT.
- **Slope variant without three leaders:** 171 trades; -11.76% return; ending 8823.80 USDT; max DD 20.03%; fees 167.56 USDT.

## 30-day slope — daily SMA slope availability by asset

| Asset | Rising % of valid time | Valid 4H bars | First valid slope close |
|---|---:|---:|---|
| BTC | 66.41% | 9577 | 2022-07-31T00:00:00Z |
| TAO | 30.96% | 4477 | 2024-11-27T00:00:00Z |
| FET | 35.84% | 9577 | 2022-07-31T00:00:00Z |
| RENDER | 12.18% | 3841 | 2025-03-13T00:00:00Z |
| VIRTUAL | 15.22% | 2287 | 2025-11-27T00:00:00Z |
| GRT | 30.45% | 9577 | 2022-07-31T00:00:00Z |
| ETH | 51.06% | 9577 | 2022-07-31T00:00:00Z |
| SOL | 44.86% | 9577 | 2022-07-31T00:00:00Z |
| INJ | 45.56% | 9577 | 2022-07-31T00:00:00Z |
| NEAR | 31.59% | 9577 | 2022-07-31T00:00:00Z |
| APT | 27.52% | 7717 | 2023-06-06T00:00:00Z |
| SEI | 27.68% | 5917 | 2024-04-01T00:00:00Z |
| ZEC | 48.13% | 9577 | 2022-07-31T00:00:00Z |
| APE | 17.37% | 9013 | 2022-11-02T00:00:00Z |

## Interpretation rule

The preferred slope, if any, must improve the second-half return and the result excluding ZEC/INJ/NEAR without materially sacrificing the full-period return. The baseline without the three leaders is −7.41%.

2026 is partial through the last archived candle. Production scanner unchanged.
