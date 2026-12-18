# TASK-068 — Correct historical arrow display and strategy timeframe

Date: 2026-12-18
Base: `main`
Branch: `fix/correct-arrows-068`
PR: #123 (open, not merged); do not merge.

## Scope
- Preserve the native mapping: Medium-term 4h, Swing 1d, Scalping 30m.
- Keep LONG / EXIT history and the single current HOLD marker.
- Keep lazy three-year candle history and rebuild the active strategy's markers whenever older candles are prepended.
- No strategy calculations, server payloads, thresholds, or trade rules changed.

## Evidence from the real published Pages artifact
Source: Pages artifact `17165488447`, produced by deployment run `50161960145`; scanner data generated at `2026-12-17T21:30:53.394196+00:00`.

| Strategy | Assets | LONG | EXIT | Total events |
|---|---:|---:|---:|---:|
| Medium-term (4h) | 15 | 276 | 276 | **552** |
| Swing (1d) | 15 | 104 | 104 | **208** |
| Scalping (30m) | 3 | 648 | 648 | **1,296** |

The initial chart window is deliberately partial for speed:
- Medium-term: latest 1,000 4h candles, approximately 166.7 days; 74 events across all assets in the snapshot window.
- Swing: latest 1,000 daily candles, approximately 1,000 days; 125 events across all assets in the snapshot window.
- Scalping: latest 3,600 30m candles, approximately 75 days; 18 events across BTC/ETH/SOL. ETH has only 2 events in that initial window, although its complete three-year published history contains 406 events (203 LONG + 203 EXIT).

This explains why a selected coin can initially show only two arrows: older events are outside the currently loaded candle window, not missing from the published strategy history.

## Root cause and correction
The server publishes the full historical LONG/EXIT event arrays. The chart maps events to currently loaded candles and correctly rebuilds markers after an older candle page is prepended. The remaining weak point was the scroll prefetch trigger: it waited until only 45 logical bars remained before the oldest loaded candle. On a zoomed-out or mobile chart, this was too close to the edge and made older arrows appear late or seem absent while scrolling.

Changed the loader to prefetch when the left edge enters a dynamic buffer: the larger of 180 bars or 75% of the current visible logical range. Existing one-page-at-a-time Binance loading, request guards, three-year history boundary, candle-range preservation, and marker rebuild path remain unchanged.

## Strategy timeframe behavior
The existing selection handler already calls `setStrategyChartInterval(selected.id)`; catalog default selection also applies the interval. The mapping remains:
- Medium-term / `classic_4h` → `4h`
- Swing / `swing` → `1d`
- Scalping / `scalping` → `30m`

Other intervals remain blocked by the strategy timeframe matcher. Swing's marker rules and single-HOLD behavior remain unchanged.

## Protected behavior audit
- No changes to `scanner.py`, `strategy_a.py`, `swing_donchian.py`, or `scalping_donchian.py`.
- No changes to strategy calculations, thresholds, server JSON contract, or signal event generation.
- One inline application script retained.
- Workflow files not changed.
- Existing tabs, indicators, RSI, coin/candle tap, interval controls, mobile table, and TradingView attribution not intentionally modified.

## Tests and verification
- Added `tests/test_task068_correct_arrows_display.py` for dynamic history prefetch, marker rebuild on history prepend, native timeframe mapping, non-native timeframe suppression, one inline script, and protected data paths.
- GitHub Actions run: pending.
- Commit: pending.
- Browser/Android visual verification: not claimed. The previous browser execution environment blocked Chromium navigation with `ERR_BLOCKED_BY_ADMINISTRATOR`; live visual confirmation remains pending.

## Arrow counts
Counts above are from the complete real published JSON across all strategy assets, not fabricated estimates. The graph displays the selected asset's events only.
