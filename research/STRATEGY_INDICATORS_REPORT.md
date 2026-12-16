# TASK-039 / TASK-039b — Strategy indicators and interval selector

**Date:** 2026-12-16  
**Branch:** `feature/strategy-indicators`  
**Pull request:** [#96 — TASK-039: strategy-specific chart indicators](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/96)

## TASK-039 — Strategy-specific indicators
- Medium-term: MA20/MA50, daily SMA200 from closed 1D candles, RSI(14) reference levels 45/50/65, and LONG/EXIT markers sourced from the existing server strategy state.
- Swing: Donchian High 55 / Low 20 and SMA200 display lines; server-provided signal, breakout, and exit prices remain visual levels.
- Scalping: Donchian High 55 / Low 20 and SMA200 display lines; server-provided signal, breakout, and exit prices remain visual levels. Experimental warning retained.
- Intraday remains planned and displays no indicators.
- Added Ukrainian explanations of indicator meanings and LONG/HOLD/EXIT states.

## TASK-039b — Restored interval selector
- Restored the visible interval selector for Medium-term, Swing, and Scalping. Available options: 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d, 3d, 1w, 1M; UI labels are localized (for example, «1 год», «4 год», «1 день»).
- Selecting an interval reloads candles from Binance for the selected coin and selected interval in all three active chart modes.
- Swing and Scalping Donchian 55/20 and SMA200 lines are recalculated from the selected chart candles for display only. Medium-term MA20/MA50/RSI are recalculated from the selected chart candles; its daily SMA200 remains a daily long-term reference.
- The selector preference remains persisted in local storage.
- Chart headings and Swing/Scalping legends reflect the selected localized interval; no «4H» or «Стратегія A» heading was reintroduced.
- Strategy signal states, server-side formulas, scoring, signal history, and strategy calculations were not changed. Browser-side calculations are chart-display indicators only; LONG/HOLD/EXIT and price levels continue to be sourced from server strategy payloads.

## Non-changes
- No strategy signal rules, formulas, scoring, backtests, server-generated calculations, or data collection were edited.
- No GitHub Actions workflow was changed.
- No merge to `main` was performed.

## Validation
- Inline JavaScript syntax parse: **SUCCESS**.
- Static checks: **SUCCESS** — exactly one inline script, one empty external script body, selector present and not hidden, selected interval wired to Swing/Scalping candle requests, localized interval titles/legends, no visible «Стратегія A» or «4H» heading.
- GitHub Actions **Scanner tests: SUCCESS** — run #304, 258 tests passed; dashboard JavaScript, Cloudflare Worker, and 122 DOM IDs validated.
- Run ID: `49745262436`.
- Browser visual smoke test: not run in this remote repository session.

## Git
- TASK-039b implementation commits: `c8521c0463f4857f81d28d8483ffe3d896727b34`, `4d2696f42b1e6763bf79d95892b3808addf4622f`, `5dae5c41fc9b04e36fd23b2210967bc55e717b03`.
- Test-contract updates: `7a234b6a4ffc38d99ddb5ea923bf50798e136bee`, `4b9dd949671d6792516f2c04c2bc67e598df3381`, `bd63a46e301d6d019bfabde8046c09be20fe3bb4`, `4a5095d3957287ee62b48389a56447146f099060`, `61e76aeaf15b8f471b87d0521d6ae242175aa09a`, `363493420b2a13c166a3f5cdddd84827fb788ff7`, `09801e01bc6037be28b88fb5d6be41156965b938`, `8b538c4d2ff8c33552f85e19f8c169e9062a82e1`.
- Pull request #96 remains open against `main`; merge was intentionally not performed.
