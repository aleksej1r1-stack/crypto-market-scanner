# TASK-023 — Smaller TradingView logo implementation report

**Date:** 2026-12-15  
**Repository:** `aleksej1r1-stack/crypto-market-scanner`  
**Task source:** `tasks/TASK-023-smaller-tv-logo.md` from `main`  
**Branch:** `fix/smaller-tv-logo`  
**Pull request:** [#81](https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/81)  
**Implementation commit (tested):** `41e6e7c3180e41f9d28ae843fba5866433e67f9d`  
**GitHub Actions run ID:** `49600787918`  
**Workflow result:** SUCCESS

## Implemented

- Reduced only the TradingView attribution link on the four chart containers (`priceChart`, `rsiChart`, `macdChart`, `adxChart`) using CSS `transform: scale(.6)`.
- Kept the same bottom-left corner as the transform origin.
- Did not hide, remove, disable, or intercept the attribution link. Its TradingView destination and click behavior are retained.
- Applied the CSS to the link only, not to chart containers, canvases, or chart contents.

## Scope / integrity checks

- Changes are limited to `index.html` CSS and a regression test in `tests/test_dashboard_contract.py`.
- No application JavaScript, trading logic, data, indicators, or chart calculations were changed.
- Exactly **1 inline script** and **1 external script** remain; the external script body is empty.
- No workflow file was modified.
- The branch is based directly on `main`; `main` was not changed.
- PR #81 is open and unmerged.
- **Physical phone testing was not performed.** The CSS behavior is covered by source-level regression checks, not by a real-device visual test.

## Tests

GitHub Actions run `49600787918` completed with **SUCCESS**:
- **222 tests passed**.
- Dashboard JavaScript syntax validation passed.
- Cloudflare Worker syntax validation passed.
- Dashboard DOM-ID contract passed.
- Workflow YAML validation passed.
- The regression test checks all four chart containers, 60% scaling, bottom-left transform origin, and absence of CSS hiding or pointer-event suppression.

## CI history

The first run (`49600673149`) failed because the new test expected a comma-separated CSS selector on one line. The selector was correctly split across lines in the stylesheet; the test was made whitespace-independent. The subsequent run `49600787918` passed.

The report-only commit was added after the successful implementation CI run; the tested implementation commit remains `41e6e7c3180e41f9d28ae843fba5866433e67f9d`.
