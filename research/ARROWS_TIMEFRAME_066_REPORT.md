# TASK-066 — Strategy arrows only on native timeframe

## Scope
Show strategy arrows only on the strategy's designated chart interval:
- Medium-term (`classic_4h`): `4h`
- Swing: `1d`
- Scalping: `30m`
- All other intervals (including `2h`): no strategy arrows.

## Root cause
The existing `buildStrategySignalMarkers(coin,candles,interval)` accepted an interval argument but never used it. Strategy-specific chart loaders still allowed the user to request other chart intervals and built the active strategy's markers on those candles. The marker application layer also trusted any previously built marker array without rechecking the loaded interval. This allowed signals to leak onto 2h and other non-native intervals.
The Medium-term chart also had its first marker build before the loader recorded the final `chartLoadedInterval`; the fix now explicitly rebuilds after the chart's coin and interval are confirmed. The existing refresh path still rebuilds markers when scanner data arrives later. The real-data fixture confirms that Medium-term has events available on 4h; the separate visibility toggle remains respected.

## Fix
- Added one explicit strategy-to-timeframe mapping and a shared exact-match predicate.
- The marker builder returns no events unless the active strategy and chart interval match.
- The final marker application layer independently blocks and clears stale/cached markers and signal details on a mismatched interval.
- Rebuild markers after each chart loader confirms the loaded coin and interval.
- Kept the existing strategy signal payloads, signal event mapping, marker shape/size/colors, user visibility toggle, history loader and chart modes.
- Updated the real-data marker regression harness to pass actual timeframe strings.
- Added real-fixture checks: Medium-term 4h = 30 sample markers; Swing 1d = 30; Scalping 30m = 6; each strategy returns zero markers on the tested non-native intervals, including 2h.

## Verification
- GitHub Actions **Scanner tests: SUCCESS**, run **50161691278** (run #450).
- **372 tests passed**.
- Dashboard JavaScript syntax, Cloudflare Worker syntax, 132 DOM IDs and workflow YAML validation passed.
- CI-tested code commit: `03e25ae5b8695089b4e0454af2a5634edb2f5bbe`.
- The real-fixture test verifies 4h marker availability and 2h suppression. It is not a real browser canvas render or a physical Android test; those visual checks remain pending and are not claimed.

## Protected behavior audit
- No strategy calculations, thresholds, entry/exit rules or server JSON payloads changed.
- No workflow files changed.
- One inline script retained.
- Existing history loading and signal visibility toggle retained.
- PR **#121** remains open and unmerged.
