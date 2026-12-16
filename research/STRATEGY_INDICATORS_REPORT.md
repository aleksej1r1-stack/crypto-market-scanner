# TASK-039 — Strategy indicators report

**Date:** 2026-12-16  
**Branch:** `feature/strategy-indicators`  
**Pull request:** [#96 — TASK-039: strategy-specific chart indicators](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/96)

## Implemented
- Medium-term: MA20/MA50, daily SMA200 from closed 1D candles, RSI(14) reference levels 45/50/65, and LONG/EXIT markers sourced from the existing server strategy state.
- Swing: existing Donchian High 55 / Low 20 and SMA200 remain; server-provided signal, breakout, and exit prices are drawn as chart price levels when present.
- Scalping: existing 30m Donchian 55/20 remains; a higher-timeframe 4h MA200 display line and server-provided signal/breakout/exit levels are drawn. The experimental warning remains.
- Intraday remains disabled and displays no indicators.
- Added concise Ukrainian explanations of indicator meanings and LONG/HOLD/EXIT states below the chart.
- Hid the generic timeframe selector and unrelated indicator controls/panels; chart titles do not expose the internal timeframe label for Medium-term.
- Exactly one inline script remains. The external Lightweight Charts script tag remains empty and unchanged.

## Non-changes
- No strategy signal rules, formulas, scoring, backtests, server-generated calculations, or data collection were edited.
- No GitHub Actions workflow was changed.
- No merge to `main` was performed.

## Validation
- JavaScript inline-script parse: **SUCCESS**.
- Static HTML checks: **SUCCESS** — exactly one inline script, empty external script body, no visible `Стратегія A` label, no visible timeframe selector, and strategy-specific indicator guide present.
- GitHub Actions **Scanner tests**: **SUCCESS** (run #297; 258 unit tests and dashboard JavaScript validation step passed).
- Run ID: `49743132969`.
- Browser visual smoke test: not run in this remote repository session.

## Git
- Implementation and final UI-fix commit: `9e72c03dd848ea7941feecd4bb738dfa6ec5aa0d`.
- This report is updated in a separate documentation commit.
- Pull request #96 is open against `main`; merge was intentionally not performed.
