# TASK-086 — mobile single-finger chart gestures

## Scope
Fix only touch gesture ownership on the price chart and indicator chart surfaces.

## Change
- Set `touch-action: none` on the TradeCanvas host/root/canvas and all legacy price/indicator chart surfaces so Android's native vertical page-pan gesture does not pre-empt chart pointer handling.
- Enable vertical touch dragging in the Lightweight Charts fallback while retaining horizontal touch dragging.
- Keep TradeCanvas `pageScroll:false` / `chart.setPageScroll(false)`, pinch zoom, and desktop wheel zoom configuration unchanged.

## Regression coverage
`tests/test_task086_mobile_chart_touch.py` checks the chart-surface touch policy, both touch-pan axes, pinch zoom, desktop wheel zoom, and TradeCanvas page-scroll configuration. The existing `tests/tradecanvas-browser-smoke.mjs` continues to cover real Chromium rendering and wheel zoom.

## Device verification
A physical Android handset was not available to this run. The requested 390×844 Android touch sequence (Medium-term, Swing, Scalping, with indicators enabled) was therefore **not physically verified**. CSS/input ownership and existing Chromium smoke coverage are automated checks, not a claim of real-device success. Owner should verify one-finger vertical drag, horizontal history pan, two-finger pinch, and page scrolling immediately above/below the chart on Android before merge.

## Protected scope
No strategy calculations, signals, price data, timeframes, price-scale settings, chart layout, or workflow files changed. No tests were disabled or weakened. PR remains unmerged.
