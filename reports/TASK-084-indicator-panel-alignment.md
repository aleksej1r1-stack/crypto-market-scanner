# TASK-084 — indicator panel alignment

## Scope
Align all lower indicator panels with the price chart without changing indicator formulas, strategy rules, candle/price data, signal markers, chart scale behavior, indicator colors, or workflow files.

## Root cause
Each Lightweight Charts instance rendered its own time axis and independently sized its right price scale. The existing logical-range synchronization therefore did not guarantee identical plot widths. Full date-time tick labels were also repeated on every panel, while crosshair synchronization was not shared between independent chart instances.

## Changes
- Hide time axes on all charts by default and show exactly one axis on the lowest currently visible panel (or on the price chart when no lower panel is visible).
- Reserve each indicator chart's right-side plot gutter using the measured width of the main price scale.
- Keep one logical visible range across the main chart, RSI, MACD, ADX and all separately created KDJ, OBV, StochRSI and CCI charts.
- Synchronize crosshair time across every registered chart, clearing it together when the pointer leaves the chart group.
- Use compact Europe/Prague axis labels (DD.MM HH:mm); retain the full date-time formatter for detailed crosshair/candle information.
- Reapply plot-width and shared-axis alignment after resize and when extra indicator panels are created or toggled.

## Verification limits
Static regression tests cover chart registration, range/crosshair synchronization, single-axis selection, shared plot gutter, all indicator panel types, compact tick labels, and the one-inline-script contract. GitHub Actions provides the repository test result. Physical Android device testing is not available in this execution environment; actual Android touch/visual behavior must be confirmed on the owner's phone.
