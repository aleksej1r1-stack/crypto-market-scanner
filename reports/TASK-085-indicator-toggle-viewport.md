# TASK-085 — preserve chart viewport when toggling indicators

## Scope
Fix only horizontal chart movement caused by showing/hiding indicator panels. Keep prices, strategy rules/signals, timeframe selection, chart scale settings, colors/theme, and workflows unchanged.

## Root cause
Two lifecycle paths could disturb the active candle range when a panel became visible:
- Newly created KDJ, OBV, StochRSI, and CCI charts called `fitContent()` before joining the shared time-scale group. That initializes a different range and can feed a range change into the linked chart group.
- Panel visibility/resize work resized chart instances and synchronized their ranges without freezing the main price chart's current logical range. A resize or newly visible chart could therefore propagate its adjusted range back to the price chart.

## Changes
- Capture the main price chart's visible logical range before indicator toggle actions and suppress linked-range feedback during the synchronous layout change.
- After panel layout/resize, restore the captured range to every registered chart, keeping the same first/last visible candle and scale.
- Make the resize pass preserve the main chart range while resizing panels and refreshing alignment.
- Initialize newly created extra indicator charts from the current price-chart range instead of calling `fitContent()`.
- Use the same preservation path for indicator controls and lower-panel controls; saved preferences still use the existing initialization path, with the resize preservation applied when charts are laid out.

## Verification
- Added `tests/test_task085_indicator_toggle_viewport.py` for range capture/restore, resize feedback suppression, new-panel initialization, all lower-panel registration, saved preferences, and one-inline-script/strategy guards.
- Workflow files are not changed.
- No physical laptop or narrow-screen browser session was available in this execution environment; actual browser animation/visual behavior remains unverified until owner testing.
