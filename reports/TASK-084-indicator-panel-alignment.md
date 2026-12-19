# TASK-084 — indicator panel alignment

## Scope
Align all lower indicator panels with the price chart without changing indicator formulas, strategy rules, candle/price data, signal markers, chart scale behavior, indicator colors, or workflow files.

## Root cause
The existing panels were independent Lightweight Charts instances. They had separate right price-scale widths and each chart rendered its own full date-time axis. More importantly, RSI, MACD, StochRSI and CCI omit their initial warm-up values, so their chart time scales could be built from fewer time points than the candle chart. Copying the same logical range between those different time scales did not guarantee the same candle indices or plot coordinates. Crosshair movement was not propagated between independent chart instances.

## Changes
- Add an invisible time-anchor series with one point for every candle to every lower indicator chart, including RSI, MACD, ADX, KDJ, OBV, StochRSI and CCI. Refresh anchors only when the candle-time sequence changes (history prepend/new candle), not on every live price tick.
- Keep one logical visible range across the main chart and every registered indicator chart.
- Reserve each indicator chart's right-side plot gutter using the measured width of the main price scale.
- Show exactly one time axis on the lowest currently visible indicator panel (or on the price chart when no lower panel is visible).
- Synchronize crosshair time across every registered chart, clearing it together when the pointer leaves the chart group.
- Use compact Europe/Prague axis labels (DD.MM HH:mm); retain the full date-time formatter for detailed crosshair/candle information.
- Reapply plot-width and shared-axis alignment after resize and when extra indicator panels are created or toggled.

## Verification limits
Static regression tests cover full candle-time anchors, warm-up periods, history/live refresh, chart registration, range/crosshair synchronization, single-axis selection, shared plot gutter, all indicator panel types, compact tick labels, and the one-inline-script contract. GitHub Actions provides the repository test result. Physical Android device testing is not available in this execution environment; actual Android touch/visual behavior must be confirmed on the owner's phone.
