# TASK-072 — Strategy chart startup, latest candles and automatic arrows

Date: 2026-12-18
Branch: `fix/task072-strategy-chart-startup`
Base: `main`
PR: [#128](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/128) — open, not merged.

## Scope delivered
- Selecting Medium-term, Swing or Scalping applies its native chart interval and reloads the chart: 4h, 1d and 30m.
- Selecting a strategy forces the strategy-signal overlay on, even if an old local preference had saved it as off. The user may still toggle the overlay manually afterward.
- Removed the separate historical-signal hint, its “Показати стрілку” button and the associated jump handler. Markers are shown directly on the chart.
- Initial 4h/1d candle fetch now explicitly requests the latest 1,000 closed candles using `endTime` rather than anchoring the request with a historical `startTime`.
- Added a freshness guard: if Binance returns a last closed candle older than the interval-based tolerance, chart loading fails with a visible error instead of presenting an old price as current.
- Medium-term, Swing and Scalping keep their latest-candle viewport positioning. Existing 30m multi-page initial fetch, three-year history boundary, older-history pagination and marker rebuild remain in place.
- Native timeframe gating remains unchanged: Medium-term 4h, Swing 1d, Scalping 30m; other intervals receive no strategy markers.

## Root causes found in the existing code
1. `applyIndicatorPreferences()` honored a saved `strategySignals=false` preference. Selecting a strategy therefore did not guarantee that arrows were enabled, despite the strategy defaults being on.
2. The chart still contained a separate signal hint and “Показати стрілку” action. That contradicted the requested direct-on-chart behavior and could make the signal appear to require a jump action.
3. The 4h/1d initial fetch specified both `startTime` and `endTime`. The initial request was not explicitly expressed as “the latest page”; it is now anchored to Binance's latest candles and validates the timestamp before rendering. This is a defensive correction to the stale-price path, not a change to strategy calculations.
4. The previous TASK-068 report documented that the initial chart windows are intentionally partial and older events become visible as candles are prepended. TASK-072 preserves that lazy-loading design while retaining the dynamic prefetch buffer and rebuilding markers after every history prepend.

## Strategy rules and protected behavior
- No edits to `scanner.py`, `strategy_a.py`, `swing_donchian.py`, `scalping_donchian.py`, strategy thresholds, signal generation, or the published JSON contract.
- No workflow files changed.
- One inline application script retained.
- No changes intended to strategy menus, tabs, indicators, RSI, coin/candle tap, interval controls, mobile table, or attribution.

## Verification
- Added TASK-072 regression tests for native timeframe selection, forced arrow activation, removal of the hint/button, latest-candle query and freshness guard, latest viewport positioning, three-year history and protected structure.
- Updated TASK-060 history test for the latest-page query and TASK-071 test for removal of the historical jump control.
- GitHub Actions Scanner tests: **SUCCESS**, run ID `50224406316`; all **394 tests passed** (`OK`).
- Verified code/test commit: `4f802eae6021ec4a06b6fabee22666bf5ec0ac27`.
- PR #128 remains open / not merged.
- First CI attempt failed because pre-existing TASK-064/065/067 tests still required the jump hint/button, TASK-062 expected the old initial `startTime` query, and one new assertion expected a different source expression. Updated those regression tests to assert the requested new behavior; the subsequent full suite passed.
- Android physical-device verification: **not performed**. No Android device/browser session was available to this execution; CI/static checks are not represented as Android verification.
