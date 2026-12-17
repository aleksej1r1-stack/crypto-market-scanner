# TASK-050 — Binance-style chart report

- Branch: `feature/binance-chart`
- Base: `main` at `152198c6a00411a1f0ce2d4764efa3a698214888`
- Scope: chart presentation only. Coin tabs, Strategies menu/catalog and strategy calculations were left unchanged.
- Added a Binance-like price header with current price, 24h change, 24h high/low and quote volume.
- Added always-visible quick intervals: 1h, 2h, 4h, 1d and 1w. Selection uses the existing interval state and persistence key.
- Added MA20/MA50/MA100/MA200 values above the chart; line visibility remains controlled by existing indicator preferences.
- Kept Binance candlesticks, volume, existing strategy markers and selected-candle metadata.
- Added selectable lower panels: MACD, RSI, KDJ, OBV, StochRSI and CCI. KDJ/OBV/StochRSI/CCI are calculated from already-loaded candles and volume data.
- Fixed duplicate dollar prefix caused by wrapping `moneyShort()` values in an additional currency symbol.
- Script contract: exactly one non-empty inline script plus the existing external library script.
- Workflow files were not changed. The pull request is intentionally left unmerged.

## Validation

- Automated GitHub Actions validation is tracked on the PR.
- Live browser/mobile verification is not claimed from this environment.
