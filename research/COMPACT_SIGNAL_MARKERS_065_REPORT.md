# TASK-065 — Compact strategy signal markers

## Scope
Compact, text-free LONG / EXIT / HOLD arrows for Medium-term, Swing and Scalping. Signal details are shown in a separate chart detail strip after selecting a candle containing a signal. Strategy rules, server signal payloads and historical event generation must remain unchanged.

## Root cause
The chart marker builder used `size:2.2` and permanent marker text. On weekly Swing and Scalping charts, large arrows and labels overlapped nearby candles and each other; mobile clipping made LONG/EXIT labels unreadable.

## Implementation
- Replaced large text-bearing markers with compact size-1 arrows.
- Kept the existing LONG / EXIT / HOLD colors, positions and active-strategy source selection.
- Preserved each event's date and price separately in display-only state.
- Added a compact details strip shown when the user selects a candle containing one or more signals.
- Kept ordinary candle information, signal visibility toggle, latest-signal hint, chart intervals and history loader.

## Validation
- Pending focused regression tests and full GitHub Actions run.
- Browser verification: pending; do not treat source-level tests as proof of full canvas rendering or a physical Android test.
- Tested commit: pending.
- Actions run ID/status: pending.

## Protected behavior audit
- No strategy engine or signal calculation files changed.
- No server JSON/data contract changed.
- No workflow files changed.
- One inline script retained.
- PR remains unmerged pending owner review.
