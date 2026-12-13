# Five-year reproduction plan — frozen 4H v1

**Status:** plan only; no backtest result claimed  
**Branch:** `research/4h-v2-experiments`  
**Control:** audited Binance Spot 4H v1  
**Requested window:** 2021-12-13 through 2026-12-12 UTC  
**Purpose:** independently reproduce the frozen v1 rules over the longest defensible Binance Spot history available for each asset, and diagnose the supplied five-year trade ledger.

## 1. What the current evidence establishes

- The archived v1 ZIP contains 4H OHLCV data only from December 2023 onward (the first timestamp differs by asset).
- Its 727-trade aggregate ledger exactly matches the supplied three-year CSV on trade identity and recorded fields.
- The supplied five-year CSV is a trade ledger only; it contains no source OHLCV candles, source hashes, code revision, symbol mapping, or full execution configuration.
- Therefore the ZIP cannot reproduce the five-year ledger. The five-year ledger is not accepted as a verified result.

## 2. Frozen v1 rules — do not change

- Binance Spot, long-only, no leverage.
- 4H signals evaluated only after candle close; entry/exit fills at the next 4H open.
- Entry: SMA20 crosses above SMA50; close > SMA50; Wilder RSI14 in [50, 70].
- Exit: SMA20 crosses below SMA50 or Wilder RSI14 > 80.
- Fees: 10 bps per side.
- Slippage scenarios: 0, 2, and 5 bps per side.
- No stop-loss, take-profit, or daily trend filter in this reproduction.
- Do not tune parameters or change execution rules to match the supplied five-year CSV.

## 3. Binance market history and symbol identity

Use Binance Spot public market data only. Preferred sources:
- REST klines endpoint `GET /api/v3/klines` on Binance's public market-data host.
- Binance Public Data archive for historical monthly/daily kline files where useful.

For every asset, establish an explicit symbol-history record before backtesting:
- asset name used by the strategy;
- exact Binance Spot symbol(s), quote asset, and any ticker migration;
- first available 4H candle timestamp and last available timestamp;
- whether the market was ever delisted, renamed, migrated, or unavailable;
- source URL, retrieval time, row count, and SHA-256 for each raw dataset.

Do not silently treat a renamed token as the same continuous market. In particular, investigate the RNDR → RENDER transition separately and document any conversion/migration boundary. If continuity cannot be proven from Binance Spot data, report the periods separately; do not stitch prices or quantities by guesswork.

Never replace missing Binance candles with another exchange, interpolated prices, zero-volume candles, or synthetic candles. A gap inside a market's asserted active period is a data-quality failure that must be investigated, not automatically filled.

## 4. Universe and fair comparison

The strategy's current 15-asset list is BTC, TAO, FET, RENDER, VIRTUAL, GRT, ETH, SOL, INJ, NEAR, APT, SEI, ACE, ZEC, APE.

A five-year calendar window does not imply five years of history for every asset. Later-listed assets must begin only at their actual first available Binance Spot candle. Report the actual coverage per asset and the number of active assets over time.

Produce two distinct result views:
1. **Per-asset replay:** each asset from its earliest defensible Binance Spot 4H history within the requested window, with indicator warm-up before the first eligible signal.
2. **Dynamic-universe shared-capital portfolio:** 10,000 USDT initial equity, 5% target notional per new position, existing audited pro-rata simultaneous-entry rules, and only assets that have actually begun trading at each timestamp. This is a fixed research comparison setting, not a recommended allocation.

For buy-and-hold, use matching per-asset dates and clearly disclose the changing asset universe. Do not compare a dynamic-universe strategy portfolio with a benchmark that assumes all assets existed on day one.

## 5. Data and implementation validation

Before any performance result is accepted:
- Verify timestamp units (REST API milliseconds; archive file formats may differ), UTC alignment, 4H interval spacing, ordering, duplicates, OHLC consistency, positive prices, and non-negative volume.
- Verify candle close time is within the requested end boundary; exclude any still-forming candle.
- Verify pagination has no skipped or duplicated rows.
- Record listing start and any market-symbol transition.
- Preserve unmodified downloaded source files and SHA-256 hashes.
- Add tests for pagination boundaries, timestamp-unit handling, empty/unsupported markets, genuine listing starts, market gaps, and migration boundaries.
- Re-run the frozen v1 test suite and the independent 727-trade archive reproduction before running the five-year portfolio.
- Use only the same v1 signal implementation and shared-capital simulator as the audited baseline unless a separately reviewed bug is found. Any bug fix must be documented and the three-year baseline rerun.

## 6. Diagnose the supplied five-year CSV

After the raw Binance datasets are validated:
- Normalize the CSV's stated UTC timestamps without assuming its 4-hour offset is correct.
- Compare each supplied trade to the frozen v1 replay by asset, signal candle, next-open fill, exit signal candle, and next-open exit.
- Classify each discrepancy: absent symbol history, different entry signal, different exit signal, execution timestamp convention, price mismatch, or unknown.
- Report exact counts and examples for each class.
- Do not infer the old script's logic from the CSV alone.

## 7. Acceptance and reporting

The five-year reproduction is accepted only if:
- all available symbol histories are documented and pass validation;
- all indicator warm-up and next-open execution rules are tested;
- every trade ledger can be regenerated from preserved raw data and a pinned code revision;
- portfolio accounting and matching buy-and-hold benchmarks are reproducible;
- per-asset and portfolio metrics, fees, slippage sensitivity, drawdown, trade counts, and equity curves are reported;
- the supplied five-year CSV is either reconciled trade-by-trade or explicitly marked incompatible/unverifiable.

No result is promoted to production. No parameter tuning is permitted during this reproduction.
