# TASK-064 — Arrows on phone and Medium-term 4h

Date: 2026-12-17  
Base main: c1155a8ec7f6fb731361baa40fcb7d4e4ecde266  
Branch: fix/arrows-phone-064  
PR: #119 (open, not merged).

## Findings from the deployed Pages artifact

The latest available Pages artifact was downloaded from the successful main deploy run 50148634540 (artifact 17159844113). Its scanner-data.json was inspected, not fabricated test data.

The Medium-term BTC state is NEUTRAL and its latest real signal is EXIT at 2026-09-28 11:59 UTC. The snapshot's Medium-term last-closed timestamp is 2026-12-17 19:59 UTC. The latest BTC marker is therefore roughly 80 days behind the latest candle.

The mobile chart range helper computes the initial visible bar count as floor(chart width / 4.5), with a lower bound of 48 and upper bound of 360. At a phone chart width near 350 CSS pixels, this shows about 77 candles. On 4h this is only about 13 days. Thus the real BTC signal marker exists in the loaded 4h history but lies outside the visible phone viewport. The same issue applies to other symbols whose latest signal is older than the last 77 bars. This is a viewport visibility issue, not missing strategy events.

The 1d startup issue came from restoring csp_chart_interval from localStorage before the strategy selection had been applied. A persisted daily interval could therefore be the first interval used by Medium-term. The strategy map already specifies classic_4h=4h, swing=1d, scalping=30m, but the persisted interval could temporarily override the initial state.

The MA20/MA50 text was a literal part of the Medium-term chart subtitle.

## Changes

- Medium-term now initializes its chart interval to 4h rather than restoring a stale saved interval. Selecting a strategy continues to apply its required interval: Medium-term 4h, Swing 1d, Scalping 30m. Manual interval selection remains available during the session.
- Removed the MA20 / MA50 wording from the chart subtitle and removed the separate `btcMa` MA20/MA50 text block from the market header above the chart, including its obsolete DOM writes. Indicator controls and calculations remain unchanged.
- Increased the visual size of LONG/EXIT/HOLD chart markers and shortened their labels to the side only, improving legibility on narrow screens.
- Added a mobile-only, in-chart latest-signal hint when the newest real signal marker is outside the visible viewport. It displays the actual symbol, side, date, and direction arrow. Its action jumps the existing chart to the exact candle/time of that real marker; it does not invent or move a signal.
- The existing strategySignals toggle still controls both chart markers and the mobile hint.
- No strategy calculations, signal conditions, data collector logic, workflow files, or strategy modules were changed.

## Validation

- The PR Actions run and final commit/run identifiers will be recorded after the CI run.
- Exactly one inline script is preserved.
- The chart signal hint is rendered only at phone widths (max-width 600px); the desktop layout is unchanged.
- The latest-signal navigation uses the timestamp of an existing marker and the chart's actual candle array.
- Browser verification attempt: Playwright with the installed system Chromium was attempted against the downloaded real Pages artifact at both localhost and file://. The execution environment blocked both navigations with ERR_BLOCKED_BY_ADMINISTRATOR before page code ran. Therefore no real-browser screenshot or rendered-arrow proof can honestly be claimed from this environment. Automated source/marker regression tests and GitHub Actions can verify the data and implementation, but they do not replace the requested mobile-browser visual check.
