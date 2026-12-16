# TASK-038 — Deploy and missing chart incident report

Date: 2026-12-16

## Root cause

After merge `bd5a9cd` (PR #94), the dashboard source changed its chart interval label implementation. The old 4h-only ternary

```js
intervalLabel=interval==='4h'?'4 год'
```

was replaced by a lookup table covering all supported intervals, with a fallback label. The existing regression test `tests/test_task036_strategies_menu.py::test_strategy_screen_contains_three_boards_and_chart` still required the removed ternary. It therefore failed despite the new chart implementation being present.

The failure occurred in the shared step **Validate Python and dashboard JavaScript**, before **Collect and validate live market data** and before the Pages artifact/deploy steps. This explains both symptoms: no new `scanner-data.json` was generated and the new dashboard HTML was not published. The Actions logs show the failing assertion explicitly:
`self.assertIn("intervalLabel=interval==='4h'?'4 год'", HTML)`.

## Failed Actions runs after merge bd5a9cd

| Workflow | Run ID | Result |
|---|---:|---|
| Market overview and Pages deploy (push) | `49711347815` | Failure |
| Market overview and Pages deploy (manual) | `49713288239` | Failure |
| Market overview and Pages deploy (manual) | `49716016154` | Failure |

The associated job IDs were `153132373467`, `153138799058`, and `153147814999`. In each run, the validation step failed and the data collection and deploy steps were skipped.

## Fix

Updated only the stale test assertion to validate the current interval lookup table (`1m`, `4h`, `1M`) and its fallback, instead of requiring the removed 4h-only ternary. This preserves meaningful regression coverage and does not weaken the workflow's inline-script, DOM-ID, JavaScript syntax, or unit-test validation.

No strategy calculations, strategy thresholds, data collection logic, or deployment workflow definitions were changed.

## Verification

- PR branch: `fix/deploy-chart`
- Fix commit: `06edaf393398a06d64a3bf806bb204438a67511e`
- Successful Actions validation run (latest PR head): `49716389906` (Scanner tests, PR #95, conclusion `success`; job `153149036631`, head `9927a70b2514fb9f47f883d7bb1aa1955979f63e`). Earlier successful validation: `49716342203` (job `153148874530`).
- Successful Pages deployment run: none yet. The deploy workflow only publishes from `main` / explicit dispatch; PR #95 is intentionally not merged, so a production deploy cannot be claimed or triggered from this branch.
- Live-site freshness, chart rendering, MA20/50/100/200, Strategies menu, and absence of legacy visible labels must be rechecked after the owner merges the PR and the deployment completes.

## Merge boundary

PR targets `main` and is intentionally left open. Do not merge automatically.
