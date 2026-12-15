# TASK-036 — Strategies menu

## Scope
- The Strategies navigation tab is styled with a silver frame and opens a collapsed/expandable four-item menu.
- Medium-term, Swing and Scalping remain active; Intraday is disabled, grey and marked “Готується”.
- Selecting an active strategy displays its existing board, signal groups, statistics and chart.
- The chart interval selector remains available.
- Strategy calculations, IDs, source data, supported intervals and strategy engine logic were not changed.

## Validation
- Exactly one inline script; external script tags have empty bodies.
- Workflow files were not changed.
- Visible user-facing labels were searched for the exact standalone token “4H” and “Стратегія A”; no occurrences remain. Existing “24H” market-period labels are not a four-hour timeframe label.
- Automated checks: pending GitHub Actions run. Run ID and tested implementation commit are recorded below after CI completes.

## Git
- Branch: `feature/strategies-menu`
- Implementation commit: pending
- GitHub Actions run ID: pending
- Pull request: pending
- Merge: not performed.
