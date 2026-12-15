# TASK-017 — Mobile coin table report

## Scope
Implemented only responsive presentation for the existing “Ринок · 15 монет” table at viewport widths up to 640px. Desktop table rules remain unchanged. The mobile layout presents each coin as a compact graphite/silver card: coin name, price and 24H change first; the remaining MA20/50/100/200, RSI, volume ratio, delta versus BTC, funding and status metrics are retained in labeled compact cells. Market cap and quote volume remain in the coin heading subline. Error/empty rows also wrap within the viewport.

No application data, filtering, sorting, selected-coin behavior, signal logic, Strategy A, Classic, thresholds, coin list, JSON data, navigation, or workflow files were changed. TASK-016 Pure Silver styling and TASK-015 regressions are preserved. Exactly one inline script remains; external script bodies remain empty.

## Validation
- Added `tests/test_task017_mobile_coin_table.py` covering mobile no-horizontal-scroll/card layout, all metric labels and data retention, desktop table preservation, TASK-015/TASK-016 preservation, and script constraints.
- CI: **SUCCESS** — GitHub Actions run `49552275635` (run #198). The `test` job passed, including Python compilation, full unittest discovery, dashboard JavaScript syntax/DOM-ID validation, Cloudflare Worker syntax, and workflow YAML validation. Tested head commit: `9429559bef7c1f2a13f797e0d3de67ec430efb4c`.
- Physical phone testing: **not performed**. Validation is automated; actual device/browser visual confirmation remains outstanding.

## Commits
- Implementation commit: 58b36575904fafa46988965d7d38312f69e187a9
- Regression test commit: 0186d2aafdeb03d269b85a73b18a4f365562ec00
- CI run ID: `49552275635` — https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49552275635


## BTC-specific follow-up — 2026-12-15

The owner reported that BTC still overlapped on mobile after the initial TASK-017 pass. Inspection confirmed that BTC is emitted by the same `drawRows()` row renderer, but the mobile stylesheet did not contain an explicit BTC override. Added a BTC-specific mobile card override in `index.html`: fixed three-column responsive grid, static/non-sticky cells, border-box sizing, bounded width, hidden overflow, and aggressive text wrapping. The silver/graphite card treatment is preserved. No data, filters, coin selection, signal logic, thresholds, or workflow files were changed.

Added a BTC-specific regression test in `tests/test_task017_mobile_coin_table.py`.

- CSS commit: `17f9e25efef64ec269ac5c200bc858b04ac7a006`
- Regression-test commit / current branch head: `9bc1b03d6363a16b8eeffd4a2b9ed7c100ea5825`
- GitHub Actions: **SUCCESS** — run #200, ID `49553719890`, tested head `9bc1b03d6363a16b8eeffd4a2b9ed7c100ea5825`. The `test` job and all its steps completed successfully, including Python/dashboard JavaScript validation. Run: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49553719890
- Physical phone testing: not performed.

## Owner clarification follow-up — 2026-12-15

The owner clarified that the defect affects **whichever coin is selected**, not BTC alone: selecting a row causes the table to shift left and its columns to overlap. The previous BTC-only override was therefore the wrong scope and has been removed.

### Correction
- Applied one shared mobile rule to every coin row, including `.active` and `:hover`; no symbol-specific exception remains.
- Explicitly reset the selected row's position/insets/transform and the first cell's sticky positioning (`position:static`, `left/right/inset:auto`).
- Constrained the mobile table wrapper, table, tbody and rows to the available width with border-box sizing and horizontal overflow clipped; reduced the active row's left border to the normal card border so selection styling does not shift its contents.
- Preserved the silver selected-card highlight and all 12 table cells/metrics. No JavaScript, data, filters, coin selection, signals, strategy logic, thresholds, coin list, JSON, navigation or workflow files were changed.

### Validation
- Added regression tests for the shared all-symbol selector, active-row reset, sticky first-column reset, no horizontal overflow, and removal of the BTC-only exception.
- GitHub Actions: **SUCCESS** — run #204, ID `49556243015`; job `test` and all steps completed successfully. Run: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49556243015
- The run is associated with tested head commit `8f057ea37e6ccf2aef57e0ee6575beeff7b0ea15`.
- CSS implementation commit: `adff47755d24ee32648c892544988993d6bea8a6`
- Regression-test commit: `8f057ea37e6ccf2aef57e0ee6575beeff7b0ea15`
- Physical phone/browser visual testing: **not performed**. CI validates the source-level mobile CSS constraints and existing project checks; it does not prove rendered geometry on a physical device.
- PR #75 remains open and unmerged; `main` was not changed.
