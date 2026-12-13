# Five-year Binance Spot 4H v1 reproduction — 15 assets

**Status:** completed successfully  
**Workflow run:** [Research — 15-asset five-year v1 reproduction, run #4](https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49084574422)  
**Research commit:** `9a3460f97eac9a02172c9f26b9895645220f3575`  
**Generated:** 2026-12-13 08:01:24 UTC  
**Artifact:** `research-five-year-15-asset-v1` (ID `16664260075`)  
**Requested window:** 2021-12-13 through 2026-12-12 UTC

## Executive summary

The reproduction downloaded and validated Binance Spot 4H OHLCV history for all 15 assets (15/15 available). The frozen v1 strategy generated **1,050 trades** across the 15-asset universe.

In the shared-capital simulation, starting with 10,000 USDT and targeting 5% of current equity per new position, the 0 bps additional-slippage case ended at **7,538.32 USDT**: **−24.62% total return**, with **48.22% maximum drawdown**. Trading fees of 10 bps per side are included. The portfolio reached at most 15 simultaneous positions; no entries were skipped for lack of cash.

This is a research result, not a live-trading result or a recommendation.

## Frozen v1 rules (unchanged)

- Binance Spot only; USDT quote; long-only; no leverage.
- Signal is evaluated on a completed 4H candle; entry/exit execution is at the next 4H open.
- Entry: SMA20 crosses above SMA50, close is above SMA50, and Wilder RSI14 is in [50, 70].
- Exit: SMA20 crosses below SMA50 or Wilder RSI14 is above 80.
- Fees: 10 bps per side.
- Additional slippage scenarios: 0, 2, and 5 bps per side.
- No stop-loss or take-profit.
- Indicator warm-up uses each market's first available history; no pre-listing candles are invented.

## Shared-capital portfolio — primary overall result

Initial equity: **10,000 USDT**. Each new position targets 5% of current equity. Simultaneous entries are allocated pro-rata.

| Additional slippage per side | Trades | Win rate | Ending equity | Total return | Maximum drawdown | Profit factor |
|---:|---:|---:|---:|---:|---:|---:|
| 0 bps | 1,050 | 32.76% | 7,538.32 USDT | **−24.62%** | **48.22%** | 0.892 |
| 2 bps | 1,050 | 32.48% | 7,382.19 USDT | −26.18% | 48.51% | 0.885 |
| 5 bps | 1,050 | 32.38% | 7,154.11 USDT | −28.46% | 48.94% | 0.874 |

The 0 bps case still includes the fixed 10 bps-per-side trading fee. “0 bps” means no *additional* slippage.

## Per-asset results — independent accounts

Each row below is a separate compounding simulation that starts with 10,000 USDT for that asset. These figures are **not** the contribution of each coin to the shared-capital portfolio.

| Asset | Trades | Win rate | Return | Maximum drawdown | Profit factor |
|---|---:|---:|---:|---:|---:|
| BTC | 81 | 34.57% | −32.26% | 46.07% | 0.809 |
| TAO | 48 | 29.17% | −53.06% | 88.46% | 0.755 |
| FET | 84 | 32.14% | −70.05% | 75.66% | 0.767 |
| RENDER | 34 | 38.24% | +1.96% | 52.06% | 1.009 |
| VIRTUAL | 26 | 23.08% | −66.54% | 73.80% | 0.332 |
| GRT | 87 | 29.89% | −76.38% | 79.97% | 0.646 |
| ETH | 93 | 39.78% | −40.42% | 66.63% | 0.831 |
| SOL | 90 | 32.22% | −57.24% | 72.54% | 0.760 |
| INJ | 90 | 37.78% | +13.64% | 81.38% | 1.016 |
| NEAR | 85 | 36.47% | −10.19% | 73.21% | 0.981 |
| APT | 65 | 29.23% | −81.21% | 84.63% | 0.565 |
| SEI | 47 | 36.17% | −9.29% | 74.61% | 0.975 |
| ACE | 47 | 27.66% | −66.13% | 79.28% | 0.622 |
| ZEC | 89 | 30.34% | −68.51% | 82.36% | 0.702 |
| APE | 84 | 27.38% | −70.53% | 86.63% | 0.774 |
| **Total** | **1,050** | — | — | — | — |

Only RENDER and INJ were positive in the independent 0 bps simulations. Their drawdowns were still large (52.06% and 81.38%, respectively). A positive final return does not imply a low-risk strategy.

## Comparison with the legacy CSV (684 trades)

The supplied `bektest-5-rokiv-uhody.csv` contains 684 rows and only six fields: coin, entry/exit UTC text, entry/exit prices, and return after fees. It does not contain the source candles, source hashes, code revision, full indicator configuration, or execution details.

A direct timestamp comparison produces no exact entry matches. When the legacy entry and exit timestamps are both shifted forward by exactly four hours, the comparison gives:

- **650 of 684** legacy entries match a fresh v1 entry for the same asset and timestamp (after the +4h alignment).
- **449 of those 650** also have the same exit timestamp after the same alignment.
- **201 of the 650** have a different exit timestamp.
- **34 legacy entries** have no matching entry in the fresh replay.
- Conversely, **400 fresh v1 entries** have no counterpart among the 684 legacy rows.
- Among the 650 matched entries, 603 have entry prices within 0.1% of the fresh replay's entry price.

Per-asset comparison:

| Asset | Legacy CSV trades | Fresh v1 trades | Entry matches after +4h | Same exit after +4h |
|---|---:|---:|---:|---:|
| BTC | 45 | 81 | 42 | 22 |
| TAO | 30 | 48 | 30 | 18 |
| FET | 50 | 84 | 48 | 34 |
| RENDER | 23 | 34 | 21 | 14 |
| VIRTUAL | 18 | 26 | 15 | 10 |
| GRT | 50 | 87 | 49 | 32 |
| ETH | 62 | 93 | 58 | 36 |
| SOL | 58 | 90 | 57 | 40 |
| INJ | 59 | 90 | 56 | 43 |
| NEAR | 62 | 85 | 59 | 41 |
| APT | 41 | 65 | 38 | 28 |
| SEI | 30 | 47 | 28 | 21 |
| ACE | 39 | 47 | 37 | 30 |
| ZEC | 57 | 89 | 53 | 34 |
| APE | 60 | 84 | 59 | 46 |
| **Total** | **684** | **1,050** | **650** | **449** |

### Interpretation of the mismatch

The ledgers **do not match**. The four-hour timestamp difference is systematic. A likely explanation is a timestamp convention difference: the legacy CSV appears to timestamp the signal candle, while the fresh v1 ledger timestamps the actual next-4H-open fill. The close entry-price agreement for most matched trades supports this interpretation. This should not be described as a proven timezone error.

That convention explains the 4-hour offset, but it does **not** explain the remaining differences: 34 legacy entries are absent from the fresh replay, 400 fresh entries are absent from the legacy ledger, and 201 matched entries have different exits. The legacy file does not preserve enough information to determine conclusively whether these remaining differences come from different signal/exit implementation, indicator details, historical candle source, symbol history, or execution assumptions. We must not change frozen v1 rules to force a match.

The fresh replay is reproducible from the archived Binance Spot 4H datasets and the frozen v1 code. The legacy CSV is useful as a comparison reference, but not as a fully reproducible specification.

## Data coverage and special cases

All 15 requested symbols were available on Binance Spot. Not every asset has five full years of listing history:

| Asset | 4H candles | First available UTC |
|---|---:|---|
| BTC | 10,956 | 2021-12-13 00:00 |
| TAO | 5,853 | 2024-04-11 12:00 |
| FET | 10,956 | 2021-12-13 00:00 |
| RENDER | 5,218 | 2024-07-26 08:00 |
| VIRTUAL | 3,663 | 2025-04-11 12:00 |
| GRT | 10,956 | 2021-12-13 00:00 |
| ETH | 10,956 | 2021-12-13 00:00 |
| SOL | 10,956 | 2021-12-13 00:00 |
| INJ | 10,956 | 2021-12-13 00:00 |
| NEAR | 10,956 | 2021-12-13 00:00 |
| APT | 9,096 | 2022-10-19 00:00 |
| SEI | 7,293 | 2023-08-15 12:00 |
| ACE | 6,545 | 2023-12-18 04:00 |
| ZEC | 10,956 | 2021-12-13 00:00 |
| APE | 10,389 | 2022-03-17 12:00 |

RENDER policy: use `RENDERUSDT` only from its own first available candle. Do not stitch old `RNDRUSDT` candles across Binance's trading suspension. Indicators restart on the new pair's first candle.

## Research limitations

- No taxes, funding (Spot), liquidity/market impact, exchange minimum-order filters, or partial fills are modeled.
- The strategy has no stop-loss; risk per trade is therefore not defined. The 5% figure is position notional, not maximum loss.
- Per-asset results use independent 10,000 USDT accounts; the portfolio result uses one shared 10,000 USDT account. Do not mix these two views.
- Buy-and-hold fixed-universe benchmark at 0 bps additional slippage: 5,942.46 USDT ending equity, or −40.58%.
- Research only. No production scanner, dashboard, Telegram, or Pages code was changed.

## Reproduction artifact contents

The workflow artifact contains:
- normalized OHLCV datasets for all 15 assets;
- a data manifest and SHA-256 hashes;
- 45 per-asset trade ledgers (15 assets × 3 slippage settings);
- shared-capital portfolio trade ledgers and equity curves for 0/2/5 bps;
- buy-and-hold benchmark results;
- machine-readable JSON and generated Markdown report.

Artifact download is available from the linked workflow run while GitHub retains it.
