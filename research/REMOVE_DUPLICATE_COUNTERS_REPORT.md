# TASK-019 — Remove duplicate Strategy A counters

## Implementation

- Removed the upper LONG / HOLD / EXIT summary strip from the Strategy A layout.
- Kept the three LONG, HOLD, and EXIT card groups and their ⓘ explanation controls.
- Moved each group count into its own heading (LONG · n, HOLD · n, EXIT · n).
- Retained the “ПЕРЕВІРЕНА СТАТИСТИКА” block and the existing 4H close timestamp and disclaimer.
- Count values are still derived from the same server-provided `state.strategyA.states` entries and the same availability/status filter; only the DOM target changed from the removed summary strip to the group heading.
- Preserved the existing silver/graphite theme and TASK-018 horizontal swipe table.

## Scope protection

- No strategy rules, Python calculation, states, source data, coin list, thresholds, or trading logic were changed.
- Exactly one inline script remains. The external Lightweight Charts script body remains empty.
- No workflow file was changed.
- Regression tests added in `tests/test_task019_remove_duplicate_counters.py`.
- Physical phone/browser testing: **not performed**.

## Commits

- Layout and heading count update: `b7426b59d48c8614bba605199e77f9dffca48b70`
- TASK-019 regression tests: `3dcd0bd6a5f9b720c48626eb44621a47a51f3f96`
- Test matcher correction: `de5e09d1fd88831fd36d9b81d55a14ac577e39a8`
- Final test matcher commit: `ad9f3799e9a4869d888d2752566a441aca7df0a1`

## CI validation

- GitHub Actions run ID: pending PR workflow execution.
- Final run URL and conclusion will be recorded after CI completes.

## Pull request

- Branch: `fix/remove-duplicate-counters`
- Target: `main`
- PR: pending creation.
- Merge: intentionally not performed.
