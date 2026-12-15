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
