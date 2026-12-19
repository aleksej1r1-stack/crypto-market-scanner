# TASK-086 — mobile single-finger chart gestures

## Scope
Fix only touch gesture ownership on the price chart and indicator chart surfaces.

## Change
- Set `touch-action: pan-y` on the TradeCanvas host/root/canvas and all legacy price/indicator chart surfaces. The browser owns one-finger vertical page scrolling; two-finger pinch remains available to the chart library because native pinch-zoom is not claimed by the browser. Horizontal drags remain available to the chart.
- Keep `overscroll-behavior-x: contain` so horizontal chart gestures do not chain to an ancestor scroller.
- Keep horizontal touch dragging enabled and vertical touch dragging disabled in the Lightweight Charts fallback, matching the page-scroll behavior.
- Keep TradeCanvas `pageScroll:false` / `chart.setPageScroll(false)` and desktop wheel zoom configuration unchanged; the CSS touch-action policy explicitly leaves native vertical panning and pinch enabled.

## Regression coverage
`tests/test_task086_mobile_chart_touch.py` checks the chart-surface touch policy, both touch-pan axes, pinch zoom, desktop wheel zoom, and TradeCanvas page-scroll configuration. The existing `tests/tradecanvas-browser-smoke.mjs` continues to cover real Chromium rendering and wheel zoom.

## Device verification
A physical Android handset was not available to this run. The requested 390×844 Android touch sequence (Medium-term, Swing, Scalping, with indicators enabled) was therefore **not physically verified**. CSS/input ownership, the legacy chart contract test, and existing Chromium smoke coverage are automated checks, not a claim of real-device success. Owner should verify one-finger vertical drag, horizontal history pan, two-finger pinch, and page scrolling immediately above/below the chart on Android before merge.

## Protected scope
No strategy calculations, signals, price data, timeframes, price-scale settings, chart layout, or workflow files changed. No tests were disabled or weakened. PR remains unmerged.
