# School2022 corpus-wide prepared-output qualification — Implementation Contract Gate

**Owner decision:** [#320, 2026-12-11](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7614918521). Owner approved batch qualification of every corresponding School2022 card under the previously proposed conditions. **Status:** owner scope APPROVED; initial independent review REQUEST CHANGES; P1/P2 correction in this revision; repeat review and merge pending. Runtime implementation must not begin before this gate is reviewed and merged. Base `0c604ef8d86d3d5921ed8869797926467d0f8ca3` (#379). Continuation of [#380](https://github.com/Mitronomik/family-food-os/pull/380); gate isolated from that PR.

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
UoW and Decimal; no new persistence. Current
[writer](../../backend/app/services/recipe_nutrition_v2.py),
[School2022 decisions](../../backend/app/services/school2022_prepared_decisions.py)
and [source policy](../../backend/app/services/school2022_prepared_source.py)
seal V1 to 38 parent cards. The current fresh expanded-profile guard requires
active Recipe and `is_fresh_recipe_head`; the latter tracks only version
insertion in the current UoW. Neither proves fresh Recipe identity. Do not
remove the active guard globally, weaken V1, or infer identity insertion from
timestamps or a caller flag.

### P1 — two disjoint publication paths

Apply [R1-F publication and activation](r1f-cooked-nutrition-authority-gate.md#13-recipe-publication--activation-order)
and the existing [activation boundary](../../backend/app/services/prepared_recipe_activation.py).
The approved V2 manifest selects exactly one path per unit. Reserve the existing
catalogue writer lock before checking identity or lineage. Use a single-use,
caller-owned Recipe Nutrition UoW; no intermediate commit. A manifest entry
cannot switch paths based on a collision or a missing profile.

| Guard | Existing active successor | New inactive root |
| --- | --- | --- |
| Identity | Exact existing reviewed Recipe and active latest pinned parent | Reviewed new identity; no existing canonical code or equivalent source/variant in current, inactive or historical catalogue |
| Version | Exact complete prior lineage; insert next version in this UoW, parent ID matches pinned current head | Insert Recipe and root v1 in this same UoW; no predecessor, no older versions |
| Fresh proof | Active Recipe and existing fresh-head check; exact parent and new version/seed/authority pins | Repository-owned tracking of successful Recipe insert AND version-detail insert in the same one-shot UoW/connection; re-read only root and latest head, inactive at commit |
| Authority | Existing accepted exact energy retained; at least one newly qualified field; preserve other independently approved values | Independently accepted exact positive ENERGY_KCAL for the same selected variant, output and serving basis; all qualified positive fields, explicit UNKNOWN remainder |
| Result | Atomic successor + profile; existing active state unchanged | Atomic inactive Recipe + v1 + profile, no implicit activation |

For the new-root branch, extend the existing UoW/repository staging proof only
as needed to track Recipe insertions (analogous to the existing staged
RecipeVersion repository); no new table, direct SQL escape hatch or public
flag. Require the exact reviewed canonical code/seed, complete resolved
ingredient identities and rights, source/variant uniqueness and zero
previous authority/value/binding rows. If either identity or version existed
in a separate committed transaction without the complete exact reviewed
profile, return typed CONFLICT without filling the partial state. A previously
committed full root is replay only; a different or active initial write is
not fresh. No fake parent, temporary activation, inactive successor waiver,
or adoption of a pre-existing orphan. If current interfaces cannot prove
these requirements within the accepted UoW, stop for gate amendment.

If no additional field qualifies, an existing recipe is HELD/no-write;
do not generate a redundant successor. For a new card with energy only,
this V2 expansion does not itself authorize a new root: use the already
accepted separately reviewed energy-only path if its own full criteria hold,
otherwise HOLD. Missing or nonpositive energy cannot be substituted by
macronutrient arithmetic and blocks a new prepared profile.

Exact replay of a committed V2 root or successor is a read-only comparison
of the original complete persisted receipt, not a second fresh publication.
It returns the same IDs and values only under the permission matrix below.
A reviewed deactivated recipe is never reactivated by replay; historical
lineage can locate a previous receipt but cannot make it a new current head.
Fresh activation is a separate explicit application command following
existing reviewed admission: current exact version, current authority,
positive energy, supported role, serving, ingredient/exclusion/allergen
conditions and applicable release constraints. Internal current-authority
diagnostic reading of an inactive prepared profile is permitted for review
and activation checks; it is not Planner admission or consumption.
Activation must recheck the same head and authority under the existing
guarded write boundary; stale or revoked state refuses activation. Failure
of activation leaves the successfully committed inactive publication
unchanged; no partial activation and no rollback of immutable history.

### P2 — independently pinned decision and read/replay permissions

Use a distinct rule identifier `SCHOOL2022_CORPUS_PREPARED_FIELDS_V2`.
The future reviewed publication manifest is immutable, versioned and sealed
by exact-byte SHA-256, with a pinned schema, rule version, source edition
SHA and approved decision reference. Writer and reader must load the same
repository-local allowlisted tuple (rule, edition, manifest revision,
independent digest, approved decision reference) from the existing trusted
policy/code boundary, **outside** the manifest and caller payload. The
concrete digest is not invented in this gate: freeze it only after
independent Data review of the actual per-card manifest and accept it in
the bounded runtime delivery. A new manifest revision or changed digest
requires reviewed policy acceptance; no mutable path or self-declared hash
confers authority. Recompute digest before parsing, validate schema and
unique exact keys/field partition, and fail closed for absent, unknown,
corrupt, duplicate, mismatched or unapproved data. Retain all V1 pins and
old manifests for historical reads; never replace the V1 digest.

Each entry pins publication kind, canonical recipe identity, exact complete
seed fingerprint (ingredients, quantities/forms, process, source serving
basis, Russian steps), source ID/edition/variant/output, per-card rights,
prior lineage or new root decision. Each available code including energy
pins its actual field header, source page/row/column or independently
reviewed energy witness, print lexeme, unit, denominator, method, normalized
Decimal and source-row digest. Explicit UNKNOWN partition covers every
remaining registry code with reason; do not silently substitute zero or a
different nutrient definition. Verify exact source and accepted mapping
against the independently reviewed manifest before persistence.

Reuse canonical
[prepared row provenance](../../backend/app/services/recipe_nutrition_v2_contracts.py)
and value-set sealing as in
[MR minerals](mr-prepared-minerals-contract.md) and
[MR fat/thiamin](mr-prepared-fat-thiamin-contract.md).
Each persisted row must have exactly canonical provenance for its recipe
code, source name/ID/edition/locator/document SHA and review reference that
resolves the externally pinned rule/manifest/card/variant entry (including
its per-field evidence). Use the existing provenance shape if sufficient;
do not add persistence columns. Writer and ordinary/neutral/historical
reader and replay validate registry, exact partition, metadata, lineage,
every row provenance and amounts against the approved entry, then verify the
stored seal; a self-consistent rehashed wrong row is not valid. Dispatch
first on actual source identity/edition/card/code and requested/persisted
fields as well as policy markers; a missing/edited marker cannot route a
School expanded profile through generic energy-only or unreviewed prepared
authority. V1 and MR dispatch, original independently accepted energy-only
paths and exact historical semantics are preserved. An unavailable/revoked
prepared authority cannot silently fall back to Composition/legacy nutrition.

Use separate accepted active-use and historical-read allowlists keyed by
rule + edition + manifest revision/digest; V1 and V2 permissions are
independent even for the same PDF. Keep review evidence and immutable
versions on withdrawal, not mutable value edits.

| V2 state | Fresh publication | Current authority / new assignments or activation | Historical read | Exact replay |
| --- | --- | --- | --- | --- |
| Active + historical permission | Allowed only by fresh branch guards | Exact current authority; assignment/activation still separately gated | Exact verified receipt with archive access | Exact receipt, zero writes |
| Current revoked, historical permitted | Denied | Denied, no fallback | Exact verified receipt only, with existing rights/access | Exact historical receipt, zero writes and no activation |
| Historical permission removed (even if current permitted) | Only if separately current-authorized | Current approved use only | Denied | Denied as historical receipt |
| Both revoked, or applicable rights/access invalid | Denied | Denied | Denied | Denied |

Current authorization of a rule does not authorize an old version as a new
assignment; use the existing current-head/activation and consumer contracts.
On a successor with inherited fields, require the applicable active authority
for inherited and new values for current use/fresh writes; historical access
requires all corresponding historical rights for the exact receipt. A V2
withdrawal cannot revoke V1 by implication, and a V1 historical replay must
not disclose revoked V2 data. A deactivation alone is not scientific or
historical-rights withdrawal; it blocks new selection and does not change
persisted source facts. Historical receipts do not grant rights to real
household data; existing Household scope and access policy apply.

### Transaction and rollback

One UoW per independent publication; rollback on failure after Recipe insert,
after version/ingredients/steps, before or during values, authority or commit,
including uniqueness races and mismatched provenance. Re-read after acquiring
the writer lock; two identical concurrent attempts converge on one committed
unit plus exact replay, or typed conflict without partial records. Preserve
prepared/Composition exclusivity and all accepted history. Separate activation
transaction may fail independently. No runtime work before reviewed merge.
If proof requires new schema or authority infrastructure, stop and amend.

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
delivery. [Initial review P1/P2](https://github.com/Mitronomik/family-food-os/pull/382#issuecomment-7615356906)
requires repeat review on this corrected HEAD. Additional acceptance:
- Positive fresh active successor and inactive new root with exact energy;
  cold read and exact replay of both, activation separately, no-write
  replay of a deactivated recipe and no replay-induced activation.
- Reject orphan separately committed Recipe or root, partial values/profile,
  stale/foreign head or parent, duplicate source variant, active initial
  write, inactive successor, absent/zero energy and energy-only V2 bypass.
  Inject failures after identity, version, values, authority and at commit;
  test activation conflict/rollback separately.
- Reject a valid-looking replacement manifest accompanied by its own hash,
  unknown rule/revision, duplicate keys/fields, resealed wrong field, row
  provenance or source/edition/variant (including energy), and marker removal.
  Check ordinary, neutral, historical reads and replay, independent current
  and historical withdrawal for V1/V2 and inherited fields, wrong rights,
  unchanged V1 37 exact receipts and held 54-1т. No generic fallback.
 Reject wrong PDF, card, output, alternative, column order, unit,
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
