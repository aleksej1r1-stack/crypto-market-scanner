# TASK-047 — GitHub Actions regression report

## Scope and failing checks

Base commit: `33cc6c8eba09e73b7a3bf32251fc9a0a9c0d6c05` (TASK-046 merge, PR #101).

The GitHub Actions logs showed exactly two failing unit-test assertions in both the `Scanner tests` run and the `Market overview and Pages deploy` run:

1. `test_dark_terminal_design.DarkTerminalDesignContractTests.test_quick_navigation_is_styled_and_omits_legacy_classic_signals` — expected `class="quick-nav"`, which TASK-046 intentionally removed.
2. `test_task014_quick_nav_links.QuickNavigationTests.test_all_eight_quick_links_exist_in_the_expected_order` — expected eight bottom quick-navigation anchors, which TASK-046 intentionally removed.

The failure was a stale test contract, not a dashboard runtime or strategy-calculation failure.

## Fix

Only the two failing tests were updated:
- `tests/test_dark_terminal_design.py`: now asserts that the removed bottom quick-navigation block and links remain absent, and that the single Market tab remains.
- `tests/test_task014_quick_nav_links.py`: now asserts that there are no bottom quick-navigation anchors or quick-nav container and that the Market tab is defined once.

No application source, strategy calculations, indicator behavior, chart interactions, or workflow files were changed. No removed UI elements were restored.

## Commits

- `a1627c12c176788d9cb89fb9c1a64ede26f61fee` — update quick-navigation test expectation.
- `188e6051c02937a3f9a2bedb2cd24ae24a5b95a8` — update design-contract test expectation; final test-fix commit.

## GitHub Actions validation

- **Scanner tests:** SUCCESS
- Workflow run: [#332](https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49885577269)
- Run ID: `49885577269`
- Event: `pull_request`
- Tested head commit: `188e6051c02937a3f9a2bedb2cd24ae24a5b95a8`
- Job `test`: SUCCESS; validation step and complete job succeeded.

- **Market overview and Pages deploy:** not run for PR #102. Its existing workflow is configured for `workflow_dispatch`, scheduled runs, and pushes to `main`; it does not run on pull requests. The fix is intentionally kept in an unmerged PR, and no workflow changes or merge were made. Therefore a Pages deploy SUCCESS cannot be claimed under the no-merge constraint.

## Guardrails

- Exactly one inline script remains in `index.html`; no dashboard code was modified.
- Strategy calculations were not changed.
- Workflow files were not changed.
- Removed quick-navigation elements were not restored.
- PR #102 remains open and unmerged.
