# TASK-062 — Fast chart, lazy 3-year history and strategy arrows

Date: 2026-12-17  
Base `main`: `38d25021f7449d0735ff223e469603dacb10153f`  
Branch: `fix/fast-chart-062`  
PR: [#117](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/117) — open, not merged.

## Root causes

### 1. The graph waited for the entire three-year history
All three chart modes (Medium-term 4h, Swing 1d and Scalping 30m) called `fetchBinanceChartHistory()`. That function downloaded the full 1096-day range page by page and only then created the chart. The first candles and markers were therefore blocked by the slowest full-history request.

For a full 1096-day window, the nominal candle/request counts are:

| Strategy / interval | Approx. candles | Old initial requests | New initial requests |
|---|---:|---:|---:|
| Medium-term 4h | 6,576 | 7 | 1 |
| Swing 1d | 1,096 | 2 | 1 |
| Scalping 30m | 52,608 | 53 | 1 |

Actual counts depend on the pair's listing date and available exchange candles.

### 2. Strategy arrows were lost in an initialization race
Startup called `refresh()` and `drawChart()` independently, one after another without awaiting the data request. The chart often finished building while `state.strategyA`, `state.swing` and `state.scalping` were still null. The marker builder consequently returned an empty array. When `refresh()` later populated those strategy states, it called `render()` but did not rebuild the chart markers. The strategy boards had data while the chart remained without arrows.

### 3. Live updates discarded older loaded candles
`connectChartKline()` truncated both `chartRaw` and `chartCandles` to 500 rows. Even if older history was prepended, the next WebSocket update could remove it again.

### 4. Medium-term daily SMA lookup delayed chart creation
The Medium-term loader awaited a separate daily SMA200 request before finishing chart setup. That lookup is now asynchronous and no longer blocks the first chart render.

## Fixes

- The first request loads only the latest 1000 fully closed candles. The chart is created from this page without waiting for a three-year download.
- Three-year history remains available: on scrolling near the left edge (visible logical range starts at or before 45), the chart requests the preceding page of up to 1000 candles.
- The history window is bounded to 1096 days and the existing 64,000-candle safety cap. No synthetic candles or placeholder months are inserted.
- Older pages are deduplicated and prepended. The visible logical range is shifted by the number of inserted candles so the user's viewed time remains stable.
- Candle, volume, MA/EMA, Bollinger, VWAP, Donchian, SMA200, Ichimoku, Supertrend, RSI, MACD and ADX series are refreshed for the expanded candle set; strategy markers are rebuilt from the existing server `signal_history`.
- After `scanner-data.json` arrives, the active chart's markers are recalculated and applied even if the chart rendered first.
- Live WebSocket updates no longer discard previously loaded history.
- The existing actual-history date subtitle is updated as older pages are loaded.

## Speed analysis

- **First chart request:** one Binance klines request, limit 1000, rather than a full-history pagination loop.
- **Scalping 30m:** from up to 53 initial requests / 52,608 candles to 1 initial request / 1,000 candles — about **98.1% fewer candles** required before first render; remaining history is deferred until the user scrolls.
- **Medium-term 4h:** from up to 7 requests / 6,576 candles to 1 request / 1,000 candles — about **84.8% fewer candles** before first render.
- **Swing 1d:** from up to 2 requests / 1,096 candles to 1 request / 1,000 candles — about **8.8% fewer candles** before first render.
- These are request/candle-count comparisons derived from the implemented limits and 1096-day window, not measured wall-clock timings. No real-device or live-network benchmark was run in CI.

## Protected behavior

- No changes to `scanner.py`, `strategy_a.py`, `swing_donchian.py`, `scalping_donchian.py`, strategy formulas, filters, entry/exit conditions, thresholds, or server signal-generation payloads.
- LONG/EXIT arrows still come from historical server signal events; HOLD remains a single marker for an open position.
- Existing MA readout removal, candle sizing, chart layout, tabs, strategy intervals, indicator toggles, RSI/MACD, candle tap details, coin selection, table behavior and TradingView attribution are preserved.
- Exactly one inline script.
- No workflow files changed.

## Validation

- Added `tests/test_task062_fast_chart_arrows.py`.
- Updated TASK-060 / TASK-061 history regression expectations and older chart tests that asserted the previous eager-pagination query.
- Final GitHub Actions **Scanner tests: SUCCESS**, run **#424**, ID **50142787123**.
- **344 tests passed**.
- Dashboard JavaScript syntax, Cloudflare Worker syntax, 128 DOM IDs and workflow YAML validation passed.
- CI-tested code and test commit: `18c9c8523cf17db27237813adce1fc23c1d0556c`.
- First CI attempt #421 exposed stale tests that still required the old eager full-history query and test-helper boundary assumptions; those tests were corrected. The final run #424 is green.

## Live verification limits

- CI uses tests and syntax checks; it does not make live Binance requests or measure mobile network latency.
- The PR branch is not deployed to the live site because PR #117 is intentionally left unmerged. Browser verification of first-render time, scroll-triggered backfill, and visible LONG/EXIT/HOLD arrows remains pending owner review, merge and deployment.
