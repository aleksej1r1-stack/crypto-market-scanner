# TASK-009 — Strategy A display report

- Status: **DONE — branch prototype ready for preview**.
- Repository: `aleksej1r1-stack/crypto-market-scanner`.
- Working branch: `feature/strategy-a-display`.
- Base: `main` after TASK-007 merge (as described in the task).
- Merge to `main`: **not performed**.
- Frozen Strategy A rules: implemented as written in `tasks/TASK-009-strategy-a-display.md`; no additional entry filters, stops, trailing logic, RSI>80 exit, or BTC filter added.
- Classic strategy, Classic thresholds, and the ordered 15-coin list were not changed. ACE remains in the existing list and is processed by the same Strategy A path as the other symbols.

## What was implemented

1. **Server-side Strategy A calculation**
   - Added `strategy_a.py` with pure calculation of LONG / HOLD / EXIT / NEUTRAL.
   - Entry is evaluated only on closed 4H candles using MA20>MA50, previous close below MA20 and latest close above MA20, RSI14 45–65, close above daily SMA200, and daily SMA200 above its value 30 days earlier.
   - EXIT is only the downward MA20/MA50 cross on a closed 4H candle.
   - HOLD is reconstructed chronologically from prior valid entries until the defined exit occurs.
   - Uses up to five years of paginated 4H history and six years of daily history. Daily history provides the SMA200 and 30-day comparison for the 4H reconstruction window.
   - All symbols are evaluated at one shared latest-available closed 4H timestamp. Per-symbol data/history failures are marked unavailable/NEUTRAL and do not block the rest of the scanner.
   - Results are published in `scanner-data.json` under `strategyA.states`; browser code does not calculate the strategy.

2. **Main-screen display**
   - Added LONG / HOLD / EXIT groups above the existing dashboard content.
   - Coins appear only in the group matching their server-provided status; NEUTRAL/unavailable coins are omitted.
   - Each group has a compact ⓘ control that opens its Ukrainian explanation.
   - The common last closed 4H candle timestamp is shown.
   - Added the required disclaimer: signals follow Strategy A rules, are not investment advice, and the decision remains with the user.
   - Existing Classic dashboard remains below the Strategy A board.

3. **Refresh**
   - Browser polling of the published scanner JSON is set to five minutes. Existing live-price connection remains separate.
   - Signal states are calculated from closed candles, so interim live-price updates do not recalculate Strategy A.

4. **Tests and workflow**
   - Added synthetic-candle tests for LONG, HOLD, EXIT, NEUTRAL, ignoring an unclosed 4H candle, and insufficient history.
   - Added browser contract tests proving the UI reads Strategy A states from JSON and contains all three groups, explanations, timestamp, and disclaimer.
   - Added branch workflow `.github/workflows/strategy-a-display.yml`: verifies Lightweight Charts SRI, compiles Python modules, checks inline JavaScript syntax, and runs the full unit-test suite.

## Commits

- `59e6a17` — add frozen Strategy A calculation module.
- `eacdc28` — add synthetic rule tests.
- `d7f2893` — publish Strategy A states in scanner JSON.
- `580ea67` — add LONG / HOLD / EXIT dashboard groups.
- `3fcf91b` — add browser JSON contract tests.
- `5470722` — add Strategy A regression workflow.
- `5aa06ae` — isolate daily SMA200 confirmation in synthetic test data.
- `8cae328` — set published-data polling to five minutes.
- `87062de` — test the five-minute refresh interval.
- `4d8431e` — preserve candle chronology in HOLD/EXIT tests.
- `65e2893` — update the existing refresh regression expectation.
- `4e53d4c` — align every coin to one shared closed 4H timestamp.

## Verification

- GitHub Actions run: **`49483801969`** (run #7) — **SUCCESS**.
- All workflow steps succeeded: SRI verification, Python compilation, inline JavaScript syntax check, and unit tests.
- Full suite: **158 tests — OK**.
- The run includes the Strategy A calculator, browser contract, and existing repository regression tests.
- Final branch-head verification after the report and TASK status commits: run **`49483980971`** (run #9) — **SUCCESS**, again **158 tests — OK**.
- Verification of the current report revision: run **`49484157704`** (run #10) — **SUCCESS**, **158 tests — OK**.

## Screen preview description

The first strategy panel appears near the top of the dashboard, before the existing Classic market cards and sections. It contains three side-by-side groups on desktop (stacked on narrow screens): green LONG, yellow HOLD, and red EXIT. Each heading has a small ⓘ button; clicking it reveals the short Ukrainian explanation. The panel shows the shared 4H close timestamp and the non-advisory disclaimer. Coins without a qualifying state are not listed.

No screenshot was captured: this GitHub-only workflow provided automated code/test verification but no browser screenshot or interactive preview session.

## Not done / limitations

- **Live Binance end-to-end execution was not run in CI.** Unit tests use synthetic candles by design; the workflow does not call the production scanner or external market APIs. Therefore real-time data availability, API rate-limit behaviour, and actual dashboard population have not been independently confirmed in this task.
- **Visual screenshot/manual browser preview was not captured** because no browser preview capability was available in this GitHub-only execution. The screen layout is described above.
- **History reconstruction is bounded to the fetched Binance history (up to five years of 4H candles).** If an open position began before the available 4H history window, the calculator cannot reconstruct that older entry and may report NEUTRAL until a new entry occurs within the fetched window.
- No production deployment or GitHub Pages change was made. The feature remains a branch prototype pending owner preview and approval.

