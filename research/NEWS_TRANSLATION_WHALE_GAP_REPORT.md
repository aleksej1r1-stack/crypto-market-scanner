# TASK-015 — News translation and whale grid spacing report

**Date:** 2026-12-15  
**Branch:** `fix/news-translation-whale-gap`  
**Pull request:** [#73](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/73)  
**Implementation commit tested by CI:** `6d4a5af8446f64f2ebcf8fbe5e6e18237be487f2`  
**GitHub Actions run ID:** `49550506534`  
**CI result:** SUCCESS

## Changes

### News headlines
- Kept the existing backend translation and persistent-cache implementation unchanged.
- Confirmed the collector loads the cache at startup, translates each selected headline, preserves `originalTitle`, and sets `titleLanguage` to `uk` or `original`.
- Confirmed the existing `ai_market.yml` restores the cache file from the `news-translation-cache-` key prefix and saves it using the per-run key. No workflow or secret changes were made.
- Fixed the dashboard renderer: it now displays `title` only when `titleLanguage === "uk"`; otherwise it displays `originalTitle` and explicitly labels Latin-script fallback headlines `ОРИГІНАЛ EN`.
- Root cause of the silent English display: the frontend ignored `titleLanguage` and did not show an original-language fallback marker. The cache may be restored or empty depending on the Actions cache hit; the cache contents for a past runner are not exposed through repository files, so no claim is made about a specific cache hit or count.

### Whale / flow cards
- Overrode the forced `grid-auto-rows: 1fr` behavior for `#flowGrid`, `#whaleActivityGrid`, and `#whalePeriodGrid`.
- Cards now use content-driven height rather than filling artificially stretched grid tracks.
- Existing visual styling and navigation were retained.

## Tests

GitHub Actions workflow: **Scanner tests**  
Run: [49550506534](https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49550506534)

- Python compilation — SUCCESS
- Full `unittest discover -s tests -v` suite — SUCCESS
- Dashboard JavaScript syntax / DOM ID validation — SUCCESS
- Cloudflare Worker syntax validation — SUCCESS
- Workflow YAML validation — SUCCESS
- Added TASK-015 regression tests for the news fallback marker, content-sized whale boards, and exactly one inline script.

The dashboard still has one inline script. The external Lightweight Charts script remains external and contains no inline code.

## Scope protection

- Strategy A / Classic logic, thresholds, and tracked coins were not changed.
- Navigation and established styling were not redesigned.
- No workflow file or secret was changed.
- PR opened against `main`; it has **not** been merged.

## Manual device check

Physical phone testing was not performed. The regression checks ran in GitHub Actions; this does not replace a real-device visual check.
