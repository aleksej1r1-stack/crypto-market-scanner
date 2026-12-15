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

Added `tests/test_task018_swipe_table_no_overlay.py` and removed the obsolete TASK-017 card-layout regression test. The new tests cover mobile horizontal scrolling, regular table display, sticky opaque first column, opaque header, consistent selected-row background, retained metrics/data rendering, desktop table behavior, and script constraints.

## Validation

- Automated GitHub Actions workflow: pending at report creation; final run details are recorded below after CI completes.
- Physical phone/browser testing: **not performed**. The checks are automated source/contract tests and CI; rendered geometry on a physical device remains unverified.

## Commit and CI

- Implementation commit: pending
- Regression test and report commit: pending
- GitHub Actions run ID: pending
- Pull request: pending
- Target branch: `main`; merge intentionally not performed.
