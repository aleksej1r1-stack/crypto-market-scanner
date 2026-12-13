# New 4H entry variants over daily SMA200 + 30-day slope filter

## Mandatory baseline reproduction gate
- Original: 336 trades, 27.47% return, max DD 25.35%, second half -8.17%.
- SMA200 + 30d slope: 245 trades, 23.08% return, max DD 22.48%, second half 0.75%, without leaders -11.76%.
- All nine checks passed; variants evaluated.

## Full five-year results

| Variant | Trades | Win rate | Ending USDT | Return | Max DD | Fees | Candidate signals removed by trend |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_pullback | 256 | 29.69% | 13708.37 | 37.08% | 23.83% | 315.03 | 2120 / 2852 (74.33%) |
| B_volume_1_2 | 89 | 37.08% | 12946.02 | 29.46% | 9.34% | 105.47 | 226 / 315 (71.75%) |
| B_volume_1_5 | 58 | 36.21% | 11199.99 | 12.00% | 8.75% | 63.81 | 143 / 201 (71.14%) |
| C_pullback_volume_1_5 | 104 | 33.65% | 10161.58 | 1.62% | 9.76% | 106.36 | 385 / 517 (74.47%) |

## A_pullback — yearly results (each year starts at 10,000 USDT)

| Year | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 0 | 0.00% | 10000.00 | 0.00% | 0.00% | 0.00 |
| 2023 | 75 | 34.67% | 11701.91 | 17.02% | 7.43% | 79.44 |
| 2024 | 103 | 22.33% | 10380.16 | 3.80% | 20.66% | 114.60 |
| 2025 | 41 | 26.83% | 10990.73 | 9.91% | 7.18% | 41.33 |
| 2026 | 39 | 38.46% | 10239.32 | 2.39% | 6.68% | 40.05 |

## A_pullback — first and second halves

| Half | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| first_half | 140 | 30.00% | 13452.04 | 34.52% | 10.33% | 165.62 |
| second_half | 116 | 29.31% | 10190.18 | 1.90% | 16.37% | 111.06 |

## A_pullback — ZEC, INJ, NEAR contribution

| Coin | Trades | Net PnL USDT | SMA200+30d baseline trades | SMA200+30d baseline net PnL |
|---|---:|---:|---:|---:|
| ZEC | 30 | 2361.47 | 25 | 1926.05 |
| INJ | 28 | 364.48 | 29 | 1026.23 |
| NEAR | 20 | 39.32 | 20 | 860.40 |
- **SMA200 + 30d slope baseline without leaders:** 171 trades; -11.76% return; ending 8823.80 USDT; max DD 20.03%; fees 167.56 USDT.
- **Variant without leaders:** 178 trades; 9.44% return; ending 10943.75 USDT; max DD 20.20%; fees 202.60 USDT.

## B_volume_1_2 — yearly results (each year starts at 10,000 USDT)

| Year | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 0 | 0.00% | 10000.00 | 0.00% | 0.00% | 0.00 |
| 2023 | 20 | 45.00% | 10898.28 | 8.98% | 3.79% | 21.59 |
| 2024 | 35 | 37.14% | 10642.66 | 6.43% | 4.98% | 37.10 |
| 2025 | 16 | 37.50% | 11018.62 | 10.19% | 7.02% | 17.00 |
| 2026 | 18 | 27.78% | 10129.81 | 1.30% | 6.65% | 18.58 |

## B_volume_1_2 — first and second halves

| Half | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| first_half | 50 | 40.00% | 11679.48 | 16.79% | 4.98% | 56.28 |
| second_half | 39 | 33.33% | 11084.41 | 10.84% | 9.34% | 42.12 |

## B_volume_1_2 — ZEC, INJ, NEAR contribution

