# TASK-074 — Strategy chart loading and complete signal arrows

Date: 2026-12-18
Branch: `fix/strategy-chart-load-arrows-074`
Base: `main`

## User scope
- Medium-term: 4h chart loads quickly and shows LONG/EXIT/HOLD markers automatically.
- Swing: 1d history displays the available three-year signal history without breaking current behavior.
- Scalping: 30m chart loads and shows markers for BTC, ETH and SOL.
- Binance Spot candle source and signal-to-candle mapping must remain explicit.
- No strategy calculations, thresholds, signal generation, JSON contract, unrelated UI, or workflow files changed.
- Exactly one inline application script; PR is not merged.

## Root causes confirmed from the current source
1. `fetchBinanceChartHistory()` waited for all historical candle pages back to the earliest published signal timestamp before returning the first chart dataset. For 30m Scalping this could mean dozens of extra Binance requests before the chart could render; 4h Medium-term also waited for historical pages. The browser's chart startup was therefore coupled to a full signal-history backfill.
2. The historical backfill was issued in six-request groups inside the initial fetch, so a single slow or rate-limited Binance response delayed the entire chart startup.
3. `ensureChartHistoryForSignals()` then fetched older history one 1,000-candle page at a time, despite the independent six-request batch approach already being used in the initial fetch.
4. The backfill set the shared `state.chartHistoryLoading` flag but its `finally` block did not clear that flag. This could prevent the ordinary scroll-back history loader from running after automatic signal-history backfill completed.

## Changes in this PR
- Initial chart startup requests only the latest 1,000 closed candles from Binance Spot `data-api.binance.vision/api/v3/klines`, with the existing freshness guard retained.
- The chart can render at the latest candles without waiting for the oldest signal event.
- Older signal candles are fetched after chart startup in bounded batches of up to six Binance pages, then merged into the existing candle series.
- The current visible logical range is preserved while older candles are prepended; indicator series and real signal markers are rebuilt from the merged history.
- The backfill always releases the shared history-loading flag, so normal scroll history loading remains available.
- The strategy signal mapping, native intervals (4h / 1d / 30m), Scalping BTC/ETH/SOL universe, and three-year history boundary remain unchanged.

## Signal/candle correspondence
The existing marker builder remains the source of displayed markers. It normalizes the published event timestamp, finds the latest Binance candle open time not later than that timestamp, and places the marker on that exact candle. No synthetic LONG or EXIT events are created; HOLD remains derived from the published current strategy state. The strategy engines append `signal_history` entries for actual LONG/EXIT transitions; HOLD is the current position state, not a separate historical event on every candle. Therefore a small number of Swing arrows can be the genuine event count under the unchanged strategy rules, rather than missing HOLD markers. The deployed `scanner-data.json` was not available through the repository interface in this check, so I do not invent numeric marker counts. Automated regression tests assert the timestamp-to-candle mapping path and Binance endpoint contract.

## Verification
- GitHub Actions **Scanner tests: SUCCESS**, run ID `50244777563`, on final code/test commit `3b7851b7b585290ab754692fdc3446a053918ee0`.
- The workflow ran **401 tests** (`Ran 401 tests in 0.530s`, `OK`) and completed its dashboard JavaScript validation successfully.
- Earlier CI attempts exposed outdated regression expectations from TASK-060/062/067/072 and one malformed new test parser; these were corrected. The final run above is the successful run, not the earlier failures.
- Physical Android phone/browser test: not performed in this environment. No claim of on-device verification is made.
- Live visual inspection of every BTC/ETH/SOL and Swing history marker against a running exchange response: not performed in this environment; automated checks cover the code path, not every live event.

## Protected scope
No strategy calculation module, scanner output contract, workflow file, or unrelated site UI is modified. One inline application script is retained.
