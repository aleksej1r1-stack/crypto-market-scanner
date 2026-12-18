# TASK-077 — Indicator panel selection and synchronization

## Scope
Repair only chart indicator panels in Medium-term (4h), Swing (1d), and Scalping (30m). Strategy calculations, candle/price feeds, signal markers, blue tap feedback, and workflow files are out of scope and remain unchanged.

## Root causes
1. The MACD panel tab set `current.macd=true` in saved preferences but did not set the actual `[data-indicator="macd"]` control's `aria-pressed` state. `syncIndicatorVisibility()` reads that control, so the tab could be highlighted while the MACD histogram and lines stayed hidden.
2. The visibility logic did not consistently bind the MACD panel to the active lower-panel selection. A selected tab and the panel visibility could disagree.
3. RSI and MACD panels can be hidden when their chart instances are created. Resizing on reveal was incomplete: only RSI had an explicit post-reveal range/size sync. The additional indicator chart used a width-derived range instead of the price chart's actual visible range, so dates and the right edge could diverge.
4. KDJ, OBV, StochRSI, and CCI shared one reused panel element rather than having their own panel containers.
5. RSI price lines supplied both a title and an axis value, producing duplicated labels. Medium-term and the shared Swing/Scalping path also used decimal axis formatting.

## Changes
- Selecting MACD or RSI now enables the corresponding real indicator toggle as well as selecting its lower panel.
- MACD and RSI panel visibility now requires both the indicator toggle and matching active panel selection.
- RSI, MACD, and the active additional indicator are resized and aligned to the main price chart's visible logical range when revealed or resized.
- Additional indicators now have distinct KDJ, OBV, StochRSI, and CCI panel/chart elements. Their chart range follows the main chart in both directions; subscriptions are removed when the active additional chart is replaced.
- Additional indicator series are refreshed when historical candles are prepended and when the latest candle updates.
- RSI 30/50/70 reference lines remain, but duplicated line titles are removed and RSI axis labels use integer formatting.
- Regression tests cover MACD toggle/panel behavior, independent additional panels, shared time range/resize behavior, and single integer RSI labels.

## Protected behavior
- No strategy rules or indicator formulas were changed.
- No candle, price, signal-arrow, or blue tap-feedback logic was changed.
- No workflow files changed.
- Exactly one inline application script remains (plus the existing external library script).
- Android physical-device verification has not been performed and is not claimed. Please verify the panel switching and alignment on the owner's phone after deployment.

## Verification
- GitHub Actions run: **50328083050 — SUCCESS**.
- Job: `test`, job ID `155248181760`.
- Result: `Ran 416 tests`; dashboard JavaScript validated; 137 DOM IDs validated.
- The successful run validates implementation and regression-test commit `8bbd61c173d827d9312b938fbf01807bbbf04f1c`.
- An earlier run (`50327820962`) exposed three stale assertions that still expected the old RSI-only visibility path and duplicate RSI labels. Those test expectations were updated; the successful rerun above passed.
- This report-only follow-up commit records the successful run; it does not change application code.


## Follow-up — one visible lower indicator at a time
The owner reported that RSI remained visible above KDJ on the phone. The follow-up fix makes lower-panel visibility exclusive:
- RSI is hidden in the initial HTML state (MACD is the default selected panel).
- A single `syncLowerIndicatorPanelVisibility()` maps the active tab to exactly one visible panel among MACD, RSI, KDJ, OBV, StochRSI, and CCI.
- Every non-selected panel gets both the `hidden` attribute and an inline `display:none!important` guard. This prevents strategy-mode CSS display rules from keeping an inactive panel visible.
- Selecting a panel applies exclusivity immediately and again after the indicator-specific chart is rendered.
- Added a regression test for exclusive visibility and initial RSI hidden state.

No strategy calculations, prices/candles, signal arrows, or blue tap feedback were changed. Android physical-device verification remains unperformed and is not claimed.

Follow-up implementation/test commit: `86b7b02f3caa70870508fc85fa662cd1c5916e16`.
Follow-up GitHub Actions run: **50331626616 — SUCCESS** (job `155260506465`).
- The successful follow-up validates the exclusive-panel implementation and updated tests at commit `1379fd38b721b16918e4c6bb90060581c1c74deb`.
- Result: `Ran 417 tests`; JavaScript validated; 137 DOM IDs validated.
- An intermediate run (`50331535735`) caught one remaining stale MACD assertion in the regression suite. Updated that expectation; the final run above passed.
