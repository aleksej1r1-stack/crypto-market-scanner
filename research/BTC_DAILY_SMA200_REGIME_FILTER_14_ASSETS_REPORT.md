# BTC daily SMA200 regime filter — 14 assets, no RSI>80 exit

## Rules

BTC daily closes are constructed only from the final 4H candle of each complete UTC day. SMA200 uses 200 completed daily closes. At a 4H signal close, use the latest BTC daily close whose timestamp is <= that signal close; no unfinished daily candle and no look-ahead.

## Full five-year comparison

| Metric | Baseline | BTC filter |
|---|---:|---:|
| Trades | 336 | 295 |
| Win rate | 30.65% | 30.85% |
| Ending equity (USDT) | 12746.72 | 11953.77 |
| Return | 27.47% | 19.54% |
| Max drawdown | 25.35% | 26.33% |
| Fees (USDT) | 437.24 | 343.10 |

BTC filter removed **41 of 336** otherwise eligible entry signals (12.20%).

## Yearly results (each year starts with 10,000 USDT)

| Year | Variant | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---|---:|---:|---:|---:|---:|---:|
| 2022 | baseline | 1 | 0.00% | 9979.45 | -0.21% | 0.38% | 0.98 |
| 2023 | baseline | 79 | 41.77% | 13607.86 | 36.08% | 7.94% | 95.57 |
| 2024 | baseline | 122 | 30.33% | 9923.57 | -0.76% | 15.77% | 124.27 |
| 2025 | baseline | 76 | 23.68% | 10097.88 | 0.98% | 18.20% | 70.83 |
| 2026 | baseline | 58 | 24.14% | 9356.60 | -6.43% | 11.07% | 56.00 |
| 2022 | btc_filter | 0 | 0.00% | 10000.00 | 0.00% | 0.00% | 0.00 |
| 2023 | btc_filter | 73 | 39.73% | 12024.10 | 20.24% | 7.94% | 79.79 |
| 2024 | btc_filter | 115 | 29.57% | 9793.70 | -2.06% | 16.87% | 116.77 |
| 2025 | btc_filter | 71 | 23.94% | 10303.49 | 3.03% | 18.20% | 65.92 |
| 2026 | btc_filter | 36 | 27.78% | 9833.78 | -1.66% | 10.85% | 36.98 |

## First and second halves

| Half | Variant | Trades | Win rate | Ending USDT | Return | Max DD | Fees |
|---|---|---:|---:|---:|---:|---:|---:|
| first_half | baseline | 157 | 36.31% | 13941.47 | 39.41% | 11.47% | 203.93 |
| second_half | baseline | 179 | 25.70% | 9182.94 | -8.17% | 23.53% | 168.12 |
| first_half | btc_filter | 150 | 35.33% | 12344.26 | 23.44% | 11.47% | 175.03 |
| second_half | btc_filter | 145 | 26.21% | 9725.95 | -2.74% | 23.53% | 136.77 |

## ZEC, INJ, NEAR contribution

| Coin | BTC-filter trades | BTC-filter net PnL | Baseline trades | Baseline net PnL |
|---|---:|---:|---:|---:|
| ZEC | 20 | 1861.53 | 32 | 2098.28 |
| INJ | 30 | 517.42 | 40 | 929.42 |
| NEAR | 22 | 1003.32 | 30 | 1007.47 |
- **Baseline, without ZEC/INJ/NEAR:** 234 trades; -7.41% return; max DD 25.93%; ending 9258.97 USDT; fees 255.23 USDT.
- **BTC filter, without ZEC/INJ/NEAR:** 223 trades; -11.09% return; max DD 23.36%; ending 8890.77 USDT; fees 226.87 USDT.

## BTC time above daily SMA200
- **57.74%** of the time for which BTC daily SMA200 is available.
- SMA200 coverage: 89.06% of the full 4H history; first valid daily close: 2022-07-01T00:00:00Z.

## Per-asset entry signals removed

| Asset | Before BTC filter | After BTC filter | Removed |
|---|---:|---:|---:|
| BTC | 40 | 40 | 0 |
| TAO | 16 | 15 | 1 |
| FET | 21 | 20 | 1 |
| RENDER | 5 | 3 | 2 |
| VIRTUAL | 4 | 3 | 1 |
| GRT | 22 | 22 | 0 |
| ETH | 43 | 42 | 1 |
| SOL | 34 | 32 | 2 |
| INJ | 40 | 30 | 10 |
| NEAR | 30 | 22 | 8 |
| APT | 19 | 18 | 1 |
| SEI | 10 | 10 | 0 |
| ZEC | 32 | 20 | 12 |
| APE | 20 | 18 | 2 |

## Conclusion

The decision is based primarily on whether the BTC filter improves second-half return and the 11-asset result excluding ZEC/INJ/NEAR, not merely on fewer trades.

2026 is partial through the last available archived candle. Research only; production scanner unchanged.
