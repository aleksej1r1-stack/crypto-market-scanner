# TASK-073 — Automatic strategy signal history backfill

## Scope
- Automatically load the Binance candles needed to display real LONG/EXIT/HOLD events when those events predate the recent chart window.
- Preserve native intervals: Medium-term 4h, Swing 1d, Scalping 30m.
- Preserve the Scalping universe: BTC, ETH, SOL only.
- Do not change strategy calculations, thresholds, signal generation, scanner JSON contract, or workflows.
- Keep exactly one inline script.

## Root cause
The chart marker builder reads each selected coin's published `signal_history`, but the initial chart request only fetched 1,000 recent candles for 4h/1d and 3,600 candles for 30m. Real events older than the first loaded candle could not be mapped to a chart candle, so the marker builder correctly omitted them. This explains a current-looking chart with no historical strategy arrows.

## Changes
- Determine the earliest real signal timestamp for the selected strategy, coin, and native interval.
- During chart startup, fetch older Binance candle pages from that timestamp through the initial recent window, using bounded batches of six requests.
- If scanner data arrives after chart startup, automatically fetch the missing candle range, prepend it, preserve the visible viewport, update indicators, and rebuild markers.
- The chart remains positioned at the latest candles; older loaded history and corresponding real markers are available by scrolling backward.
- No synthetic signal markers are generated. Existing `signal_history` and the existing HOLD handling remain the only marker sources.
- Add regression tests for backfill behavior, generic per-coin marker lookup across the configured 15-coin universe, and the unchanged BTC/ETH/SOL-only Scalping universe.

## Verification
- First GitHub Actions run 50228202489 failed because two legacy test cases still expected the old chart-fetch function signature. The dashboard JavaScript syntax check passed. Those tests were updated for the new signal-history argument; the follow-up run 50228337279 completed with SUCCESS on code/test head 687bd13ee8960d0a783f4481647ba5982448f4dd. It ran 395 tests and validated dashboard JavaScript, the Cloudflare Worker, 128 DOM IDs, and workflow YAML.
- Code-level universe coverage: all 15 configured coins are included in regression assertions; Scalping is asserted to remain BTC/ETH/SOL.
- Physical Android browser/device verification: not performed in this environment.
- Live visual verification of all 15 coins: not performed; Actions tests validate the generic code path and universe configuration, not exchange responses for every coin.

## Protected behavior
No strategy calculation module, scanner signal calculation, scanner JSON contract, or workflow file is modified.
