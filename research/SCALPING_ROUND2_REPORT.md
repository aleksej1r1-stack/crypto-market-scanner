# TASK-033 — Scalping round 2

- Period: 2025-12-15T00:00:00+00:00 — 2026-12-15T21:19:21.270000+00:00
- Source: Binance Spot public klines only; BTC, ETH, SOL.
- Capital: 10,000 USDT; fixed notional 500 USDT per symbol; one position per symbol; max 3 concurrent.
- Execution: signal at completed candle close, entry/exit at next candle open; Spot LONG only; no stops.
- Slippage: adverse 5 bps on entry and 5 bps on exit in both fee scenarios.
- Taker fee: 0.10% per side. Maker fee: hypothetical 0.02% per side; limit fill is not guaranteed.

## Data coverage

| Symbol | 30m candles | 1h candles | 4h candles | 30m start | 30m end |
|---|---:|---:|---:|---|---|
| BTCUSDT | 17562 | 8781 | 2195 | 2025-12-15T00:00:00+00:00 | 2026-12-15T20:30:00+00:00 |
| ETHUSDT | 17562 | 8781 | 2195 | 2025-12-15T00:00:00+00:00 | 2026-12-15T20:30:00+00:00 |
| SOLUSDT | 17562 | 8781 | 2195 | 2025-12-15T00:00:00+00:00 | 2026-12-15T20:30:00+00:00 |

## Results — taker and maker

| Candidate | Fee scenario | Trades | Net PnL USDT | Net % | Max DD | PF | H1 | H2 | Fees USDT (% capital) | Slippage USDT | Selection (taker only) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| volume_breakout_30m_ma50 | taker_0.10pct | 406 | -500.08 | -5.00% | 5.01% | 0.703 | -2.17% | -2.83% | 405.91 (4.059%) | 202.95 | FAIL |
| volume_breakout_30m_ma50 | maker_hypothetical_0.02pct | 406 | -175.36 | -1.75% | 2.74% | 0.879 | -0.51% | -1.24% | 81.18 (0.812%) | 202.95 | INFO ONLY |
| donchian_55_20_30m_ma200 | taker_0.10pct | 168 | 55.58 | 0.56% | 2.69% | 1.067 | -1.39% | 1.94% | 168.22 (1.682%) | 84.11 | FAIL |
| donchian_55_20_30m_ma200 | maker_hypothetical_0.02pct | 168 | 190.16 | 1.90% | 2.00% | 1.257 | -0.86% | 2.76% | 33.64 (0.336%) | 84.11 | INFO ONLY |
| volume_breakout_30m_ma200_rsi50_70 | taker_0.10pct | 190 | -91.98 | -0.92% | 2.16% | 0.860 | -0.59% | -0.33% | 190.10 (1.901%) | 95.05 | FAIL |
| volume_breakout_30m_ma200_rsi50_70 | maker_hypothetical_0.02pct | 190 | 60.10 | 0.60% | 1.38% | 1.109 | -0.02% | 0.62% | 38.02 (0.380%) | 95.05 | INFO ONLY |
| volume_breakout_1h_control | taker_0.10pct | 234 | -248.66 | -2.49% | 3.48% | 0.796 | -3.46% | 0.97% | 233.99 (2.340%) | 116.99 | FAIL |
| volume_breakout_1h_control | maker_hypothetical_0.02pct | 234 | -61.48 | -0.61% | 2.86% | 0.944 | -2.48% | 1.86% | 46.80 (0.468%) | 116.99 | INFO ONLY |

## Frozen selection rule

Taker only: net PnL must be positive in both halves, max drawdown <35%, PF >1.1 and at least 50 completed trades. All four conditions are mandatory. Maker scenario is informational only and cannot activate Scalping.

## Candidate definitions

- **volume_breakout_30m_ma50 (30m):** Entry: Close above prior 20 completed 30m highs AND current volume >2x prior 20-bar average AND close above latest fully closed 4h SMA50. Exit: Close below current 20-bar SMA.
- **donchian_55_20_30m_ma200 (30m):** Entry: Close above prior 55 completed 30m highs AND close above latest fully closed 4h SMA200. Exit: Close below prior 20 completed 30m lows.
- **volume_breakout_30m_ma200_rsi50_70 (30m):** Entry: Volume breakout as defined above AND close above latest fully closed 4h SMA200 AND RSI14 between 50 and 70 inclusive. Exit: Close below current 20-bar SMA.
- **volume_breakout_1h_control (1h):** Entry: Same volume breakout (prior 20 highs, volume >2x prior 20 average) on 1h AND close above latest fully closed 4h SMA50. Exit: Close below current 20-bar SMA on 1h.

## Methodology and limitations

- Binance Spot public klines; no derivatives, leverage, short positions or cross-exchange fallback.
- 4h moving averages use only the latest fully closed 4h candle to avoid look-ahead.
- Both fee scenarios use identical next-open fills and adverse 5 bps per side. Maker is an optimistic fee-only sensitivity, not a realistic queue/fill simulation.
- 30m/1h signal calculated on candle close and executed at next candle open. Positions remaining at each symbol's final candle close are liquidated at that close.
- Fixed universe of BTC/ETH/SOL; historical survivorship and exchange listing history limitations remain.
- Split attribution is based on trade exit timestamp relative to midpoint of requested UTC window.

## Dataset SHA-256

| File | Rows | SHA-256 |
|---|---:|---|
| BTCUSDT_1h.csv | 8781 | ee9da76174d3f02b850a3e6c09d104921c44fdfe93cf3f044bbeac6f3034ae56 |
| BTCUSDT_30m.csv | 17562 | 5e21c4804215e33e301ec508119bdf42785c703418b6665d4549eafac3583062 |
| BTCUSDT_4h.csv | 2195 | 0d2df58df10bd1ab039ea1121d3bb23426c40aedfff3b760b97e7967a563228f |
| ETHUSDT_1h.csv | 8781 | 70fe2e8d49909dd4c3e1c3cfdbf974f57502cf777c86e493b09c0e3e12454fc6 |
| ETHUSDT_30m.csv | 17562 | a323e791fade95ad9fe896ec9885afc71b03fbc973be4f12e43b7422bb1f02dc |
| ETHUSDT_4h.csv | 2195 | 41e5bc65777dc4b0793de99fb49f1e4d6cd21941a09c3fb58dd70f28e4454291 |
| SOLUSDT_1h.csv | 8781 | d7b9f929e2fbfde5c4eed3e0f85ae780e2059aeb76148844bc6306fc936be014 |
| SOLUSDT_30m.csv | 17562 | 70c044d0ec77141719331229a35b32fc6e6ebcdd1ea49c52f649f1f1dcddf19c |
| SOLUSDT_4h.csv | 2195 | 4c9d69e90c6d4eca6bfa5d3b8a57d8c86ef206a2a34047a2ed313d708e5aed57 |
| trades.csv | 1996 | 5e2df7a729f2c80e16071061602ca46122183ac5ebba426674b167d2adb0fa82 |

Full trade ledger: 1996 rows in trades.csv; machine-readable metrics in results.json.

## Reproducibility

- Corrected research commit: \`b7d1e1221dcae571cbbcdb5e2a4bd1096c7962ed\`
- GitHub Actions Run ID: \`49649979733\` — SUCCESS.
- Focused tests: 7 passed.
- Artifact ID: \`16931277972\` — raw 30m/1h/4h candles, results.json and trades.csv.
- First exploratory run \`49649813211\` is superseded; it used the incorrect volume-average reference and is not used for these results.
