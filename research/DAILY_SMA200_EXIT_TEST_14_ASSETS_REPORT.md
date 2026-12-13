# Daily SMA200 filter — controlled exit test (14 assets; ACE excluded)

**Inputs:** exact existing archived 4H CSVs, SHA-256 checked; no Binance download.
**Portfolio:** 10,000 USDT shared capital; 5% target position; fee 10 bps/side; long-only Spot.

## Shared portfolio comparison

| Variant | Slip/side | Trades | Win rate | Ending USDT | Return | Max DD | Fees | Avg hold bars | Avg hold days |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline_14_no_sma200 | 0 | 1003 | 33.00% | 7827.25 | -21.73% | 44.46% | 974.70 | 34.79 | 5.80 |
| baseline_14_no_sma200 | 2 | 1003 | 32.70% | 7672.32 | -23.28% | 44.76% | 965.14 | 34.79 | 5.80 |
| baseline_14_no_sma200 | 5 | 1003 | 32.60% | 7445.73 | -25.54% | 45.47% | 951.03 | 34.79 | 5.80 |
| sma200_both_exits | 0 | 336 | 31.25% | 8856.08 | -11.44% | 28.94% | 356.59 | 32.65 | 5.44 |
| sma200_both_exits | 2 | 336 | 31.25% | 8797.04 | -12.03% | 29.23% | 355.37 | 32.65 | 5.44 |
| sma200_both_exits | 5 | 336 | 30.95% | 8709.26 | -12.91% | 29.67% | 353.54 | 32.65 | 5.44 |
| sma200_no_rsi80_exit | 0 | 336 | 30.65% | 12746.72 | 27.47% | 25.35% | 437.24 | 41.82 | 6.97 |
| sma200_no_rsi80_exit | 2 | 336 | 30.65% | 12660.32 | 26.60% | 25.55% | 435.65 | 41.82 | 6.97 |
| sma200_no_rsi80_exit | 5 | 336 | 30.06% | 12531.87 | 25.32% | 25.85% | 433.28 | 41.82 | 6.97 |

## Average holding time at 0 bps

| Variant | Average bars | Average days |
|---|---:|---:|
| baseline_14_no_sma200 | 34.79 | 5.80 |
| sma200_both_exits | 32.65 | 5.44 |
| sma200_no_rsi80_exit | 41.82 | 6.97 |

## Time above daily SMA200

Above % is calculated only while SMA200 is available; coverage is valid-SMA bars divided by all 4H bars.

| Asset | Above (% valid time) | Coverage (% history) | Valid bars | First valid SMA date |
|---|---:|---:|---:|---|
| BTC | 57.74% | 89.06% | 9757 | 2022-07-01T00:00:00Z |
| TAO | 37.62% | 79.57% | 4657 | 2024-10-28T00:00:00Z |
| FET | 30.62% | 89.06% | 9757 | 2022-07-01T00:00:00Z |
| RENDER | 14.77% | 77.06% | 4021 | 2025-02-11T00:00:00Z |
| VIRTUAL | 16.05% | 67.35% | 2467 | 2025-10-28T00:00:00Z |
| GRT | 29.33% | 89.06% | 9757 | 2022-07-01T00:00:00Z |
| ETH | 48.33% | 89.06% | 9757 | 2022-07-01T00:00:00Z |
| SOL | 45.08% | 89.06% | 9757 | 2022-07-01T00:00:00Z |
| INJ | 49.13% | 89.06% | 9757 | 2022-07-01T00:00:00Z |
| NEAR | 35.48% | 89.06% | 9757 | 2022-07-01T00:00:00Z |
| APT | 23.63% | 86.82% | 7897 | 2023-05-07T00:00:00Z |
| SEI | 27.95% | 83.60% | 6097 | 2024-03-02T00:00:00Z |
| ZEC | 45.69% | 89.06% | 9757 | 2022-07-01T00:00:00Z |
| APE | 24.48% | 88.49% | 9193 | 2022-10-03T00:00:00Z |

## Independent per-asset accounts (0 bps)

Each asset is a separate 10,000 USDT account. CSV contains all three variants and all slippage settings.

