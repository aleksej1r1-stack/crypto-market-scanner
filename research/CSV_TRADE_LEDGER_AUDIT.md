# 4H v1 CSV Trade Ledger Audit

Date: 2026-12-12 UTC

## Scope

Audited the user-provided `bektest-3-roky-uhody.csv` against the raw Binance Spot 4H OHLCV datasets and per-symbol trade ledgers from GitHub Actions artifact `16642551789` (run `49034815343`). This is a research-only audit. No production scanner code or signals were changed.

## File integrity and reconciliation

- Uploaded CSV: 727 rows, 15 assets, 14 columns.
- No null values.
- No full duplicate rows.
- No duplicate (asset, entry_timestamp, exit_timestamp) trade keys.
- All timestamps are ordered; no trade has exit before entry.
- Uploaded CSV has exactly 727 rows, matching the combined artifact trade ledgers.
- After sorting by asset and entry timestamp, every field in the uploaded CSV matches the corresponding artifact ledger exactly, including timestamps, prices, quantity, exit reason, gross PnL, fees, net PnL, return_pct and bars_held.

## Independent OHLCV signal/fill audit

For each of the 15 assets, the audit loaded the raw 4H OHLCV CSV from the same artifact and independently recalculated the strategy inputs:
- SMA(20) and SMA(50), using the documented rolling running-sum method;
- Wilder RSI(14), including its initial average-gain/loss seed;
- entry condition: previous SMA20 <= SMA50, current SMA20 > SMA50, close > SMA50, RSI between 50 and 70 inclusive;
- exit condition: bearish SMA20/SMA50 crossover or RSI > 80.

For each trade:
- Entry signal was checked on the candle immediately preceding the recorded entry fill timestamp.
- Exit signal was checked on the candle immediately preceding the recorded exit fill timestamp.
- Recorded raw entry/exit prices were checked against the next candle open.
- DATA_END trades were checked against the final candle close.

Results:
- Entry records passing the entry rule: 727 / 727.
- Signal-based exits passing the exit rule: 724 / 724.
- Next-open raw entry prices matching OHLCV: 727 / 727.
- Next-open raw exit prices matching OHLCV: 724 / 724.
- Forced DATA_END liquidations matching the final close: 3 / 3.
- Unexplained mismatches: 0.

### Floating-point boundary note

A first vectorized pandas rolling-mean cross-check flagged one ACE entry. Inspection showed the difference was only floating-point summation order around a mathematically equal prior SMA20/SMA50 value (difference approximately 2.2e-15). Recalculating with the exact running-sum convention used by the strategy implementation confirmed the crossover and the trade. This is a numerical boundary case, not a missing or invalid trade. Future implementations should define a consistent numerical convention or a small comparison tolerance.

## Conclusions

1. The uploaded CSV is an exact copy of the trade ledgers produced by the audited research run.
2. All 727 entries and all 724 signal exits are consistent with the documented v1 rules when checked against the artifact's raw Binance 4H candles.
3. All recorded fills match the expected next-candle open; the three final liquidations match the final close.
4. This verifies internal consistency of this specific 727-trade run. It does not independently prove the correctness of Binance as an external data source, nor explain the earlier user-reported 460-trade result.
5. The 460-versus-727 discrepancy remains unresolved because the original 460-trade script, exact parameters, raw data snapshot or trade ledger have not been located. Do not optimize the strategy until that earlier result is recovered or formally marked unreproducible.

## Reproduction references

- Research workflow run: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49034815343
- Trade artifact: `research-4h-v1-binance-only` (artifact ID `16642551789`)
- Backtest implementation: `research/backtest_v1.py` on branch `research/4h-v1-audit`
- Raw datasets and per-asset ledgers are contained in the artifact ZIP.


## Follow-up: search for the historical 460-trade source (2026-12-13)

- Reviewed repository commit history through 2026-12-05, relevant 4H signal commits, and available Actions artifacts.
- Downloaded Actions artifact `crypto-report` ID `15950264193` (created 2026-12-05 20:08 UTC). It contains only a market brief `report.md` and 249 recent 4H candles per asset; it is not a three-year backtest, trade ledger, or strategy configuration.
- Reviewed commits `946accfe` and `bb0de8a`. They document browser-local signal history, with TP/SL checked against current price while the page is open and without fees, slippage, or order execution. This is explicitly not an exchange backtest.
- No original 460-trade ledger, complete backtest script, configuration, or matching workflow artifact was found in the repository history inspected.

Conclusion: the source of the earlier 460-trade result remains unavailable and unreproducible from the inspected repository material. This does not prove that no external/local calculation existed. The 727-trade replay remains the only currently reproducible v1 ledger available in this repository. No strategy optimization should begin until the 460-trade source is recovered or formally retired as unverified.
