# TASK-075 — Binance candle identity and signal-price alignment

Date: 2026-12-18
Branch: `fix/signal-candle-price-alignment-075`
Base: `main`

## Findings: price discrepancy root cause

The reported values were compared across different timestamps:
- The chart values around 44.7k–44.9k are the latest BTCUSDT Spot candle prices on 18 December 2026.
- The signal values are historical event prices, not current prices:
  - Medium-term 4h EXIT: 2026-09-28 11:59:59.999 UTC, 83,082.54 USDT.
  - Swing 1d EXIT: 2026-10-29 23:59:59.999 UTC, 77,991.89 USDT.
  - Scalping 30m EXIT: 2026-10-22 01:59:59.999 UTC, 83,403.66 USDT.
- Historical Binance Spot references confirm the matching event candles:
  - BTCUSDT 4h, 2026-09-28 08:00 UTC candle close = 83,082.54: https://huggingface.co/datasets/vaquum/binance_btcusdt_4h_klines/viewer/default/train?p=147
  - BTCUSDT 1d, 2026-10-29 candle close = 77,991.89: https://chartexchange.com/symbol/crypto-btcusdt/historical/?exchange=binance
  - BTCUSDT 30m, 2026-10-22 01:30 UTC candle close = 83,403.66: the final 15m segment of that 30m candle closes at the same value: https://huggingface.co/datasets/vaquum/binance_btcusdt_15m_klines/viewer/default/train?p=2385
- Therefore the reported 83k/77k values are not the current candle and must not be compared to the 18 December close. No evidence was found of a wrong BTC symbol, USD/USDT conversion, foreign coin, or stale current-candle data in the chart request path. The chart requests Binance Spot `<coin>USDT` and maps kline OHLC directly from fields [1]–[4].

## Actual code defect found

The chart history loader used shared flags `chartSignalHistoryLoading` and `chartHistoryLoading`. When a chart was switched while a signal-history backfill was awaiting Binance:
1. `clearChartForPendingLoad()` reset `chartHistoryLoading` but did not invalidate/reset `chartSignalHistoryLoading`.
2. The new chart's `ensureChartHistoryForSignals()` returned early because the old operation still owned the shared loading flag.
3. The old operation's `finally` could clear the signal flag but, because its request ID was stale, leave the new chart's history flag locked. Older candles and historical arrows could then fail to load automatically.

This race explains missing historical arrows after switching strategy/coin. It does not make the latest BTC close 44k incorrect.

## Changes

- Added one canonical `binanceSpotSymbolForCoin()` mapping for all 15 tracked assets; chart REST, history backfill, daily SMA request, and WebSocket use the same explicit Binance Spot symbol.
- Added strict OHLC validation and direct Binance kline field mapping in all three chart modes and historical merges. No price conversion or cross-asset fallback is permitted.
- Added `signalPriceMatchesCandle()` and included the same-time candle close plus a match status in the existing signal detail panel. A mismatch is exposed rather than silently treated as a correct price; marker placement remains candle-time-based.
- Fixed history-loader ownership by resetting/invalidation of signal-history state on chart changes and allowing only the owning request to release the shared flags. This prevents stale requests from blocking a newly selected chart.
- Medium-term 4h, Swing 1d, and Scalping 30m keep their native timeframes; 15-coin universe and Scalping BTC/ETH/SOL universe remain unchanged.

## Price comparison

| Check | Before (reported live site) | Correct reference after alignment |
|---|---:|---:|
| BTC latest Medium-term 4h candle, 18 Dec | ~44,743 | Keep Binance Spot latest close; no conversion |
| BTC latest Swing 1d candle, 18 Dec | ~44,843 | Keep Binance Spot latest close; no conversion |
| BTC latest Scalping 30m candle, 18 Dec | ~44,859 | Keep Binance Spot latest close; no conversion |
| Medium-term historical EXIT, 28 Sep | 83,082.54 | Same-time Binance 4h close 83,082.54 |
| Swing historical EXIT, 29 Oct | 77,991.89 | Same-time Binance 1d close 77,991.89 |
| Scalping historical EXIT, 22 Oct | 83,403.66 | Same-time Binance 30m close 83,403.66 |

Latest-candle values above are preserved, not rewritten to historical signal prices. Exact live latest closes for every one of the 15 coins and all three timeframes require a live deployed-site/API run; the automated test validates symbol routing and OHLC conversion for all tracked symbols, plus the three dated BTC signal/candle examples.

## Verification limitations

- Regression tests use recorded Binance Spot candle values for the three dated BTC signal events and exercise the actual chart mapping/marker builder in Node.
- Automated checks do not substitute for a live API comparison of all 15 coins at the exact time of the run.
- Physical Android phone/browser verification has not been performed.
- Strategy calculation modules, strategy rules, scanner output contract, unrelated UI, and workflow files are not changed.
- One inline application script is retained.
- PR will remain open and unmerged.
