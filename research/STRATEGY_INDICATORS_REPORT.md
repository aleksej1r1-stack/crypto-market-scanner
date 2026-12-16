# TASK-039 — Strategy indicators report

**Date:** 2026-12-16  
**Branch:** `feature/strategy-indicators`  
**Scope:** presentation-only changes in `index.html`.

## Implemented
- Medium-term: MA20/MA50, daily SMA200 from closed 1D candles, RSI(14) reference levels 45/50/65, and LONG/EXIT markers sourced from the existing server strategy state.
- Swing: existing Donchian High 55 / Low 20 and SMA200 remain; server-provided signal, breakout, and exit prices are drawn as chart price levels when present.
- Scalping: existing 30m Donchian 55/20 remains; a higher-timeframe 4h MA200 display line and server-provided signal/breakout/exit levels are drawn. The experimental warning remains.
- Intraday remains disabled and displays no indicators.
- Added Ukrainian descriptions of indicator meaning and LONG/HOLD/EXIT states below the chart.
- Hid the generic timeframe selector and unrelated indicator controls/panels; strategy chart titles no longer expose the internal timeframe.
- Kept exactly one inline script. The external Lightweight Charts script tag remains empty and unchanged.

## Non-changes
- No strategy signal rules, formulas, scoring, backtests, server-generated calculations, or data collection were edited.
- No GitHub Actions workflow was changed.
- No merge to `main` was performed.

## Validation
- JavaScript inline-script parse: **SUCCESS**.
- Static checks: **SUCCESS** — exactly two script tags total, exactly one inline script, empty external script body, no visible `Стратегія A` text, no visible timeframe selector, and strategy-specific indicator sections present.
- Browser visual smoke test: not run in this remote repository session.
- GitHub Actions: pending PR workflow check.

## Git
- Implementation commit: `683d03411540722a1850e5a59cd7cbf7325f3e16`
- Report commit: pending
- PR: pending
- Workflow run ID: pending
