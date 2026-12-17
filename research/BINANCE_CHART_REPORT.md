# TASK-050 — Binance-style chart report

- Branch: `feature/binance-chart`
- Base: `main` at `152198c6a00411a1f0ce2d4764efa3a698214888`
- Scope: chart presentation only; existing coin tabs and Strategies menu/catalog/calculations were not changed.
- Added a Binance-like price header with 24h change, high/low and quote volume.
- Added always-visible quick intervals: 1h, 2h, 4h, 1d and 1w; selection is persisted using the existing chart interval key.
- Added MA20/50/100/200 value row; chart series visibility remains governed by existing indicator preferences.
- Kept candlesticks and volume from Binance klines, retained existing strategy markers and candle selection, and made MACD the initial lower panel.
- Added selectable MACD, RSI, KDJ, OBV, StochRSI and CCI lower panels. KDJ/OBV/StochRSI/CCI are calculated from the already-loaded chart candles/volume; no strategy signal calculation was altered.
- Candle tap details remain sourced from the existing Binance candle metadata and are now visible in the chart screen.
- Fixed duplicate dollar prefix by removing redundant currency prefixing around `moneyShort()`.
- Script contract: exactly one non-empty inline script plus the existing external library script.
- Workflow files were not changed. PR is intentionally left unmerged.

## Validation

- Automated GitHub Actions validation: see PR check run.
- Browser/manual verification on a live mobile device is not claimed from this environment.
