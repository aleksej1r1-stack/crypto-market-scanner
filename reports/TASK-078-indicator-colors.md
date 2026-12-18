# TASK-078 — chart indicator colors

## Result

Replaced the ambiguous/reused indicator colors with one centralized palette of 11 unique CSS color tokens. Both chart series and indicator-menu swatches read the same tokens, so the legend marks cannot drift away from their chart lines.

The most visible collision is fixed: **MA200 is pink (#F472B6), EMA50 is orange (#FB923C)**.

## Color map

| Indicator | Hex | Display color |
|---|---:|---|
| MA20 | `#60A5FA` | Blue |
| MA50 | `#A78BFA` | Violet |
| MA100 | `#22D3EE` | Cyan |
| MA200 | `#F472B6` | Pink |
| EMA20 | `#2DD4BF` | Teal |
| EMA50 | `#FB923C` | Orange |
| Bollinger Bands (upper / middle / lower) | `#E879F9` | Fuchsia |
| VWAP | `#E2E8F0` | Silver |
| Ichimoku Span A | `#818CF8` | Indigo |
| Ichimoku Span B | `#C4B5FD` | Light lilac |
| Supertrend | `#94A3B8` | Blue-grey |

Every token is unique. The palette avoids the signal colors used by LONG (green), HOLD (yellow), and EXIT (red). The three Bollinger lines intentionally share one distinct Bollinger color because they are the upper/middle/lower parts of the same indicator.

## Root cause

- Several overlays reused the same hue family (Bollinger and MA50/Supertrend used yellow; Ichimoku spans overlapped with LONG/EXIT signal hues).
- MA200 and EMA50 both used purple-family colors.
- The indicator menu did not show a color key beside the relevant names.

## Changes

- Added 11 centralized CSS color tokens.
- Updated MA20/50/100/200, EMA20/50, Bollinger Bands, VWAP, Ichimoku Span A/B, and Supertrend series to use those tokens.
- Updated Swing and Scalping SMA200 series to use the MA200 token as well as Medium-term.
- Added matching colored swatches beside all 11 indicator names. The swatches and plotted lines reference the same CSS variables.
- Added regression tests for unique palette values, EMA50/MA200 separation, signal-color separation, swatch mapping, and the chart-builder color wiring.

## Scope protection

- No strategy calculations, conditions, thresholds, or trading rules changed.
- No candle/price fetching or display logic changed.
- No signal arrows or LONG/HOLD/EXIT colors changed.
- No RSI/MACD lower-panel code changed.
- No blue tap-feedback behavior changed.
- No workflow file changed.
- Exactly one inline application script remains (plus the existing external library script).

## Verification

- GitHub Actions **Scanner tests**: [run 50334558237 — SUCCESS](https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/50334558237).
- Tested implementation/test commit: `f13a09087d1605a1d10f1cb5638eee87d118e700`.
- Test result: **420 tests passed**.
- Dashboard JavaScript, Cloudflare Worker JavaScript, 137 DOM IDs, and workflow YAML validation all passed.
- PR: [#137 — TASK-078: distinct chart indicator colors](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/137).
- The report-only commit is separate from the tested code commit.

## Android verification

No physical Android browser/device test was performed. The CI validates source/tests and JavaScript syntax; it does not prove the swatches and line visibility on the owner's phone. Android visual verification remains unverified.

## Status

PR is open and unmerged. Do not merge automatically.
