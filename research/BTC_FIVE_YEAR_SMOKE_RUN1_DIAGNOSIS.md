# BTC five-year smoke test — run 1 failure and fix

Date: 2026-12-13

## Run 1
- Workflow: `Research — BTC five-year v1 smoke test`
- Run ID: `49083302748`, attempt 1
- Result: failed during the BTC replay command; no output artifact was produced.
- Compile step passed.
- Frozen v1 unit tests passed (7 tests); portfolio tests passed (5 tests).
- Root cause from the Actions log: `ModuleNotFoundError: No module named 'historical_data'` at the first import in `research/five_year_v1_smoke.py`.
- The script was launched by path from the `research/` directory, but unlike `research/backtest_v1.py`, it did not add the repository root to `sys.path`. The artifact warning was consequential: the replay never started, so the output directory was never created.

## Fix
- Updated `research/five_year_v1_smoke.py` on `research/4h-v2-experiments` to add the repository root to `sys.path` before importing root-level modules.
- Fix commit: `912b987fc59ec02d358d28855b45b123b3c37d60`.
- Verified the updated file was fetched back from GitHub; blob SHA: `ea7c54b386d30d21014005f1503ce9281f46e11a`.

## Retry
- Re-ran the failed job as workflow attempt 2 using GitHub Actions.
- At the time of this note, attempt 2 was queued; outcome and artifact are pending.
- No BTC performance results are claimed until the retry completes and its dataset/report artifact is inspected.

## Scope reminder
The BTC smoke test is BTCUSDT-only and is not the requested full 15-asset five-year study. The full-universe study remains pending and must retain the frozen v1 rules, preserve per-asset listing coverage, and clearly distinguish unavailable/short histories rather than inventing candles or silently substituting exchanges.
