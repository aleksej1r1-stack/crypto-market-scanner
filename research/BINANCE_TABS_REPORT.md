# TASK-049 — Binance-style coin tabs (step 1)

Date: 2026-12-16  
Branch: `feature/binance-coin-tabs`  
Pull request: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/104

## Scope completed

Implemented only step 1 from `tasks/TASK-049-binance-coin-tabs.md`:

- Added the coin screen tabs **Ціна / Інформація / Дані**.
- Selecting a coin from the existing coin cards/table opens the **Ціна** tab.
- The existing chart, interval selector, indicator controls, signal arrows, chart selection and existing detail panel remain the price view.
- The information view displays price, 24-hour change, volume and market cap when available. Rank, dominance, supply, ATH/ATL and 24-hour high/low are shown only when their source values exist; otherwise the UI says **«немає даних»**.
- The data view uses only per-coin flow fields when the expected large/medium/small breakdown is present. If not, it clearly reports that the source or size breakdown is not connected. It does not substitute data from another coin or invent figures.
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

- Main UI implementation and unavailable-data handling: `af84aa10dccde39bca2d2b3f7cff0423c2b5273d`
- Regression test commit: `51b3e23351410504b6a5f9de77375e191fce5fe6`
- Final successful code commit tested by Actions: `af84aa10dccde39bca2d2b3f7cff0423c2b5273d`
- GitHub Actions run: **49904675056** — **SUCCESS**
- Run URL: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49904675056
- Result: **272 tests passed**; dashboard JavaScript and Cloudflare Worker syntax validated; 131 DOM IDs validated.

## Merge status

PR #104 is open and intentionally **not merged**.
