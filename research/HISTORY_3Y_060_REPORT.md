# TASK-060 — Three-year chart and strategy history

Date: 2026-12-17  
Branch: `feature/history-3y-060`  
Base `main`: `0314999a188cc5769b99f3aacdd07e32f97ad5b6`  
PR: [#115](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/115) — open, not merged.

## Requested and actual chart period

- The chart requests the trailing **1096 days**, including the 2024 leap day.
- For a run on 2026-12-17 UTC, the requested window is **2023-12-17 through 2026-12-17 UTC**, ending at the latest fully closed Binance Spot candle.
- The application does not assume every pair existed at the beginning of that window. It keeps only candles actually returned by Binance, without fabricating or filling pre-listing history or exchange gaps.
- Each chart subtitle now reports the factual returned range for the selected symbol and interval as `History YYYY-MM-DD → YYYY-MM-DD · N candles`. The start/end are taken from the first and last actual returned candle-open timestamps.
- Scanner strategy state also exposes per-symbol coverage bounds:
  - Medium-term: `history_4h_start_at` / `history_4h_end_at`
  - Swing: `history_1d_start_at` / `history_1d_end_at`
  - Scalping: `history_30m_start_at` / `history_30m_end_at`
- Medium-term already fetches five years of 4H candles; Swing already fetches six years of daily candles. The chart displays the last three-year requested window for both. Scalping server reconstruction was expanded from 90 days to 1096 days.
- **Live Binance availability caveat:** CI uses deterministic mocked pagination and does not make live Binance API calls. Therefore it does not claim that every coin has a full 1096 days. The exact actual range is measured from the real API response and displayed in the chart subtitle/state metadata at runtime. Unsupported or later-listed pairs naturally show a shorter period.

## Implementation

- Added paginated Binance Spot `/api/v3/klines` history loader, limit 1000 per page, with duplicate removal, closed-candle filtering, stale-request cancellation, pagination-progress checks, and a 64-page safety limit.
- Medium-term 4H, Swing 1D and Scalping 30M chart loaders now use the shared history loader. The 3-year strategy defaults fit within the page budget.
- Other existing interval choices remain supported. Smaller intervals use a maximum 64,000-candle request budget; their actual range is also displayed.
- Historical LONG / EXIT markers continue to map to their actual candles. HOLD markers are reconstructed between LONG and EXIT from each strategy's existing signal history, with prices.
- Removed the MA20 / MA50 / MA100 / MA200 readout panel above the chart. The separate indicator toggle controls remain.
- Increased vertical price-scale margins to give candle wicks and signal markers additional room.
- TASK-057 right-side free space, candle scrolling/panning, and shared chart layout remain intact.

## Protected behavior

- No strategy engine function, rule, threshold, entry/exit formula, or signal semantics changed. The Scalping calculation receives a longer history input only.
- Strategies menu, tabs, indicator toggles, RSI, coin/candle selection, TradingView attribution, table behavior and existing interval controls remain.
- Exactly one inline script in `index.html`.
- No workflow files changed.

## Regression tests and GitHub Actions

- Added `tests/test_task060_history_3_years.py` for three-year lookback, paginated fetch, closed-candle filtering, actual range metadata, all interval support, removed MA readout, candle scale room, chart step 1 preservation, and one inline script.
- Updated four older UI assertions to check the new URLSearchParams-based pagination and vertical scale margins.
- Final verified run: **Scanner tests SUCCESS**, run **#412**, ID `50135212994` (run #411 also passed).
- Tested head commit: `1b506ca60a7c88b091f192726956144dbf151cd5`.
- **330 tests passed**.
- Dashboard JavaScript syntax, Cloudflare Worker syntax, 128 DOM IDs, and workflow YAML validation passed.

## Manual verification still required

The real-browser chart should be checked after merge/deploy for full historical pan/zoom, wick visibility at both extremes, and marker density on the 30m Scalping chart. This manual visual check has not been performed in CI.
