# TASK-011 — Strong redesign report

## Result

Implemented on `feature/strong-redesign`. The branch remains separate from `main`; PR #67 is open and unmerged. No production deployment was performed.

Final implementation head tested by GitHub Actions: `341a45f6fba6ca88039e82399e6c261c8c9a899a`.

## Phone layout

- Compact header: product name, concise analysis freshness status, sound control and notification bell.
- Initial screen order: BTC market traffic light and BTC price/change/MA context; one compact four-metric strip (Fear & Greed, market capitalization, 24h volume, BTC dominance); Strategy A.
- Strategy A keeps LONG / HOLD / EXIT counters and coin groups, explanations, last closed 4H candle timestamp and disclaimer.
- Five lower tabs: Market (15 coins), Classic, Chart, Whales and News. Only one tab panel is visible at a time.
- Tab controls support pointer and keyboard navigation. On narrow screens the four context metrics and five tabs stay in compact responsive grids.

## Desktop layout

- Preserves the same information order and five-tab navigation.
- Uses the available width for the market context and tab content rather than simply stretching a phone column.
- Existing chart and coin table layouts remain within their existing responsive rules; no data or columns were removed.

## Preserved behavior and scope

- Presentation-only change in `index.html`; existing dashboard nodes are moved, not recreated with replacement data sources.
- Existing DOM IDs, refresh/render functions, chart, market data, Strategy A display groups, Classic module UI, signal candidates, whale/flow panels, history, AI commentary and news are retained.
- No changes to strategy calculation modules, Classic rules, signal thresholds, the configured 15-coin universe, JSON contracts or JSON data files.
- Compare against `main` showed changes limited to `index.html`, this report, `tasks/TASK-011-strong-redesign.md` and `tests/test_task011_strong_redesign.py`. No backend or JSON files changed.
- The compact notification control uses a bell glyph; sound and notification handlers remain attached to their original controls.

## Tests and CI

- Added `tests/test_task011_strong_redesign.py`: checks initial hierarchy, four context metrics, five tabs, preserved Strategy A/Classic DOM IDs, phone/desktop breakpoints and retained data/render function markers.
- Full repository workflow `Scanner tests`: **SUCCESS**.
- Final run ID: **49502836379** (run number 161).
- Run URL: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49502836379
- Tested head: `341a45f6fba6ca88039e82399e6c261c8c9a899a`.
- Job `test`: SUCCESS. Python compilation, full `unittest` discovery, dashboard inline JavaScript syntax and DOM-ID validation, Cloudflare Worker syntax and workflow YAML validation all completed successfully.

## Commits

- `5598a1f370443c8f68147e13590995baa5ca22bf` — strong dashboard redesign.
- `94b2a93122950f9627296796572e73fb4e233fe1` — redesign regression tests.
- `ead1bb4f935400596b9dce0ff7512d0b2a1c5eea` — implementation report and regression tests.
- `776793087d873d9b42b29b98d8bf1ec22ecf80b0` — successful validation report record.
- `2a21cd8124da586b215359d8082517c11f5a5060` — mark TASK-011 complete.
- `341a45f6fba6ca88039e82399e6c261c8c9a899a` — clarify notification bell in compact header.

## Not done / limitations

- No merge to `main`; PR #67 remains open and unmerged.
- No production deployment.
- No real-device screenshots or interactive browser session were available. Phone and desktop behavior is covered by responsive CSS/DOM regression checks, but pixel-level visual acceptance on physical devices is not claimed.


## TASK-011 follow-up: script loading regression

- Fixed the Lightweight Charts tag: the external `<script src="...">` is now immediately closed and remains empty. Its SRI value is unchanged.
- Moved the complete `initStrongRedesign` block into its own following inline `<script>`, before the existing dashboard application script. No strategy or signal logic was changed.
- Added `test_external_script_tags_have_no_inline_code` to `tests/test_task011_strong_redesign.py`; it checks every script tag with `src` has an empty body.
- Updated `.github/workflows/tests.yml` to syntax-check every inline script, because the page now correctly has two inline scripts rather than exactly one.
- Verified by source inspection: all external script bodies are empty and the Lightweight Charts integrity attribute is unchanged.
- GitHub Actions run **49515012747** (run 164), tested commit `a6973b645c6d55a93ea88444dc69258414560008`: all **174 Python unit tests passed**, including the new regression test. The overall workflow did not pass because its old JavaScript-validation step still required exactly one inline script (the step stopped before Node syntax checks).
- Updated that CI validation in commit `f83258c71d6fd26e921c4f94ed6e7cb939edd7b4` to validate all inline scripts. Full GitHub Actions workflow **SUCCESS**: run #168, ID **49515402178**, tested head `9c4613c81b32aa83824c5144db6ad2e19f75b3eb`. Run URL: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49515402178.
- Follow-up commits: `939ad3dacbdd2f3bea6ef0bfb358697805b3ec52` (script separation + regression test), `a6973b645c6d55a93ea88444dc69258414560008` (regex correction), `963cfcf89adea22a6b1a92efbb438ca3b1173b2c` and `f83258c71d6fd26e921c4f94ed6e7cb939edd7b4` (CI supports multiple inline scripts), `d439a0ca2a1b687371138ae4336851a5237f1707` (validation retry commit).
- Branch remains `feature/strong-redesign`; PR #67 remains open and unmerged. `main` was not changed.


## TASK-011 deployment compatibility follow-up

- In branch `fix/redesign-inline-script`, moved the entire `initStrongRedesign` IIFE into the existing application inline `<script>`. There is now exactly one inline script; the separate second inline script was removed.
- The Lightweight Charts external script tag remains empty and its original SRI value is unchanged.
- No application/trading logic was changed. No workflow files were modified.
- Regression tests now assert exactly one inline application script containing `initStrongRedesign`, and separately assert every external `script[src]` body is empty.
- GitHub Actions validation: **SUCCESS**, run #173, ID **49516466842**, commit `64244e131b4822c99b34f56857331c77d19e782f`. Run: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49516466842.
- An earlier attempt on the same PR failed because the new test's regex was over-escaped; the matcher was corrected before the successful run above.
- PR #69 targets `main` and remains open, unmerged. The fix is not live on Pages until this PR is merged and the Pages deploy workflow runs successfully.
