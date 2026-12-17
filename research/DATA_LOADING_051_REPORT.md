# TASK-051 — Data loading recovery

- Branch: `fix/data-loading-051`
- Base: `main`
- Scope: startup/data retrieval only. Strategy calculations, strategy catalog, Binance chart rendering, coin tabs, and workflow files were not edited.

## Findings and correction

1. The dashboard's large DOM-reorganization initializer ran before the scanner's data bootstrap and was not isolated. An exception in that presentation-only initializer could stop execution of the rest of the inline script, leaving the initial “Підключення…” / “очікування даних” placeholders untouched. The initializer is now guarded; a layout failure is logged but does not prevent the scanner's data startup from continuing.
2. JSON assets were fetched using page-relative `./...` URLs. The new `appAssetUrl()` resolves them against the GitHub Pages application directory, including when the page URL is opened without a trailing slash. The common JSON loader and strategy-catalog fetch use this resolver.
3. HTTP errors from the common JSON loader now include the resolved URL to make a failed asset request diagnosable.

## Protected behavior

- No strategy formulas, scores, signal statuses, or strategy data were changed.
- Binance chart, interval buttons, indicator panels, and coin tabs were preserved.
- Exactly one inline script remains; the existing external Lightweight Charts script is unchanged.
- No `.github/workflows/` files were changed.

## Validation

- Static checks: one non-empty inline script; expected data URL resolver and startup guard present.
- GitHub Actions validation is triggered by the pull request. The verified run ID and result are recorded in the PR check and completion report response.
- A live physical-phone browser session is not available from this environment; the owner should confirm the page on the same device after the PR is reviewed and merged.
