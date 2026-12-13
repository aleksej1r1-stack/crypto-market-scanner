# Variant A — out-of-sample Binance Spot test (2019-01-01 to 2021-12-13)

## Frozen strategy and execution

- Rules were not changed or optimized for this period.
- The already-confirmed 2022-2026 baseline was not re-run.
- Entry: 4H MA20 > MA50, previous close below previous MA20, signal close above signal MA20, RSI(14) 45-65 inclusive.
- Daily filter: latest completed UTC daily close > SMA200 and SMA200 > its value 30 completed daily candles earlier.
- Exit: reverse MA20/MA50 cross down only. No RSI>80, stop, trailing stop, BTC filter or volume.
- Entry fill: next 4H open; 10 bps fee per side; shared 10,000 USDT; 5% current-equity target position; pro-rata scaling for simultaneous entries.

## Binance history coverage

| Coin | Included | Historical symbol | First 4H candle UTC | Binance Spot first trading date | 4H rows | 1D rows | Reason |
|---|---|---|---|---|---:|---:|---|
| BTC | Yes | BTCUSDT | 2018-01-01T00:00:00Z | Not established here | 8750 | 1443 | Included: cached Binance Spot 4H and daily history available. |
| TAO | No | TAOUSDT | — | 2024-04-11 | 0 | 0 | No trading during the OOS period; Binance Spot listing began 2024-04-11. |
| FET | Yes | FETUSDT | 2019-02-28T08:00:00Z | Not established here | 6221 | 1020 | Included: cached Binance Spot 4H and daily history available. |
| RENDER | Yes | RNDRUSDT | 2021-11-27T08:00:00Z | 2021-11-27 | 100 | 17 | Included as historical RNDRUSDT (same asset, 1:1 swap/rebrand to RENDER in 2024). Daily history is too short for the frozen SMA200+30d-slope filter, so it generates no eligible entries. |
| VIRTUAL | No | VIRTUALUSDT | — | 2025-04-11 | 0 | 0 | No trading during the OOS period; Binance Spot listing began 2025-04-11. |
| GRT | Yes | GRTUSDT | 2020-12-17T20:00:00Z | Not established here | 2275 | 362 | Included: cached Binance Spot 4H and daily history available. |
| ETH | Yes | ETHUSDT | 2018-01-01T00:00:00Z | Not established here | 8750 | 1443 | Included: cached Binance Spot 4H and daily history available. |
| SOL | Yes | SOLUSDT | 2020-08-11T04:00:00Z | Not established here | 3047 | 490 | Included: cached Binance Spot 4H and daily history available. |
| INJ | Yes | INJUSDT | 2020-10-21T04:00:00Z | Not established here | 2621 | 419 | Included: cached Binance Spot 4H and daily history available. |
| NEAR | Yes | NEARUSDT | 2020-10-14T04:00:00Z | Not established here | 2663 | 426 | Included: cached Binance Spot 4H and daily history available. |
| APT | No | APTUSDT | — | 2022-10-19 | 0 | 0 | No trading during the OOS period; Binance Spot listing began 2022-10-19. |
| SEI | No | SEIUSDT | — | 2023-08-15 | 0 | 0 | No trading during the OOS period; Binance Spot listing began 2023-08-15. |
| ZEC | Yes | ZECUSDT | 2019-03-21T04:00:00Z | Not established here | 6097 | 999 | Included: cached Binance Spot 4H and daily history available. |
| APE | No | APEUSDT | — | 2022-03-17 | 0 | 0 | No trading during the OOS period; Binance Spot listing began 2022-03-17. |

Included assets: BTC, FET, RENDER, GRT, ETH, SOL, INJ, NEAR, ZEC.
Excluded because Binance Spot trading had not begun by the OOS period: TAO, VIRTUAL, APT, SEI, APE.
- RENDER history is correctly mapped from RNDRUSDT (Binance Spot RNDR listing: 2021-11-27; 1 RNDR = 1 RENDER on 2024-07-26). It is included but has insufficient daily history for the SMA200 plus 30-day slope entry filter, so it has no eligible trades.
- Official Binance listing references: APE: https://www.binance.com/en/support/announcement/detail/089704e00ad1473dac72bf7bb9a5ce89; APT: https://www.binance.com/en/support/announcement/detail/1139c7e87dd84664abb62f73c5e1dea2; SEI: https://www.binance.com/en/support/announcement/detail/fe281e1fa6e7493788969242995ba04a; TAO: https://www.binance.com/en/support/announcement/detail/dd856efc9c1a4a209eb48992e190e4d6; VIRTUAL: https://www.binance.com/en-AU/support/announcement/detail/2216f0665d9542f69b2957933ad551d4; RENDER_RNDR: https://www.binance.com/en/support/announcement/detail/75041025aefd416596f12fbdb90b3521; RENDER_SWAP: https://www.binance.com/en/support/announcement/detail/7aa2bb48ab194bb9aebbc3f72b5819ed

## Aggregate results

| Scenario | Trades | Win rate | Ending USDT | Return | Max DD | Fees USDT |
|---|---:|---:|---:|---:|---:|---:|
| 2019-01-01 to 2021-12-13, 0 bps slippage | 115 | 39.13% | 13970.90 | 39.71% | 8.52% | 137.87 |
| Same period, 5 bps slippage per side | 115 | 39.13% | 13886.97 | 38.87% | 8.57% | 137.37 |

## Independent calendar-year results (each starts with 10,000 USDT)

| Year | Trades | Win rate | Ending USDT | Return | Max DD | Fees USDT |
|---|---:|---:|---:|---:|---:|---:|
| 2019 | 11 | 27.27% | 10024.82 | 0.25% | 3.80% | 11.10 |
| 2020 | 39 | 38.46% | 10187.76 | 1.88% | 8.52% | 39.41 |
| 2021 | 66 | 42.42% | 13580.64 | 35.81% | 7.43% | 85.76 |

## Per-coin contribution (shared portfolio)

| Coin | Trades | Net contribution USDT |
|---|---:|---:|
| BTC | 31 | 334.27 |
| FET | 21 | 733.34 |
| RENDER | 0 | 0.00 |
| GRT | 0 | 0.00 |
| ETH | 30 | 603.31 |
| SOL | 9 | 1461.34 |
| INJ | 1 | -75.72 |
| NEAR | 6 | 342.44 |
| ZEC | 17 | 571.93 |

## Concentration checks

- Without ZEC: 98 trades; return 33.19%.
- Top three by realized net PnL: SOL, FET, ETH.
- Without those three: 55 trades; return 11.25%.

## Data handling and limitations

- Cached 4H and daily candles for BTC, FET, GRT, ETH, SOL, INJ, NEAR and ZEC were reused without re-downloading.
- Only missing historical RNDRUSDT candles were fetched to correct the ticker migration.
- Requests were sequential with pauses; HTTP 429 stops the run immediately without retry.
- No parameters were fitted to 2019-2021. Production scanner was not modified.
