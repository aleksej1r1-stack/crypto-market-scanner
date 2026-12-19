# TASK-070 — Signal truth audit (published scanner-data vs independent Binance recalculation)

Audit date: 2026-12-18
Published source: deployed GitHub Pages `scanner-data.json`
Snapshot generated: `2026-12-18T03:12:33.658655+00:00`
Medium-term / Swing cutoff: `2026-12-17T23:59:59.999000+00:00`
Scalping cutoff: `2026-12-18T02:59:59.999000+00:00`
Provider: Binance Spot OHLCV.

## Verdict

**PASS — 2,050 / 2,050 published LONG/EXIT events match an independent chronological recalculation.**

| Check | Result |
|---|---:|
| Published LONG + EXIT events | 2,050 |
| Independently recalculated events | 2,050 |
| Exact event matches (symbol + side + close time + price) | **2,050** |
| Missing published events | **0** |
| Unexpected recalculated events | **0** |
| Price mismatches | **0** |
| Timestamp / closed-candle mismatches | **0** |
| HOLD published / recalculated / mismatches | **0 / 0 / 0** |
| Final status mismatches | **0** |
| Event rows with both recalculation and Binance candle verification = YES | **2,050 / 2,050** |

No strategy calculation code was imported or called by the independent recalculation. Only fully closed Binance candles at or before each published strategy cutoff were included. The signal timestamp is the Binance candle close timestamp; the signal price equals that candle's close (tolerance 1e-10).

## Counts by strategy and coin

Each cell is LONG / EXIT (total). The source has no current HOLD state for any asset in this snapshot.

| Coin | Medium-term 4h | Swing 1d | Scalping 30m |
|---|---:|---:|---:|
| BTC | 42 / 42 (84) | 14 / 14 (28) | 228 / 228 (456) |
| TAO | 10 / 10 (20) | 4 / 4 (8) | — |
| FET | 20 / 20 (40) | 7 / 7 (14) | — |
| RENDER | 2 / 2 (4) | 3 / 3 (6) | — |
| VIRTUAL | 1 / 1 (2) | 4 / 4 (8) | — |
| GRT | 18 / 18 (36) | 5 / 5 (10) | — |
| ETH | 37 / 37 (74) | 11 / 11 (22) | 202 / 202 (404) |
| SOL | 32 / 32 (64) | 10 / 10 (20) | 215 / 215 (430) |
| INJ | 29 / 29 (58) | 9 / 9 (18) | — |
| NEAR | 28 / 28 (56) | 9 / 9 (18) | — |
| APT | 9 / 9 (18) | 5 / 5 (10) | — |
| SEI | 4 / 4 (8) | 4 / 4 (8) | — |
| ACE | 2 / 2 (4) | 2 / 2 (4) | — |
| ZEC | 32 / 32 (64) | 12 / 12 (24) | — |
| APE | 10 / 10 (20) | 5 / 5 (10) | — |
| **TOTAL** | **276 / 276 (552)** | **104 / 104 (208)** | **645 / 645 (1,290)** |

Scalping is intentionally published only for BTC, ETH and SOL. The em dash means no Scalping signal stream is published for that asset, not a failed match.

## Rule-by-rule independent recalculation

- **Medium-term 4h:** SMA20 > SMA50; prior close below SMA20 and current closed 4h close above SMA20; RSI14 in [45, 65]; daily filter requires close > daily SMA200 and current daily SMA200 > its value 30 completed daily candles earlier. EXIT is the MA20/MA50 downward cross. Position state is reconstructed chronologically.
- **Swing 1d:** LONG when the closed daily close is above the highest high of the preceding 55 completed daily candles and above daily SMA200. EXIT when close is below the lowest low of the preceding 20 completed daily candles. Current candle excluded from both Donchian bands.
- **Scalping 30m:** LONG when the closed 30m close is above the highest high of the preceding 55 completed 30m candles and above the latest fully closed 4h SMA200. EXIT when close is below the lowest low of the preceding 20 completed 30m candles. Position state is reconstructed chronologically.

HOLD is an active-position state, not another historical LONG/EXIT event. It is checked against the final reconstructed position and latest fully closed candle. This snapshot has no active HOLD positions, so no HOLD markers should appear.

## Sample event price/time verification

These are examples from the full event ledger; every other event is included in the attached CSV.

| Strategy / coin | Side | Closed candle time (UTC) | Price (USDT) |
|---|---|---|---:|
| Medium-term / BTC | LONG | 2021-12-26 23:59:59.999 | 50,775.49 |
| Medium-term / BTC | EXIT | 2026-09-28 11:59:59.999 | 83,082.54 |
| Swing / ETH | LONG | 2021-08-04 23:59:59.999 | 2,724.78 |
| Swing / ETH | EXIT | 2026-10-29 23:59:59.999 | 2,253.13 |
| Scalping / SOL | LONG | 2023-12-20 09:29:59.999 | 77.02 |
| Scalping / SOL | EXIT | 2026-10-12 12:59:59.999 | 110.25 |

## Timeframe isolation and UI

Inspected deployed `index.html`:
- Strategy selection sets `classic_4h → 4h`, `swing → 1d`, `scalping → 30m`.
- `buildStrategySignalMarkers` returns no markers unless active strategy and loaded interval match exactly.
- `applyChartMarkers` clears markers and details on a non-native interval and calls `setMarkers([])`.
- Exactly one inline application script exists.

Therefore no strategy arrows should appear on a non-native chart timeframe. This is a source-level gate audit; the closed-candle event truth is separately verified against Binance data.

## Files and reproducibility

- Full 2,050-row event ledger: `signal-truth-audit-events.csv` (companion file supplied with the audit).
- Machine-readable totals: `signal-truth-audit.json`.
- The published source snapshot and event ledger were audited at the timestamps above. This is not a guarantee about future market data or subsequent scanner refreshes.

## Protected scope

No strategy rule, strategy calculation module, scanner data contract, `index.html`, or workflow was changed for this audit. The PR contains only audit evidence and regression checks.
