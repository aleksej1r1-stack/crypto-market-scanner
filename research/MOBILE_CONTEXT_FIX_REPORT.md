# TASK-012 — Mobile market context fix

- Branch: `fix/mobile-context`
- Scope: CSS-only responsive layout correction in `index.html`; no strategy, market data, thresholds, coin list, or JSON contract changes.
- Mobile (≤640 px): market context becomes a compact 2×2 grid; cards size to content, labels and values wrap instead of clipping, and gaps/padding above Strategy A are reduced.
- Narrow phones (≤380 px): card typography and spacing scale down slightly.
- Desktop: existing four-column market context rule is preserved; no desktop selectors changed.
- Scripts: retained exactly one inline application script; external script remains empty. No workflow files changed.
- Tests: pending CI run.
- Commit: pending.
- GitHub Actions run ID: pending.
- Physical phone verification: not performed; owner will verify on device after merge and deployment.
