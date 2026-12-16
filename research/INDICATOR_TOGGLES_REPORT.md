# TASK-042 — Indicator toggles report

**Date:** 2026-12-16  
**Branch:** `feature/indicator-toggles`  
**Pull request:** [#98 — TASK-042: chart indicator toggles](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/98)  
**Implementation commit:** `94728d45a199cb31f6f41835038adeebc0fbf7ce`

## Implemented

- Added an «Індикатори» dropdown above the chart with exactly 11 visible, independent switches: Volume, MA20, MA50, MA100, MA200, EMA20, EMA50, Bollinger Bands, VWAP, RSI, MACD.
- Preferences persist in device-local storage under `csp_chart_indicators_v1`, separately for Medium-term, Swing, Scalping, and Intraday.
- Medium-term defaults: MA20, MA50, daily SMA200, RSI; volume remains enabled as chart context.
- Swing and Scalping retain Donchian High 55 / Low 20 and SMA200 by default; common MA/EMA, Bollinger, VWAP, RSI and MACD overlays can be enabled on top.
- Added independent volume histograms to Swing and Scalping. The volume scale is isolated at the bottom (18% of chart height).
- RSI and MACD secondary panels are wired to their own visibility switches.
- The existing interval selector and its device preference are unchanged.

## Safety boundaries / non-changes

- Display-only browser calculations and rendering were changed; server strategy formulas, scoring, entry/exit rules, signal generation, backtests and data collection were not changed.
- TASK-041 candle-scale isolation remains: remote SMA200 reference lines use `autoscaleInfoProvider: () => null`; out-of-range daily SMA200 values do not expand the candle price scale.
- Price candles retain the main price scale; volume uses its separate bottom scale.
- Exactly one inline script remains. The external Lightweight Charts script body remains empty.
- No file under `.github/workflows/` was changed.
- No merge to `main` and no deployment were performed.

## Validation

- Python compilation: **SUCCESS**.
- Unit tests: **SUCCESS — 263 tests passed**.
- Inline dashboard JavaScript syntax check: **SUCCESS**.
- Cloudflare Worker JavaScript syntax check: **SUCCESS**.
- DOM ID reference validation: **SUCCESS — 124 DOM IDs**.
- Workflow YAML validation: **SUCCESS**.
- Static checks: **SUCCESS** — 11 visible indicator switches, per-strategy local persistence, interval selector retained, exactly one inline script, empty external script body, TASK-041 scale guard retained.
- GitHub Actions **Scanner tests: SUCCESS** — run #314.
- **Run ID:** `49787961276`.
- Browser visual smoke test on a real device: not run in this remote repository session.

## Test iteration note

The first PR run (#313, ID `49787848451`) exposed two existing dashboard-contract checks for legacy ADX-panel visibility and log-scale wiring. The visible TASK-042 menu remains limited to the 11 requested options; the non-visible legacy compatibility hooks were retained. The final run #314 passed all 263 tests.

## Git / review

- Initial UI and persistence commit: `17d475a45eb3dddecce35443c8d15d26a72c336f`.
- Strategy chart overlays and bounded volume commit: `74adcc60136061ef87a10ad28a43973d7b3077e6`.
- Final implementation / compatibility commit: `94728d45a199cb31f6f41835038adeebc0fbf7ce`.
- PR #98 remains open against `main`; merge was intentionally not performed.
