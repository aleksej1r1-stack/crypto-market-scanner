# TASK-018 — Swipe table without overlay report

## Scope and implementation

Implemented the owner-approved mobile table behavior in `index.html` using CSS only:

- Restored the regular coin table at mobile widths with horizontal swipe scrolling; removed the TASK-017 block-card layout.
- Kept the first column sticky while horizontally scrolling.
- Gave the sticky first column an opaque solid background (`#202020`) with an isolated stacking context in normal, hover, and selected states, so cells beneath cannot show through.
- Kept the table header sticky and opaque while scrolling.
- Applied one consistent selected-row background across all cells, including the sticky first cell, preventing duplicate/overlaid coin text.
- Preserved the silver/graphite visual direction.

No application logic, data, Strategy A, Classic, thresholds, coin list, JSON, or workflow files were changed. The single existing inline script was preserved; external script bodies remain empty.

## Regression coverage

Added `tests/test_task018_swipe_table_no_overlay.py` and removed the obsolete TASK-017 card-layout regression test. The new tests cover mobile horizontal scrolling, regular table display, sticky opaque first column, opaque header, consistent selected-row background, retained table metrics and data rendering, desktop table behavior, and script constraints.

## Validation

- GitHub Actions **SUCCESS** — Scanner tests, run #213, ID `49559643338`.
- Run: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49559643338
- Tested commit: `1d4dc829f090f02d14c5968aca080a1077afd24b`.
- The final branch includes a subsequent newline-only test-file formatting commit; the test and implementation content are unchanged from the successful run.
- Physical phone/browser testing: **not performed**. CI verifies automated source contracts, Python tests, dashboard JavaScript syntax/DOM IDs, Cloudflare Worker syntax, and workflow YAML; it does not prove rendered geometry on a physical device.

## Commits

- CSS implementation: `4d7ccc4d7beb44076aae0fc76165ac5f422d48ad`
- Regression assertion corrections: `66ac6afc9f455c76127b2281b75a4ae21f09e46e`
- Test-file newline-only follow-up: `d36e6606fdcb9da2929040d252262348906ed10b`

## Pull request

- PR #76: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/76
- Branch: `fix/swipe-table-no-overlay`
- Target: `main`
- State: open, unmerged. Merge was intentionally not performed.


## Final pull-request head check

- GitHub Actions **SUCCESS** — Scanner tests, run #215, ID `49559758865`.
- Run: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49559758865
- Tested pull-request head: `a86f8dd7f8c4b3fc61e6c485e5f63b87168813dd`.
- The `test` job and all steps completed successfully, including Python compilation, full unittest discovery, dashboard JavaScript syntax/DOM-ID validation, Cloudflare Worker syntax, and workflow YAML validation.
- This report-only follow-up records the later successful PR-head run; it does not change application code or tests.
