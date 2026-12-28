# Текущая задача · 28 декабря 2026

**Управляющая цель:** BETA_READY. **Этап:** PC1 runtime. [PC0–PC8](../docs/family-food/master-roadmap-addendum-2026-12-24-product-core-completion.md).

[#427 MERGED](https://github.com/Mitronomik/family-food-os/pull/427), accepted main `fe1b561e577525fc438ff9dec7f897b963653db8`, exact HEAD `3b1a9c9f47f0f6b2588ceb44491057ac021420a1`, same tree `322af8f54d1628826e9379fedbd199356ef3fb88`, 24/24 workflows SUCCESS. [PC1 contract](../docs/family-food/pc1-member-reference-targets-contract.md) accepted. Do not reopen PC0 or the gate without a concrete contract conflict.

[#428](https://github.com/Mitronomik/family-food-os/pull/428) runtime candidate: canonical member linking, atomic profile writes, server-monotonic v2 preview/save and snapshots, explicit applicability confirmation, range-aware solver, Russian family UI, held-week settlement with actual Pantry reconciliation and distinct terminal history. No new SQL migration. Local public-package tests: reference targets 12/12, PC1 API/SQLite 5/5, separate actual #425 database upgrade replay 5/5 original receipts with historical/stock/movement rows unchanged; synthetic data only. JavaScript syntax and browser script compile pass. Local Chromium loopback blocked by environment policy; real browser, full backend/launcher CI and independent review remain required. Do not mark PC1 accepted before gates. AI_ENABLED=false. No PC2/PC3 scope.

Existing [active decisions](handoff.md#действующие-решения-и-открытые-обязательства), release gates, independent review and explicit merge authorization remain. No real family DB/private source publication.
