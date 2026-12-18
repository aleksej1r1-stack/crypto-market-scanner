# TASK-073 — Strategy cards and last closed candle label

## Scope
Fix only strategy-picker visibility and the last-closed-candle status line. Strategy calculations, candle sources, signal generation/marker logic, workflows, and deployment configuration are unchanged.

## Root causes
1. The strategy picker was authored with the HTML `hidden` attribute. The page initializer also treated it as a toggle when activating the Strategies tab, and the strategy-selection handler explicitly hid it after every selection. Thus cards were absent on initial load and after selection.
2. `updateLastClosedCandleLabel(raw, coin)` was called only by the Medium-term chart loader. Swing and Scalping use separate Binance chart loaders and never updated the shared label, leaving the initial “очікування даних” text visible.

## Changes
- Show the strategy picker by default on the Strategies view.
- Tab activation shows it on Strategies and hides it only when leaving that view.
- Selecting a strategy no longer closes the picker.
- Call the existing candle-label updater in Swing and Scalping after their Binance history request succeeds. Medium-term behavior is retained.
- Update three historical UI contract tests that required the now-obsolete collapsed picker. They now assert visible-by-default behavior.
- Strategy formulas, Binance requests, signal markers and history loading remain unchanged.
- No workflow files modified. The existing single inline application script is retained.

## Acceptance checks
- Initial load: Medium-term, Swing and Scalping cards are visible without switching tabs.
- After selecting any of the three strategies: picker remains visible.
- Medium-term 4h, Swing 1d and Scalping 30m: label is populated from the latest closed Binance kline (open timestamp for date, close field for price).
- Requested historical markers remain untouched: Medium-term 26/28 Sep 2026, Swing 29 Oct 2026, Scalping 21–22 Oct 2026.

## Verification
- Initial GitHub Actions run failed only because three pre-existing UI tests asserted that the strategy picker must be hidden/collapsed. Those tests were updated to the new explicitly requested behavior; production logic was not changed to satisfy obsolete assertions.
- Updated GitHub Actions run **SUCCESS**: run ID `50287311458` (Scanner tests), commit `f435fc4981e175370f0fbd4c791dbf84d0db97ab`.
- Physical Android device/browser validation is unavailable in this execution environment and is not claimed as passed. Owner should verify on Android after Pages deployment.
