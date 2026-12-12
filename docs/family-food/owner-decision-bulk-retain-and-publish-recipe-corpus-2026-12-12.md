# Owner decision — bulk retention and publication of the retained recipe corpus

**Date:** 2026-12-12  
**Authority:** explicit owner instruction in FamilyFoodOS Project  
**Applies to:** PR #380 / Issue #320 and the retained recipe source corpus

## FACT

The current retained-corpus package is an inventory and evidence package, not a complete set of fully materialized recipe bodies. It accounts for 1,039 source memberships across cohorts; memberships are not unique recipes. Some entries point to complete structured source records already present in the repository, some to card/route indexes or historical crosswalks, and some to operator-managed/private source archives. The School2022 and FNS-430 source-native packages preserve substantial source facts, but do not constitute a complete normalized production catalogue.

The existing architecture distinguishes source-corpus records from immutable production `RecipeVersion` truth. It also requires provenance, immutable history, deterministic nutrition/quantity handling, and lawful source use.

## OWNER DECISION

The owner explicitly changes the previous execution strategy:

1. **Do not require per-recipe manual qualification as a prerequisite for preserving a source record.**
2. **Bulk-retain every recipe/card/variant/source membership that is actually present in the retained inputs.** Preserve source IDs, edition/variant identity, source locator, available original text/structured payload, source digest, declared serving/output facts, and all unknown or unresolved fields.
3. **Do not discard, overwrite, or collapse variants merely because they are incomplete, duplicated by title, held, or not yet planner-usable.** Use stable source identity and explicit cross-links; keep duplicate/edition relationships as metadata.
4. **Publish the retained source catalogue in bulk as browseable source records**, with truthful machine-readable states such as `RETAINED_UNQUALIFIED`, `SOURCE_REFERENCE_ONLY`, `DUPLICATE_OR_EDITION_LINK`, or `SOURCE_BYTES_UNAVAILABLE`. No per-item approval is required merely to retain or expose the existence and available source facts of a record.
5. Apply deterministic batch normalization and validation to the whole available corpus. Route exceptions to a consolidated queue by shared cause; do not stop the batch because some records have unresolved fields.
6. Keep planner eligibility separate from source retention. A source record with missing quantities, ambiguous ingredient form, unresolved allergens, unsupported role, uncertain rights, or incomplete nutrition remains preserved and visible as a source record, but must not silently become an executable household recipe or authoritative nutrition profile.
7. Do not invent missing recipe text, ingredients, quantities, yields, nutrition, allergen facts, rights, or source bytes. Preserve unknowns as unknowns.
8. Preserve source material only within its permitted retention/use scope. Where full-text redistribution is not authorized, retain the permissible metadata, stable source locator and digest; keep any authorized raw payload in its restricted source archive rather than copying it into a public consumer catalogue.
9. Run one idempotent batch import with an auditable reconciliation receipt: input revision/digests, discovered memberships, materialized source records, reference-only records, duplicate/edition links, unavailable source payloads, failures, and replay result. A failure in one record must not roll back unrelated valid records; the batch must report every record outcome.
10. Do not rewrite accepted historical RecipeVersions or prior publication receipts. New normalized or qualified versions are append-only successors.

## IMPLEMENTATION CONSEQUENCES

- PR #380 must prioritize complete bulk preservation and source-catalogue publication over per-card qualification as a prerequisite for storage.
- The corpus inventory must reconcile every source membership to exactly one retained outcome; no silent drops.
- Existing approved RecipeVersions and accepted writer paths remain unchanged.
- Source records are not automatically Planner, Nutrition, Shopping, Pantry or household-serving authority.
- The existing deterministic backend and source-provenance contracts remain in force. No LLM-generated facts may be promoted as source truth.
- This decision does not claim that all source payload bytes are currently available. Missing/private archives must be identified by source reference and digest, not fabricated.
- A production deployment is a separate operation. A CI/test-database receipt is not a production publication receipt.

## ACCEPTANCE

The bulk-retention part is complete only when:

- every membership in the frozen retained inventory has a durable retained outcome;
- every available source payload is preserved within its authorized storage scope;
- unavailable payloads remain represented by exact source identity/reference and an explicit reason;
- repeated import is idempotent;
- no record disappears because qualification is incomplete;
- browseable source records are distinguishable from planner-eligible production recipes;
- the batch receipt reconciles input counts to retained outcomes without treating memberships as unique recipes.

Planner-eligible publication remains governed by the existing deterministic domain and release contracts; this owner decision removes per-item qualification as a prerequisite for **retention**, not the requirement to represent unknown facts honestly.
