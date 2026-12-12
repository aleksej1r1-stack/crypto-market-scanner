# 4H strategy v1 — independent Binance-only reproduction

**Run date:** 2026-12-12  
**Workflow:** [GitHub Actions run 49034198174](https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49034198174)  
**Branch:** `research/4h-v1-audit`  
**Artifact:** `research-4h-v1-binance-only` (datasets, trades, JSON report and CSV summary)

## 1. Data validation

- Requested period: 2023-12-14 through 2026-12-12 (UTC).
- Source: Binance Spot only.
- Universe: BTC, TAO, FET, RENDER, VIRTUAL, GRT, ETH, SOL, INJ, NEAR, APT, SEI, ACE, ZEC, APE.
- Available and validated: **15/15 assets**.
- All available series are contiguous 4H OHLCV rows from each market's first available candle to the final completed candle at 2026-12-12 20:00 UTC.
- No exchange substitution and no synthetic candles.
- Later listing dates are respected: TAO 2024-04-11, RENDER 2024-07-26, VIRTUAL 2025-04-11; ACE history in this extract begins 2023-12-18.

## 2. Exact v1 replay assumptions

- LONG only.
- Entry signal on a completed 4H candle: SMA20 crosses from at/below SMA50 to above SMA50; close > SMA50; Wilder RSI(14) in [50,70].
- Exit signal on a completed 4H candle: SMA20 crosses below SMA50 or RSI(14) > 80.
- Signal is filled at the next 4H candle open, not the signal candle close.
- Fee: 10 bps on entry and 10 bps on exit.
- Primary case: 0 bps slippage; sensitivity cases: 2 and 5 bps per side.
- One independent account per asset, initial 10,000 USDT, all available cash used per trade, compounded, no overlapping position within one symbol.
- Open trade at the end of the dataset is liquidated at the last completed candle close.
- Max drawdown uses mark-to-market at candle close, with the candle low as adverse intrabar excursion and estimated exit fee included.
- Buy-and-hold benchmark buys at first candle open and sells at last candle close, with the same fee/slippage assumptions.

This is a clearly specified independent interpretation of the supplied v1 rules. It is not proof of the methodology used for the earlier 460-trade result.

## 3. Primary results — 10 bps fee per side, 0 bps slippage

| Coin | Candles | Trades | Win rate | Total return | Max drawdown | Profit factor | Buy & hold |
|---|---:|---:|---:|---:|---:|---:|---:|
| BTC | 6,570 | 50 | 34.0% | -38.86% | 44.96% | 0.5913 | +11.94% |
| TAO | 5,853 | 48 | 29.17% | -53.06% | 88.46% | 0.7546 | -66.39% |
| FET | 6,570 | 46 | 32.61% | -71.91% | 73.91% | 0.5050 | -86.45% |
| RENDER | 5,218 | 34 | 38.24% | +1.96% | 52.06% | 1.0090 | -84.98% |
| VIRTUAL | 3,663 | 26 | 23.08% | -66.54% | 73.80% | 0.3317 | -37.73% |
| GRT | 6,570 | 50 | 30.0% | -47.70% | 71.18% | 0.7817 | -91.40% |
| ETH | 6,570 | 59 | 38.98% | -33.80% | 58.34% | 0.7669 | -35.09% |
| SOL | 6,570 | 55 | 36.36% | -41.56% | 54.60% | 0.7793 | -18.49% |
| INJ | 6,570 | 57 | 29.82% | -76.18% | 81.38% | 0.4816 | -83.37% |
| NEAR | 6,570 | 55 | 40.0% | -5.26% | 73.21% | 0.9878 | +7.04% |
| APT | 6,570 | 51 | 27.45% | -80.23% | 84.63% | 0.4806 | -96.09% |
| SEI | 6,570 | 44 | 34.09% | -55.13% | 74.61% | 0.7003 | -88.45% |
| ACE | 6,545 | 47 | 27.66% | -66.27% | 79.28% | 0.6215 | -79.65% |
| ZEC | 6,570 | 47 | 34.04% | -31.78% | 66.29% | 0.8638 | +2,260.07% |
| APE | 6,570 | 58 | 25.86% | -64.41% | 86.63% | 0.7473 | -97.22% |

