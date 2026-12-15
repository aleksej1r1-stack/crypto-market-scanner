# TASK-025 — Horizon strategies research report

Generated: 2026-12-15 18:26 UTC

## Frozen methodology

- Binance Spot public klines; fixed 15-asset universe: BTC, TAO, FET, RENDER, VIRTUAL, GRT, ETH, SOL, INJ, NEAR, APT, SEI, ACE, ZEC, APE.
- Spot LONG only; no leverage, shorts, stop-losses or trailing stops. One position per asset; maximum 15; target allocation 5% of current equity.
- Initial shared equity 10,000 USDT. Fee 0.10% per side; adverse slippage 5 bps per side, calculated separately.
- Signals only on completed candles; execution at next candle OPEN. Open positions liquidated at final completed candle CLOSE with costs.
- No missing candles filled, no cross-exchange substitutions. Any internal OHLCV gap aborts the run.
- Higher-timeframe filters use only the latest fully completed higher-timeframe candle available at signal close.
- Weekly momentum checks Sunday UTC closes only; 4-week return uses close four completed Sundays earlier; filter is daily SMA200.
- RSI(2) uses Wilder smoothing. Donchian levels exclude the signal candle; exits use the prior 10-bar low. The TASK-025 15m Donchian candidate did not specify an exit band, so the 10-bar low exit from the 1H Donchian 20/10 definition was carried over as the fixed interpretation before the replay.
- Drawdown uses shared portfolio close-to-close liquidation-marked equity. Half periods split each primary evaluation window at its temporal midpoint.

## All eight candidates

| ID | Mode / strategy | Trades | Net return | Max DD | Win rate | First half | Second half | PF | Fees USDT (% capital) | Slippage USDT (% capital) | Verdict |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| SW-DON55 | Donchian 55/20 + daily SMA200 | 109 | 219.97% | 29.08% | 40.37% | 192.50% | 9.39% | 2.32 | 304.40 (3.04%) | 152.20 (1.52%) | PASS — eligible for research review |
| SW-GC50-200 | Golden Cross SMA50/200 | 71 | -18.58% | 59.96% | 25.35% | 28.68% | -36.73% | 0.82 | 78.99 (0.79%) | 39.49 (0.39%) | FAIL — keep mode preparing |
| SW-WMOM4 | Weekly 4-week momentum + daily SMA200 | 180 | 277.12% | 31.85% | 36.11% | 222.03% | 17.11% | 2.03 | 560.42 (5.60%) | 280.22 (2.80%) | PASS — eligible for research review |
| IN-EMA9-21 | 1h EMA9/21 cross + daily SMA200 | 1620 | -28.61% | 28.81% | 24.26% | -13.67% | -17.31% | 0.76 | 1392.86 (13.93%) | 696.43 (6.96%) | FAIL — keep mode preparing |
| IN-DON20-10 | 1h Donchian 20/10 + daily SMA200 | 1186 | -24.26% | 24.51% | 30.86% | -14.60% | -11.31% | 0.77 | 1020.80 (10.21%) | 510.40 (5.10%) | FAIL — keep mode preparing |
| IN-RSI2 | 1h RSI(2) <10/>90 + SMA50 + daily SMA200 | 1006 | -22.69% | 23.36% | 56.76% | -13.86% | -10.26% | 0.69 | 890.39 (8.90%) | 445.19 (4.45%) | FAIL — keep mode preparing |
| SC-EMA9-21 | 15m EMA9/21 cross + completed 1h SMA50 | 5961 | -69.06% | 69.15% | 20.63% | -42.69% | -46.01% | 0.59 | 3599.37 (35.99%) | 1799.68 (18.00%) | FAIL — keep mode preparing |
| SC-DON20-10 | 15m Donchian 20/10 + completed 1h SMA50 | 5418 | -69.16% | 69.89% | 25.42% | -46.18% | -42.70% | 0.62 | 3124.71 (31.25%) | 1562.35 (15.62%) | FAIL — keep mode preparing |

## Separate Swing legacy period (2019-01-01 to 2021-01-01)

| Candidate | Trades | Net return | Max DD | Win rate | First half | Second half | PF | Fees USDT (% capital) | Slippage USDT (% capital) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SW-DON55 | 14 | 24.79% | 12.42% | 64.29% | 4.59% | 19.31% | 7.70 | 17.40 (0.17%) | 8.70 (0.09%) |
| SW-GC50-200 | 9 | 22.03% | 15.70% | 55.56% | 3.50% | 17.90% | 4.47 | 11.22 (0.11%) | 5.61 (0.06%) |
| SW-WMOM4 | 23 | 32.54% | 13.29% | 52.17% | 2.56% | 29.24% | 7.27 | 27.76 (0.28%) | 13.88 (0.14%) |

**Legacy-period interpretation:** the frozen selection rule is applied to the primary 2021–2026 Swing window. The 2019–2021 segment is reported separately and is not pooled with the primary period. None of the three legacy samples reaches the Swing minimum of 30 trades (14, 9 and 23 trades respectively), so none independently validates the Swing selection rule in that legacy segment.

## Data coverage and reproducibility

- Successful HTTP requests: 985. All 45 asset/interval datasets validated as chronological, unique and contiguous; no synthetic gap filling.
- Exact row counts, first/last candle timestamps and SHA-256 hashes for every downloaded asset/timeframe are recorded in the JSON summary.
- Fees and slippage are also reported as percentages of initial 10,000 USDT in the JSON; for scalping this makes turnover costs explicit.
- PASS means only that the frozen numeric selection rule was met on this historical sample. It is not production approval or a profitability guarantee.
- Data listing history differs by asset; each dataset's first available candle is recorded. Assets with shorter history naturally produce fewer signals; none are silently substituted.

## Mode decision

- **Swing:** numeric rule passed by SW-DON55, SW-WMOM4; keep research-only pending independent review.
- **Intraday:** no candidate passed the frozen rule; mode remains «готується».
- **Scalping:** no candidate passed the frozen rule; mode remains «готується».

No parameters were tuned after seeing results. All eight candidate definitions and the acceptance rule were taken from TASK-025 before the data run.
