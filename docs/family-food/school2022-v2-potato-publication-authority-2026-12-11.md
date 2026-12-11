# School2022 V2 — exact potato publication authority proposal

**Status: SOURCE_FACTS_PASS; FINAL_PIN_ACCEPTANCE_PENDING; NO_PUBLICATION_AUTHORITY.** Reviewed input HEAD `f235b1d094c9815184a3261dc04ce085ef6fc28d`, base `b5ed6042589117d3dea4d2f55e1aae9b492e2397`. [Data authority review](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7632629145) returned REQUEST_CHANGES solely for missing final manifest/pin and applicable sign-off, with exact primary-source facts and four forms PASS. [Gate #382](https://github.com/Mitronomik/family-food-os/pull/382) is merged at c54517568f6ed668fb2face51c1d676ef40d198d (contract blob 8909cfa6c386b9332dab5f49e3564fe7836726c6). This packet freezes the intended exact review-ready manifest and proposes a fully specified external pin/compatibility change. **Neither the proposed code nor its permissions is installed.** The current allowlists remain empty. Do not treat reviewed source markers as an accepted policy decision.

## Exact artifact and preservation

- Historical potato candidate [unchanged](../../data/curation/school2022-corpus-prepared-v2/revision-2026-12-11-potato-only.json): Git blob `390faa26512f781c1edc02b807303d04da1574f8`, SHA-256 `0e76a94ad679a0748eac6faf2182d85c8ee6dcbede8c9e4984aa392f4a2179a4`.
- New [review-ready manifest](../../data/curation/school2022-corpus-prepared-v2/revision-2026-12-11-potato-reviewed-r1.json): UTF-8 bytes 15725, Git blob `be80d31530aa0d01fcc1c9f8769c7fe503b9d3e3`, SHA-256 `0a4db93e1346b782cbb60801bd1a8295fad628be8923f361aa8db3005cf058b7`.
- Eight scalar replacements only: revision, review_reference, review_state, source_review, four ingredient form_review markers. All scientific quantities, code/name/identity seals, source edition/variant/route/card and row digests, rights, method enums, process, exact source output, 12 fields and 42 UNKNOWN, no predecessors, activation HOLD are identical. Marker changes reflect the recorded source-fact PASS and prepare the final intended format; external admission still requires independent acceptance of these exact bytes.
- Recomputed both original blob/SHA-256 identities from retrieved UTF-8 bytes, compared JSON structures recursively, matched all 54 registry codes without overlap and recomputed all four identity fingerprints. No new raw nutrient or yield inference. No new primary-source research in this preparation; rely on the actual independent recovery recorded in the source review.

## Durable source evidence

The original 2022 School2022 PDF has 276 PDF pages, 4102547 bytes, SHA-256 c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d. Original acquisition **2026-09-20** per recovered source.json; recovery/review 2026-12-11, not a replacement acquisition date. [Exact independent recovery and source evidence](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7632629145): segment manifest, parts 06/08, complete member CRC 81aad36d and qualification ZIP checksums; not verification of unrelated segments. No raw PDF or private locators committed. Exact source page 76, card 54-11г, variant 1, one selected route, 150 g publisher-declared reference for ages 7–11, 139.4 kcal, not measured household yield. Route digest ab7fdfa300694e1825e540f467524637c678c8166ae216fb209f2754e69e54a9; four source identities and masses, 12 positive fields and 42 UNKNOWN verified in the source review. Exact card gross/net 171.4/126 g potato; not generic 25% loss. Card fat 5.2 g vs menu 5.3 g; card wins, protein remains UNKNOWN.

**Method clarification:** original PDF §1.5 p4 describes generalized nutrient losses during thermal processing. Existing #382 identifier PUBLISHER_DECLARED_METHOD_NOT_STATED denotes absence of a sufficiently detailed analytical/calculation method, not absence of any publisher methodology. The publisher already accounts for generalized losses. Do not apply a second retention calculation or call these laboratory measurements. Cooking water unquantified and discarded. No home-process equivalence, individual serving, AP/EP/Shopping/Pantry, exclusion, storage/freezing, or adult/child assignment authority. Copyright Rospotrebnadzor 2022; bounded factual-data use only per accepted normative-corpus policy, not unrestricted redistribution. Acquisition date retained here in durable provenance without changing the existing seed schema or inserting a fabricated timestamp.

## Proposed exact external pin

This is a review proposal, **not executable policy and not authorization**. The intended independent-review reference is a stable repository-local locator to the final acceptance record below. It becomes a genuine accepted review reference only when a designated separate reviewer explicitly accepts the exact manifest SHA, target and policy bytes and the actual acceptance URL/identity is recorded at that anchor. Currently the anchor is PENDING. Do not enable the pin merely because the string is nonempty. If the reviewer requires a direct GitHub acceptance URL rather than this stable receipt locator, substitute that actual URL and recompute/review the policy and compatibility blob before admission.

Target: `(SCHOOL2022_54_11G_MASHED_POTATO, 1, ru-school2022:recipe:54-11г)`, kind NEW_INACTIVE_ROOT, no rice. Both current and historical permission proposed for this one pin; activation remains separately denied.

Replace only the three empty allowlist declarations in [current policy](../../backend/app/services/school2022_corpus_prepared.py) with the following exact block **after final acceptance**:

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

Actual current policy Git blob `43bfee4b1634e2bfd0a286af20096b87872f13dd`, SHA-256 `54fe446deb4e0359e560c5fa5b0b2a583b4841dded26d4dfe6aee2da872270a4` (unchanged). Prospective policy, substituting only the exact block above: Git blob `5adb4963bdda29947e281c6b15839c966cfb8d43`, SHA-256 `eed6489551e9c7d1720916b6af6a51c915698e648b95c2f0c756accf76e0fe07`. This is a deterministic static proposal, not a committed runtime policy or runtime test result.

For the existing PR10 compatibility guard, the only proposed change after acceptance is the current draft V2 dependency entry in [pre-generation inputs](../../scripts/pr10_ff_pre_generation_inputs.py): replace the exact policy blob `43bfee4b1634e2bfd0a286af20096b87872f13dd` with `5adb4963bdda29947e281c6b15839c966cfb8d43`. Prospective compatibility-script blob `e1cf64d68a5e9576a5829d83cd7e57d7f694b1e6`. Preserve original frozen A/B and all other source pins and negative tamper/drift tests. Reproduce A/B on fresh CI. No blanket compatibility exception.

## Final acceptance

**PENDING — no accepted final review reference yet.** The recorded source-fact PASS is not this final sign-off. An independent reviewer must record an actual ACCEPTED disposition with identity/context, immutable manifest SHA-256 and Git blob, exact proposed policy SHA-256/blob, target tuple, both permission keys and HOLD activation; link their genuine review here. The proposed reference points here, but no acceptance is currently claimed. No approval may be manufactured or inferred from this packet. Preserve old candidate revisions.

## Execution and acceptance after authorization

Only after final acceptance, apply the exact approved block and compatibility change, preserve the original candidate files, verify the resulting Git blobs, and run the existing ordinary writer against a disposable nonpersonal DC4 catalogue with AI_ENABLED=false. Require the existing production-policy test to execute positively, not SKIP: 1 FRESH inactive root, exact 12 fields and 42 UNKNOWN, cold current/historical read, 1 EXACT_REPLAY with stable ID, zero replay writes, exactly six expected changed tables and exact increments (Recipe 1, RecipeVersion 1, ingredients 4, steps 5, authority 1, values 12), rice absent, no activation. Preserve rollback/revocation and historical evidence, full CI and A/B; ordinary publication evidence is not actual household consumer admission. No real household data. Keep #380 Draft, all independent eligible retained families in scope. No new schema, API/UI, infrastructure, scientific definition, D3/Gate2 or scope change.

Input CI at inspection: {"success":31,"in_progress":1}; [replay](https://github.com/Mitronomik/family-food-os/actions/runs/48860835293) and [Core](https://github.com/Mitronomik/family-food-os/actions/runs/48860835296). This preparation has not run local application runtime or the publisher. Actual new production RecipeVersions/profiles/qualified adult lunches remain 0/0/0; current policy and compatibility script unchanged.
