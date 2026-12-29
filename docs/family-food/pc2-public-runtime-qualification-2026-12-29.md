# PC2-A public catalogue qualification, 29 December 2026

**Disposition: partial engineering delivery. P1-01 and P2-03 remain OPEN.**
No strict physical/source publication changes, new medical norms, synthetic
production decisions, or PC2 acceptance. Manual v3 remains available.

## Provenance and reproduction

Parent PR #430 HEAD: `a24dd3edc79d32180bf9ce35953757227258cee4`.
Recovered public runtime artifact 18160185402,
SHA-256 `cde355e06e6a44bb6105eb0bb8093b018f804a1a4abb590bd8090126f7f40c08`.
Repository source files used for focused tests were checked against HEAD.
Disposable SQLite and public catalogue, AI_ENABLED=false, no real household DB.

    cd backend
    AI_ENABLED=false python -m pytest -q -s app/tests/test_family_pc2_review.py app/tests/test_family_pc2.py --disable-warnings

## Batch qualification

The resolver now accepts an explicitly reviewed class of pinned component
alternatives within a single declared compatibility scope. It compiles
deterministically, does not cross independent compatibility classes, does not
infer quantity/scale from calories, and rejects malformed/oversized definitions.
Each resulting complete event is still validated against the existing
source/role/context/form/scale/batch/member predicate. Every existing active card
is audited using the same technical prerequisites; passing them is not admission.

| Source | Active | Numeric complete | Meets technical prerequisites | Admitted |
|---|---:|---:|---:|---:|
| МР-2019 | 320 | 295 | 290 | 0 |
| School2022 | 44 | 38 | 38 | 0 |
| FNS430 | 39 | 30 | 0 | 0 |
| DC4 | 1 | 1 | 1 | 0 |
| Seed | 31 | 1 | 1 | 0 |
| AFRS | 3 | 0 | 0 | 0 |
| PR4 | 27 | 0 | 0 | 0 |
| PR70 | 358 | 0 | 0 | 0 |
| R1 | 7 | 0 | 0 | 0 |
| R3 | 22 | 0 | 0 | 0 |
| R4 | 1 | 0 | 0 | 0 |
| СССР-1982 | 9 | 0 | 0 | 0 |
| Total | 862 | 365 | 330 | 0 |

All active records lack a reviewed exact local quantity/compatibility record.
Multiple technical hold reasons can coexist; counts are not exclusive. For
example FNS430: 39 unsupported basis, 39 missing process/composition, 32
missing purchase/form. Seed: 30 missing positive output, 28 missing published
energy, 28 unsupported basis. The audit identifies candidate revisions, not
physical inadequacy or categorical permanent rejection.

Independent data review:
- MR-2019/School2022 institutional child amounts do not establish adult
  applicability. DC4 whole chicken/child potato facts do not establish a
  household cooked partition. Seed's one complete sandwich
  `sad28-hosted:techcard:3:cheese-sandwich:20-10` is a kindergarten card.
- Retained 30 USDA seeds have known ingredient quantities but no cooked output;
  28 also lack all four published nutrient fields. Two HARV6 aliases overlap
  FNS430, whose status remains RESEARCH_ONLY_NOT_PRODUCTION. A label match
  cannot transfer that authority.
- USDA primary [Spanish Frittata SNAP4, PDF page 2](https://snaped.fns.usda.gov/sites/default/files/documents/HowMuchFoodandPhysicalActivityHandouts.pdf#page=2):
  four 4-oz wedges, 281 kcal, 13 g protein, 10 g fat; total carbohydrate not
  supplied (UNKNOWN, not derived from energy). Original four-wedge partition
  is evidence, not permission to halve a recipe or allocate surplus for a
  two-adult batch. Retained seed does not contain these prepared facts;
  supplement must be pinned in reviewed authority, not silently rewrite bytes.
- USDA primary [Orange Pork Chops FNS2](https://www.fna.usda.gov/americasharvest/budget/main/orange-porkchops):
  two native servings, sweet potatoes/orange in method; cooked grams and energy
  for this exact version not established. Do not copy different adaptations'
  panels. This is a source lead, not permission.

No positive reviewed class identified from these inputs. The empty production
class/rule registries are therefore explicit and no fake records were added.
The concrete next data step is to recover source-complete adult recipe classes
with exact prepared amount, energy, purchasing form, scale/partition and
compatibility (including applicable native household context) and attach
reviewed source evidence; then rerun the same predicate. Multi-serving native
basis support must preserve per-serving vs batch output and exact partition,
not assume base=1 or permit unaccounted surplus.

## Real runtime comparison (no injected authority)

Two disposable adult profiles, start 2027-01-06, all 21 home events, identical
reference objectives and full shares .3/.4/.3. PC1 weekly signed energy gaps
(kcal): -3001.590000 / +1667.200000. PC2 public runtime covered 0/21 events,
0 admitted alternatives, Preview HTTP 409, MISSING_EVIDENCE. No PC2 plan or
quality metric exists; it is not zero energy or an infeasible exhaustive
search. The synthetic PC2 comparison is still explicitly TEST_ONLY.
Actual uncovered event dates, roles, occurrences, and recipient IDs are
exposed by runtime coverage, with no writes during Preview.

Heterogeneous schedule A=21, B=14: same public runtime probe records uncovered
opportunities and actual recipients. Do not compare unequal PC1 and PC2 scope.

## Receipt stability

Unchanged cooked assignments resaved with a fresh token after equivalent
authority expansion retain their saved evidence, not the lexically smallest
new authorization. Exact saved authorization revocation still holds, even
with an equivalent offer present; restoration reopens. Historical all-away
weeks without cooked receipts do not require receipt pinning.
