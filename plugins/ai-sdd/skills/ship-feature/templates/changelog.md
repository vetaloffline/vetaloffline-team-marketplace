# Changelog — <change id>

<!-- instruction: what changed + why, not a file list. Link the PRD and the load-bearing ADRs.
Include the operational note (migrations, feature flags) the deployer needs. Keep it readable by
someone who didn't write the feature. No secrets and no personal data: no tokens, passwords, cookies,
keys or real people's emails — an example request shows `<redacted>` in place of each value. -->

## <change id> — <one-line summary>

**What:** <the user-facing capability that now exists, in plain language>.

**Why:** <the problem it solves — link [PRD](./PRD.md) §1/§2; cite the key decision(s) — [ADR-NNNN](<path in docs/system/…/adr/>)>.

**How to use:** <the endpoint/flow + an example, from the API contract — see ./contracts/api-sync-report.md>.

**Operational notes:**
- Migration: <e.g. "adds 000023_create_notification_preferences — applied on deploy; reverts cleanly">, or `<!-- none -->`.
- Feature flag / config: <any>, or `<!-- none -->`.
- Rollback: <how to back out — usually `migrate down` + revert the deploy>.

**Acceptance criteria delivered:** <AC-01 … AC-NN — the business outcomes now guaranteed>.
