# TASK-026 — Незалежна перевірка Swing кандидатів

## Контекст
TASK-025: Donchian 55/20 +219,97% (109 угод, DD 29,08%, половини +192,50%/+9,39%, PF 2,32) і Weekly 4-week momentum +277,12% (180 угод, DD 31,85%, +222,03%/+17,11%, PF 2,03) пройшли правило відбору на 2021–2026. Intraday і Scalping відхилені. Перед вмиканням Swing потрібна незалежна перевірка, правила не міняти.

## Перевірки, обидва кандидати
1. Без лідерів: прибрати 3 монети з найбільшим внеском у прибуток, перерахувати.
2. По роках: результат кожного року 2021–2026 окремо.
3. Інша біржа: OKX Spot, ті самі правила і період, чесно вказати покриття монет.
4. Прослизання 10 bps замість 5.
5. Тільки BTC+ETH окремо.
6. Порівняння з триманням BTC і стратегією A на тому самому періоді.

## Вердикт
Swing вмикаємо тільки якщо обидва або хоча б один кандидат: без лідерів > 0, на OKX > 0, при 10 bps > 0, не більше двох збиткових років. Інакше research-only.

Тимчасовий дослідницький workflow дозволений тільки для TASK-026, після завершення прибрати в тому самому PR. Production не чіпати. Гілка `research/swing-validation`, PR до main, самому не зливати. Звіт `research/SWING_VALIDATION_REPORT.md`, коміт і run id.

## Execution status

DONE — independent frozen validation completed 2026-12-15.

- Branch: `research/swing-validation`.
- Report: `research/SWING_VALIDATION_REPORT.md`.
- Full JSON metrics and SHA-256 dataset manifest: `research/results/task026_swing_validation_summary.json`.
- Successful GitHub Actions run: `49616794343` (run #2).
- Successful run head: `3a8825af1632378d8a21a9c632d4bee7b93e2e9e`.
- Tests: 10/10 passed; Python compilation passed.
- Data: 205 successful Binance requests, 216 successful OKX requests; 44 validated datasets with SHA-256. OKX coverage 14/15; ACE-USDT is unavailable. Some OKX pairs have shorter listing history; detailed start dates are in the report and JSON.
- Both candidates pass all four frozen TASK-026 gates:
  - SW-DON55: no leaders +27.14%; OKX +71.72%; 10 bps slippage +217.95%; two losing years.
  - SW-WMOM4: no leaders +18.98%; OKX +50.35%; 10 bps slippage +273.43%; two losing years.
- Benchmarks on the same period: Strategy A 4H +71.78%; BTC buy-and-hold +57.67%.
- Production was not changed. Both candidates are eligible for owner-approved controlled rollout, not automatically enabled.
- Temporary TASK-026 workflow and trigger marker are removed from this PR branch. No production workflow or application code was changed.
- PR is left open and unmerged.
- First workflow attempt (run `49616709240`) failed only because a unit-test fixture expected the wrong annual-boundary return; the test expectation was corrected without changing strategy or calculation logic. Final run #2 succeeded.
