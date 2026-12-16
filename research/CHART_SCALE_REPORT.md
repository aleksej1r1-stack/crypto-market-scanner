# TASK-041 — Chart scale fix

**Date:** 2026-12-16  
**Branch:** `fix/chart-scale`  
**PR:** [#97](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/97) — open, not merged  
**Source main revision:** `08ad4752b53351c979b71003e5c48d022bfecfbd`  
**PR base revision at final validation:** `a09bf8b8aa697f9b704d8c138a5fe714d07c956a`

## Changes
- Price autoscaling is protected from distant SMA200 values in Medium-term, Swing, and Scalping charts using a series autoscale provider that excludes SMA200 from the price range.
- SMA200 is drawn only where its values intersect the visible candle price envelope (with a small visual tolerance). When its latest value is outside that range, the chart subtitle reports the SMA200 value and whether price is above or below it.
- The independent volume scale remains constrained to the bottom 18% of the Medium-term chart; the main price scale reserves the lower 20% for volume.
- The selected interval control, localized interval labels, chart indicators, and strategy payloads remain intact.

## Frozen boundaries
- No strategy formulas, signal scoring, server-side calculations, backtests, or data collection were changed.
- No workflow file was modified.
- HTML retains exactly one inline script and one empty external script body.
- No merge into `main` was performed.
- Automated browser/phone visual smoke test was not available in this remote editing session.

## Validation
- GitHub Actions: **SUCCESS**
- Workflow: `Scanner tests`
- Run ID: `49772798797`
- Result: 263 unit tests passed; dashboard JavaScript and Cloudflare Worker syntax validated; 122 DOM IDs validated; workflow YAML validated.
- Run: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49772798797

## Git
- Implementation: `c4fc1349439d2fcf9573c6b0108f31d10995a086`
- Follow-up fixes: `3a2beea06c119b1cd76ea9336e0e5856422586cf`, `f2debc51aa0368a1862e10be2fc2806afc96d0de`
- Test alignment: `b6fffb7afc45196c1e1ed103b373482a151d514e`
- Final PR head: `b6fffb7afc45196c1e1ed103b373482a151d514e`
