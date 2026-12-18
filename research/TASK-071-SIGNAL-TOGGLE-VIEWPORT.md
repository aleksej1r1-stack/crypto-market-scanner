# TASK-071 — Keep chart at its current/latest candles when toggling strategy arrows

## Defect
Turning the **Сигнали стратегії** indicator on/off could disturb the chart's current visible range while marker state was reapplied. The user expects the chart to remain at the latest candles (or, if they deliberately scrolled back, remain at that same historical viewport).

## Fix
- Capture the current visible logical range before changing the strategy-signal toggle.
- Reapply markers and indicator visibility as before.
- Restore the captured range on the same chart instance after the marker update has rendered.
- Do not restore or navigate if there was no chart/range at click time.
- Keep the explicit **Показати стрілку** action separate; it remains the only control that intentionally jumps to the latest historical strategy signal.

## Protected scope
- No strategy calculations, signal timestamps/prices, candle loading, timeframe mapping, history loader, or scanner data contract changed.
- No workflow files changed.
- Exactly one inline application script remains.
- Change limited to the strategy-signal indicator click behavior plus regression tests.

## Validation
Automated source regression tests verify viewport capture/restore, same-chart guard, separation from explicit historical-signal navigation, and the single-inline-script constraint. A real mobile/browser visual check is still required after deployment; this PR does not claim that check.
