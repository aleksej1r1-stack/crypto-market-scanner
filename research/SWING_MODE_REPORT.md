# TASK-027 — Swing mode: Donchian 55/20

## Implementation

- Added `swing_donchian.py`: a pure server-side state calculator over closed Binance Spot daily OHLC candles.
- Entry is LONG only when the daily close is above the highest high of the preceding 55 daily candles and above SMA200.
- Once entered, state remains HOLD until a daily close falls below the lowest low of the preceding 20 daily candles; that candle reports EXIT. Position state is reconstructed chronologically.
- Both Donchian bands exclude the signal candle. Unclosed candles are ignored; timestamps are deduplicated; no synthetic candles are created.
- The scanner reuses its already-fetched six-year daily OHLC history and publishes states under the separate top-level `swing` key in `scanner-data.json`. All 15 watchlist symbols receive a state or an explicit unavailable status.
- The browser reads the server payload only; it does not calculate Donchian, SMA200, or position state.
- Swing is available in the mode selector. Classic 4H remains the default. Intraday and Scalping remain marked as planned.
- The Swing board displays LONG/HOLD/EXIT groups, the 1D closed-candle label, and the frozen research statistics: +219.97% return (2021–2026), 29.08% maximum drawdown, 109 trades, 40.37% win rate. It also displays the past-performance disclaimer.

## Frozen boundaries

- Classic signal calculation and Strategy A calculation were not changed.
- Strategy A's JSON block remains separate and unchanged.
- Production workflows were not edited.
- The HTML contract remains exactly one inline script and one empty external script.
- Temporary research workflows `task025-horizon-research.yml` and `task026-swing-validation.yml` are deleted in this PR. No TASK-027 temporary workflow was added.
- No orders are placed; the mode is read-only signal display.

## Validation

Automated tests cover Donchian entry, HOLD, EXIT, 55/20 prior-bar exclusion, closed-candle filtering, insufficient history, deduplication, separate server payload, browser no-recalculation contract, mode availability, and script-tag contract. Full repository CI result is recorded below after the PR run.

## Research statistics source

The displayed figures are the previously validated TASK-025 Donchian 55/20 backtest, not a live performance calculation and not a promise of future returns. Historical returns do not guarantee future results.

## CI result

- GitHub Actions run ID: `49619823747` — SUCCESS.
- Tested head commit: `b7827ff02fe61f5c7b667eef3b979e63a19c0e38`.
- Full repository suite: 236 tests passed.
- Python compilation, dashboard JavaScript syntax/DOM-ID validation, Cloudflare Worker syntax, and workflow YAML validation passed.
- The first PR run (`49619711953`) exposed one outdated catalog test that still expected Swing to be disabled. The fixture was corrected to use planned Scalping as the invalid default. No strategy calculation or production code was changed by this correction.
