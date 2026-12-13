# Stop-loss test — SMA200 without RSI>80 exit

Frozen v1 entry; daily close > SMA200 entry filter; exit only SMA20 cross below SMA50; RSI>80 exit disabled; 14 assets; ACE excluded.

Signal close fills next 4H open. Stop active from entry candle: if 4H open <= stop, fill at open; else if 4H low <= stop, fill at stop. Fees 10 bps each side; extra slippage 0 bps.

## No-stop baseline

- 336 trades; win rate 30.65%; ending equity 12746.72; return 27.47%; max DD 25.35%; fees 437.24.

## Full five-year results

| Stop | Trades | Win rate | Ending equity | Return | Max DD | Fees | Stop exits |
|---:|---:|---:|---:|---:|---:|---:|---:|
| -8% | 336 | 25.30% | 11396.27 | 13.96% | 24.18% | 402.23 | 135 |
| -10% | 336 | 28.27% | 11949.27 | 19.49% | 26.09% | 416.64 | 101 |
| -12% | 336 | 28.87% | 12186.43 | 21.86% | 28.06% | 414.53 | 73 |

## Stop -8% — yearly results

| Year | Trades | Win rate | Ending equity | Return | Max DD | Fees | Stop exits |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 1 | 0.00% | 9979.45 | -0.21% | 0.38% | 0.98 | 0 |
| 2023 | 79 | 35.44% | 12529.83 | 25.30% | 7.81% | 92.18 | 17 |
| 2024 | 122 | 24.59% | 9652.02 | -3.48% | 13.79% | 123.63 | 52 |
| 2025 | 76 | 21.05% | 9780.68 | -2.19% | 16.03% | 71.27 | 39 |
| 2026 | 58 | 17.24% | 9636.51 | -3.63% | 10.64% | 57.75 | 27 |

## Stop -8% — halves

| Half | Trades | Win rate | Ending equity | Return | Max DD | Fees | Stop exits |
|---|---:|---:|---:|---:|---:|---:|---:|
| first_half | 157 | 31.21% | 12772.25 | 27.72% | 9.14% | 191.78 | 47 |
| second_half | 179 | 20.11% | 8939.44 | -10.61% | 19.45% | 165.10 | 87 |

## Stop -10% — yearly results

| Year | Trades | Win rate | Ending equity | Return | Max DD | Fees | Stop exits |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 1 | 0.00% | 9979.45 | -0.21% | 0.38% | 0.98 | 0 |
| 2023 | 79 | 39.24% | 13090.44 | 30.90% | 7.87% | 93.82 | 9 |
| 2024 | 122 | 27.87% | 9694.02 | -3.06% | 14.75% | 123.00 | 39 |
| 2025 | 76 | 22.37% | 9687.04 | -3.13% | 17.22% | 70.36 | 31 |
| 2026 | 58 | 20.69% | 9729.70 | -2.70% | 11.62% | 58.53 | 22 |

## Stop -10% — halves

| Half | Trades | Win rate | Ending equity | Return | Max DD | Fees | Stop exits |
|---|---:|---:|---:|---:|---:|---:|---:|
| first_half | 157 | 34.39% | 13247.54 | 32.48% | 11.09% | 197.21 | 34 |
| second_half | 179 | 22.91% | 9046.04 | -9.54% | 21.81% | 166.14 | 66 |

## Stop -12% — yearly results

| Year | Trades | Win rate | Ending equity | Return | Max DD | Fees | Stop exits |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 1 | 0.00% | 9979.45 | -0.21% | 0.38% | 0.98 | 0 |
| 2023 | 79 | 39.24% | 13127.19 | 31.27% | 8.02% | 93.83 | 4 |
| 2024 | 122 | 27.87% | 9470.51 | -5.29% | 16.04% | 121.31 | 31 |
| 2025 | 76 | 23.68% | 10068.51 | 0.69% | 18.19% | 70.64 | 23 |
| 2026 | 58 | 22.41% | 9744.82 | -2.55% | 11.04% | 58.37 | 15 |

## Stop -12% — halves

| Half | Trades | Win rate | Ending equity | Return | Max DD | Fees | Stop exits |
|---|---:|---:|---:|---:|---:|---:|---:|
| first_half | 157 | 34.39% | 13081.96 | 30.82% | 11.92% | 196.38 | 24 |
| second_half | 179 | 24.02% | 9351.75 | -6.48% | 23.12% | 167.44 | 48 |

## Interpretation notes

Compare second-half return and drawdown directly with the no-stop baseline. A stop that reduces drawdown but materially worsens second-half return may simply crystallize temporary volatility. Annual windows and halves each start from a separate 10,000 USDT account.

2026 is partial through the last available candle. No parameters or entries were tuned; ACE excluded. Production scanner untouched.


## Did stops cut trades that later recovered?

A post-run audit matched each stopped trade in the full-period stop scenario to the no-stop baseline trade with the same asset and entry timestamp. All stopped trades matched a baseline trade. The count below shows how many of those baseline trades would eventually have closed with positive net PnL without a stop:

| Stop | Stop exits | Matched no-stop trades later profitable | Their no-stop net PnL | Their realized net PnL with stop | Difference |
|---:|---:|---:|---:|---:|---:|
| -8% | 135 | 18 | +2,293.99 USDT | -906.21 USDT | 3,200.20 USDT |
| -10% | 101 | 8 | +1,229.99 USDT | -523.35 USDT | 1,753.34 USDT |
| -12% | 73 | 6 | +553.74 USDT | -471.31 USDT | 1,025.05 USDT |

This confirms that some stops did close positions which, under the baseline exit rule, would later have become profitable. This is a retrospective matched-trade comparison; position sizing can differ because stop exits release shared cash earlier, so the PnL amounts are not a pure one-to-one counterfactual at identical size.
