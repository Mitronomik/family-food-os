# School2022 corpus-wide prepared-output qualification — Implementation Contract Gate

**Owner decision:** [#320, 2026-12-11](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7614918521). Owner approved batch qualification of every corresponding School2022 card under the previously proposed conditions. **Status:** owner scope APPROVED; independent contract review and merge NOT_RUN. Runtime implementation must not begin before this gate is reviewed and merged. Base `0c604ef8d86d3d5921ed8869797926467d0f8ca3` (#379). Continuation of [#380](https://github.com/Mitronomik/family-food-os/pull/380); gate isolated from that PR.

## Goal / scope / non-goals

Reuse the eleven source-declared prepared-output field semantics in
[School2022 V1](school2022-prepared-nutrition-contract.md) across the exact
edition, only after each card/variant passes the same applicable scientific,
rights, recipe and output predicates. A successful group is not an endpoint;
account for and process every eligible independent unit in the retained corpus.
Use [product-first qualification](data-corpus-v1.md#product-first-recipe-qualification)
and the existing [prepared-output writer contract](r1f-cooked-nutrition-authority-gate.md).
No per-card owner approval is required for a row satisfying the accepted rule.

No new Nutrition engine, schema, migration, API, UI, ingestion platform,
LLM numeric authority, automatic clinical/adult admission, source definition,
unreviewed zero convention, storage safety, D3/Gate2 or release-policy change.
This scope concerns School2022 only, not FNS-430, MR or USSR82 scientific
authority. Do not write restricted source text or supplier dictionaries to Git.

## FACT — dependency inventory and measured source evidence

Exact PDF: 4102547 bytes, SHA-256
`c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d`;
corpus ZIP SHA-256
`c0d90020798b2998e841328b9081f06f8197efda084b852aa8457fd41a5ce8ea`.
Previous 38-card projection independently re-extracted to exact V1 digest.
All 265 source cards and 471 retained route IDs are accounted for. The strict
unique named macro/micro row check gives 244 cards, 2529 positive candidate
fields of 2684 slots and 155 printed zeros held pending definition/convention.
Remaining 21 cards require exact output row/variant resolution. The 37 V1
published parents are not new candidates.

Of the 227 cards with nonclinical procurement routes, 169 outside V1 have
unique named pairs and 270 nonclinical procurement routes with matching
output mass. 84 of those cards have 85 routes without retained process
choices or unquantified process-input flags. These flags are triage, not a
proof of physical applicability. The old archive's 1664 draft identities
have no production UUIDs; all 2818 ingredient occurrences need independently
verified binding or reuse of an existing accepted recipe's exact lineage.
Using exact-label search leads from the accepted R3-A/B/C manifests, 399
outside-V1 routes were screened; 29 have a unique prior label lead for every
row. Among the 85 priority routes, six cards have such leads for all rows:
54-11г, 54-18к, 54-1соус, 54-4соус, 54-5соус, 54-6г.
This does not authorize name-based equivalence, process choice or a new
recipe role. For example, 54-18к is a 1000 g declared output, not proof of
an individual serving; 54-1соус has a printed zero salt input while its
process mentions salt; 54-11г uses unquantified boiling water (separate
process resource); sauces are components, not automatically MAIN.
The source-only audit cannot supersede the verified runtime catalogue.

## DECISION — exact qualifying predicate

1. Bind source edition, card ID, PDF page/row/column and exact source variant,
   selected optional/alternative branch, process and declared output mass to
   the same factual record. Verify original printed header, unit and lexeme
   independently. A matching output mass alone is not branch equivalence.
   Validate complete source ingredient lines, including process resources,
   AP/EP/RAW/INPUT/COOKED boundaries, nested composition, process suitability
   and Russian factual consumer steps. Do not reproduce protected expression,
   layout or images. Apply [normative rights policy](ru-normative-recipe-corpus.md)
   to exact facts and record the per-card rights basis. Keep unresolved
   source issues explicitly held.
2. Apply the same 11 canonical fields as V1: FAT_TOTAL (g), THIAMIN and
   RIBOFLAVIN (mg), SODIUM/POTASSIUM/CALCIUM/MAGNESIUM/PHOSPHORUS/IRON
   (mg), IODINE/SELENIUM (µg). Follow actual column headers K before Ca.
   Only positive, unambiguous publisher-declared lexemes for the exact
   output are eligible under this scope; retain print precision and method
   PUBLISHER_DECLARED_METHOD_NOT_STATED. Hold each printed zero unless
   separately established by accepted source convention; blank, censored,
   conflicting or unsupported definition remains UNKNOWN. Energy requires
   the existing separately verified authority for the same variant/output.
   PROTEIN, carbohydrate definitions, fibre, vitamins A/C/D and fluoride
   are not newly admitted. Do not derive missing fields from energy or
   convert source output into nutrient facts for a different variant.
3. Identify existing Recipe by exact accepted card/edition/variant and frozen
   seed, authority and lineage. Never deduplicate by name alone. An existing
   accepted version gets an immutable successor only for new qualified fields.
   For an actually new recipe freeze the exact new canonical identity and
   complete reviewed seed, source/variant/rights and qualified fields. Use
   existing reviewed publication path, initial inactive. New ingredient
   identities require existing identity/food-form and provenance rules;
   a previous label lead, FoodOS draft ID or source occurrence is not UUID
   authority. No identity-only record gains nutrition automatically.
4. Distinguish declared source output, calculated quantities, actual measured
   yield and individual serving. Explicit single source portion can be a
   prepared-output reference; other batch/ambiguous output is held unless
   represented by an already accepted exact batch/serving contract. No
   adult or child assignment by numeric scaling alone. Reuse accepted
   individual portion, role, allergen and exclusion contracts. Do not
   activate automatically because the prepared profile is present.
5. Freeze a reviewable manifest for every selected independent unit, with
   edition/card/variant and source row digests, exact quantities and mass
   states, canonical ingredient codes/IDs and review references, Russian
   seed digest, rights reference, expected available and UNKNOWN fields,
   source output and serving basis, prior lineage or new identity decision.
   Include all candidate/hold IDs with evidence and responsible role.
   A private source audit supplies inputs, not reviewed publication truth.

## Runtime design (after independent review and merge only)

Existing `PREPARED_OUTPUT_V1`, reviewed spec, RecipeVersion, SQLAlchemy Core
UoW and Decimal; no new persistence. Current `school2022_prepared_source.py`
and `school2022_prepared_decisions.py` explicitly seal V1 to 38 parent cards.
Do not loosen `is_school_decision` or replace V1 pins to admit arbitrary
nonenergy profiles. Add a separately versioned reviewed decision manifest
and validation branch in the existing writer/reader trust boundary, preserving
V1 verification and historical replay byte-for-byte. The new validation
must distinguish a verified initial new Recipe from an exact successor;
bind complete seed, immutable source/variant and field-value partition,
not caller-supplied review text. Missing or corrupt manifest fails closed.
If implementation cannot preserve old invariants without schema/authority
change, stop the dependent work and amend this gate; do not broaden silently.

One transaction per independent recipe publication. Reserve write before
reading identities/versions. Fresh new Recipe + version + exact profile
commit atomically; successor requires exact prior lineage and next version.
Identical replay returns original UUID and no new rows. Conflicting identity,
source, values, missing rights, old lineage, incompatible composition,
concurrent writer or invalid variant rejects/rolls back that unit.
Retain existing prepared/profile/Composition authority exclusivity.

| Preservation boundary | Required invariant |
| --- | --- |
| #379 38 pinned cards | identical historical digests and 37 exact replay IDs; 54-1т still held |
| Accepted MR, R1/R3/DC4 and PR4/DATA2 | unchanged historical inputs, versions, original nutrition and replay |
| FoodIngredient / Nutrition V2 | exact identity and method; no false equivalence or unknown-to-zero |
| MealPlan / Serving / Shopping / Pantry | old version pins and allocations unchanged; no implicit reassignment |
| D3 and A/B | previous independent fixture and gate semantics unchanged |
| DB / API / UI | no schema, migration, public endpoint or user-surface change |

## Tests and acceptance

Review independent Data/source, Architecture and adversarial QA before runtime
delivery. Reject wrong PDF, card, output, alternative, column order, unit,
tampered source/pin/rights, fake review reference, quantity or food form,
new zero, unknown protein/carbohydrate mapping, process-only additions,
ambiguous servings, incorrect role, old parent, mixed authority and arbitrary
new recipe identity. Include positives spanning all new supported classes,
and negatives (54-18к, 54-1соус, old 54-1т), rather than hardcoding one dish.
Exercise fresh/exact replay, concurrent identical write, conflicting write,
failure after RecipeVersion, before authority, before values and before commit;
verify no partial publication and independent neighboring success.
Cold read exact version and prepared profile, compare old/new lineage and
scientific values, verify all actual accepted new entries, and demonstrate
permitted Planner/Serving and Shopping/Pantry consumption for real synthetic
household assignments. If role/portion gate holds, report no consumer
assignment and do not call it a ready household meal.

Run affected domain/application/persistence tests, existing School2022
authority/publication/legacy/consumer tests, old A/B exact replay, full
backend and launcher regression for trust-boundary change, diff/CI at exact
head, independent pre/final reviews, and required post-merge receipt.
Report counts BEFORE→AFTER on same non-personal catalogue, new recipe
versions, fields, complete KBJU/fibre, consumer assignments and remaining
HOLD by concrete reason. Do not count previously replayed #379 as #380 delta.
No incident or PR #380 completion until applicable checks and actual
publication for every qualified unit; continue independent source classes.

**Open questions:** exact remaining source branches, canonical ingredient
binding per occurrence, reviewed roles/portions, applicability/rights for
each candidate and independently reviewed manifest. User scope approved;
no runtime implementation or publication authorized merely by this draft.
