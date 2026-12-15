# TASK-021 — BTC insufficient-data fix report

**Date:** 2026-12-15  
**Pull request:** [#79](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/79)  
**Branch:** `fix/btc-insufficient-data`  
**Validated implementation commit:** `056cceedfa220e38d77d9994e22ad545dd196ebc`  
**GitHub Actions run ID:** `49597566100`  
**Workflow result:** SUCCESS

## Root cause

BTC is intentionally skipped by the backend's cross-asset `build_signals` loop. Consequently, its snapshot has no server-provided `classic_long_score` or `classic_short_score`. The dashboard's Classic status functions treated those absent score fields as missing market data and returned `Недостатньо даних`, even when BTC's actual market fields were complete. BTC's relative performance against itself is also not a normal cross-asset measurement.

## Change

- Detect the BTC self-reference by object identity (`d === btc`) in the Classic LONG and SHORT status functions.
- Treat BTC-relative change as `0`; it is not missing data and does not earn the relative-strength points.
- Calculate BTC's Classic score locally from the same existing checklist weights and thresholds using BTC's own market fields.
- Keep the existing server-provided `classicLongScore` / `classicShortScore` path unchanged for every other asset.
- Keep the incomplete-data guard active: missing required BTC market fields still produce `Недостатньо даних`.

## Regression coverage

Added a JavaScript-backed regression test for:
1. Complete BTC data with no self-relative change and no server score: neither LONG nor SHORT status is `unknown`.
2. Genuinely incomplete BTC data: status remains `unknown`.

Updated the existing TASK-007 score contract test to accept the BTC-local fallback while still requiring server scores for other coins.

## Scope checks

- Strategy A: unchanged.
- Classic thresholds for other coins: unchanged.
- Coin list: unchanged.
- GitHub Actions workflow files: unchanged.
- Inline scripts: exactly one; external script tags remain external.
- Files changed versus `main`: `index.html`, `tests/test_dashboard_contract.py`, `tests/test_task007_signal_scores.py`.

## Validation

GitHub Actions run `49597566100` completed with **SUCCESS**:
- Python compilation: passed.
- Unit tests: **219 passed**.
- Dashboard JavaScript syntax check: passed.
- Cloudflare Worker JavaScript syntax check: passed.
- Dashboard DOM-ID contract: passed.
- Workflow YAML validation: passed.

The PR remains open and unmerged. No changes were made to `main`.
