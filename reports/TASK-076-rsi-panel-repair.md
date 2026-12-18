# TASK-076 — RSI panel repair

## Confirmed causes

1. Selecting the RSI lower-chart tab stored `rsi=true` in localStorage but did not set the actual `[data-indicator="rsi"]` control to pressed. The chart visibility synchronizer reads that control to decide whether the RSI series is visible. This allowed the RSI panel to be selected while its line remained hidden.
2. The RSI chart is initially hidden whenever another lower indicator is selected. The main chart can therefore receive its visible logical range while the RSI chart has zero width. When the RSI panel is later shown, its resize was applied, but its visible time range was not explicitly copied from the price chart. The panel could consequently show a different date window or unused space on the right.
3. Swing/Scalping RSI used the same RSI calculation and a 0–100 autoscale provider, but the hidden-series state above prevented the line from contributing/rendering reliably. The RSI scale is now explicitly assigned to the right axis with normal mode and zero top/bottom margins in all three strategy chart paths.

## RSI-only changes

- Selecting the RSI tab now enables the RSI series control as well as selecting the RSI panel.
- Turning RSI off hides the RSI panel; turning it on selects the RSI panel and makes the series visible. MACD controls and calculations are unchanged.
- RSI is explicitly bound to the right price scale, fixed to 0–100, with 30/50/70 reference levels.
- After the RSI panel is revealed or resized, its chart width/height and visible logical range are aligned to the main price chart. Normal pan/zoom synchronization remains in place.
- The RSI calculation itself (`rsiValues`, period 14), price candles, strategy calculations, signal arrows, and other indicators are unchanged.

## Verification

- Regression tests cover tab/toggle state, fixed RSI scale, and RSI time-range alignment.
- Exactly one inline script remains; workflow files are not changed.
- GitHub Actions PR validation for implementation/test commit `45cf9ced4fb5c7fefe1558204e0b360b02356b86`: run **50321592846 — SUCCESS**; **412 tests passed**; dashboard JavaScript and Cloudflare Worker syntax validated; 128 DOM IDs checked. The follow-up report-only commit records this result.
- No physical Android device was available for hands-on testing. The owner should verify the deployed RSI panels on the phone after merge.
