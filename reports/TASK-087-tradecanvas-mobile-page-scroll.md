# TASK-087 — TradeCanvas vertical page scrolling on Android

## Root cause (verified in the library source)

The previous TASK-086 changed the outer CSS and the Lightweight Charts fallback, but left TradeCanvas's own interaction manager in its default/forced `pageScroll:false` mode:
- `ChartOptions.pageScroll` defaults to `false` and means the chart takes every gesture over it.
- `InteractionManager.setPageScroll(false)` recalculates the chart's inline `touch-action`. With chart pan and zoom handlers active, that becomes `touch-action:none`, overriding the outer CSS `pan-y`.
- Its one-finger `touchstart` therefore prevents the browser default; subsequent `touchmove` calls preventDefault and feed both X and Y into chart panning. This explains the vertical movement of the chart/price scale instead of page scrolling.
- With `pageScroll:true`, the library's own `pageTakes()` includes the vertical axis, `touch-action` becomes `pan-y`, and the first vertical move yields the gesture to the page. Horizontal drags stay in the chart; the two-touch branch still prevents default and calls the pinch zoom handler. This is the documented TradeCanvas behavior.

## Fix

- Use `pageScroll:true` only when `matchMedia('(pointer: coarse)')` reports a touch-first device (Android/phone/tablet).
- Pass that value into `ChartWidget.chartOptions` and apply the same value with `chart.setPageScroll(pageScroll)`; remove the later forced `setPageScroll(false)`.
- Keep desktop/fine-pointer devices at `pageScroll:false`, so the existing mouse-wheel chart zoom remains unchanged.
- Keep the existing horizontal drag, two-finger pinch and legacy chart fallback configuration. No strategy calculations, indicators, data, price-scale configuration or chart layout are changed.

## Regression tests

- Existing Python checks now assert the TradeCanvas-owned setting is selected by pointer capability and that the forced false override is absent.
- Extended `tests/tradecanvas-browser-smoke.mjs` for a 390×844 mobile Chromium profile. CDP `Input.dispatchTouchEvent` drives the native one-finger vertical swipe and asserts document scroll changes while the chart range stays fixed. The chart's own `touchstart`/`touchmove` handlers are then exercised with synthetic `TouchEvent`-shaped events dispatched on the actual `.tcw-chart-container`: horizontal movement must change the visible time range without changing document scroll, and two fingers moving apart must reduce the visible range without scrolling the page. The test also asserts `getPageScroll() === true`, `features.panning === true`, and the interaction surface's computed `touch-action` is `pan-y`.
- Existing desktop Chromium wheel-zoom assertions remain in place and run with the fine-pointer configuration.
- No tests are disabled or weakened.

## Device verification

The 390×844 case is exercised in automated Chromium mobile emulation. Native browser-level touch input is used for vertical scrolling; horizontal pan and pinch are validated at the TradeCanvas interaction-handler level with synthetic touch events, not native physical touch input. A real Android device is not connected to this execution environment; physical handset verification remains unconfirmed and must not be represented as passed.

## Scope

One focused fix to TradeCanvas touch gesture ownership plus regression coverage and this report. PR is to remain unmerged.
