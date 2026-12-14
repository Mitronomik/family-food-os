# Implementation Contract Gate — retained source-catalogue bulk import

**Status:** docs-only pre-implementation gate; independent review and merge required before runtime/data-generator implementation.
**Date:** 2026-12-12
**Owner decision:** [bulk retention and publication](owner-decision-bulk-retain-and-publish-recipe-corpus-2026-12-12.md)
**Issue / parent delivery:** #320 / #380
**Accepted implementation-design base:** `cfa25001615de036490393e04b7f1f578161d3bc`; parent whitespace-only correction `9a51ee069e39f00607bd46a50fc4a99411dacbb3` must be included in the reviewed integration base.
**Frozen accounting baseline:** `0c604ef8d86d3d5921ed8869797926467d0f8ca3`

## FACT

The retained-corpus accounting currently represents 1,039 source memberships, not 1,039 unique complete recipe bodies:

- 998 memberships across the 11 frozen inventory cohorts;
- 41 additional FNS-430 source-native card records;
- the FNS-430 derivative currently contains 533 panel fields and 370 ingredient-fact rows;
- 214 MR 2.4.0162-19 cards have an existing raw-source bundle in `data/seed/ru_normative_recipe_corpus/mr_2_4_0162_19.bundle.json`;
- some School2022, USSR82 and historical families are represented by crosswalks, indexes, route records or source references rather than full recipe text;
- the FNS-430 original PDF and curation archive were recovered and verified according to the [2026-12-11 recovery audit](retained-source-recovery-audit-2026-12-11.md) and its machine-readable receipt. The original PDF SHA-256 is `36582eae02afef1fbb3e9b5ae3e1a2409c73bb84a60e8c40d53e486fad56169e`. The PDF and private archives are not in the repository; the 41-card derivative is available. Preserve verified recovery provenance without claiming access to private bytes during the build.

The frozen ledger and existing validator pin 17 source inputs and five extraction artifacts. These pins protect accounting and source identity; they do not grant recipe, nutrition, rights or Planner authority.

The current source-corpus domain and migration `0030_recipe_source_corpus` represent raw source cards with raw text. They do not represent every reference-only or unavailable source membership. No existing application persistence contract has been found that can truthfully represent all 1,039 memberships without either dropping references or changing schema.

## DECISION

Implement a **repository-backed, deterministic, versioned source catalogue** as the first bulk-retention layer. Do not introduce a database migration, API, consumer UI or Planner integration in this bounded implementation.

The generated catalogue is a browseable source archive/index, not a production RecipeVersion catalogue. Existing source bytes remain in their current pinned, rights-permitted locations; the generated catalogue points to exact file + record identities and records digests rather than duplicating restricted payloads.

## GOAL

One command must reconcile every frozen source membership into exactly one durable catalogue record, preserve exact provenance and available source facts, and produce a deterministic receipt. One missing or malformed source record must not silently remove unrelated memberships.

## SCOPE

1. Add a deterministic builder under `scripts/` that consumes only the frozen, pinned repository inputs. It must not perform network acquisition, call an LLM, access a household database or infer source facts.
2. Generate:
   - `data/curation/retained-source-catalogue-v1/records.jsonl` — one record per source membership;
   - `manifest.json` — schema/version, input Git-blob pins, generated-file SHA-256 values, generator version and total counts;
   - `reconciliation.json` — exact input-to-output accounting, cohort counts, outcome counts, source-payload availability and grouped exceptions.
3. Include the 998 inventory memberships and all 41 FNS-430 cards. Do not count ingredient rows as additional recipe memberships.
4. Preserve each inventory row and its exact `cohort`, `source_id`, `source_ref`, `source_ref_key`, optional source digest, edition/variant identifiers, known cross-links and unknown fields. Preserve exact source-native identifiers; never deduplicate by title.
5. Resolve available source records deterministically by exact source keys. Where the source payload already exists in the repository and its use is permitted, retain a precise record locator and payload digest. For MR 2.4.0162-19, link the exact section-scoped card in the existing 214-card bundle and preserve its raw-card SHA-256. For FNS-430, link each exact source-native card and its matching ingredient-fact rows while distinguishing verified historical recovery from original PDF availability in the frozen repository inputs.
6. Use explicit truthful availability states, at minimum:
   - `RAW_SOURCE_CAPTURED`;
   - `STRUCTURED_DERIVATIVE_AVAILABLE`;
   - `INDEX_OR_CROSSWALK_ONLY`;
   - `SOURCE_REFERENCE_ONLY`;
   - `SOURCE_BYTES_UNAVAILABLE`;
   - `IMPORT_ERROR`.
