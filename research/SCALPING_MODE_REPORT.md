# TASK-034 — Scalping mode and 30m chart

## Scope
Implemented on `feature/scalping-mode` from the repository's `main` codebase. This task adds an experimental server-calculated Scalping mode for BTC, ETH and SOL only. Intraday remains preparing. Strategy A (medium-term) and Swing calculation rules are not modified.

## Frozen strategy
- Spot only; BTC / ETH / SOL.
- Signal timeframe: 30 minutes.
- LONG: a completed 30m close is above the highest high of the preceding 55 completed 30m candles and above the latest fully closed 4h SMA200.
- HOLD: a LONG position has been opened and no exit condition has occurred.
- EXIT: a completed 30m close is below the lowest low of the preceding 20 completed 30m candles.
- NEUTRAL: no active position or signal.
- Signal price is the close of the candle that generated LONG or EXIT; current Spot price is shown separately.
- Server publishes states and chart OHLC/channel values under `scanner-data.json` → `scalping`. The browser does not recalculate strategy state.

## Interface
- Scalping added to the strategy selector, restricted to BTC / ETH / SOL and 30m Spot.
- LONG / HOLD / EXIT / NEUTRAL groups show signal/entry close, current price, Donchian levels, and candle/signal timestamps.
- 30m candlestick chart includes Donchian High 55, Donchian Low 20 and the signal marker.
- Exactly one inline script remains. The external Lightweight Charts script tag retains an empty body.
- Existing workflow files were not changed.

## Experimental warning
**The strategy has not passed the frozen selection rule and remains experimental.** TASK-033 measured Donchian 55/20 + 4h MA200 at +0.56% net with taker fees, Profit Factor 1.067, and a negative first half. Enabling this display mode is not evidence of profitability and does not change the selection decision.

## Validation
GitHub Actions validation is tracked in PR #92. The first run exposed a synthetic test-fixture timestamp alignment issue: the 30m candles in the test fixture did not overlap the 200-bar 4h history, so a valid closed 4h SMA200 was unavailable at the test candle timestamps. The fixture has been corrected to align its 30m timeline after the 200 completed 4h candles. The final run ID and result are recorded after the rerun.

## Scope protection
- No production workflow file changed.
- No changes intended to Strategy A / medium-term or Swing calculation modules.
- No PR merge performed.
