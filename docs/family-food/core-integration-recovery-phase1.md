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

### Observed results — 2026-12-01

[Run 46629634757, job 142580444680](https://github.com/Mitronomik/family-food-os/actions/runs/46629634757/job/142580444680) on exact implementation HEAD `300f668b0af1b95826393537f327bac28e5855b3`: **2 passed in 18.11s**; [actual JSON artifact](https://github.com/Mitronomik/family-food-os/actions/runs/46629634757/artifacts/15477472885) uploaded. Ruff subsequently failed only on two import formatting blocks (I001); corrected in the follow-up commit, new exact-head verification required. No local execution claimed. This is actual seeded-catalogue evidence, not independent review of external source bytes.

| Observation | Result |
| --- | --- |
| Real persisted Planner week | 7 shared events / 14 Servings, two synthetic members |
| Composed in-memory hypothesis | 7 events / 4 component Servings for one shared FIRST + SECOND lunch; no insert |
| Persisted UUID exclusion (beef, member A only) | Authoritative request union PASS; all 7 A events in an in-memory replan exclude beef |
| Current real-catalogue composition service | BLOCKED on both empty and explicit caller code maps: Component ingredient allergen review is incomplete. |
| Ingredient inventory | 14 active mandatory g rows, 12 distinct food codes, all allergens_reviewed=false |
| Direct member intersection | Goulash beef intersects A; no direct B intersection |
| Nested resolution | No recipe-composition binding for these rows; nested exclusion completeness not established |
| Separate synthetic control with prior approved synthetic test data | Saved exclusion + empty caller code map reaches final insertion boundary; explicit TEST_POTATO code rejects. No insertion or mutation. |
| Real Shopping V2 | NOT_RUN_SOURCE_ADMISSION_BLOCKED |
| Data preservation | Previous/current plan readback unchanged; draft absent; full SQLite byte hash and dump unchanged during assessment |

The 12 food codes are BEEF_CATEGORY_1_RAW, BUTTER_PEASANT_72_5_UNSALTED, CABBAGE_GREEN, CARROT, FLOUR_WHEAT_HIGH_GRADE, ONION_BULB_FRESH, POTATO, SALT_IODIZED, TOMATO, TOMATO_PUREE_PASTE, VEGETABLE_OIL_REFINED_UNSPECIFIED, WATER.

| Pinned recipe | Recorded output g / base | Canonical prepared energy per base serving | Required vector |
| --- | ---: | ---: | --- |
| MR2019_1_2A_VEGETARIAN_CABBAGE_SOUP v1 | 350 | 112 kcal | PARTIAL, 1/54 known |
| SCHOOL2022_54_2M_BEEF_GOULASH v1 | 80 | 185.6 kcal | PARTIAL, 1/54 known |

Both source/rights status pins are SOURCE_VERIFIED / REVIEWED. The pairing is not a published menu; source output is not independent proof of suitable physical portions. Course suitability UNKNOWN; physical member portion NOT_PROVEN; complete member Nutrition NOT_PROVEN; Prep NOT_PROVEN; consumer activation NO_GO. The remaining 6 legacy events are structurally preserved, not subject to a full weekly quality assessment.

### Recommendation for review (not runtime authority)

The smallest justified next step is a reviewed cross-context admission contract: replace the old non-medical preference admission dependency on allergen review with authoritative Household member UUID exclusions, union additional request exclusions, revalidate the exact persisted snapshot before insertion, resolve pinned ingredient references (including nested where applicable), reject unresolved/invalid required facts and assigned-member intersections. Preserve independent source/rights, role, physical, Nutrition, Prep and V1 public isolation. No blanket allergen metadata update, medical claim or public composed admission. Verify positive real-source case with no intersecting exclusions, assigned-member negative, nonparticipant/no-intersection controls, stale preference write conflict and exact Shopping V2 quantities/replay where technically admitted. The legacy frozen fixture and historical Shopping are unchanged. No new runtime or publication authorization. If independent evidence prevents admission, retain NO_GO and return to owner.

Shopping V2 NOT_RUN when source admission blocks; internal synthetic arithmetic is not actual real-catalogue demand proof. Evidence Registry closed, PR10/PDF/Gate2 unchanged.