7. Use a separate retention disposition:
   - `RETAINED_UNQUALIFIED`;
   - `SOURCE_REFERENCE_ONLY`;
   - `DUPLICATE_OR_EDITION_LINK`.
   A duplicate/edition link is permitted only when an exact existing source crosswalk proves the relationship; same title or similar ingredients are insufficient.
8. Keep rights/use, source-byte availability, scientific qualification and Planner eligibility as independent dimensions. Every generated source record must explicitly remain `planner_eligible=false` and `recipe_version_id=null`.
9. Where rights are unknown or redistribution is not authorized, do not copy source text or structured payload into the generated public catalogue. Retain the allowed metadata, exact locator, source/derivative digest and rights state; point to the existing restricted archive when a valid authorized locator is already recorded. Never invent a private locator.
10. Normalize only structural metadata deterministically. Do not rewrite quantities, units, ingredient identities, source text, nutrition, allergens, yield, serving facts or technology.
11. Group exceptions by common cause in the receipt while retaining a per-membership outcome. A per-membership ambiguous source locator produces `IMPORT_ERROR`, retains the membership and marks the batch incomplete; unrelated rows continue. Invalid input pins, malformed membership ledgers or duplicate membership identities fail closed before publishing outputs.
12. Re-running against byte-identical inputs must produce byte-identical outputs. A check mode must compare generated bytes and fail on drift. Existing accepted RecipeVersions, source bundles, input files and historical receipts remain immutable.

## NON-GOALS

- No new migration or database table.
- No changes to `RecipeSourceCorpus`, `RecipeVersion`, nutrition, ingredient resolution, Planner, Shopping, Pantry, Prep or household assignment.
- No source acquisition, web crawling, private Drive access, external API, LLM or OCR.
- No automatic scientific, rights, allergen, child/adult, process, nutrition or recipe-execution qualification.
- No automatic deduplication by name or ingredient similarity.
- No public copying of restricted/private raw archives.
- No production database write or deployment.
- No consumer UI or admin UI.

## ARCHITECTURE CONSTRAINTS

- Backend/source truth remains deterministic and backend-owned; `AI_ENABLED=false` is the only supported mode required.
- The builder is a developer/data-curation script, not a runtime service.
- Preserve the existing `SourceDocument → SourceCard → SourceVariant` model for records that already satisfy its raw-text contract. Do not weaken `SourceCardInput` to accept references.
- Use only repository inputs whose exact Git blob hashes match the frozen pins. Verify all 17 source-input pins and all five extraction pins before generation. Additionally pin the exact MR raw bundle Git blob `9210458b9ad81aa3650eccad7935519f8d375432` at `data/seed/ru_normative_recipe_corpus/mr_2_4_0162_19.bundle.json`; verify its blob identity and each referenced raw-card hash. Explicitly pin every additional consumed repository input not covered by the existing validator.
- Never change the existing migration number or consume a new one.
- The generated package is versioned source-catalogue data and must be reproducible from a clean checkout.

## DATA CONTRACT

Each output row has a stable membership key derived from exact `cohort + source_id`, and includes:

- schema version and stable membership key;
- cohort and exact source ID;
- exact source locator and locator key;
- source edition/variant identity when present, otherwise explicit null/unknown;
- source-reference Git blob identity where pinned;
- referenced record digest with its digest scope clearly named;
- raw-source or derivative digest only when actually available;
- source URL/version/date only when present in the source;
- availability state and retention disposition;
- rights/use state and evidence reference, or explicit unknown;
- explicit planner ineligibility and no RecipeVersion link;
- grouped exception code(s) and exact record-level reason where needed.

Do not use a generated catalogue digest as if it were the original source digest. Distinguish Git blob SHA-1 pins, SHA-256 of a referenced JSON/CSV record, and source-declared SHA-256 fields.

