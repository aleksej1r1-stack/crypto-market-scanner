# TASK-003 — frozen protocol v2 (before calculations)

Frozen by owner approval: 2026-12-14. This supersedes the earlier market-cap-only eligibility protocol. No performance calculations may begin before this commit.

## Primary experiment: Binance Spot USDT rolling-volume universe, five years

- Evaluation interval: UTC 4H closes, from 2022-01-01 00:00 UTC through 2026-12-14 00:00 UTC (matching the fixed-14 baseline start), or the latest complete archived 4H close if archive coverage ends earlier. Report exact first/last timestamps and coverage.
- Warm-up data: download from at least 230 daily closes before 2022-01-01 so the first evaluated signals have fully formed SMA200 plus 30-day slope and six-bar volume history. Warm-up bars are indicator-only and excluded from performance.\n- Candidate assets: current Binance Spot exchangeInfo symbols with quoteAsset=USDT, status=TRADING and spot trading enabled, plus the 14 baseline symbols (BTC, TAO, FET, RENDER, VIRTUAL, GRT, ETH, SOL, INJ, NEAR, APT, SEI, ZEC, APE) so that known legacy archive series can still be tested. Historical symbols outside this current catalogue and these 14 baseline assets are not discoverable through the documented direct-file interface used here. Therefore this is a rolling-volume proxy over a current-symbol candidate pool, not a complete historical Binance market universe. Explicitly report survivorship bias and candidate-pool coverage.
- At each 4H signal close, compute rolling 24h USDT quote volume as the sum of quote-asset volume from the six latest fully closed 4H candles ending at or before that close. No future candle. If any of six bars is missing, candidate is ineligible at that timestamp.
- Liquidity floor: rolling 24h quote volume >= 5,000,000 USDT.
- Rank eligible candidates by that rolling 24h quote volume, descending; retain ranks 1–500. Ties: symbol ascending. The top-500 rank is formed after the liquidity and token-type exclusions.
- Only Binance Spot BASEUSDT; no BUSD, USDC, FDUSD, BTC-quoted, margin, futures, perpetual or other venues.
- Exclude fiat/commodity stablecoins and wrapped/bridged representations using a versioned, explicit symbol/asset exclusion list. Do not exclude native L1/L2 or liquid-staking assets by assumption. Publish the exact list used.
- Require >=230 fully closed daily candles before signal timestamp (SMA200 plus 30-day slope lookback). Daily SMA200 is aligned to the latest daily candle whose close timestamp is <= signal close.
- Incident exclusion is timestamped, not retroactive: ACE excluded from 2026-11-22 00:00 UTC until a documented clear timestamp; if no clear evidence, exclusion remains through sample end. Other incidents only when supported by a dated register and source. No invented incident windows.
- Every 4H signal is evaluated after candle close. Strategy A stays unchanged: MA20>MA50; previous close <= previous MA20 and current close > current MA20; RSI14 45–65 inclusive; close > aligned daily SMA200; daily SMA200 > value 30 completed daily bars earlier; next 4H open entry; reverse MA20/MA50 cross down exit; no RSI>80, stop, trailing stop or BTC filter.

## Ranking signals into top-15

For all Strategy A signals at the same 4H close, sort lexicographically:
1. Higher (MA20 / MA50 - 1) * 100 first.
2. Higher (daily SMA200 / daily SMA200 30 completed days earlier - 1) * 100 first.
3. Smaller abs(RSI14 - 55) first.
4. Higher rolling 24h USDT quote volume first.
5. Uppercase symbol ascending as deterministic tie-breaker.

No fitted composite score, weight optimization, parameter search or ranking changes after observing returns. Accept all signals if fewer than available slots. If more signals than slots, accept only the highest-ranked signals; reject the rest permanently (no queue). One open position per asset, maximum 15 portfolio positions. Each new position targets 5% of shared equity at entry; no leverage. If cash is insufficient, skip lower-ranked signals. Entry at next 4H open; exit at next 4H open after the confirmed reverse-cross candle. Fee 0.1% per side. Run slippage scenarios 0, 2, and 5 bps per side. Same-candle entry/exit conflicts must be resolved deterministically and documented; never use intrabar future information.

## Separate CoinGecko control experiment: approximately one year

- Use only CoinGecko historical market_chart data returned for each candidate ID, including timestamped market cap, total volume and price series.
- Candidate pool is the first 1,000 assets by current CoinGecko market-cap rank at collection time. Historical rank is reconstructed among these 1,000 candidates and the historical top 500 are retained. This is a convenience pool, NOT a historically complete universe; delisted and fallen-out-of-current-top-1,000 assets are absent. This pool is a convenience sample, NOT a historically complete universe; delisted and fallen-out assets are absent. Explicit survivorship and selection bias are mandatory.
- At each daily timestamp, reconstruct rank by market cap among candidates with a valid observation at or before that timestamp (no forward fill; no future data). Retain historical ranks 1–500 within this candidate pool. Apply 24h total-volume floor >= USD 5,000,000. Stablecoin/wrapped exclusions and 230 completed daily bars apply where the data supports them.
- Use only 4H price data if CoinGecko actually returns hourly points that can be safely resampled to closed 4H bars; otherwise this is a daily-resolution eligibility check only and must NOT be reported as a 4H Strategy A backtest.
- CoinGecko control window: most recent approximately 365 days available to the actual API response; record exact first/last timestamps, interval/granularity, candidate count, per-asset coverage, failures, and plan/access limitations. On HTTP 429 stop immediately and do not retry this source in this task; record NOT RUN and do not synthesize.
- Report CoinGecko results separately; never pool or compare its price series directly with Binance PnL.

## Reporting / integrity

- Criteria and this protocol are committed before performance calculations.
- Report candidate symbol count, bars downloaded/verified, 4H timestamps, mean/median/max eligible assets after filters, mean/median/max simultaneous signals, accepted trades, rejected signals, top-15 inclusion frequency, top-3 PnL contribution, yearly and half-period metrics, fees, and each slippage case when actually computed.
- Compare to fixed-14 baseline only with identical portfolio accounting and costs. If accounting differs or cannot be reproduced, mark comparison non-comparable.
- Distinguish: measured result, unavailable data, not run, and estimates. Never turn missing into zero.
- Explicitly discuss archive coverage, delisted-symbol completeness, survivorship bias, quote-volume ranking bias, and CoinGecko candidate-pool bias.
- Public data only, no API keys. Sequential requests with pauses. On HTTP 429 stop that source and report. Do not use Bybit or work around its 403.
- Research branch only. Do not modify main, production scanner, GitHub Pages or TASK-002 prototype.
