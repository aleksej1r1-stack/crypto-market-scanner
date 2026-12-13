# Preliminary audit of the supplied five-year trade ledger

Date: 2026-12-13

## Source files inspected
- `bektest-5-rokiv-uhody.csv`: 684 rows, 6 columns (`coin`, entry/exit UTC text, entry/exit price, return after fees).
- `bektest-3-roky-uhody.csv`: 727 rows, 14 columns, including millisecond timestamps, raw/fill prices, quantity, fees, net P&L, and holding bars.

## Five-year ledger coverage
- Entry timestamps: 2021-12-24 00:00 through 2026-12-01 12:00 (as represented in the file).
- Exit timestamps: 2021-12-31 00:00 through 2026-12-04 20:00.
- All 15 declared assets appear in the ledger.

## Alignment diagnostic against the 3-year ledger
The two files do not use directly matching entry timestamps. Testing 4-hour UTC shifts shows that shifting both five-year entry and exit timestamps forward by 4 hours maximizes exact entry matches. This is a diagnostic alignment only; it is not proof that the original file's timezone label is wrong, and the offset must not be silently treated as fact.

At that +4-hour alignment:
- 441 of 684 five-year trades have an entry timestamp/asset match in the 3-year ledger.
- Of those 441, 303 also have the same exit timestamp and 138 have a different exit timestamp.
- 243 five-year entries have no matching entry in the 3-year ledger; 224 are before the 3-year ledger's observed period and 19 fall inside the overlapping period.
- 286 entries from the 3-year ledger have no matching entry in the five-year ledger.

## Interpretation
The supplied five-year file is a summary trade ledger, not raw Binance OHLCV. It does not contain source candles, source hashes, code revision, full signal configuration, or enough execution detail to reproduce the SMA/RSI signals. The timestamp offset and trade mismatches therefore remain unresolved until compared trade-by-trade with the fresh Binance Spot 4H replay.

Do not tune the frozen v1 rules to force a match. The fresh replay is the reference calculation; any differences must be classified (entry signal, exit signal, symbol history/migration, timestamp convention, price, or unknown).
