# Variant A — robustness and sensitivity test

## Mandatory baseline A reproduction gate
- Full: 256 trades; 37.08% return; max DD 23.83%.
- Second half: 1.90%.
- Without ZEC/INJ/NEAR: 9.44%.
- All five mandatory checks passed; otherwise the workflow stops before running any sensitivity test.

## 1–4. One-variable-at-a-time comparisons

| Scenario | Trades | Return | Max DD | Second half | Without ZEC/INJ/NEAR |
|---|---:|---:|---:|---:|---:|
| baseline_A | 256 | 37.08% | 23.83% | 1.90% | 9.44% |
| slippage_2bps_per_side | 256 | 36.37% | 23.97% | 1.66% | 9.05% |
| slippage_5bps_per_side | 256 | 35.31% | 24.18% | 1.31% | 8.46% |
| RSI_40_60 | 247 | 37.18% | 21.42% | 4.44% | 9.05% |
| RSI_50_70 | 257 | 38.23% | 24.24% | 0.72% | 9.27% |
| pullback_MA15 | 288 | 27.69% | 27.18% | -6.58% | 3.75% |
| pullback_MA25 | 252 | 20.57% | 24.79% | -5.36% | 5.94% |
| SMA200_slope_20d | 273 | 36.17% | 22.66% | 1.48% | 9.40% |
| SMA200_slope_45d | 243 | 34.10% | 19.78% | 2.57% | 6.17% |

## 5. Per-coin contribution in the shared baseline portfolio

Contribution is net PnL in USDT in the shared 10,000 USDT portfolio. Return on cumulative allocated cash is also shown; it is not a standalone equal-capital coin backtest.

| Coin | Trades | Net contribution USDT | Contribution to initial portfolio | Return on cumulative allocated cash | Wins | Losses |
|---|---:|---:|---:|---:|---:|---:|
| BTC | 39 | -31.80 | -0.318% | -0.14% | 10 | 29 |
| TAO | 10 | -645.72 | -6.457% | -10.03% | 1 | 9 |
| FET | 19 | 1569.32 | 15.693% | 14.26% | 7 | 12 |
| RENDER | 2 | -12.88 | -0.129% | -0.92% | 1 | 1 |
| VIRTUAL | 1 | 112.33 | 1.123% | 16.34% | 1 | 0 |
| GRT | 18 | 21.97 | 0.220% | 0.21% | 4 | 14 |
| ETH | 35 | -239.93 | -2.399% | -1.15% | 7 | 28 |
| SOL | 31 | 917.00 | 9.170% | 4.77% | 14 | 17 |
| INJ | 28 | 364.48 | 3.645% | 2.26% | 10 | 18 |
| NEAR | 20 | 39.32 | 0.393% | 0.30% | 4 | 16 |
| APT | 9 | -86.43 | -0.864% | -1.54% | 3 | 6 |
| SEI | 4 | -208.21 | -2.082% | -8.10% | 1 | 3 |
| ZEC | 30 | 2361.47 | 23.615% | 12.13% | 11 | 19 |
| APE | 10 | -452.54 | -4.525% | -7.15% | 2 | 8 |

## 6. Leave-one-coin-out (14 separate shared-portfolio runs)

- Worst result: exclude **ZEC** → 13.76% return; 226 trades; max DD 24.22%.
- Best result: exclude **TAO** → 44.42% return; 246 trades; max DD 20.99%.

| Excluded coin | Trades | Return | Max DD |
|---|---:|---:|---:|
| BTC | 217 | 37.39% | 23.19% |
| TAO | 246 | 44.42% | 20.99% |
| FET | 237 | 21.33% | 22.20% |
| RENDER | 254 | 37.22% | 23.83% |
| VIRTUAL | 255 | 35.98% | 23.83% |
| GRT | 238 | 37.57% | 22.83% |
| ETH | 221 | 39.86% | 22.19% |
| SOL | 225 | 25.77% | 21.96% |
| INJ | 228 | 31.72% | 22.76% |
| NEAR | 236 | 37.22% | 20.97% |
| APT | 247 | 38.42% | 23.02% |
| SEI | 252 | 39.26% | 22.57% |
| ZEC | 226 | 13.76% | 24.22% |
| APE | 246 | 42.10% | 21.29% |

## Interpretation

A is robust to a tested change only when the return remains positive in the full sample, in the second half, and without ZEC/INJ/NEAR. The leave-one-out test checks whether any single coin is indispensable to the portfolio result.
A positive historical result under these finite perturbations is not proof of future profitability or proof against all forms of overfitting. A negative result identifies sensitivity to that specific change.
2026 is partial through the last archived candle. Production scanner unchanged.
