# 4H v2 — controlled experiment protocol

**Status:** research protocol; no production changes authorized  
**Branch:** `research/4h-v2-experiments`  
**Control:** audited 4H v1 replay and shared-capital portfolio report  
**Market/data:** Binance Spot only; 15-asset universe

## 1. Purpose

Test whether a small number of predeclared rule changes improve the audited v1 baseline. Change one factor at a time. Do not select rules based on the best-performing single coin, and do not silently change the universe, data source, fees, execution model, or portfolio accounting.

This document defines experiments, not a production strategy or investment recommendation.

## 2. Frozen control: v1

Keep the audited v1 signal logic unchanged:

- Timeframe: 4H.
- Entry, on a completed 4H candle: SMA20 crosses above SMA50 (previous SMA20 at/below SMA50, current SMA20 above SMA50), close above SMA50, Wilder RSI(14) from 50 through 70 inclusive.
- Exit, on a completed 4H candle: SMA20 crosses below SMA50 or Wilder RSI(14) > 80.
- Long-only Binance Spot; no leverage.
- Signal is actionable only after candle close; fill at next 4H candle open.
- Fees: 10 bps each side.
- Slippage scenarios: 0, 2, and 5 bps each side.
- Universe: BTC, TAO, FET, RENDER, VIRTUAL, GRT, ETH, SOL, INJ, NEAR, APT, SEI, ACE, ZEC, APE.
- Portfolio comparison: shared 10,000 USDT starting equity and 5% target notional per new position, with the same simultaneous-signal pro-rata cash allocation rules as the audited v1 portfolio replay. This is a fixed research comparison setting, not a recommended allocation or risk limit.
- Preserve the exact date range and per-symbol Binance listing coverage of the audited input datasets. Report missing or incomplete data; do not substitute another exchange.

The audited baseline report is `research/PORTFOLIO_V1_SHARED_CAPITAL_REPORT.md` on `research/4h-v1-audit`.

## 3. Experiment A — daily trend filter only

**Single change:** add a daily trend condition to the v1 entry. No ATR stop or other new exit is active in this experiment.

- Compute SMA200 from daily Binance Spot closes for the same symbol.
- At a 4H entry signal close, require the most recently completed daily close to be strictly above its daily SMA200.
- The daily candle must have fully closed by the timestamp at which the 4H signal is evaluated. Never use the still-forming daily candle or any future daily value.
- Keep all v1 entry conditions and both v1 exits unchanged.
- Do not use BTC's daily MA200 as a market-wide filter; this is a per-asset filter.

Compare Experiment A with v1 on identical assets, timestamps, fees, slippage, fills, and portfolio accounting. Report how many entry signals the filter removes per asset and in total.

## 4. Experiment B — initial ATR stop only

Run this as a separate experiment against v1, without the daily MA200 filter.

- Calculate Wilder ATR(14) on 4H OHLC data.
- Use only ATR from the completed 4H signal candle that generated the entry.
- At the next 4H open, enter as in v1 and set a fixed initial stop at entry fill minus 2.0 × that known ATR.
- The stop is not trailed or widened. No take-profit is added.
- Evaluate the stop from the first candle after entry, including the entry-fill candle.
- If the candle opens below the stop, fill at the candle open (then apply adverse slippage); otherwise, if its low reaches the stop, fill at the stop (then apply adverse slippage).
- A stop hit takes precedence over a v1 signal exit within the same candle. This is the conservative ordering.
- If no stop is hit, the v1 signal exit remains active and fills at the next candle open.
- If the stop and a signal are both observable on the same completed candle, the stop exit is recorded; do not also schedule a signal exit.

Predeclared sensitivity variant: repeat the same experiment with 3.0 × ATR. Do not search a dense range of multipliers or choose a multiplier separately for each coin.

## 5. Experiment C — combined filter and stop

Only after A and B have been independently implemented, tested, and reported, run the combination:

- Daily SMA200 filter from A.
- Initial 2.0 × ATR stop from B.
- All other rules and assumptions remain frozen.

The 3.0 × ATR combination may be reported as a separately labeled sensitivity, not silently substituted for the primary combination.

## 6. ATR trailing exit — later experiment

Do not combine a trailing stop with Experiments A–C. Design and test it separately after the initial-stop experiments. Its update timing, whether it can only tighten, and gap/intrabar fill rules must be specified before coding or inspecting its results.

## 7. Data integrity and anti-look-ahead requirements

- Binance Spot only. No cross-exchange substitutions.
- Validate timestamps, duplicate rows, monotonic ordering, candle intervals, OHLC consistency, missing intervals, and actual listing start for every symbol and timeframe.
- Daily candles must be aligned to UTC and joined to 4H bars strictly point-in-time.
- Indicator warm-up must be complete before a signal is eligible.
- Include automated tests proving that changing future candles cannot change earlier signals or earlier daily-filter values.
- Test boundary cases: daily candle not yet closed, exact MA200 equality, stop gap-through, stop touch, and simultaneous stop/signal exit.
- Preserve raw datasets, SHA-256 hashes, configuration, trade ledgers, equity curves, code revision, and run metadata.

## 8. Reporting and acceptance criteria

For every experiment, report:

- Per asset: trade count, win rate, gross and net return, maximum drawdown, profit factor, expectancy, average win/loss, and fees.
- Portfolio: ending equity, total net return, maximum drawdown, win rate, profit factor, fees, skipped/scaled entries, maximum concurrent positions, and equity curve.
- Entry signals removed by the daily filter and stop-exit counts by asset.
- Slippage sensitivity at 0/2/5 bps per side.
- Buy-and-hold comparison with matching dates, fee assumptions, and portfolio construction.
- Bull, bear, and sideways period breakdowns using classifications defined without future information.
- Chronological in-sample, validation, and out-of-sample results, plus walk-forward checks. Do not randomly shuffle time-series data.

A change is not accepted merely because total return improves. Examine drawdown, trade count, profit factor, expectancy, regime stability, per-asset dispersion, and out-of-sample behavior. If results are mixed, unstable, or dependent on one outlier asset, record the experiment as inconclusive or failed.

## 9. Scope boundary

All work stays on this research branch. Do not modify production scanner logic, dashboard presentation, Telegram alerts, GitHub Pages deployment, or live signal generation. Do not merge this branch into production as part of these experiments.

## 10. References

- Control strategy and audit: `STRATEGY_4H_BASELINE_AND_BACKTEST.md` on `research/4h-v1-audit`.
- Shared-capital control report: `research/PORTFOLIO_V1_SHARED_CAPITAL_REPORT.md` on `research/4h-v1-audit`.
- Audited v1 implementation: `research/backtest_v1.py` on `research/4h-v1-audit`.
- Shared-capital simulator: `research/portfolio_backtest.py` on `research/4h-v1-audit`.
