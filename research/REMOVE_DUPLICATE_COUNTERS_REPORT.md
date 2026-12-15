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
- Updated legacy UI contract tests: `ecd430fbaf24de6617044712e8e443e61f9e283a`, `c51cbdf386267d6e69f3e12d0750f7a7241c8429`

## CI validation

- GitHub Actions **SUCCESS** — Scanner tests, run #219, ID `49563496999`.
- Run: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49563496999
- Tested PR head: `c51cbdf386267d6e69f3e12d0750f7a7241c8429`.
- The `test` job passed all steps: Python compilation, full unittest discovery (213 tests), dashboard JavaScript syntax and DOM-ID validation, Cloudflare Worker syntax, and workflow YAML validation.
- The first CI attempt (run #218) exposed two legacy UI contract tests that still required the removed summary strip. Those presentation assertions were updated to validate the new group-heading counters; no application or strategy logic was changed.

## Pull request

- Branch: `fix/remove-duplicate-counters`
- Target: `main`
- PR #77: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/77
- Merge: intentionally not performed.
