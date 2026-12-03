# Target consumer slice

Read root AGENTS, ADR 0033 and FamilyFoodOS UI skill. This directory is the
single target consumer app; legacy frontend is not a target design system.
Before Gate 2 the permitted internal flows are the member exclusions editor
and the [read-only Pantry view](../docs/family-food/early-pantry-read-contract-2026-12-03.md).
For «Дома», the existing Next page reads the fixed loopback Pantry and food
catalogue GET endpoints. Keep synthetic households separate and use no-store.
Other consumer routes, API changes, release, Auth, Prep and Shopping remain
outside this scope. Russian copy, backend-owned facts and no persistent personal cache.
Both flows are local and use synthetic data only.
