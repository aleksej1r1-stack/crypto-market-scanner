# TASK-067 — Medium-term 4h and Scalping 30m arrows

Date: 2026-12-17  
Base: `main`  
Branch: `fix/arrows-4h-30m-067`  
PR: #122 (open, not merged); do not merge.

## Scope
- Medium-term: show LONG / EXIT / HOLD signals on native 4h only.
- Swing: preserve the existing 1d arrows.
- Scalping: show signals on native 30m only.
- No arrows on 2h or other non-native intervals.
- No strategy calculations, signal payloads, thresholds or trade rules changed.

## Evidence from the latest published Pages artifact
Inspected Pages deployment run `50161960145`, artifact `17165488447`; scanner data generated at `2026-12-17T21:30:53Z`.

The published JSON contained:
- Medium-term: 552 events across 15 assets.
- Swing: 208 events across 15 assets.
- Scalping: 1,296 events across BTC / ETH / SOL.

Using the actual published event timestamps and the app's initial history windows:
- Medium-term 4h, first 1,000 bars: 74 marker events across assets.
- Swing 1d, first 1,000 bars: 125 marker events across assets.
- Scalping 30m, first 1,000 bars: 0 marker events across assets.
- Scalping 30m, 3,600 bars: 18 marker events across assets (BTC 10, ETH 2, SOL 6).

## Root causes
1. **Scalping 30m:** the chart initially requested only the latest 1,000 candles (~20.8 days). In the published snapshot the latest Scalping signal was from 2026-10-22, while the initial 1,000-bar window started around 2026-11-27. Therefore the marker builder correctly returned zero markers: the signal candles were not loaded yet. The history-on-scroll feature could eventually load them, but the phone's initial chart had no signal marker or jump hint.
2. **Medium-term 4h:** published signal history and the marker builder produce real 4h events (74 across assets in the first 1,000 bars). On a narrow viewport the latest event can be outside the initial visible 48–360-bar range, so the actual arrow is off-screen. The chart already has a mobile `Показати стрілку` hint; the loader now explicitly refreshes that hint after the final phone viewport range is applied, rather than relying only on an earlier layout pass.
3. **Swing 1d:** it already has signals in the initial 1,000-bar window (125 events across assets). Its chart loader, timeframe and marker behavior are left unchanged.

## Changes
- Scalping initial 30m history now requests 3,600 candles (four Binance pages of at most 1,000 each), enough to include the latest published signal dates for BTC / ETH / SOL.
- All other intervals retain the existing 1,000-candle initial request.
- The 3-year history boundary and prepend-on-scroll loader are preserved; the initial history expansion does not change signal timestamps or calculations.
- Medium-term explicitly re-syncs the mobile signal-jump hint after its final viewport range is applied.
- Scalping explicitly re-syncs the same hint after its initial phone chart range is applied.
- Added regression coverage using the committed real-published-data fixture: native 4h / 1d / 30m marker presence, zero Scalping markers in the old 1,000-bar window, positive Scalping markers in the 3,600-bar window, and 2h suppression.

## Browser verification limitation
A real headless Chromium phone-size run was attempted at 390×844 against both a local server and a local file copy. The execution environment blocked navigation with `net::ERR_BLOCKED_BY_ADMINISTRATOR`; the container also could not resolve the public GitHub Pages hostname. Therefore a rendered-browser screenshot / visual assertion could not be completed here. The real-data JavaScript regression tests are not represented as a substitute for browser rendering. Physical Android verification remains pending.

## Protected behavior audit
- No strategy calculation modules or rule files changed.
- No server JSON schema / signal payload changed.
- Swing chart implementation and 1d mapping unchanged.
- 2h and other non-native intervals remain blocked by the TASK-066 matcher and marker-application guard.
- One inline script retained.
- No workflow files changed.

## CI
- GitHub Actions **Scanner tests SUCCESS**, run **50164733141** (#457).
- **378 tests passed**.
- Dashboard JavaScript, Cloudflare Worker, 132 DOM IDs and workflow YAML validation passed.
- Tested head commit: `a40747f1f27488c3b677375966a2c0dee92adf87`.
- PR #122 remains open and unmerged.
