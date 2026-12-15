# TASK-031 — strategies on the main page

## Implemented

- Removed the user-facing `Classic 4H` mode/name from the strategy selector and quick navigation.
- Added a dedicated `Стратегії` tab with separate selectable strategy cards:
  - `Середньострокова · 4H` — Strategy A, server-calculated LONG / HOLD / EXIT.
  - `Swing · Donchian 55/20` — daily 1D mode.
  - Intraday and Scalping remain disabled and marked `Готується`.
- Removed the legacy Classic LONG / SHORT score panel from user-visible navigation and hid its legacy DOM section. The remaining market/data quick links are preserved.
- Kept the medium-term chart timeframe selector. Swing still switches to the existing daily chart.
- Updated the strategy catalog display names and descriptions only; the stable strategy IDs and default strategy ID remain unchanged.

## Protected boundaries

- Strategy A renderer is byte-for-byte unchanged compared with `main`.
- Swing renderer is byte-for-byte unchanged compared with `main`.
- No server-side strategy calculation files were changed (`strategy_engine.py`, `scanner.py`, `backtest_core.py`, `historical_data.py`, or Cloudflare worker).
- Exactly one inline script remains; the existing external script tag remains empty.
- No GitHub workflow file was changed.
- PR #89 remains open and unmerged.

## Validation

- GitHub Actions run: **49645858967 — SUCCESS**.
- Tested commit: `6d103431b4882d8908c75f0a94644b39b95b4545`.
- Python test suite: **248 tests passed**.
- Python compilation passed.
- Dashboard JavaScript syntax and Cloudflare Worker syntax passed.
- Dashboard DOM-ID validation passed: 108 IDs.
- Workflow YAML validation passed.
- Script contract verified: 1 inline script, 1 external script, external body empty.

## Pull request

- PR #89: https://github.com/aleksej1r1-stack/crypto-market-scanner/pull/89
- Branch: `feature/strategies-main`
- Base: `main`
- The PR was intentionally not merged.
