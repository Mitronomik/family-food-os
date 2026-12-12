# School2022 V2 — exact potato publication authority proposal

**Status: SOURCE_FACTS_PASS; FINAL_PIN_ACCEPTED; EXACT_POLICY_INSTALLED; ORDINARY_DISPOSABLE_PUBLICATION_PASS.** Reviewed input HEAD `f235b1d094c9815184a3261dc04ce085ef6fc28d`, base `b5ed6042589117d3dea4d2f55e1aae9b492e2397`. [Data authority review](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7632629145) returned REQUEST_CHANGES solely for missing final manifest/pin and applicable sign-off, with exact primary-source facts and four forms PASS. [Gate #382](https://github.com/Mitronomik/family-food-os/pull/382) is merged at c54517568f6ed668fb2face51c1d676ef40d198d (contract blob 8909cfa6c386b9332dab5f49e3564fe7836726c6). This packet freezes the intended exact review-ready manifest and proposes a fully specified external pin/compatibility change. The original proposal was reviewed at aa3a5954; the exact proposed policy is installed with the accepted decision below. The historical proposal and its reviewed hash remain available at that revision.

## Exact artifact and preservation

- Historical potato candidate [unchanged](../../data/curation/school2022-corpus-prepared-v2/revision-2026-12-11-potato-only.json): Git blob `390faa26512f781c1edc02b807303d04da1574f8`, SHA-256 `0e76a94ad679a0748eac6faf2182d85c8ee6dcbede8c9e4984aa392f4a2179a4`.
- New [review-ready manifest](../../data/curation/school2022-corpus-prepared-v2/revision-2026-12-11-potato-reviewed-r1.json): UTF-8 bytes 15725, Git blob `be80d31530aa0d01fcc1c9f8769c7fe503b9d3e3`, SHA-256 `0a4db93e1346b782cbb60801bd1a8295fad628be8923f361aa8db3005cf058b7`.
- Eight scalar replacements only: revision, review_reference, review_state, source_review, four ingredient form_review markers. All scientific quantities, code/name/identity seals, source edition/variant/route/card and row digests, rights, method enums, process, exact source output, 12 fields and 42 UNKNOWN, no predecessors, activation HOLD are identical. Marker changes reflect the recorded source-fact PASS; the exact bytes are now accepted per the final decision below.
- Recomputed both original blob/SHA-256 identities from retrieved UTF-8 bytes, compared JSON structures recursively, matched all 54 registry codes without overlap and recomputed all four identity fingerprints. No new raw nutrient or yield inference. No new primary-source research in this preparation; rely on the actual independent recovery recorded in the source review.

## Durable source evidence

The original 2022 School2022 PDF has 276 PDF pages, 4102547 bytes, SHA-256 c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d. Original acquisition **2026-09-20** per recovered source.json; recovery/review 2026-12-11, not a replacement acquisition date. [Exact independent recovery and source evidence](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7632629145): segment manifest, parts 06/08, complete member CRC 81aad36d and qualification ZIP checksums; not verification of unrelated segments. No raw PDF or private locators committed. Exact source page 76, card 54-11г, variant 1, one selected route, 150 g publisher-declared reference for ages 7–11, 139.4 kcal, not measured household yield. Route digest ab7fdfa300694e1825e540f467524637c678c8166ae216fb209f2754e69e54a9; four source identities and masses, 12 positive fields and 42 UNKNOWN verified in the source review. Exact card gross/net 171.4/126 g potato; not generic 25% loss. Card fat 5.2 g vs menu 5.3 g; card wins, protein remains UNKNOWN.

**Method clarification:** original PDF §1.5 p4 describes generalized nutrient losses during thermal processing. Existing #382 identifier PUBLISHER_DECLARED_METHOD_NOT_STATED denotes absence of a sufficiently detailed analytical/calculation method, not absence of any publisher methodology. The publisher already accounts for generalized losses. Do not apply a second retention calculation or call these laboratory measurements. Cooking water unquantified and discarded. No home-process equivalence, individual serving, AP/EP/Shopping/Pantry, exclusion, storage/freezing, or adult/child assignment authority. Copyright Rospotrebnadzor 2022; bounded factual-data use only per accepted normative-corpus policy, not unrestricted redistribution. Acquisition date retained here in durable provenance without changing the existing seed schema or inserting a fabricated timestamp.

## Proposed exact external pin

The block below is the original exact proposal, now accepted by the bounded Data review and installed without changes. The stable repository-local locator points to the genuine acceptance recorded below. A nonempty reference alone never grants authority.

Target: `(SCHOOL2022_54_11G_MASHED_POTATO, 1, ru-school2022:recipe:54-11г)`, kind NEW_INACTIVE_ROOT, no rice. Both current and historical permission accepted for this one pin; activation remains separately denied.

The only change to [current policy](../../backend/app/services/school2022_corpus_prepared.py) replaces the three empty declarations with this exact accepted block:

```python
POTATO_REVIEWED_PIN = ManifestPin(
    path=PACKAGE + "revision-2026-12-11-potato-reviewed-r1.json",
    revision="2026-12-11-potato-reviewed-r1",
    sha256="0a4db93e1346b782cbb60801bd1a8295fad628be8923f361aa8db3005cf058b7",
    independent_review_reference=(
        "docs/family-food/"
        "school2022-v2-potato-publication-authority-2026-12-11.md#final-acceptance"
    ),
    targets=(("SCHOOL2022_54_11G_MASHED_POTATO", 1, "ru-school2022:recipe:54-11г"),),
)
APPROVED_MANIFESTS: tuple[ManifestPin, ...] = (POTATO_REVIEWED_PIN,)
ACTIVE_PINS: frozenset[tuple] = frozenset({POTATO_REVIEWED_PIN.key})
HISTORICAL_PINS: frozenset[tuple] = frozenset({POTATO_REVIEWED_PIN.key})
```

Pre-installation policy Git blob `43bfee4b1634e2bfd0a286af20096b87872f13dd`, SHA-256 `54fe446deb4e0359e560c5fa5b0b2a583b4841dded26d4dfe6aee2da872270a4` (historical). Installed policy, substituting only the exact block above: Git blob `5adb4963bdda29947e281c6b15839c966cfb8d43`, SHA-256 `eed6489551e9c7d1720916b6af6a51c915698e648b95c2f0c756accf76e0fe07`. The exact installed bytes match the accepted static proposal; runtime evidence is separate.

For the existing PR10 compatibility guard, the only installed change is the current draft V2 dependency entry in [pre-generation inputs](../../scripts/pr10_ff_pre_generation_inputs.py): replace the exact policy blob `43bfee4b1634e2bfd0a286af20096b87872f13dd` with `5adb4963bdda29947e281c6b15839c966cfb8d43`. Installed compatibility-script blob `e1cf64d68a5e9576a5829d83cd7e57d7f694b1e6`. Preserve original frozen A/B and all other source pins and negative tamper/drift tests. Reproduce A/B on fresh CI. No blanket compatibility exception.

## Final acceptance

**ACCEPTED — bounded Data authority, 2026-12-11.** [Final bounded Data authority review](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7634336093) at exact HEAD `aa3a59542bc362bc174e885b34208e513417dc5e`, base `b5ed6042589117d3dea4d2f55e1aae9b492e2397`. Reviewer context: ChatGPT, explicitly tasked by owner to review the newly frozen artifacts, not author of the manifest or proposed pin block; prior PR10/CI engineering participation disclosed. The owner supplied and confirmed the ACCEPTED decision and authorized the specified execution. This is not final independent engineering/QA acceptance of the entire runtime PR or medical/legal advice.

Accepted exact manifest: Git blob `be80d31530aa0d01fcc1c9f8769c7fe503b9d3e3`, SHA-256 `0a4db93e1346b782cbb60801bd1a8295fad628be8923f361aa8db3005cf058b7` (15725 UTF-8 bytes). Accepted exact policy: blob `5adb4963bdda29947e281c6b15839c966cfb8d43`, SHA-256 `eed6489551e9c7d1720916b6af6a51c915698e648b95c2f0c756accf76e0fe07`. Accepted compatibility script: blob `e1cf64d68a5e9576a5829d83cd7e57d7f694b1e6`, SHA-256 `85da75cd8eec84b800612e9cd53be7bbe7c001f840a1df30225b284de54878d7`. All recomputed and matched before installation; historical candidate and joint manifest preserved. The reviewer approved this stable final-acceptance locator with the genuine review linked here.

Only target (SCHOOL2022_54_11G_MASHED_POTATO, 1, ru-school2022:recipe:54-11г), NEW_INACTIVE_ROOT, revision 2026-12-11-potato-reviewed-r1. Both ACTIVE_PINS and HISTORICAL_PINS contain only the accepted POTATO_REVIEWED_PIN.key. Activation remains HOLD_ROLE_PORTION_SHOPPING_AP_EP_AND_EXCLUSION_REVIEW. No rice publication, Planner/Serving, Shopping/Pantry, household yield, storage, allergy, or release approval. Input CI 32/32 SUCCESS; [Core](https://github.com/Mitronomik/family-food-os/actions/runs/48863152054), [replay](https://github.com/Mitronomik/family-food-os/actions/runs/48863152047). Independent primary-source recheck and exact-byte acceptance are documented in the linked review; no new primary research in this execution.

The exact reviewed policy block and compatibility pin are installed in the same commit as this acceptance receipt. Ordinary publication evidence and fresh runtime CI remain pending at commit preparation.

## Execution and acceptance after authorization

The exact approved block and compatibility change are installed and hashes verified, with original candidate files preserved. Run the existing ordinary writer against a disposable nonpersonal DC4 catalogue with AI_ENABLED=false. Require the existing production-policy test to execute positively, not SKIP: 1 FRESH inactive root, exact 12 fields and 42 UNKNOWN, cold current/historical read, 1 EXACT_REPLAY with stable ID, zero replay writes, exactly six expected changed tables and exact increments (Recipe 1, RecipeVersion 1, ingredients 4, steps 5, authority 1, values 12), rice absent, no activation. Preserve rollback/revocation and historical evidence, full CI and A/B; ordinary publication evidence is not actual household consumer admission. No real household data. Keep #380 Draft, all independent eligible retained families in scope. No new schema, API/UI, infrastructure, scientific definition, D3/Gate2 or scope change.

Input CI at inspection: {"success":31,"in_progress":1}; [replay](https://github.com/Mitronomik/family-food-os/actions/runs/48860835293) and [Core](https://github.com/Mitronomik/family-food-os/actions/runs/48860835296). Historical preparation snapshot only. At installation, input CI is 32/32 SUCCESS. New runtime CI and ordinary publication receipt are not yet available; no actual new RecipeVersion/profile or household assignment is claimed here.

## Ordinary production-policy receipt — 2026-12-12

Exact tested runtime HEAD `f39c3dd0abf910ff9ef5ef8d0dbbfdaf6997082b`: **32/32 workflows SUCCESS**; [Core regression](https://github.com/Mitronomik/family-food-os/actions/runs/48873455479) 11/11 jobs, eight backend shards 930+568+712+718+731+467+748+797 = 5671 passed with no skip; launcher 643 passed, 2 skipped. [Retained catalogue replay](https://github.com/Mitronomik/family-food-os/actions/runs/48873455325/job/150295812128) SUCCESS, focused Ruff job 150295812518 SUCCESS. Real-policy test executed on disposable nonpersonal DC4, AI_ENABLED=false; actual log: `{"activated": 0, "available_fields": 12, "exact_replay": 1, "fresh": 1, "scope": "ORDINARY_PRODUCTION_POLICY_DISPOSABLE_DC4"}`. 35 V2 passed (no NO_ADMITTED_MANIFEST skip), 233 legacy passed (one warning). The actual positive test asserts cold current/historical read of 12 exact amounts and 42 UNKNOWN, stable replay IDs, zero replay writes, exactly six changed tables with deltas Recipe +1, RecipeVersion +1, RecipeIngredient +4, RecipeStep +5, Prepared Nutrition Authority +1, Prepared Nutrient Values +12; all other tables unchanged, old rows preserved, rice absent and no activation. Rollback/revocation/tamper cases passed in the full V2 suite (test-local policy for adversarial cases, not a second actual production authorization). No exact UUID printed in the log; test compared actual persisted IDs. No personal database or deployed release touched.

Legacy #379 independent replay 37 FRESH / 37 EXACT_REPLAY + 1 HELD, 407 fields, stable IDs; separate from V2 delta. [PR10 A/B](https://github.com/Mitronomik/family-food-os/actions/runs/48873455330/job/150295811038) 33 passed, byte hashes A d160b995b680d11cf9e04f3f97c0d01cd1c65ecd2518e685b8e3cfa783e0a885 and B 9a9260a4a8d849fa4284ff64b861d8c2db74d15777b04ca5d3741d25f1f0089f reproduced. No Planner generation in A/B. The first ordinary publication is now demonstrated, not release authorization: +1 inactive recipe/version/profile and +12 nutrient values on reproducible disposable catalogue, 0 activated/qualified adult lunches/household assignments. Exact reviewed policy/manifest unchanged. Full independent final runtime PR review and #320 corpus acceptance remain open. Continue other independent eligible groups; no change to D3/Gate2.
