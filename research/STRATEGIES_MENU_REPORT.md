# TASK-036 — Strategies menu

## Scope
- The Strategies navigation tab uses a silver frame and opens a collapsed/expandable four-item menu in the requested order.
- Medium-term, Swing and Scalping are active; Intraday is disabled, grey and marked “Готується”.
- Selecting an active strategy displays its existing board, LONG/HOLD/EXIT signal groups, statistics and chart. The existing Chart tab remains as a second route to the same chart.
- The chart interval selector remains available.
- Strategy calculations, IDs, source enums, supported intervals and strategy engine logic were not changed.

## Validation — SUCCESS
- GitHub Actions run `49657329851` completed with conclusion `success`.
- `python -m unittest discover -s tests -v`: **258 tests passed**.
- Dashboard JavaScript syntax, Cloudflare Worker syntax, 120 DOM IDs and workflow YAML validation passed.
- Exactly one inline script; external script tags have empty bodies.
- Workflow files were not changed.
- Static visible HTML and reviewed dynamic UI copy were searched for the “4H” timeframe label and “Стратегія A”; no visible instances remain. The “24H” market-period labels remain because they mean one day, not the four-hour timeframe.

## Git
- Branch: `feature/strategies-menu`
- Tested implementation commit: `3f7a4935c042d2f2e4c67cad79ccb5ffadeb56b5`
- GitHub Actions run ID: `49657329851`
- Pull request: [#93](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/93)
- Merge: not performed.
