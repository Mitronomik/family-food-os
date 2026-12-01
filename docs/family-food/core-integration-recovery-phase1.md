# Core Integration Recovery — phase 1 diagnostic (Issue #320)

Base: `fbf5c4d1352da8566f70a0273de060e7aeb41fea` (merged #321). Scope: no production changes; a new disposable DC4-A3 seeded database with two synthetic lunch participants and real source-pinned MR2019 soup / School2022 goulash. The pairing and scale 1 per participant per course are research inputs, not reviewed menu/portion policy.

## FACT — static source inspection on accepted base

- `PlannerService._compose_authoritative_with_snapshot` unions persisted canonical UUID exclusions with request exclusions and standard MealPlan generation revalidates the persisted snapshot at commit.
- `persist_diagnostic_composition_revision` instead requires caller-supplied food **codes** and normalized allergen codes. It reads recipe source/unit/active/optional facts and checks `allergens_reviewed` before the caller-code intersection. It does not read or guard persisted member exclusions. DiagnosticIngredientFacts does not expose a canonical UUID. The internal writer is not registered in public API/Planner.
- Historical #299 observed 14 unreviewed rows / 12 foods. This PR tests that result on current code rather than treating historical evidence as current. A separate existing synthetic-fixture control exercises the final admission boundary when the old allergen gate is satisfied; it never inserts a composed revision.
- Public Shopping V1 isolation and independent source/rights, role, mass, Nutrition and Prep gates remain unchanged.

## Reproduction

```bash
AI_ENABLED=false PYTHONPATH=backend:. python -m scripts.core_integration_recovery
AI_ENABLED=false PYTHONPATH=backend:. python -m pytest -q backend/app/tests/test_core_integration_recovery.py
```

Setup only writes to a new disposable database: real Planner week, explicit immutable legacy anchor before preference changes, then a persisted beef exclusion for participant A. The assessment invokes the actual composition service predicates with real read repositories and a hard stop at insertion; it does not persist the proposed composed event or fabricate Shopping results. The legacy Planner request/replan uses the actual saved UUID exclusion, while the component inventory reports direct and exact recipe-bound nested identities when available. Absence of a binding is not proof of no hidden ingredients. Source pins are recorded metadata, not new independent source review. Exact canonical Nutrition coverage is read via applicable authority; physical and course suitability are unproven.

The regression requires the old guard to return its actual rejection on both caller maps; separate synthetic control must reach insertion only with an empty caller map despite saved preference, and reject with the explicit code. Byte digest and full database dump before/after assessment must match. A changed predicate requires explicit investigation, not weakened tests.

## Disposition

Execution pending exact-head CI. If the observed results match expectations, smallest follow-up is a reviewed cross-context admission contract, not simply flipping flags: canonical UUID exclusions from Household state, commit-time snapshot guard, preservation of independent ingredient/source/form/role/Nutrition/physical gates, no public activation, no historical rewrite. No new runtime or publication authorization. If independent evidence prevents admission, retain NO_GO and return to owner.

Shopping V2 NOT_RUN when source admission blocks; internal synthetic arithmetic is not actual real-catalogue demand proof. Evidence Registry closed, PR10/PDF/Gate2 unchanged.