| Coin | Trades | Net PnL USDT | SMA200+30d baseline trades | SMA200+30d baseline net PnL |
|---|---:|---:|---:|---:|
| ZEC | 9 | 1660.04 | 25 | 1926.05 |
| INJ | 14 | 762.07 | 29 | 1026.23 |
| NEAR | 6 | 936.32 | 20 | 860.40 |
- **SMA200 + 30d slope baseline without leaders:** 171 trades; -11.76% return; ending 8823.80 USDT; max DD 20.03%; fees 167.56 USDT.
- **Variant without leaders:** 60 trades; -2.83% return; ending 9717.24 USDT; max DD 8.77%; fees 60.43 USDT.

## B_volume_1_5 — yearly results (each year starts at 10,000 USDT)

| Year | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 0 | 0.00% | 10000.00 | 0.00% | 0.00% | 0.00 |
| 2023 | 13 | 46.15% | 10525.20 | 5.25% | 2.08% | 13.69 |
| 2024 | 22 | 31.82% | 10546.98 | 5.47% | 4.98% | 23.33 |
| 2025 | 11 | 36.36% | 9845.72 | -1.54% | 2.42% | 10.76 |
| 2026 | 12 | 33.33% | 10247.35 | 2.47% | 4.18% | 12.47 |

## B_volume_1_5 — first and second halves

| Half | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| first_half | 32 | 37.50% | 11175.87 | 11.76% | 4.98% | 34.97 |
| second_half | 26 | 34.62% | 10021.59 | 0.22% | 5.10% | 25.80 |

## B_volume_1_5 — ZEC, INJ, NEAR contribution

| Coin | Trades | Net PnL USDT | SMA200+30d baseline trades | SMA200+30d baseline net PnL |
|---|---:|---:|---:|---:|
| ZEC | 6 | -117.37 | 25 | 1926.05 |
| INJ | 10 | 457.97 | 29 | 1026.23 |
| NEAR | 4 | 976.67 | 20 | 860.40 |
- **SMA200 + 30d slope baseline without leaders:** 171 trades; -11.76% return; ending 8823.80 USDT; max DD 20.03%; fees 167.56 USDT.
- **Variant without leaders:** 38 trades; -0.93% return; ending 9906.98 USDT; max DD 6.42%; fees 38.29 USDT.

## C_pullback_volume_1_5 — yearly results (each year starts at 10,000 USDT)

| Year | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | 0 | 0.00% | 10000.00 | 0.00% | 0.00% | 0.00 |
| 2023 | 37 | 32.43% | 10199.80 | 2.00% | 3.81% | 37.09 |
| 2024 | 41 | 29.27% | 10190.26 | 1.90% | 7.04% | 42.15 |
| 2025 | 15 | 26.67% | 9811.56 | -1.88% | 3.99% | 14.51 |
| 2026 | 11 | 54.55% | 9954.12 | -0.46% | 2.04% | 10.87 |

## C_pullback_volume_1_5 — first and second halves

| Half | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---:|---:|---:|---:|---:|---:|
| first_half | 62 | 33.87% | 10682.75 | 6.83% | 5.50% | 63.53 |
| second_half | 42 | 33.33% | 9512.13 | -4.88% | 7.87% | 40.10 |

## C_pullback_volume_1_5 — ZEC, INJ, NEAR contribution

| Coin | Trades | Net PnL USDT | SMA200+30d baseline trades | SMA200+30d baseline net PnL |
|---|---:|---:|---:|---:|
| ZEC | 11 | 31.49 | 25 | 1926.05 |
| INJ | 16 | -132.07 | 29 | 1026.23 |
| NEAR | 6 | 141.63 | 20 | 860.40 |
- **SMA200 + 30d slope baseline without leaders:** 171 trades; -11.76% return; ending 8823.80 USDT; max DD 20.03%; fees 167.56 USDT.
- **Variant without leaders:** 71 trades; 1.26% return; ending 10125.99 USDT; max DD 6.19%; fees 72.47 USDT.

## Decision context

Research baseline (SMA200 + 30d slope): +23.08% full period; +0.75% second half; −11.76% without ZEC/INJ/NEAR. Prefer an entry variant only if it improves the result without the three leaders, not merely the headline return.

2026 is partial through the last archived candle. Production scanner unchanged.
