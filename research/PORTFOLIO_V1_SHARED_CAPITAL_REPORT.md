# 4H v1 — shared-capital portfolio replay

**Research date:** 2026-12-13 UTC  
**Verified CI run:** [49040212502 — success](https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49040212502)  
**Artifact:** `16644103472`  
**Research branch:** `research/4h-v1-audit`  
**Input data:** audited Binance Spot 4H datasets from the 2026-12-12 replay; 15/15 assets  
**Portfolio implementation:** `research/portfolio_backtest.py`

## 1. Purpose

The earlier v1 replay gave each coin a separate 10,000 USDT account. Those results cannot be combined into a real account return because signals overlap and the same capital cannot be spent more than once.

This experiment keeps the v1 signal rules unchanged and replaces independent accounts with one shared 10,000 USDT Spot account.

## 2. Fixed rules and execution

- Universe: BTC, TAO, FET, RENDER, VIRTUAL, GRT, ETH, SOL, INJ, NEAR, APT, SEI, ACE, ZEC, APE.
- Period: 2023-12-14 through 2026-12-12 UTC, respecting each asset's actual Binance listing start.
- Long only; no leverage.
- Entry signal: completed 4H candle, SMA20 crosses from at/below SMA50 to above SMA50, close above SMA50, Wilder RSI(14) from 50 through 70 inclusive.
- Exit signal: completed 4H candle, SMA20 crosses below SMA50 or RSI(14) > 80.
- Entry and signal exit fill: next 4H candle open.
- Open positions at data end are liquidated at the final completed candle close.
- Fee: 10 bps per side.
- Slippage: 0, 2, and 5 bps per side.
- Initial shared account equity: 10,000 USDT.

## 3. Shared-capital allocation scenarios

Three notional position-size targets were tested: 5%, 10%, and 20% of current portfolio equity for each new position.

If several coins signal on the same timestamp, they receive equal pro-rata allocations. If the cash balance cannot fund all target allocations, each same-time signal is scaled down equally. If cash is zero, the signal is skipped. No arbitrary coin ranking is used.

**Important:** these percentages describe position notional, not maximum loss. The v1 strategy has no stop-loss, so risk per trade is not defined and cannot be capped from the current rules.

## 4. Primary results — 10 bps fee per side, 0 bps slippage

| Target notional per new position | Trades filled | Signals skipped for zero cash | Ending equity | Total return | Max portfolio DD | Win rate | Profit factor | Fees |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 5% | 727 | 0 | 6,866.45 USDT | -31.34% | 48.22% | 32.32% | 0.797 | 632.57 USDT |
| 10% | 692 | 35 | 5,317.83 USDT | -46.82% | 69.33% | 32.51% | 0.828 | 1,110.97 USDT |
| 20% | 519 | 208 | 6,596.73 USDT | -34.03% | 72.44% | 32.76% | 0.912 | 1,592.84 USDT |

Maximum simultaneous open positions observed: 15 (5% target), 11 (10%), and 9 (20%). The gross exposure cap is enforced by available cash; open positions are not leveraged.

The 5% case filled all 727 entries. Its per-asset entry and exit timestamps match the independently audited single-asset trade ledgers for all 727 trades. Larger position targets ran into shared-cash constraints and missed some entry signals.

## 5. Slippage sensitivity

Total return with 10 bps fee per side:

| Target notional | 0 bps slippage | 2 bps slippage | 5 bps slippage |
|---:|---:|---:|---:|
| 5% | -31.34% | -32.32% | -33.77% |
| 10% | -46.82% | -48.25% | -50.32% |
| 20% | -34.03% | -36.40% | -39.79% |

Portfolio drawdown includes close-to-market valuation, each open position's candle low as adverse excursion, estimated exit fee and slippage, and final liquidation.

## 6. Equal-weight buy-and-hold reference

A separate reference invests one fifteenth of the initial capital in each asset at that asset's first available candle open, keeps the allocation in cash until later-listed assets begin trading, then holds each position to the final close without rebalancing. It applies the same 10 bps fee per side.

- Equal-weight 15-asset buy-and-hold, 0 bps slippage: **+92.24%**.
- This result is highly skewed by ZEC: its contribution to portfolio profit is about **+14,900.60 USDT**.
- As a sensitivity only, excluding ZEC and redistributing the full initial capital equally across the other 14 assets gives approximately **-60.82%**.

The full-universe buy-and-hold result should therefore not be interpreted as a typical or diversified market return; the single ZEC outlier dominates it.

## 7. Conclusions

1. The shared-capital model confirms that independent per-coin returns materially overstate what one account can execute when signals overlap.
2. All three tested allocation sizes still lose money in the tested period. Lower notional allocation reduces drawdown but does not make v1 profitable.
3. At 10% and 20% position targets, cash constraints prevent some valid signals from being taken. The skipped entries are reported rather than silently assumed to be filled.
4. The v1 strategy still has no stop-loss. A position-size percentage is not a defined risk budget; maximum loss per position remains the full invested notional in Spot if the asset collapses.
5. No allocation size is selected as a recommended setting. These are controlled sensitivity cases, not parameter optimization.
6. Do not deploy this strategy or change production scanner signals on the basis of this experiment.

## 8. Limitations

- This replay uses the audited 727-trade v1 interpretation. The earlier 460-trade report remains unreproducible and unverified.
- Spot only; no futures, funding, borrowing, leverage, tax, exchange minimum order, or market-impact model.
- No stop-loss, ATR stop, trailing stop, or per-trade risk budget.
- Simultaneous signals are treated equally; no score-based ranking or coin preference.
- Buy-and-hold benchmark is an equal initial allocation with no rebalancing and is dominated by ZEC.
- Historical results do not establish future performance.

## 9. Reproducibility

- `research/portfolio_backtest.py`: shared-capital portfolio simulator and 9 allocation/slippage scenarios.
- Successful full Binance refresh + portfolio workflow: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49040212502
- Artifact ID: `16644103472` (raw OHLCV, trade ledgers, equity curves, and portfolio JSON report).
- `tests/test_research_portfolio_backtest.py`: cash allocation tests.
- `research/backtest_v1.py`: unchanged v1 signal and single-symbol replay.
- Workflow: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions
