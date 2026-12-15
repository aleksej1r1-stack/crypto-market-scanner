# TASK-028 — Intraday round 2 research report

## Verdict

**No candidate passed the frozen selection rule. Intraday remains “готується”.** No candidate is eligible for the independent TASK-026-style validation stage, and no Intraday strategy is enabled in production.

## Test setup

- Venue: Binance Spot; long-only, no leverage.
- Universe: 15 requested assets — BTC, TAO, FET, RENDER, VIRTUAL, GRT, ETH, SOL, INJ, NEAR, APT, SEI, ACE, ZEC, APE.
- Timeframe: 1H; requested window: 730 days, 2024-12-15 18:58 UTC through 2026-12-15 18:58 UTC.
- Coverage: all 15 assets returned sufficient data. Fourteen assets have 17,519 closed hourly candles; VIRTUAL has 14,716 candles because its pair has a shorter listing history. Daily data: 990 bars for fourteen assets and 614 for VIRTUAL.
- Fee: 0.1% per side. Slippage: 5 bps per side.
- Position sizing: 5% of portfolio equity per entry, shared cash, pro-rata scaling when simultaneous entries exceed available cash; maximum 15 concurrent positions, one per asset.
- Signal is evaluated only on a closed hourly candle; entry/exit fills at the next hourly candle open. Remaining positions are liquidated at the final close.
- The daily SMA200 filter uses the previous completed UTC daily candle only; no same-day daily close is used ahead of time.
- No stop-loss, trailing stop, leverage, short positions, or parameter optimization.

## Frozen candidates and results

| Candidate | Net return | Max drawdown | Trades | Win rate | Profit factor | First half | Second half | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| MA20/50 reclaim + RSI14 45–65 | -24.13% | 26.68% | 650 | 25.08% | 0.654 | -7.66% | -17.84% | FAIL |
| Supertrend(10,3) | -19.89% | 21.60% | 862 | 30.16% | 0.798 | -12.94% | -7.99% | FAIL |
| Donchian 55/20 (1H) | -13.32% | 18.04% | 570 | 31.75% | 0.830 | -2.19% | -11.38% | FAIL |
| Volume breakout 20H | -6.14% | 12.74% | 960 | 30.31% | 0.922 | -6.21% | +0.07% | FAIL |

## Frozen selection rule

A candidate passes only if all conditions hold simultaneously:

1. Net return is positive in both halves of the test window.
2. Maximum drawdown is below 35%.
3. Profit factor is above 1.1.
4. At least 50 completed trades.

All four candidates had more than 50 trades and drawdown below 35%. None passed the profitability requirements: the first three were negative in both halves and had PF below 1.1. Volume breakout was negative in the first half, barely positive in the second (+0.07%), and also had PF below 1.1.

## TASK-024 control comparison

The MA20/50 reclaim candidate is the control for the already-investigated 1H MA reclaim approach, not a newly discovered strategy. Its TASK-028 implementation includes the specified RSI14 45–65 filter. The measured result here is -24.13%; the earlier TASK-024 context records -25.38%. These figures are not numerically identical, so this report does not claim an exact reproduction or present the control as a new strategy. The rule family is already known to be weak and fails the current gate.

## Data coverage

| Asset | Binance Spot pair | Closed 1H candles | 1D candles | Status |
|---|---|---:|---:|---|
| BTC | BTCUSDT | 17,519 | 990 | OK |
| TAO | TAOUSDT | 17,519 | 979 | OK |
| FET | FETUSDT | 17,519 | 990 | OK |
| RENDER | RENDERUSDT | 17,519 | 873 | OK |
| VIRTUAL | VIRTUALUSDT | 14,716 | 614 | OK — shorter listing history |
| GRT | GRTUSDT | 17,519 | 990 | OK |
| ETH | ETHUSDT | 17,519 | 990 | OK |
| SOL | SOLUSDT | 17,519 | 990 | OK |
| INJ | INJUSDT | 17,519 | 990 | OK |
| NEAR | NEARUSDT | 17,519 | 990 | OK |
| APT | APTUSDT | 17,519 | 990 | OK |
| SEI | SEIUSDT | 17,519 | 990 | OK |
| ACE | ACEUSDT | 17,519 | 990 | OK |
| ZEC | ZECUSDT | 17,519 | 990 | OK |
| APE | APEUSDT | 17,519 | 990 | OK |

## Reproducibility

- Runner: `research/intraday_round2.py`.
- Temporary workflow: `.github/workflows/task028-intraday-round2.yml`; it ran only on pushes to `research/intraday-round2` and is deleted in this same PR.
- Authoritative research workflow run: [49621274985](https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49621274985) — SUCCESS.
- Tested research-runner commit: `f4aac067d00737a657a9ed362459acf91e0b2a40`.
- The workflow uploaded `results.json` and `report.md` as the `task028-intraday-round2-results` artifact.
- PR CI run: [49621774336](https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49621774336) — SUCCESS; 241 repository tests passed, including 5 TASK-028 contract tests.
- Preliminary runs before the final closed-hour-candle correction are superseded and are not used for this report.

## Conclusion

No Intraday candidate qualifies. Keep Intraday disabled and marked “готується”. Do not tune the thresholds after seeing these results. Any future search should be a separately scoped task with new rules frozen before testing. These are historical backtest results, not live performance or a promise of future returns.
