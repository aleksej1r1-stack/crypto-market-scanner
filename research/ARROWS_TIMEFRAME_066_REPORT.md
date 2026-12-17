# TASK-066 — Strategy arrows only on native timeframe

## Scope
Show strategy arrows only on the strategy's designated chart interval:
- Medium-term (`classic_4h`): `4h`
- Swing: `1d`
- Scalping: `30m`
- All other intervals (including `2h`): no strategy arrows.

## Root cause
The existing `buildStrategySignalMarkers(coin,candles,interval)` accepted an interval argument but never used it. Strategy-specific chart loaders still allowed the user to request other chart intervals and built the active strategy's markers on those candles. The marker application layer also trusted any previously built marker array without rechecking the loaded interval. Thus signals leaked onto 2h and other non-native intervals.

## Fix
- Added one explicit strategy-to-timeframe map and a shared exact-match predicate.
- The marker builder returns no events unless the active strategy and chart interval match.
- The final marker application layer independently blocks and clears stale/cached markers and signal details on a mismatched interval.
- Kept the existing strategy signal payloads, signal event mapping, marker shape/size/colors, user visibility toggle, history loader and chart modes.
- Updated the real-data marker regression harness to pass actual timeframe strings.
- Added a real-fixture regression test that requires Medium-term 4h, Swing 1d and Scalping 30m markers and zero markers on 2h.

## Verification
- Pending GitHub Actions run and result.
- 4h/2h source-level and real-fixture checks are included in `tests/test_task066_strategy_timeframe_arrows.py`.
- Full browser rendering / physical Android verification: pending; do not claim until actually completed.
- Tested commit and Actions run ID: pending.

## Protected behavior audit
- No strategy calculations, thresholds, entry/exit rules or server JSON payloads changed.
- No workflow files changed.
- One inline script retained.
- Existing history loading and signal visibility toggle retained.
- PR to main; do not merge without owner approval.
