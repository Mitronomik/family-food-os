# School2022 V2 — actual first candidate publication packet

Status: OPERATOR_SOURCE_REVIEW, NOT ADMITTED. Accepted implementation gate
[#382](https://github.com/Mitronomik/family-food-os/pull/382) is on main
`c54517568f6ed668fb2face51c1d676ef40d198d`. [Owner decision](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7614918521).

The exact private PDF was restored (SHA-256 `c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d`, 4102547 bytes).
Pages 71–72 and 76 rendered and checked; two unique source output pairs
and eight input rows inspected. This packet proposes two **inactive root**
versions, not adult portions or new Planner roles.

| Card | Declared output | Printed energy | Printed additional positive fields |
| --- | ---: | ---: | ---: |
| 54-6г | 150 g | 203.5 kcal | 11 |
| 54-11г | 150 g | 139.4 kcal | 11 |

[Candidate manifest](../../data/curation/school2022-corpus-prepared-v2/revision-2026-12-11.json)
retains row digests, exact unit/lexeme/column, 42 UNKNOWN codes per recipe,
proposed existing FoodIngredient reuse, gross/net evidence, process resources
and factual Russian steps. No personal data, original PDF, protected expression
or private locator committed. The source's printed energy and mineral sums
are declared values, not a measured home yield. Independent Data reviewer must
confirm the exact variant, existing ingredient identity/form, energy basis,
rights and manifest seed before the separate trusted policy pin is enabled.
No automatic activation: school reference mass is not adult serving authority.
The rice water is an input, not a cooked mass; the potato cooking water is
unquantified and drained, kept as a process instruction, not invented mass.
Gross/net conversion and purchase applicability need accepted Shopping evidence.

The remaining 169-card / 84-priority queue is unchanged except these two
actual review candidates; neither is a terminal result. Of the original six
all-row search leads, the 1000 g milk soup still lacks serving basis, sauce
54-1соус has zero/mismatched salt, sauces 54-4соус and 54-5соус lack component
serving/role authority. Do not treat 100 g sauce output as an individual
serving. All other retained cards and branches continue by the existing queue;
other source families are independent. This is not a reduction of #380 scope.

The production allowlist must remain empty for this revision until independent
review accepts the exact manifest. Test-only injection is allowed only on
ephemeral non-personal SQLite and must not be a public or runtime override.

## Runtime candidate delivery

The separate manifest boundary is implemented in
[School2022 V2](../../backend/app/services/school2022_corpus_prepared.py).
The [operator](../../backend/app/seed/school2022_corpus_prepared.py)
uses the existing writer in one UoW per unit, with separate root/successor
guards, inactive root commit protection, exact replay and guarded activation.
The concrete candidate manifest remains **not approved** in production;
the active/historical pin sets are empty until independent review accepts
exact bytes. There is no runtime override. The CLI
`python -m scripts.publish_school2022_corpus_prepared --database <copy.sqlite>`
refuses completion when no approved entries exist.

The [tests](../../backend/app/tests/test_school2022_corpus_prepared.py)
inject test-only pins and use a disposable DC4 catalogue to exercise the
two real candidate roots, cold read, replay, rejection and an isolated
successor fixture. No test receipt is production authority. Current role
and individual portion/Shopping applicability are not admitted; activation
is separately held. Required full backend/launcher and independent reviews
remain pending, plus all remaining source groups. This is a bounded runtime
candidate for #380, not final acceptance.

## Independent source recovery and factual check — 2026-12-11 continuation

**Scope:** source facts and candidate-only process correction, not approval of
the complete manifest. Reviewed input HEAD `b1c9b4d528ae73c1aa6f51f511d5bbc0eddcfbdd`,
candidate Git blob `4b4dc5e30c24c0ed0ba8730d3c5acb9c7ac26819`;
accepted main `b5ed6042589117d3dea4d2f55e1aae9b492e2397`. #382 and #383 accepted. No change of rule,
runtime, database, activation, current/historical pins, D3 or release gates.

### Actual retrieval and source check

- Fresh authorized Drive download of existing
  `School2022-qualification-batch-2026-12-11.zip`, 172762 bytes,
  SHA-256 `abd4342bfa69baeaaa5cc81b70a03e0f2de40312ecd9c8fdd0813fb0b65db00c`;
  ZIP CRC and every SHA256SUMS entry verified locally. Read all 265
  source-fields, 471 route-qualification and 399 ingredient-leads records.
- Recovered exact primary PDF independently from the existing private corpus
  archive without downloading unrelated members: checked segment-manifest
  SHA-256 `4e4ca8d43e565e776f007179f1bd05bd5aa631db35b07f8b0a282ec14b02e384`,
  parts 06 and 08 against that manifest, read central directory and the
  complete member `corpus-work/packages/school2022/raw/source.pdf`.
  Verified member CRC, 4102547 bytes, SHA-256
  `c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d`.
  This is exact member verification, not a fresh verification of the full
  206692075-byte archive. No private IDs, raw bytes or rendered pages committed.
- Rendered and visually checked PDF pages 4, 71, 72, 76, 261, 262; extracted
  page 266 text for iodized salt. Source age 7–11, side dish, named output
  150 g for both; all 8 gross/net ingredient rows and 24 positive source
  values match the existing candidate. Cross-checked derivative package
  card/process hashes, variant/route IDs, output, exact 24 lexemes/amounts,
  row hashes, page/line and ingredient label/code leads: zero mismatches.
  Actual cell order K then Ca, I/Se in micrograms. Do not admit additional
  macros or zero fields. §1.5 already describes source-level cooking losses;
  no second retention calculation.
- Corrected candidate process paraphrases only: rice repeated warm washes and
  hot butter; potato small tubers whole, hot potato at least 80 °C, milk
  added in 2–3 stages, original institutional layer/machine and service
  temperature retained as source constraints in process_resource_review.
  Source/card/process digests, all amounts, unknowns, ingredients, roles,
  rights basis, activation HOLD and candidate-only review state unchanged.
  No claim of home-process equivalence. Potato gross/net 171.4/126 g
  implies ~26.49% loss, distinct from §1.4's general 25%; preserve exact
  card masses, do not derive a universal procurement factor.
- Existing normative factual-use rule remains the basis; no new license
  conclusion or scientific definition. Full Data acceptance of exact
  ingredient bindings and revised seed still pending.

### Six reusable dependency classes (search leads, not accepted bindings)

Source form evidence: §1.4 p4 sets 2.5% milk and 72.5% butter;
appendix 2 p261 requires unsalted butter, p262 identifies polished rice
groats, p266 describes iodized salt (iodine 40 ± 15 µg/g). Do not infer
specific variety, supplier quality, new nutrient content or a universal
mass conversion. Source water and potatoes retain recipe context.

| Canonical candidate | Occurrences in 399 outside-V1 routes | Priority occurrences in 85 routes | Prior accepted evidence / required check |
|---|---:|---:|---|
| RICE_GROATS | 29 | 3 | R3-B Druzhba porridge ingredient 0; R3-C lazy cabbage rolls ingredient 2; verify exact dry polished groats identity, not cooked rice or generic flour. |
| POTATO | 65 | 11 | R3-C potato/beef casserole ingredient 0; PR3 ingredients.csv POTATO; retain raw edible/gross separation. |
| MILK_2_5 | 88 | 21 | R2 identity-only publication-specs.json new_identity_only_foods/0; R3-A/B reuse; no unsupported heat-treatment narrowing. |
| BUTTER_PEASANT_72_5_UNSALTED | 148 | 40 | Step8 butter publication record/platform and form_binding, R3-B omelet ingredient 3; 72.5% unsalted form. |
| SALT_IODIZED | 243 | 59 | R3-B omelet ingredient 4, R3-C boiled chicken ingredient 3; check exact accepted iodized identity, no new iodine mass inference. |
| WATER | 245 | 62 | PR3 ingredients.csv WATER, R3-C boiled chicken ingredient 4; distinguish retained input from drained/process-only water. |

Union: 818 unique-prior-label occurrences across 376 routes / 217 cards
of 399 inspected routes; priority union 196/491 occurrences across
83/85 routes / 82/84 cards. Only the two current candidates have every
ingredient in these six unique leads among the priority routes. Outside
priority also 53-19з and two branches of 54-7г (rice pripushchennyi):
not automatically eligible; 54-7г source p72 has alternative process
paths, 53-19з lacks the strict output pair. Reuse shared dependency review,
not a blanket admission of 217 cards. Counts overlap and are not unique
recipe totals.

Exact accepted references checked at input HEAD:
- [R3-A specs](../../data/curation/r3a-school2022-main-batch/publication-specs.json)
  blob ab40c2b8c6a646a60d72922faea451225e875697 and
  [identity review](../../data/curation/r3a-school2022-main-batch/food-identity-review.json)
  blob 2def51f5b95a04d1263d132e201ef71ec1f2df7e.
- [R3-B specs](../../data/curation/r3b-school2022-breakfast-batch/publication-specs.json)
  blob 96d134265a8c256e34ad985670feed8ca56c295d and
  [identity review](../../data/curation/r3b-school2022-breakfast-batch/food-identity-review.json)
  blob 5985436867a0acf7fb26a67871998709821755d4.
- [R3-C frozen batch](../../data/curation/r3c-post-r3b-catalogue-gate/frozen-batch.json)
  blob c11fd55695c655fee5add14a3416a27527771e75.
- [R2 milk identity](../../data/curation/r2-breakfast-capacity/publication-specs.json)
  blob 9951b8105d6cabdf22e173ab1315f8f2418d5bf9;
  [Step8 butter form](../../data/curation/ru-nut-db-step8-butter-runtime/publication.json)
  blob 8d2e0dc35092402a1d71f2ed2593e938ffe6c730;
  [PR3 ingredient seed](../../data/seed/food_ingredients/ingredients.csv)
  blob 6c5edfa35367d7c69e362905a07ddf4b76524acd.

### Verification checkpoint and precise next task

Input HEAD CI 32/32 SUCCESS: Core run 48796344914, 11/11 jobs;
5659 backend passed over 284 distinct files, launcher 643 passed / 2 skipped.
[Specialized replay](https://github.com/Mitronomik/family-food-os/actions/runs/48796344531)
11 ledger + 23 V2 + 233 legacy tests PASS, Ruff PASS, accepted #379
37 fresh/replay / 407 fields, new #380 production 0.
[PR10 frozen A/B](https://github.com/Mitronomik/family-food-os/actions/runs/48796344545)
33 tests and identical independent A/B rematerialization:
A d160b995b680d11cf9e04f3f97c0d01cd1c65ecd2518e685b8e3cfa783e0a885,
B 9a9260a4a8d849fa4284ff64b861d8c2db74d15777b04ca5d3741d25f1f0089f.
Previous runtime code and test files unchanged in this candidate correction.
New candidate exact-HEAD CI and independent review remain required.

Next bounded implementation under accepted #382 (not a new architecture):
resolve the six actual FoodIngredient identities in a disposable migrated
DC4 catalogue; compare the exact accepted creation/identity and source-form
evidence, record portable semantic fingerprint and target-resolved UUID
(not guessed or fixture UUID). In the reviewed manifest replace proposed
mapping only when supported; independently pin the complete entry and
validate the persisted ingredient IDs against the actual code owner and
reviewed form/identity at writer, current/historical read and replay.
Reject missing/proposed form, changed semantic identity, wrong UUID/rebind,
unknown or broader/narrower form; preserve unrelated current nutrition
updates and old V1 authority. No global mutable mapping or new schema.
Use the existing UoW and verifier; tests need positive root and successor,
wrong/stale form, collision/rebind, tampered manifest and cold/replay refusal,
and preserve frozen A/B with exact compatible source pins. Do not simply
enable the current candidate allowlist. Once independently accepted,
run the ordinary publisher on a nonpersonal catalogue without TEST_ONLY
pins, report BEFORE/AFTER and replay; keep inactive until separate
role/portion/Shopping/exclusion authority. Continue all eligible independent
groups; full #380 scope unchanged. No current production publications.

Reproduction: follow [artifact recovery](artifact-recovery.md) and its private
inventory for original corpus and qualification ZIP. After full verified
restore (or exact verified member retrieval as above), use
`unzip -p "$CORPUS" corpus-work/packages/school2022/raw/source.pdf > "$PDF"`,
verify the exact PDF SHA, inspect `pdftotext -layout -f 71 -l 72 "$PDF" -`
and p76, §1.4/1.5 p4, appendix 2. Read the existing qualification package
JSONL and recompute unique prior-lead occurrence/card/route counts;
see the package README for original pinned scripts. Do not unpack or
publish restricted archive contents into Git. No full local application
runtime or independent final Data/Engineering acceptance was performed
in this continuation. New source candidate is not an approved manifest.

## Exact ingredient identity guard — continuation candidate

Input HEAD `8bd30ac73f3267fcf4feb2449ab10ff2eb8130cb`: all 32 workflows SUCCESS.
[Core regression](https://github.com/Mitronomik/family-food-os/actions/runs/48816404616):
5659 backend passed over 284 distinct files, launcher 643 passed / 2 skipped.
[Specialized replay](https://github.com/Mitronomik/family-food-os/actions/runs/48816404897):
11 ledger, 23 V2 and 233 legacy tests PASS, Ruff PASS.
[PR10 A/B](https://github.com/Mitronomik/family-food-os/actions/runs/48816404728):
33 passed; original A/B SHA values above reproduced. No additional publication.

The accepted creation sources for six proposed codes were reopened and
the exact identity fields transcribed into the candidate's new
`identity_binding` (expected code, Russian canonical name, category, unit,
portable SHA-256, creation locator/blob and source-form evidence).
Rice comes from Step4 FIC DB/103, milk from the R2 identity-only manifest,
butter from Step8, iodized salt from R1-G, potato and drinking water from PR3.
Each is a candidate for independent form review, not a new identity decision.
In particular generic FIC rice groats still require confirmation against
polished groats in the source; do not infer a new scientific equivalence.

The existing V2 boundary now refuses a candidate-only manifest even with
a matching self-hash in an adversarial test. Approved manifest, source/seed
and row-level form-review states and identity evidence are required in
addition to the external policy pin. Writer and current/historical/replay
compare each persisted ingredient UUID with its current exact code owner
and the resolved semantic identity with the pinned manifest's expected
fields. A fresh publication also requires active ingredient identities.
The immediate parent UUID sequence of a nutrition-only successor must
match its new version. Historical read does not by itself require a food
to remain active; current/historical authority permissions remain separate.
The portable digest excludes random target UUID, dates, current nutrient
profiles, and mutable allergen/storage/quantity metadata; it is not a
claim that a name alone proves a source form, or protection against arbitrary
database reconstruction. Source form evidence remains subject to independent
Data review; no new source authority is established. No schema change.

Added focused tests for candidate/unreviewed/missing/malformed identity
evidence, actual six-identity readback from a disposable accepted DC4,
same-code semantic mutation, wrong persisted UUID, no-write refusal,
cold ordinary/historical/neutral read and exact replay. The synthetic
test helper explicitly promotes a copied manifest only under test-local
pins; production allowlists and actual candidate review statuses remain
unchanged. Existing root/successor/revocation/replay tests are retained.
The existing replay CI emits the read-only six-identity receipt with
target-local UUIDs (not production pins). To reproduce in an exact checkout
with the accepted backend test environment:
`AI_ENABLED=false python -m pytest -q -s backend/app/tests/test_school2022_corpus_prepared.py::test_candidate_identity_receipt`.
Run the entire V2 test file, existing focused CI, and full central
regression. The exact changed draft V2 policy blob must be checked against
unchanged historical A/B before final acceptance; original frozen pins
and older accepted V1 compatibility are untouched. No local full checkout
or application execution available in this session (GitHub DNS failure).
Candidate CI and independent Engineering/QA/Data review are required.

**Next:** inspect actual CI receipt for six identities and exact candidate
tests, verify all source-form mappings (especially rice) and independent
review of final manifest bytes. Only after acceptance set external manifest
pins and run ordinary publisher on nonpersonal DC4, FRESH/EXACT_REPLAY/cold
read and before/after. Preserve activation HOLD; no adult portions,
Shopping/AP-EP authority or new release decision. Continue all independent
eligible groups under original #380 scope. Production publications 0.

### Actual disposable DC4 readback and adversarial fixture correction

The candidate run at `f93296c4edf9740ebc5e2dbb7f70eb09ad057acb`,
[Retained catalogue replay job 150109371357](https://github.com/Mitronomik/family-food-os/actions/runs/48820970186/job/150109371357),
emitted the actual six-code read-only receipt. All six expected identity
fingerprints and exact code-owner lookups match, six unique target UUIDs,
zero database changes. Independent static source comparison at the same
HEAD also matched all six creation Git blobs and expected identity fields.

| Code | Observed target-local UUID (disposable seed only) |
| --- | --- |
| BUTTER_PEASANT_72_5_UNSALTED | 4d70e767-34fa-4528-b5b0-5cae53f0e58d |
| MILK_2_5 | 76e78fb3-438b-4a2d-95fb-9c77873fd304 |
| POTATO | ea93a74f-0342-4d8e-a993-6b8eeb3a8577 |
| RICE_GROATS | 707c0e75-1564-4a1e-8fca-fd56094c3076 |
| SALT_IODIZED | 9d35b076-1088-425b-b57c-21260dd2b87e |
| WATER | 46b473d9-8f8f-4a80-8919-f44b0be097bc |

Identity SHA-256 values and creation references are in the candidate
manifest blob `d3640ba184a21e4b82100d84f3c9c92da173df92`.
Do not use these random target UUIDs as global production pins.
This proves catalogue identity, not scientific form applicability.

The focused V2 suite had 32 passed and 1 failed, not a full PASS.
Failure was the negative rebind fixture itself: the normal
`food_recipe_ingredients are immutable` trigger refused its direct
UPDATE before reaching the cold reader. Ruff job 150109371849 passed.
The test-only correction follows the existing MR adversarial restore:
assert normal direct rebind fails and original DB is unchanged; restore
a distinct disposable image, simulate the corrupted historical row before
installing all original triggers, check FK integrity and exact trigger
definitions, then require cold current/historical/neutral read and replay
to reject without writes. No production trigger, schema, runtime service,
source pin or authority changes in this correction. New exact-head CI
and independent review remain required.

### Restore-test verification

HEAD `5c22b4925cb7e9ae66ef11fdd78f47dafe895ee0`: 31/32 workflows SUCCESS, Core and PR10 A/B workflow SUCCESS. Actual retained replay job 150111638199: 33 V2 + 233 legacy tests PASS, 11 ledger tests, 6/6 identity fingerprints, 0 writes. Only focused-format job 150111638881 failed SIM117 (nested with); combine contexts without changing assertions. New exact-head CI pending. No runtime, data or authority change. Next independent form/manifest review, ordinary publication only after approval. Keep Draft/full scope.

## Source-form resolution and independent potato candidate

Input HEAD `5742b2e4773e2cd042cdd754a6dade63c68eef2a`. The preceding restore-test receipt and 33 passing V2
tests are recorded above. This continuation does not approve any manifest,
ingredient binding or new scientific equivalence.

### Rice: actual primary record, not another name search

Recovered `corpus-work/packages/nutrition/raw/ion-db.html` from the exact
retained corpus member in verified part 06. Its SHA-256
`155107ddb381c14721c77fe995d604a5197982441446b54034e4d84645efbd6d`
and 2093345 bytes match the accepted Step4 source. Decoded the actual JSON
record code 66 (`/DB/103` in the accepted publication); its exact raw JSON
byte SHA-256
`08d4a8a374095622d5f5a52f4c8b88ce956a0546ab5ebcaf115c4e4437a71c85`
matches the accepted [Step4 publication](../../data/curation/ru-nut-db-step4-runtime/publication.json).
The record calls the product rice groats and classifies it as cereal raw
material/groats/flour. It contains no explicit milling/polishing or grain
length attribute. The School2022 appendix 2, PDF page 262, specifies
polished rice. Do not infer this form from nutrient values, or substitute
the narrower white long-grain `RICE_WHITE`, brown rice or cooked rice.
Previously accepted R3-B card 54-16к and R3-C exact-edition rows use
`RICE_GROATS` for the same source label; they are concrete evidence for
a narrowly scoped reuse proposal, not proof of a universal FIC form
equivalence or permission to apply its raw nutrient vector to this recipe.

Disposition for 54-6г: **HOLD_EXACT_FORM_REVIEW** in this continuation.
Independent Data review must confirm the prior same-edition binding is
applicable to this precise source form and prepared-output-only use, or
propose a separately reviewed exact identity through the existing
FoodIngredient path. No new identity, raw profile, procurement or safety
authority inferred. The joint candidate remains unchanged for traceability.

### Potato: one independent review unit

Reopened exact School2022 PDF p76, §1.4 and earlier accepted creation and
recipe binding evidence. Four source ingredient rows match the existing
candidate; the expected canonical identities were actually resolved
in the disposable DC4 receipt above.

| Source row | Gross/net g | Existing identity and review basis |
| --- | ---: | --- |
| Potato | 171.4 / 126 | POTATO; raw peeled input, exact card amounts; prior R3-C 54-26м potato row, not a universal loss factor |
| Milk | 24 / 24 | MILK_2_5; §1.4 and accepted R2/R3-A/B 2.5% identity, no narrower heat-treatment subtype |
| Butter | 6.8 / 6.8 | BUTTER_PEASANT_72_5_UNSALTED; §1.4 and p261, accepted Step8 form evidence |
| Iodized salt | 0.5 / 0.5 | SALT_IODIZED; exact source label/p266 and R1-G identity-only decision, no iodine mass extrapolation |

Recommend reuse of these existing four forms for this exact source/variant
as a prepared-output-only review candidate. The original 150 g output,
139.4 kcal, 12 available fields and 42 UNKNOWN fields are retained.
The institutional process, unknown water input, role, serving, Shopping
AP/EP, personal exclusions and safety remain separate HOLD conditions.
The candidate status and all four proposed form-review statuses are not
promoted here; independent acceptance of exact bytes is still required.

[Separate potato candidate](../../data/curation/school2022-corpus-prepared-v2/revision-2026-12-11-potato-only.json) is a deterministic subset of
the existing joint candidate, changing only manifest revision and its
record review_reference. It is not a second approved recipe version.
The joint candidate and the separate unit are mutually exclusive as
publication authority for the same recipe/version; do not approve both.
Added focused test of the actual separate candidate under TEST_ONLY pins:
unapproved ordinary publisher writes nothing, simulated reviewed potato
writes only one inactive root with 12 fields, rice remains absent,
exact replay returns the same ID with no writes. This is candidate test
coverage, not a production publication. New CI must verify the test.

Reproduce the FIC evidence without acquiring another dataset: use the
verified retained corpus recovery procedure, extract the member
`corpus-work/packages/nutrition/raw/ion-db.html`, verify the full HTML
SHA and exact raw JSON record code 66 digest above, compare source
fields to the existing Step4 publication. Source PDFs and FIC raw
HTML remain private. No external new scientific method or new source
authority. Next: independent Data/Architecture/QA review of the separate
potato candidate and policy implementation; after that freeze reviewed
manifest and exact external pin, run ordinary publisher on nonpersonal
DC4. Continue remaining independent corpus groups. Production 0.