| Variant | Asset | Trades | Win rate | Return | Max DD | Fees | Avg hold days |
|---|---|---:|---:|---:|---:|---:|---:|
| baseline_14_no_sma200 | BTC | 81 | 34.57% | -32.26% | 46.07% | 1444.60 | 6.16 |
| baseline_14_no_sma200 | TAO | 48 | 29.17% | -53.06% | 88.46% | 728.38 | 5.46 |
| baseline_14_no_sma200 | FET | 84 | 32.14% | -70.05% | 75.66% | 1068.24 | 5.16 |
| baseline_14_no_sma200 | RENDER | 34 | 38.24% | 1.96% | 52.06% | 908.71 | 5.47 |
| baseline_14_no_sma200 | VIRTUAL | 26 | 23.08% | -66.54% | 73.80% | 284.96 | 5.97 |
| baseline_14_no_sma200 | GRT | 87 | 29.89% | -76.38% | 79.97% | 858.84 | 5.49 |
| baseline_14_no_sma200 | ETH | 93 | 39.78% | -40.42% | 66.63% | 1382.62 | 5.70 |
| baseline_14_no_sma200 | SOL | 90 | 32.22% | -57.24% | 72.54% | 1227.50 | 5.69 |
| baseline_14_no_sma200 | INJ | 90 | 37.78% | 13.64% | 81.38% | 3978.38 | 6.14 |
| baseline_14_no_sma200 | NEAR | 85 | 36.47% | -10.19% | 73.21% | 2027.94 | 6.21 |
| baseline_14_no_sma200 | APT | 65 | 29.23% | -81.21% | 84.63% | 723.68 | 5.86 |
| baseline_14_no_sma200 | SEI | 47 | 36.17% | -9.29% | 74.61% | 1340.92 | 6.13 |
| baseline_14_no_sma200 | ZEC | 89 | 30.34% | -68.51% | 82.36% | 870.69 | 6.07 |
| baseline_14_no_sma200 | APE | 84 | 27.38% | -70.53% | 86.63% | 1154.94 | 5.60 |
| sma200_both_exits | BTC | 40 | 27.50% | -42.01% | 44.47% | 631.32 | 5.25 |
| sma200_both_exits | TAO | 16 | 18.75% | -62.35% | 76.94% | 196.12 | 5.03 |
| sma200_both_exits | FET | 21 | 23.81% | -28.79% | 64.06% | 517.74 | 5.35 |
| sma200_both_exits | RENDER | 5 | 20.00% | -20.97% | 33.08% | 92.91 | 3.63 |
| sma200_both_exits | VIRTUAL | 4 | 25.00% | -33.02% | 33.29% | 65.37 | 5.92 |
| sma200_both_exits | GRT | 22 | 31.82% | -21.98% | 52.51% | 431.31 | 5.61 |
| sma200_both_exits | ETH | 43 | 39.53% | -31.57% | 49.11% | 867.28 | 4.77 |
| sma200_both_exits | SOL | 34 | 32.35% | -25.96% | 39.31% | 606.60 | 5.12 |
| sma200_both_exits | INJ | 40 | 32.50% | 6.36% | 71.14% | 1541.55 | 5.76 |
| sma200_both_exits | NEAR | 30 | 40.00% | 6.01% | 73.75% | 987.53 | 6.02 |
| sma200_both_exits | APT | 19 | 26.32% | -47.89% | 65.19% | 344.01 | 6.34 |
| sma200_both_exits | SEI | 10 | 30.00% | -15.44% | 43.56% | 193.45 | 7.70 |
| sma200_both_exits | ZEC | 32 | 34.38% | -39.31% | 72.04% | 557.25 | 5.30 |
| sma200_both_exits | APE | 20 | 25.00% | -26.83% | 63.50% | 410.05 | 5.17 |
| sma200_no_rsi80_exit | BTC | 40 | 27.50% | -35.87% | 48.94% | 676.48 | 6.49 |
| sma200_no_rsi80_exit | TAO | 16 | 18.75% | -63.02% | 76.94% | 195.92 | 5.60 |
| sma200_no_rsi80_exit | FET | 21 | 23.81% | 43.16% | 72.11% | 1082.01 | 7.03 |
| sma200_no_rsi80_exit | RENDER | 5 | 20.00% | -32.00% | 42.90% | 83.88 | 4.47 |
| sma200_no_rsi80_exit | VIRTUAL | 4 | 25.00% | -33.02% | 33.29% | 65.37 | 5.92 |
| sma200_no_rsi80_exit | GRT | 22 | 31.82% | 25.86% | 66.28% | 542.16 | 7.17 |
| sma200_no_rsi80_exit | ETH | 43 | 37.21% | -19.11% | 53.22% | 943.05 | 7.05 |
| sma200_no_rsi80_exit | SOL | 34 | 32.35% | 0.92% | 52.29% | 800.41 | 6.59 |
| sma200_no_rsi80_exit | INJ | 40 | 32.50% | 137.47% | 75.77% | 2994.89 | 7.38 |
| sma200_no_rsi80_exit | NEAR | 30 | 40.00% | 109.51% | 68.55% | 1230.87 | 7.39 |
| sma200_no_rsi80_exit | APT | 19 | 26.32% | -53.14% | 67.42% | 317.86 | 7.15 |
| sma200_no_rsi80_exit | SEI | 10 | 30.00% | -15.44% | 43.56% | 193.45 | 7.70 |
| sma200_no_rsi80_exit | ZEC | 32 | 31.25% | 219.36% | 79.59% | 1251.13 | 7.94 |
| sma200_no_rsi80_exit | APE | 20 | 25.00% | -55.69% | 72.21% | 312.84 | 6.49 |

## Controls and interpretation

- Only experimental change: remove RSI>80 exit. Entry rules, daily SMA200 entry filter, MA20/MA50 exit, data, fee, slippage, sizing and execution are fixed.
- Baseline control: 1,003 trades reproduces the supplied 14-asset result. The SMA200 control reproduced 336 trades rather than the previously reported 344 (and 8,856.08 USDT rather than 8,835 USDT); this discrepancy is explicitly recorded and not hidden. Both SMA200 variants use the exact same reproduced flags, so their difference isolates only the RSI>80 exit removal.
- Daily SMA uses each UTC day's close from the final 4H candle that closes at midnight. A partial first listing day may contribute its midnight close. The daily close is available only after that 4H close; SMA200 requires 200 daily closes, with no lookahead.

## Limitations
- Per-asset rows are independent 10,000 USDT accounts; portfolio summary is one shared 10,000 USDT account.
- Fees are included; 0 bps means no additional slippage.
- No taxes, market impact, exchange minimum order constraints or partial fills.
- Research only; production scanner unchanged.
