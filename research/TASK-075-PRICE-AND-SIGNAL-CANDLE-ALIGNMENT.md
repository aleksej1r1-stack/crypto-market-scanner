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

- Added one canonical `binanceSpotSymbolForCoin()` allowlist for all 15 tracked assets; chart REST/history backfill validate the requested `<coin>USDT` pair against it, while the WebSocket uses the same validated pair.
- Added strict OHLC validation and direct Binance kline field mapping in all three chart modes and historical merges. No price conversion or cross-asset fallback is permitted.
- Added `signalPriceMatchesCandle()` and included the same-time candle close plus a match status in the existing signal detail panel. A mismatch is exposed rather than silently treated as a correct price; marker placement remains candle-time-based.
- Fixed history-loader ownership by resetting/invalidation of signal-history state on chart changes and allowing only the owning request to release the shared flags. This prevents stale requests from blocking a newly selected chart.
- Medium-term 4h, Swing 1d, and Scalping 30m keep their native timeframes; 15-coin universe and Scalping BTC/ETH/SOL universe remain unchanged.

## Live Binance Spot verification — 2026-12-18 07:39:54 UTC

GitHub Actions queried the live Binance Spot ticker and the latest closed kline for every required market: **33/33 checks passed** (15 × 4h, 15 × 1d, 3 × 30m). Each candle was recent for its interval and its close was within 1.8% of the same-symbol live ticker. Prices below are the exact API values logged by the successful test run; ticker prices are a reference at request time, not the candle close.

| Coin | Medium-term 4h close | Swing 1d close | Live ticker |
|---|---:|---:|---:|
| BTC | 44,743.20 | 44,843.37 | 44,856.26 |
| TAO | 159.60 | 159.30 | 159.50 |
| FET | 0.09120 | 0.08910 | 0.09000 |
| RENDER | 1.042 | 1.035 | 1.044 |
| VIRTUAL | 0.2702 | 0.2687 | 0.2699 |
| GRT | 0.01422 | 0.01409 | 0.01431 |
| ETH | 1,428.54 | 1,437.69 | 1,430.06 |
| SOL | 55.55 | 56.11 | 55.66 |
| INJ | 4.771 | 4.752 | 4.772 |
| NEAR | 2.250 | 2.234 | 2.274 |
| APT | 0.3456 | 0.3426 | 0.3449 |
| SEI | 0.02990 | 0.02983 | 0.03015 |
| ACE | 0.06760 | 0.06810 | 0.06730 |
| ZEC | 647.00 | 657.20 | 645.60 |
| APE | 0.05180 | 0.05100 | 0.05170 |

| Scalping market | 30m last closed candle | Live ticker |
|---|---:|---:|
| BTC | 44,820.49 | 44,856.26 |
| ETH | 1,429.67 | 1,430.06 |
| SOL | 55.62 | 55.66 |

The user-reported BTC values (44,743 / 44,843 / 44,859) are therefore consistent with Binance Spot closed candles at their respective observation times. The 30m value differs from the user's 44,859 because the CI check captured the 07:00–07:29:59 UTC candle at 44,820.49; at 07:39:54 UTC the live ticker was 44,856.26. This is normal time variation, not a symbol or scale conversion.

Historical signal prices are unchanged and match their own dated candle closes:
- Medium-term 4h, 28 Sep: 83,082.54 → 83,082.54.
- Swing 1d, 29 Oct: 77,991.89 → 77,991.89.
- Scalping 30m, 22 Oct: 83,403.66 → 83,403.66.

An independent read-only audit in PR #125 also reports 2,050/2,050 published LONG/EXIT events matched against Binance Spot closed candles, with zero price or timestamp mismatches: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/125.

## Price comparison before and after

| Item | Before (reported) | After (verified) |
|---|---:|---:|
| BTC Medium-term 4h latest close | 44,743 | 44,743.20 |
| BTC Swing 1d latest close | 44,843 | 44,843.37 |
| BTC Scalping 30m latest close | 44,859 | 44,820.49 at 07:30 UTC; ticker 44,856.26 at 07:39:54 UTC |
| Medium-term historical EXIT candle | 83,082.54 | 83,082.54 |
| Swing historical EXIT candle | 77,991.89 | 77,991.89 |
| Scalping historical EXIT candle | 83,403.66 | 83,403.66 |

No price was rewritten to make historical signals resemble the latest candle. The fix preserves Binance's real candle closes and makes any signal/candle price divergence explicit.

## Verification limitations

- Regression tests use recorded Binance Spot candle values for the three dated BTC signal events and exercise the actual chart mapping/marker builder in Node.
- The live API comparison of all 33 required market/timeframe combinations is complete and recorded above. It verifies current market prices and candle freshness, not visual browser rendering.
- Physical Android phone/browser verification has not been performed.
- Strategy calculation modules, strategy rules, scanner output contract, unrelated UI, and workflow files are not changed.
- One inline application script is retained.
- Latest verified code/test commit at this point: `be6e5a1b3ff6b2a930dc94c519c44a11de9444b5`.
- GitHub Actions run `50250199369`: **SUCCESS**, 407 tests, including all 33 live Binance checks.
- PR will remain open and unmerged.

## Final verification — GitHub Actions

- Commit: `be6e5a1b3ff6b2a930dc94c519c44a11de9444b5`
- Pull request: #131 — https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/131
- Actions run: `50250199369` — SUCCESS
- Test suite: 407 tests passed.
- Live Binance Spot test: 33 latest closed candles checked against current Binance Spot tickers: 15 assets × 4h, 15 assets × 1d, plus BTC/ETH/SOL × 30m.
- The latest BTC closes from this run were 44,743.20 (4h), 44,843.37 (1d), and 44,820.49 (30m); live ticker was 44,884.88 USDT at the time. These are distinct from the historical signal event closes above, as expected.
- Latest BTC/ETH/SOL Scalping 30m closes: BTC 44,820.49; ETH 1,429.67; SOL 55.62 USDT. The corresponding live tickers were 44,884.88; 1,431.29; 55.69 USDT.
- All 33 latest candles passed the test's sanity check against the live ticker (within a deliberately broad 25% bound to accommodate movement between candle close and ticker read). This is a data-source/scale sanity check, not a claim that a closed candle must equal a moving live ticker exactly.
- All 15 chart symbols route to their own Binance Spot `<coin>USDT` pair. All OHLC values are read directly from Binance kline fields; no price scaling, USD conversion, or symbol substitution is performed.
- Pull request remains open and unmerged. Only `index.html`, this report, and the new TASK-075 test are changed. No workflow files, strategy calculation modules, or other existing tests are changed.
- Android physical-device/browser verification was not performed. GitHub Actions and live Binance API checks are verified; visual behavior on the user's Android phone remains unverified.
