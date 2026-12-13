# Variant A — out-of-sample Binance Spot test (2019-01-01 to 2021-12-13)

## Frozen strategy and execution

- Rules were not changed or optimized for this period.
- The already-confirmed 2022-2026 baseline was not re-run.
- Entry: 4H MA20 > MA50, previous close below previous MA20, signal close above signal MA20, RSI(14) 45-65 inclusive.
- Daily filter: latest completed UTC daily close > SMA200 and SMA200 > its value 30 completed daily candles earlier.
- Exit: reverse MA20/MA50 cross down only. No RSI>80, stop, trailing stop, BTC filter or volume.
- Entry fill: next 4H open; 10 bps fee per side; shared 10,000 USDT; 5% current-equity target position; pro-rata scaling for simultaneous entries.

## Binance history coverage

| Coin | Included | First available 4H candle UTC | 4H rows | 1D rows | Reason |
|---|---|---|---:|---:|---|
| BTC | Yes | 2018-01-01T00:00:00Z | 8750 | 1443 | Included: cached Binance Spot 4H history is available. |
| TAO | No | Unknown | 0 | 0 | No 4H candles returned in the completed 2018-2021 Binance request; first listing date is not available in the cached kline data. |
| FET | Yes | 2019-02-28T08:00:00Z | 6221 | 1020 | Included: cached Binance Spot 4H history is available. |
| RENDER | No | Unknown | 0 | 0 | No 4H candles returned in the completed 2018-2021 Binance request; first listing date is not available in the cached kline data. |
| VIRTUAL | No | Unknown | 0 | 0 | No 4H candles returned in the completed 2018-2021 Binance request; first listing date is not available in the cached kline data. |
| GRT | Yes | 2020-12-17T20:00:00Z | 2275 | 362 | Included: cached Binance Spot 4H history is available. |
| ETH | Yes | 2018-01-01T00:00:00Z | 8750 | 1443 | Included: cached Binance Spot 4H history is available. |
| SOL | Yes | 2020-08-11T04:00:00Z | 3047 | 490 | Included: cached Binance Spot 4H history is available. |
| INJ | Yes | 2020-10-21T04:00:00Z | 2621 | 419 | Included: cached Binance Spot 4H history is available. |
| NEAR | Yes | 2020-10-14T04:00:00Z | 2663 | 426 | Included: cached Binance Spot 4H history is available. |
| APT | No | Unknown | 0 | 0 | No 4H candles returned in the completed 2018-2021 Binance request; first listing date is not available in the cached kline data. |
| SEI | No | Unknown | 0 | 0 | No 4H candles returned in the completed 2018-2021 Binance request; first listing date is not available in the cached kline data. |
| ZEC | Yes | 2019-03-21T04:00:00Z | 6097 | 999 | Included: cached Binance Spot 4H history is available. |
| APE | No | Unknown | 0 | 0 | No 4H candles returned in the completed 2018-2021 Binance request; first listing date is not available in the cached kline data. |

Included assets: BTC, FET, GRT, ETH, SOL, INJ, NEAR, ZEC.
Excluded for unavailable 4H history: TAO, RENDER, VIRTUAL, APT, SEI, APE.
For excluded assets the exact first exchange listing date was not available in the cached kline data; no date is guessed.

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

- Cached 4H candles from the previous completed download were reused. No 4H data was downloaded again.
- Daily candles were fetched only because the failed run had not persisted its daily data.
- All requests were sequential with pauses; HTTP 429 would stop the run immediately without retry.
- No parameters were fitted to 2019-2021. Production scanner was not modified.
