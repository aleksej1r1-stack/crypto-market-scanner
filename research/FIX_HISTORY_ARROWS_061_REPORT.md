# TASK-061 — Fix history arrows, pagination, MA readout and candle sizing

Date: 2026-12-17  
Base `main`: `2d7809a844f0ef12deccc1ec504c31f357d41cb8`  
Branch: `fix/history-arrows-061`  
PR: [#116](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/116) — open, not merged.

## Root causes found

1. **HOLD on every candle.** `buildStrategySignalMarkers()` replayed the open-position state candle by candle and called `addMarker('HOLD', ...)` on every candle after LONG until EXIT. One open position therefore produced a chain of HOLD arrows, visually obscuring historical LONG/EXIT markers.
2. **History could stop on a short page.** `fetchBinanceChartHistory()` stopped as soon as Binance returned fewer than 1000 klines, even if the last returned candle was still earlier than the requested end. A short/sparse page could therefore truncate later available history. Pagination now advances after every non-empty page and stops only when the latest requested candle is reached or Binance returns an empty page.
3. **Stale MA readout styles remained after TASK-060.** The MA readout DOM had already been removed, but CSS still contained forced `display:flex!important` rules for `#chartMaPanel` / `#chartMaValues`, and the coin-tab visibility selector still named the deleted panel. These obsolete CSS and JS references are now removed. The MA20/50/100/200 indicator toggles remain available in the Indicators menu.
4. **Candle width was capped too low.** The shared range limited the visible window to 90–110 bars, then reserved 38% of the width to the right of the latest candle. That left too few visible candles and made each candle much wider than a normal Binance chart. The visible bar count now scales with chart width (`width / 4.5`), permits up to 360 bars, and caps bar spacing at 8 px.

## Changes

- Historical LONG and EXIT events continue to be mapped to their actual candles and retain price labels.
- HOLD is emitted once at the latest closed candle, only when the server's current strategy state is HOLD. It no longer creates one marker per candle during the open position.
- Marker ordering is deterministic for same-time events; duplicate side/time markers remain suppressed.
- Binance pagination continues after a short non-empty response. No synthetic candles or missing-month placeholders are created; the displayed history range still uses actual returned candle timestamps.
- Removed all stale MA readout selectors/styles and renamed the remaining last-closed-candle label updater so it cannot be confused with the removed MA panel.
- Applied the wider responsive candle range to Medium-term, Swing and Scalping, preserving the existing 38% right-side reserve, chart panning/scrolling, price autoscale and TASK-057 layout.

## Protected behavior

- No changes to `scanner.py`, `strategy_a.py`, `swing_donchian.py`, `scalping_donchian.py`, or any strategy engine.
- No changes to entry/exit conditions, thresholds, calculations, signal history contract, or server payload.
- Strategies menu and default intervals (Medium-term 4h / Swing 1d / Scalping 30m), tabs, coin selection, candle details, indicator toggles, RSI/MACD panels, interval buttons, table behavior and TradingView attribution remain.
- Exactly one inline script in `index.html`.
- No workflow files changed.

## Regression tests and GitHub Actions

- Added `tests/test_task061_fix_history_arrows.py`.
- Updated the older chart assertions in TASK-055 through TASK-060 and the dashboard contract test to reflect the new responsive candle range and single-HOLD behavior.
- **Scanner tests: SUCCESS**, run **#418**, ID **50138661738**.
- **337 tests passed**.
- Dashboard JavaScript syntax, Cloudflare Worker syntax, 128 DOM IDs and workflow YAML validation passed.
- CI-tested code/test commit: `b7954aec4a4ae717b89f2dad0d336ae100f4540a`.
- This report is documentation-only and is committed after that successful run.

## Live-site verification limits

- The TASK-060 main-branch Pages deployment (run **#572**, ID **50135833289**) completed successfully.
- TASK-061 itself is a PR branch and has **not** been deployed to the live site because the PR is intentionally left unmerged.
- The live page could not be independently inspected from this execution environment. Therefore the final browser appearance of MA labels, candle dimensions and historical arrow spacing remains unverified until PR #116 is reviewed, merged by the owner, deployed, and checked in a browser.
- CI uses mocked tests; no live Binance request was made. Actual coverage remains pair-dependent and is reported from the first/last real returned candle. Binance listing dates and periods without exchange candles cannot be filled with fabricated data.
