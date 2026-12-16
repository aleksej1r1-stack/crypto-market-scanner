# TASK-049 — Binance-style coin tabs (step 1)

Date: 2026-12-16  
Branch: `feature/binance-coin-tabs`  
Pull request: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/104

## Scope completed

Implemented only step 1 from `tasks/TASK-049-binance-coin-tabs.md`:

- Added the coin screen tabs **Ціна / Інформація / Дані**.
- Selecting a coin from the existing coin cards/table opens the **Ціна** tab.
- The existing chart, interval selector, indicator controls, signal arrows, chart selection and existing detail panel remain the price view.
- The price view displays current price, 24-hour change, high/low and quote volume from Binance's live 24-hour ticker when supplied.
- The information view displays price, 24-hour change, volume and market cap when available. Rank, dominance, supply, ATH/ATL and other unavailable metrics are honestly marked **«немає даних»**.
- The data view uses the existing per-coin Binance Spot flow fields: large trades (threshold $25,000), total aggTrades buy/sell flow, and taker buy/sell windows for 1h / 4h / 24h.
- The current source does not split trades into medium and small categories; these are explicitly labelled as not separated by the source. No values are invented or copied from another coin.
- Unavailable coin data receives an explicit empty state rather than leaving values from the previously selected coin.

## Protected behavior

- TASK-046 removals remain intact; quick navigation was not restored.
- Strategies menu and strategy states were not changed.
- No strategy calculations, scoring, signal generation or risk formulas were changed.
- Existing timeframe selector and indicator toggles remain in place.
- Existing coin table horizontal swipe behavior was not changed.
- TradingView attribution CSS remains unchanged.
- Exactly one non-empty inline script remains; the external chart-library script body remains empty.
- No workflow files or Cloudflare Worker files were changed.

## Files changed

- `index.html`
- `tests/test_task049_binance_coin_tabs.py`

## Commits and GitHub Actions

- Final code and regression-test commit: `a34243102f7f24cf191b09e5e50b4cc8b2dd06dd`
- Report commit: recorded in GitHub as the commit that updates this file.
- GitHub Actions run: **49905046841** — **SUCCESS**
- Run URL: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49905046841
- Result: **274 tests passed**; dashboard JavaScript and Cloudflare Worker syntax validated; 131 DOM IDs validated.

## Merge status

PR #104 is open and intentionally **not merged**.
