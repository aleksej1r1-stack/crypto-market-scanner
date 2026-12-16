# TASK-046 — Stabilization report

Branch: `fix/stabilization-list`
Base: `main`
Pull request: [#101](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/101) — open, not merged
Final implementation commit: `687d2e3aa7038e51c364c428bcae82529393cac4`
Indicator-control commit: `b239766b206f01cf0e8c804c2718aea41273f628`
Initial stabilization commit: `c60c0b1fd505661886958cbea958a0574c423964`

## Owner checklist

| # | Owner item | Result | Commit |
|---|---|---|---|
| 1 | Remove duplicate “Ринок” shortcut | SUCCESS — removed both the static quick-navigation block and its generated DOM insertion; the Market section remains accessible from the single Market tab. | `c60c0b1`, `687d2e3` |
| 2 | Default all indicator lines off; each line has its own switch; candles and signal arrows remain independently controlled | IMPLEMENTED — default preferences moved to a fresh v2 key so stale v1 preferences cannot re-enable old overlays. Added separate switches for Donchian High/Low and Ichimoku Tenkan/Kijun/Span A/Span B and Supertrend; existing MA/EMA/Bollinger/VWAP/RSI/MACD/volume controls retained. Strategy signal arrows remain on their own switch. | `c60c0b1`, `b239766` |
| 3 | Remove the bottom quick-navigation block | SUCCESS — removed the static block, its DOM creation and insertion. | `c60c0b1`, `687d2e3` |
| 4 | Remove the “MEDIUM-TERM · ІНДИКАТОРИ ТА УМОВИ” comment below the chart | SUCCESS — removed the strategy guide block. | `c60c0b1` |
| 5 | Remove the second similar comment block | SUCCESS — removed the shared strategy guide renderer/container, including the other strategy explanations. | `c60c0b1` |
| 6 | Remove non-working indicator chips under Scalping | SUCCESS — removed the Scalping chart legend/chips. | `c60c0b1` |
| 7 | Remove the “SCALPING · ЕКСПЕРИМЕНТАЛЬНІ ІНДИКАТОРИ” explanation block; retain one honest warning line | SUCCESS — replaced the multi-paragraph warning with one concise experimental-status sentence beside the Scalping board. | `c60c0b1` |

## Guardrails checked

- Strategy calculation files and backend strategy logic were not changed; only `index.html` and this report are intended PR changes.
- Candle interval selector and coin selector remain in place.
- Existing candle range/zoom and selected-candle handling code remains in place.
- Existing LONG/EXIT/HOLD marker generation and signal-marker toggle remain in place.
- The four-strategy menu code was not changed.
- No visible “4H” or “Стратегія A” labels were introduced.
- HTML has exactly one inline script; the external Lightweight Charts script tag remains empty.
- No workflow file was edited.

## Validation

- Static source checks: SUCCESS — exactly one inline script; one empty external script tag; selectors, marker generation, and visible-range positioning calls remain; quick-nav builder, guide renderer, and Scalping legend are absent.
- Overlay mapping check: SUCCESS — every chart overlay series is either covered by an existing indicator switch, one of the new individual switches, or intentionally hidden (Fib price lines).
- GitHub Actions: NOT RUN / no run ID issued. The repository returned zero workflow runs for the final commit for both `push` and `pull_request` events, and the commit combined status returned no status checks. No browser/runtime or deployed-site interaction test was executed. Therefore an Actions SUCCESS and run ID cannot honestly be reported yet.

## CI run record

- Run ID: **N/A — GitHub Actions did not create a run for this commit.**
- Required final state before merge: run the repository's existing test workflow without modifying workflow files, confirm SUCCESS, then update this report with the actual run ID.
- PR #101 remains open and unmerged.
