# Scalping — isolated strategy specification

Status: **implemented as an isolated signal module; not enabled in production**.

## Inputs
- Closed 1m, 5m and 15m candles for the same symbol and market mode.
- The caller must set `closed_candles_only=true`; the module refuses an unconfirmed feed.
- At least 30 candles per timeframe.

## Entry conditions
- 15m EMA 9/21 defines the trend direction.
- Both 1m and 5m EMA 9/21 must agree with that direction.
- The selected signal timeframe (1m or 5m) must be on the correct side of its 20-candle VWAP.
- RSI(14): 52–70 for LONG; 30–48 for SHORT.
- Last completed candle volume must be at least 1.5 times the average volume of the preceding 20 candles.

## Risk geometry
- Stop is placed beyond the lowest low / highest high of the last 10 signal-timeframe candles, with a 0.1% buffer.
- Reject stop distances below 0.15% or above 1.2%.
- Initial target is 1.5R.
- Score is a fixed setup classification (80), not a probability or win-rate estimate.
- Fees, spread, slippage, funding, liquidity and market impact are not yet modeled. A warning is attached to every signal.

## Deliberate limitations
- This module does not fetch data, run a WebSocket, render signals in the dashboard, or place orders.
- It is not registered in the production pipeline and does not change Classic 4H.
- GitHub Pages is static. A continuously running WebSocket consumer requires a separate persistent backend/worker. That hosting decision is still open.
- Before activation: connect a verified closed-candle data feed, add cost/liquidity filters, backtest with fees and slippage, and paper-trade.
