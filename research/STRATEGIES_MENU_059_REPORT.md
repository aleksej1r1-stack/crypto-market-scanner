# TASK-059 — Strategies menu, strategy chart and historical HOLD markers

Date: 2026-12-17  
Branch: `feature/strategies-menu-059`  
Base: `main` at `b4584715018da3a9b7a9e8b74837c0c71a093bd0`  
PR: [#114](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/114) — open, not merged.

## Implemented

- Kept the main navigation tab named **Strategies** in English.
- Added a short vertical reveal animation to the strategy choice panel; respects `prefers-reduced-motion`.
- Strategy choices now show:
  - Medium-term — 4h
  - Swing — 1d
  - Scalping — 30m
  - Intraday — disabled/grey, with “Готується”.
- Selecting Medium-term, Swing or Scalping sets the matching chart interval, updates the interval selector/buttons, and redraws the selected strategy chart.
- Strategy chart titles and timeframe abbreviations are English.
- Historical LONG and EXIT events remain tied to the selected strategy and mapped to actual loaded candles.
- Added yellow HOLD markers with the entry price to every subsequent candle while a LONG position is open, from the candle after LONG until the EXIT candle. This is display-only reconstruction from the existing LONG/EXIT history; no server or strategy engine changes.
- If an open position predates the visible candle window, HOLD markers are shown from the first visible candle.

## Protected behavior

- No changes to strategy engine modules, rules, thresholds, entry/exit calculations, signal generation or server JSON contract.
- TASK-057 Binance chart range and right-side free space are preserved.
- Indicator toggles, RSI, coin/candle selection, tabs, chart interval controls, TradingView attribution and other dashboard behavior remain in place.
- Exactly one inline script in `index.html`.
- No workflow files changed.
- No production scanner or market data pipeline changes.

## Regression tests

- Added `tests/test_task059_strategies_menu_chart.py`.
- Updated existing UI contract tests whose old assertions contradicted the new requested English chart title/timeframe labels and the normalized historical-event loop:
  - `tests/test_task029_swing_chart.py`
  - `tests/test_task058_strategy_arrows_step2.py`
- Existing TASK-031 and TASK-036 menu tests continue to pass with the compact lowercase timeframe labels.

## GitHub Actions

- First validation run #402, ID `50130977321`: FAILURE. Seven new TASK-059 tests passed; five older assertions still expected the previous chart title/label/event-loop text. Those assertions were updated to match the requested UI and equivalent event mapping contract.
- Corrected validation: **Scanner tests SUCCESS**, run #403, ID `50131432299`.
- Tested head commit: `5732121a0a7cd927e96681d3fe27cc653e5a12b5`.
- **321 tests passed**.
- Dashboard JavaScript and Cloudflare Worker syntax validation passed; 132 DOM IDs validated.

## Remaining manual check

Phone/browser visual verification of the menu animation, strategy switching, and historical HOLD marker density is still required after the PR is merged and deployed. This report does not claim that manual visual check has been performed.
