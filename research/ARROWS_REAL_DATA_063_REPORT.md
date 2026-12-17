# TASK-063 — Strategy arrows on real published data

Date: 2026-12-17  
Base main: 897b066b1d60bbdc396efdfec5391a49c8da868a  
Branch: fix/arrows-real-data-063  
PR: #118 (open, not merged).

## Real data inspected

Downloaded and inspected the latest available GitHub Pages artifact at the time of the audit:

- Pages deploy run: 50144151052 (success)
- Artifact ID: 17159281612 (github-pages, created 2026-12-17T20:02:48Z)
- scanner-data.json generated at: 2026-12-17T20:02:24.563991+00:00

The published JSON contains the expected structure for all three active strategies:
strategyA.states[SYMBOL].signal_history, swing.states[SYMBOL].signal_history, and scalping.states[SYMBOL].signal_history.

Each historical event has an ISO-8601 UTC time, numeric price, and side equal to LONG or EXIT. The browser parser already accepted this real event shape. The suspected data-format mismatch was not the cause.

## Counts from the full real snapshot

| Strategy | Assets | LONG | EXIT | Total historical markers |
|---|---:|---:|---:|---:|
| Medium-term (4h) | 15 | 276 | 276 | **552** |
| Swing (1d) | 15 | 104 | 104 | **208** |
| Scalping (30m) | 3 | 648 | 648 | **1,296** |

Approximate event counts within the first 1,000-bar time window at the snapshot timestamp:

| Strategy | LONG + EXIT events in first-page window |
|---|---:|
| Medium-term (4h) | 74 (37 + 37) |
| Swing (1d) | 125 (58 + 67) |
| Scalping (30m) | 0 |

Scalping's zero is expected for the initial latest-1,000-bar view: the newest historical event in this snapshot is 2026-10-22, while the nominal initial 1,000-bar 30m window begins 2026-11-27. Its arrows should appear after scrolling back and loading older candles. This does not mean Scalping has no historical signals.

The 1,000-bar counts are based on actual event timestamps and the nominal interval window; they are not a live-device screenshot or wall-clock browser measurement.

## Root cause

The server data and marker-builder contract matched. The race was in startup coordination:

1. The chart interval is restored from local storage before the strategy catalog is loaded.
2. Startup launched loadStrategyCatalog() and drawChart() independently. The chart could begin loading using the previously saved interval.
3. When the asynchronous catalog completed, applyStrategyCatalog() selected the default strategy and reset its required interval (Medium-term = 4h), but did not redraw the chart.
4. refresh() rebuilt markers only when chartLoadedInterval equaled chartInterval. If the chart had been started with the stale persisted interval, the guard skipped marker rebuilding after scanner-data.json arrived.
5. The chart could therefore retain the empty marker list created before scanner data loaded, even though the published JSON contained hundreds of LONG/EXIT events.

This explains why a successful data refresh and successful deployment did not guarantee visible strategy arrows. The previous TASK-062 tests checked for a refresh rebuild path but did not exercise the real published event structures or the catalog/interval startup race.

## Changes in TASK-063

- After the strategy catalog is applied (including the fallback catalog), redraw the chart so its candle interval matches the selected strategy's default interval.
- Added rebuildActiveChartMarkers() as the shared display-only path. It checks that the active chart belongs to the selected coin, rebuilds markers from the selected strategy's already-published signal_history, and applies the current strategySignals visibility toggle.
- refresh() now invokes the shared rebuild after loading scanner data without the stale chartLoadedInterval/chartInterval equality guard. The builder still uses the interval of the candles actually loaded in the chart.
- Older-history prepend now invokes the same rebuild path, so previously loaded signals are restored when their candles enter chart history.
- Kept the existing one-HOLD-marker rule and existing LONG/EXIT marker styles. No marker is fabricated from market-flow data.

## Regression and validation

- Added a compact fixture sampled from the actual published JSON. It preserves real event field names, timestamp format, prices, all strategy asset counts, and full-snapshot event totals.
- Added tests that pass real published event records through the JavaScript marker builder for Medium-term, Swing, and Scalping; verify all three actual event schemas and totals; assert first-page window counts; and cover catalog redraw, refresh rebuild, history prepend, HOLD uniqueness, and the signal visibility toggle.
- Updated the TASK-062 regression assertion to expect the shared rebuild helper.
- Local full suite: **352 tests passed**.
- Python compilation passed for the scanner and related application modules.
- Dashboard JavaScript and Cloudflare Worker syntax checks passed.
- Dashboard has exactly **one inline script** and all **128** $() DOM references resolve to existing IDs.
- No workflow files changed. No strategy calculation modules changed: scanner.py, strategy_a.py, swing_donchian.py, and scalping_donchian.py remain untouched.

## GitHub Actions

- PR #118 head commit tested: d1521f65d9559ae09abb779feaf41ff36a43d094.
- Scanner tests: **SUCCESS**, GitHub Actions run ID **50148235919**.
- Run URL: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/50148235919

## Verification limits

GitHub Actions on the PR branch and actual mobile-browser rendering still need to be verified after PR creation. The real published JSON was inspected, and the JavaScript marker builder was exercised with real event records, but this run did not automate a live Binance chart screenshot or a physical Android browser session. The PR is intentionally left unmerged.
