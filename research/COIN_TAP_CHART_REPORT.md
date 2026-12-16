# TASK-043 — Coin tap opens chart

Date: 2026-12-16
Branch: `fix/coin-tap-chart`
Pull request: #99 (open, not merged)

## Scope

Navigation and display only. Strategy calculations and signal scoring were not changed.

## Changes

- Market-table row selection now selects the coin and navigates to the chart.
- Chart tab is activated before scrolling; its button is resolved dynamically because the tab is created at runtime.
- Navigation uses smooth scrolling and respects `prefers-reduced-motion`.
- A delegated click handler routes coin cards marked with `data-coin` through the existing `selectCoin` flow. This covers LONG/SHORT signal cards, early-signal cards, and Strategy A, Swing, and Scalping coin cards.
- Existing selected-coin state continues to drive chart data, chart title, and the selector above the chart.
- Existing interval, hour selection, candle scaling, and indicator controls were left in place.

## Validation

- GitHub Actions run #320, run ID `49807521884`: SUCCESS.
- Job `test`: SUCCESS.
- 263 unit/contract tests passed.
- Python compilation and dashboard JavaScript syntax validation passed.
- Exactly one inline script remains; external script tag bodies remain empty.
- PR diff contains only `index.html`; no workflow files changed.
- The CI run caught a static DOM-ID check issue in the initial implementation. The chart-tab lookup was changed to a dynamic selector and the subsequent run passed.

## Manual verification limitation

Automated tests passed. Physical-device taps on FET, ETH, and SOL on a phone were not independently performed in this environment; please verify on the target phone before merging.

## Git

Latest branch commit: `0b8651bcf81fe6a306948abc8df2124b2258e663` (before this report commit).

PR: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/99

Do not merge automatically.