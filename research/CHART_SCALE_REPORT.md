# TASK-041 — Chart scale fix

**Date:** 2026-12-16  
**Branch:** `fix/chart-scale`  
**Base:** `main` at `08ad4752b53351c979b71003e5c48d022bfecfbd`

## Changes
- Price autoscaling is protected from distant SMA200 values in Medium-term, Swing, and Scalping charts using a series autoscale provider that excludes SMA200 from the price range.
- SMA200 is drawn only where its values intersect the visible candle price envelope (with a small visual tolerance). When its latest value is outside that range, the chart subtitle reports the SMA200 value and whether price is above or below it.
- Existing independent volume scale remains constrained to the bottom 18% of the Medium-term chart; the main price scale reserves the lower 20% for volume.
- The selected interval control, localized interval labels, chart indicators, and strategy payloads remain intact.

## Frozen boundaries
- No strategy formulas, signal scoring, server-side calculations, backtests, or data collection were changed.
- No workflow file was modified.
- HTML retains exactly one inline script and one empty external script body.
- Changes are limited to `index.html`, this report, and chart-scale contract tests.
- Pull request targets `main` and is intentionally left unmerged.

## Validation
- Contract tests added for SMA200 scale isolation, visible-range display/fallback label, bottom volume allocation, preserved hour selector, and one-inline-script contract.
- GitHub Actions test result and run ID: pending CI.
- Automated browser/phone visual smoke test: not available in this remote editing session.

## Git
- Implementation commit: pending.
- Pull request: pending.
