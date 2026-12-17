# TASK-065 — Compact strategy signal markers

## Scope
Compact, text-free LONG / EXIT / HOLD arrows for Medium-term, Swing and Scalping. Signal details are shown in a separate chart detail strip after selecting a candle containing a signal. Strategy rules, server signal payloads and historical event generation remain unchanged.

## Root cause
The chart marker builder used `size:2.2` and permanent marker text. On weekly Swing and Scalping charts, large arrows and labels overlapped nearby candles and each other; mobile clipping made LONG/EXIT labels unreadable.

## Implementation
- Replaced large text-bearing markers with compact size-1 arrows.
- Kept the existing LONG / EXIT / HOLD colors, positions and active-strategy source selection.
- Preserved each event's date and price separately in display-only state.
- Added a compact details strip shown when the user selects a candle containing one or more signals.
- Kept ordinary candle information, signal visibility toggle, latest-signal hint, chart intervals and history loader.
- Kept the marker builder independent of the chart DOM so the real-data marker regression harness can execute it directly.

## Validation
- GitHub Actions **Scanner tests: SUCCESS**, run **50158135605**: **367 tests passed**.
- Dashboard JavaScript syntax, Cloudflare Worker syntax, **132 DOM IDs**, and workflow YAML validation passed.
- Final CI-tested commit: `89b829dae71ccd1c4e9d0ca31da2a070aff77cb5`.
- Superseded run **50157891591** failed because legacy tests still asserted permanent marker labels and the old size 2.2, and the marker builder referenced the DOM. Those assertions were updated to the approved compact-marker behavior; the builder was made DOM-independent. A TradingView attribution test also exposed CSS ordering, corrected by placing the new details styles before the existing attribution rule.
- Browser verification: **not completed**. The available GitHub Actions workflow validates JavaScript and DOM contracts but does not render the chart canvas in a real browser. No claim is made for physical Android or full browser rendering; this remains a post-deployment visual check.
- PR: [#120](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/120) — open, not merged.

## Protected behavior audit
- No strategy engine or signal calculation files changed.
- No server JSON/data contract changed.
- No workflow files changed.
- Exactly one inline script retained.
- Existing history loading, selected-strategy isolation, signal visibility toggle and candle details preserved.
- PR remains unmerged pending owner review.
