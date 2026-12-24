# Передача работы · 24 декабря 2026

Accepted main at PC0 start: `d33eca62e73a9b31602b34995a44667dfb773d79` (#425 merged). Exact final HEAD `3e9409d7e121fcfc4d6e0bf41b4ac6fc131fb977`; tree `b1ca0591c567253d289973f9b7a3612ad397f024`; 31/31 workflow success. Use [PR report](https://github.com/Mitronomik/family-food-os/pull/425) for previous regression/browser evidence. Do not repeat accepted #425 review as a pending task.

Read AGENTS, [current-focus](current-focus.md), [PC0–PC8](../docs/family-food/master-roadmap-addendum-2026-12-24-product-core-completion.md), [product readiness](product-readiness.md), [family-week](../docs/family-food/family-week.md) and [nutrition-core](../docs/family-food/nutrition-core.md). PC0 is docs-only, no local DB change. Verify independent pre-PR review, applicable CI/final review and merge/main before runtime work. Continue PC1 from actual new main.

Read-only preflight: backend/app/domain/nutrition_targets.py already calculates versioned reference targets from HouseholdMember; NutritionService scopes reads by household/member. Existing reference estimates and macro ranges are not prescribed point goals; non-maintain adjustment not applied. The family Person request currently requires servings and four goals slots, with profiles/plan snapshots stored separately as JSON. Investigate reuse and identity/snapshot/replay contract before changes. No formula fork, no silent use of midpoint/deficit, no new unsupported age or medical authority. First supported-adult E2E on synthetic data, then PC2 portions/day composition. Details and tests in addendum.

Local launch: see family-week.md; use isolated database and authorized local private inputs only. Do not publish private archives, real profiles or databases. Preserve historical plan JSON and receipt replays, strict mode, migration 0048, user data and unknowns. Gate 2/3/Data Readiness/PORTION_RELEASE_READY/SAFE_BATCH_READY/supported-member acceptance/Gate 4 remain open or not established; no family-beta approval.

[Historical handoff at #425](https://github.com/Mitronomik/family-food-os/blob/d33eca62e73a9b31602b34995a44667dfb773d79/state/handoff.md) (not current authorization).