### Aggregate descriptive statistics

- Total trades: **727**.
- Trade-weighted win rate: **32.32%**.
- Arithmetic mean of the 15 per-coin compounded returns: **-48.72%**.
- Median per-coin return: **-53.06%**.
- Only RENDER is positive (+1.96%); NEAR is -5.26%.
- Mean per-coin result under 2 bps slippage per side: -49.69%.
- Mean per-coin result under 5 bps slippage per side: -51.13%.

These are descriptive per-symbol results, not a combined portfolio return. A properly capital-constrained multi-asset portfolio simulation remains separate work.

## 4. Comparison with the earlier supplied report

Earlier supplied three-year result: 460 trades, 41% winners, mean per-coin result -26.3%; positive results were reported for NEAR, BTC, TAO and ETH.

This independent replay produces 727 trades, 32.32% winners, and mean per-coin result -48.72%; only RENDER is positive.

**The earlier result is not reproduced.** The current repository's project log recorded historical backtesting as still outstanding on 2026-12-10, and no original signal-replay script or trade ledger for the 460 trades was found in the repository. Therefore the earlier result must remain unverified until its original code/configuration/data are located.

ZEC is a useful cross-check: this replay gives buy-and-hold +2,260.07%, close to the previously supplied +2,295%, while the strategy result is -31.78% versus the earlier -27.8%. This supports broadly similar period/data coverage for ZEC, but does not validate all earlier strategy calculations.

## 5. Conclusion and next checks

1. Do not publish v1 as a working strategy.
2. Keep the 460-trade result marked unverified; do not overwrite it with the new replay.
3. Review the exact signal semantics and historical RSI/MA implementation against any original external calculation that produced the 460 trades.
4. Add an independent second implementation or hand-checked sample trades to validate signal timestamps and fills.
5. After v1 is fully reconciled, test the daily MA200 filter and ATR stop/trailing exit as separate controlled experiments.
6. Build a separate portfolio simulator with explicit capital allocation, simultaneous positions, exposure and portfolio-level drawdown.
7. Do not change production scanner signals or deploy this research branch to GitHub Pages.

## 6. Reproducibility files

- `research/backtest_v1.py`: Binance-only downloader and v1 replay.
- `tests/test_research_backtest_v1.py`: indicator, signal and cost tests.
- `.github/workflows/research_4h_v1.yml`: isolated workflow.
- Workflow run: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49034198174


## 7. Manual spot-check of one BTC trade

The first BTC trade was independently checked against the downloaded raw Binance CSV and the indicator calculations:

- Signal candle: 2024-01-27 20:00 UTC.
- Previous MA20 / MA50: 40,783.1085 / 40,793.9620 (MA20 below MA50).
- Signal-candle MA20 / MA50: 40,886.6045 / 40,818.4804 (bullish cross confirmed).
- Signal-candle close: 42,120.63, above MA50.
- Wilder RSI(14): 67.5952, inside the 50–70 entry band.
- Entry: next candle open at 2024-01-28 00:00 UTC, 42,120.63.

Exit spot-check:

- Exit signal candle: 2024-02-06 04:00 UTC.
- Previous MA20 / MA50: 42,933.0780 / 42,902.7338.
- Signal-candle MA20 / MA50: 42,917.5780 / 42,919.9126 (bearish cross confirmed).
- RSI(14): 50.6517, so the MA cross triggered the exit.
- Exit: next candle open at 2024-02-06 08:00 UTC, 42,889.99.

This verifies the first sampled trade's indicator conditions and next-open execution against the raw downloaded series. It is a spot-check, not a substitute for automated validation of every trade.

**Re-entry assumption:** after a position is closed, the strategy may open a new position only after a later, fresh bullish MA20/MA50 crossover that also passes the close-above-MA50 and RSI 50–70 filters. It does not re-enter merely because MA20 remains above MA50.


### Second validation run

After adding a trade-level test that asserts the first valid entry is executed at the next candle open, the full research workflow ran again successfully:

- Validation + data replay run: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49034815343
- Latest artifact ID: `16642551789`.
- The second run again fetched all 15 Binance markets and reproduced 727 trades; strategy returns were stable to rounding. Minor buy-and-hold changes reflect refreshed market prices/data.