## FAILURE, REPLAY AND PRESERVATION MATRIX

| Condition | Required result |
| --- | --- |
| Exact source record and permitted source payload available | Retain a stable catalogue row with exact locator/digest and `RAW_SOURCE_CAPTURED` or `STRUCTURED_DERIVATIVE_AVAILABLE` |
| Only an index/crosswalk exists | Retain the row with exact index locator and `INDEX_OR_CROSSWALK_ONLY` |
| Exact locator exists but source bytes are not in the frozen inputs | Retain the row with `SOURCE_REFERENCE_ONLY` or `SOURCE_BYTES_UNAVAILABLE`; never fabricate bytes |
| Explicit crosswalk identifies another edition/record | Retain this membership and an exact link; do not collapse it |
| Two rows share a title but have no explicit identity relation | Retain both independently |
| One source record cannot be resolved uniquely | Emit `IMPORT_ERROR` for that membership, group the cause, continue unrelated rows, and mark the batch incomplete |
| Frozen input pin mismatch or duplicate membership identity | Fail closed before publishing outputs |
| Existing generated output is byte-identical | Exact replay; zero semantic changes |
| Existing generated output differs for the same input revision | Fail with a deterministic conflict; do not silently overwrite |
| Source rights/use is unknown or restricted | Preserve only permitted metadata/locator/digest; do not copy payload |
| Planner/nutrition/ingredient facts are incomplete | Retain source record; keep Planner ineligible |

## TESTS AND VERIFICATION

Required tests:

1. Exact accounting: 998 ledger memberships + 41 FNS-430 cards = 1,039; 11 ledger cohorts plus FNS-430; ingredient-fact rows are not counted as cards.
2. Every input membership appears exactly once; no output membership is unaccounted; no duplicate stable membership key.
3. Exact source locator/key and pinned Git blob identity are preserved.
4. MR section-scoped identity resolves all 214 cards without merging repeated card numbers across appendices; raw-card hashes match the existing bundle.
5. FNS-430 resolves all 41 cards and the exact 370 ingredient rows by source page; the original PDF remains outside the frozen repository inputs, with verified recovery provenance retained.
6. PR4, School2022, USSR82, DC4 and Recipe Assembly source families retain all rows, including reference-only records.
7. Same-title different-ID records remain separate; only explicit crosswalk relationships produce edition/duplicate links.
8. Rights-unknown records do not leak raw payload into public generated output.
9. Tampered input pins, missing rows, duplicate identities, ambiguous locators and malformed JSONL fail closed or produce explicit per-row import errors as specified.
10. Two independent builds from the same clean input produce byte-identical outputs; check mode detects tampering.
11. No generated row is Planner-eligible and no RecipeVersion or database row is created.
12. Full existing retained-catalogue validator and its adversarial tests remain green.

Verification tier: data curation/import. Run the existing full retained-catalogue validator, its tests, new builder tests, clean double-build/replay, and generated-output reconciliation. No full backend regression is required unless implementation changes backend runtime or persistence.

## ACCEPTANCE CRITERIA

- The reconciliation receipt accounts for exactly 1,039 memberships.
- Every membership has exactly one durable record and an explicit availability/disposition.
- No source membership is silently dropped or deduplicated.
- All available source payloads are referenced by exact locator/digest within their authorized use scope.
- Unavailable/private source bytes are explicitly represented with exact known references and reasons.
- Repeated builds are idempotent and byte-identical.
- Existing source bundles, accepted RecipeVersions and receipts are unchanged.
- No new database migration, runtime API, Planner activation or production deployment occurs.

## RISKS

- Some source archives remain unavailable or restricted; the result can be a complete membership catalogue without complete recipe text for every row.
- The current ledger's source locators are heterogeneous; exact adapters must be tested per file shape and fail closed on ambiguity.
- Some source data is derivative/index evidence, not an original recipe source. The output must label that distinction.
- This gate does not itself publish data into a live application database or make recipes usable in meal plans.

## FOLLOW-UP

After independent review and merge of this docs-only gate, implement the bounded builder and generated catalogue on a feature branch. Then independently review exact output bytes and run the acceptance suite. Any future requirement to browse these records in the application or persist reference-only rows in the database needs a separate architecture/schema contract.
