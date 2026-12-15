# TASK-036 — Strategies menu

## Scope
- The Strategies navigation tab uses a silver frame and opens a collapsed/expandable four-item menu in the requested order.
- Medium-term, Swing and Scalping are active; Intraday is disabled, grey and marked “Готується”.
- Selecting an active strategy displays its existing board, LONG/HOLD/EXIT signal groups, statistics and chart. The existing Chart tab remains as a second route to the same chart.
- The chart interval selector remains available.
- Strategy calculations, IDs, source enums, supported intervals and strategy engine logic were not changed.

## Validation
- Exactly one inline script; external script tags have empty bodies.
- Workflow files were not changed.
- Static visible HTML and reviewed dynamic UI copy were searched for the “4H” timeframe label and “Стратегія A”; no visible instances remain. The “24H” market-period labels remain because they mean one day, not the four-hour timeframe.
- Automated checks: awaiting the next GitHub Actions run. The run ID will be added after completion.

## Git
- Branch: `feature/strategies-menu`
- Implementation commit: pending final commit
- GitHub Actions run ID: pending
- Pull request: #93
- Merge: not performed.
