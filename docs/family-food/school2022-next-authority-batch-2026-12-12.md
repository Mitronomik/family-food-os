# School2022 V2 — three independent exact authority proposals

Date 2026-12-12. Input HEAD `946e584910002d8d74701d5a7965aaf329eb5bfe`, accepted base `b5ed6042589117d3dea4d2f55e1aae9b492e2397`. **STATUS: BEET_AUTHORITY_ACCEPTED_AND_INSTALLED; CABBAGE_AND_BULGUR_HELD; RUNTIME_RECEIPT_PENDING.** Preparation by the implementation author, not independent approval. The existing [potato acceptance](school2022-v2-potato-publication-authority-2026-12-11.md#final-acceptance) is untouched. This document preserves the original exact proposal and records the later bounded decisions below. Only the beet proposal is now accepted and pinned alongside potato. Cabbage and bulgur remain unpinned; reviewed-state strings alone do not confer authority. No automatic activation.

## Actual verification receipt

All 32 workflows SUCCESS at exact input HEAD; [Core](https://github.com/Mitronomik/family-food-os/actions/runs/48878621169), [Docs](https://github.com/Mitronomik/family-food-os/actions/runs/48878621456), [retained replay job](https://github.com/Mitronomik/family-food-os/actions/runs/48878621051/job/150313913873), [PR10 A/B](https://github.com/Mitronomik/family-food-os/actions/runs/48878621401). V2 36 passed, no skip, legacy 233 passed; potato ordinary fresh 1 / exact replay 1 / 12 fields / activated 0. Old #379 replay 37+1 held / 407 fields / stable IDs. Actual NEXT_CANDIDATE_GROUP_DC4_READBACK: 3 records, all 17 ingredient occurrences, 13 unique active code owners, 13 distinct target UUIDs, exact portable identity hashes matched, existing exact source-edition versions 0, writes 0. Parsed actual CI log and compared all 17 hashes against proposed records. This proves catalogue identity and absence, not scientific form acceptance. UUIDs are fixture-local, not authority pins. No new ordinary publication beyond potato.

Reopened mounted retained part06/08 bytes; verified size and SHA-256 against segment manifest SHA-256 4e4ca8d43e565e776f007179f1bd05bd5aa631db35b07f8b0a282ec14b02e384; reconstructed only those ranges and verified full PDF member CRC and SHA-256 c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d (4102547 bytes). Qualification ZIP SHA-256 abd4342bfa69baeaaa5cc81b70a03e0f2de40312ecd9c8fdd0813fb0b65db00c, CRC and every SHA256SUMS member PASS. Recomputed all three canonical card digests, process digests and both output-row digests per card from exact archived normalized records. Re-rendered original PDF pp14,73,81; actual K before Ca header, 36/36 available source values, all 17 gross/net pairs and declared outputs match. Original acquisition 2026-09-20 retained; no private locators or raw source in Git. Not a whole-archive verification.

## Material findings for the independent reviewer

- Cabbage 54-8г: all 10 input rows and 150 g/113.5 kcal match. P4 §1.4 explicitly specifies tomato puree with 20% dry matter; appendix 2 p266 identifies concentrated puree/paste. Preserve this narrower source requirement, not generic concentration equivalence. Prior R1-G identity is exact-label identity-only, not raw Composition authority. Listed water 204.8 g and butter 6.8 g are used in more than one operation; source does not allocate amounts or specify additional blanching/sauteing media. Source net sum 405.9 g vs declared 150 g output is not measured household yield. **Review question:** is the existing bounded prepared-output reference adequate under #382 despite these process/resource limits, with no executable Prep/Shopping/activation and source concentration retained? Otherwise HOLD this unit; no inferred amounts.
- Beet salad 54-13з: p14 71.2/57 g beet, 3/3 g oil, 0.2/0.2 g salt; 60 g/45.6 kcal. P4 §1.4 specifies 20% beet refuse; 71.2 × 0.8 = 56.96 g, consistent with rounded 57 g. Source says boil before peeling, not a measured raw peeled or cooked mass. The 60.2 g sum of source net quantities and 60 g output stay distinct. Appendix 2 p263 identifies fresh table beet (GOST 32285); p262 lists sunflower oil with selectively recommended refined/deodorized grades. No raw form/grade/profile transfer or extra water quantity. **Review question:** accept BEET and source-net as bounded published-input reference only, or hold if exact seed semantics require a mass state not established by the source? No Shopping/AP/EP/Serving permission.
- Bulgur 54-22г: p81 60/60 g dry groats, 5/5 g butter, 0.5/0.5 g salt, 120/120 g water; output 150 g/201.5 kcal. Correct the previous locator: procurement table is PDF p263 (not 262), identifies parboiled wheat and durum procurement. Existing dry BULGUR code is generic and does not prove a specific wheat subtype or raw profile. Keep the source requirement; don't invent a narrower identity or treat source cooking water as retained mass. Net sum 185.5 g vs declared 150 g stays distinct. **Review question:** accept the generic dry identity for this exact source reference with source restriction preserved, or HOLD_EXACT_FORM_REVIEW if the narrower identity is required? No universal equivalence or household yield.

All 36 available values and all 126 UNKNOWN entries remain unchanged; method PUBLISHER_DECLARED_METHOD_NOT_STATED denotes absence of detailed analytical/calculation method, not absence of §1.5 generalized thermal losses. No second losses. Source rows, identities, quantities, preparation steps, rights, role, source variant/route, no predecessors, and activation HOLD preserved from historical candidate files. The only proposed per-record differences are review_reference/source_review, 10/3/4 form_review markers, and the explicit evidence/resource clarifications. Original candidate files unchanged. No raw nutrient or yield authority. Bounded factual-data rights only, not PDF redistribution.

## Exact intended artifacts (original proposal; dispositions below)

| Unit | Manifest | Git blob | SHA-256 |
| --- | --- | --- | --- |
| 54-8г | [2026-12-12-cabbage-authority-proposal-r1](../../data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-cabbage-authority-proposal-r1.json) | `4551d0b545d2f3563fe1c71dd72fa756f7afd41d` | `d94e7b8486a40f2a6748c640a378bfc0ff0f00a8359b2e4d6456e4e75bf0ef3b` |
| 54-13з | [2026-12-12-beet-authority-proposal-r1](../../data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-beet-authority-proposal-r1.json) | `a8624f334887ec96c93a27456f6d790928277115` | `48afb9ef8babe723501f1521adc86ff0c6b5052bdf688b4f4ef53458a548f1db` |
| 54-22г | [2026-12-12-bulgur-authority-proposal-r1](../../data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-bulgur-authority-proposal-r1.json) | `57b4283a479e87b435cf4ecae8460f09c02158ee` | `4b4e928854ccd00473a26e87a4e8cc7705105aa727464fba9f308a8e3677c7f0` |

Each is exactly one new inactive root v1. Existing potato remains separately accepted. Actual bytes: cabbage 23779; beet 14206; bulgur 15227 UTF-8 bytes. Original candidate digests: cabbage 2e36f7cc5b04a9cfdcdcaeb60f97e7579d72cf7d1070f867f822c06d58ae8f72, simple sides d835e8219596f028d561473d711bb193dc5dc04f4c7f4e50050cd61950dfb0d2. Recomputed original Git blobs and SHA-256; all matched. Reverse the intended markers/locator and evidence-text edits and compare recursively: no scientific or seed quantity/step/identity changes. Verified actual 54-code registry partitions and portable identity fingerprints. No new canonical FoodIngredient.

## Exact external policy proposals — original reviewed snapshot

Pre-installation policy blob `5adb4963bdda29947e281c6b15839c966cfb8d43`, SHA-256 `eed6489551e9c7d1720916b6af6a51c915698e648b95c2f0c756accf76e0fe07`. Pre-installation PR10 compatibility blob `e1cf64d68a5e9576a5829d83cd7e57d7f694b1e6`, SHA-256 `85da75cd8eec84b800612e9cd53be7bbe7c001f840a1df30225b284de54878d7`. These are the exact historical input files for all seven prospective combinations. To avoid coupling decisions for three independent cards, each pin has its own acceptance anchor. Reviewer may accept all or any subset and must name the exact prospective policy/compatibility hashes for that subset. No reference is genuine until the appropriate acceptance anchor below records the actual accepted review URL and reviewer context.

Full three-unit proposal: replace only the current three declarations (original potato pin definition remains byte-identical):

```python
CABBAGE_REVIEWED_PIN = ManifestPin(
    path=PACKAGE + "revision-2026-12-12-cabbage-authority-proposal-r1.json",
    revision="2026-12-12-cabbage-authority-proposal-r1",
    sha256="d94e7b8486a40f2a6748c640a378bfc0ff0f00a8359b2e4d6456e4e75bf0ef3b",
    independent_review_reference=(
        "docs/family-food/"
        "school2022-next-authority-batch-2026-12-12.md#cabbage-acceptance"
    ),
    targets=(("SCHOOL2022_54_8G_STEWED_CABBAGE", 1, "ru-school2022:recipe:54-8г"),),
)
BEET_REVIEWED_PIN = ManifestPin(
    path=PACKAGE + "revision-2026-12-12-beet-authority-proposal-r1.json",
    revision="2026-12-12-beet-authority-proposal-r1",
    sha256="48afb9ef8babe723501f1521adc86ff0c6b5052bdf688b4f4ef53458a548f1db",
    independent_review_reference=(
        "docs/family-food/"
        "school2022-next-authority-batch-2026-12-12.md#beet-acceptance"
    ),
    targets=(
        (
            "SCHOOL2022_54_13Z_BOILED_BEET_SALAD",
            1,
            "ru-school2022:recipe:54-13з",
        ),
    ),
)
BULGUR_REVIEWED_PIN = ManifestPin(
    path=PACKAGE + "revision-2026-12-12-bulgur-authority-proposal-r1.json",
    revision="2026-12-12-bulgur-authority-proposal-r1",
    sha256="4b4e928854ccd00473a26e87a4e8cc7705105aa727464fba9f308a8e3677c7f0",
    independent_review_reference=(
        "docs/family-food/"
        "school2022-next-authority-batch-2026-12-12.md#bulgur-acceptance"
    ),
    targets=(("SCHOOL2022_54_22G_BOILED_BULGUR", 1, "ru-school2022:recipe:54-22г"),),
)
APPROVED_MANIFESTS: tuple[ManifestPin, ...] = (
    POTATO_REVIEWED_PIN,
    CABBAGE_REVIEWED_PIN,
    BEET_REVIEWED_PIN,
    BULGUR_REVIEWED_PIN,
)
ACTIVE_PINS: frozenset[tuple] = frozenset(
    {
        POTATO_REVIEWED_PIN.key,
        CABBAGE_REVIEWED_PIN.key,
        BEET_REVIEWED_PIN.key,
        BULGUR_REVIEWED_PIN.key,
    }
)
HISTORICAL_PINS: frozenset[tuple] = frozenset(
    {
        POTATO_REVIEWED_PIN.key,
        CABBAGE_REVIEWED_PIN.key,
        BEET_REVIEWED_PIN.key,
        BULGUR_REVIEWED_PIN.key,
    }
)
```

All-subset exact construction: take the selected pin definitions from the full block in fixed order cabbage, beet, bulgur, with one LF between definitions. Then the three declarations use the exact formatting above, retaining POTATO_REVIEWED_PIN first and only the selected names in order, one item per line with trailing comma (for both sets append .key). Replace precisely the existing three declarations, including their two interior LFs, without replacing the following blank lines. No other policy edits. The corresponding PR10 script changes only the exact policy dependency blob entry, from `5adb4963bdda29947e281c6b15839c966cfb8d43` to that prospective policy blob. Both original A/B hashes remain pinned. No blanket compatibility exception.

| Selected new units | Exact prospective policy Git blob | Policy SHA-256 | Exact prospective compatibility Git blob | Compatibility SHA-256 |
| --- | --- | --- | --- | --- |
| cabbage | `a8001ee35005949d73be446a27fef5df5a303301` | `d696cc80bfdc7790682b877f13155c34d97b74281972d0db6615e2f9ac4a1d85` | `3f50dd96cb56d8cbaa912ea169b53e8fad30ab80` | `59803b4c8e06652877b1a760f0add3f66d5d55dde68a07b9c11f6d87a09a2e40` |
| beet | `84b63122d5de3875063f3ebc345ba6712e87a71a` | `f0bce0d3426ccf01310a51347dc2164ed57d7412620c8415b18e6baa4c16a8bf` | `a2efea8349adabf8cf2bc1513f555399fc7ebf2b` | `c366936d6e657958a430ff9769d277b60997f9618e141cfed27db788cf662494` |
| cabbage+beet | `303c71f289c2417de7ea1f95f5213354be29f1a9` | `bd95653c55315c1b298274ff6094525f2ac5bfe4d9a03ef9618d47594c0794db` | `8bcb68d2e3981a6766ae9e8279b9af6a360c9fd9` | `843dca3c694c2ade014a2b15592efa524eae28de39a3dd99ec5ea706031c29d8` |
| bulgur | `1929bf3d345a434226ff53ccc8398197d6ca009f` | `11f8eec9063ff64b253581b03098265b8f87957598fad705a923ec7eb1f41ed9` | `a4317c21d9d351adc9df07df4d186fe82c1c6e66` | `6cf870562957c24e2dc5fdd8c4745626b03ab70a67dc1d9187bc97956037a2b6` |
| cabbage+bulgur | `dd01e00b2021c05a3d9e2fa4c57e231276ce3f91` | `00e82677dbd70d6b4a7219078194dd71ddaed7d43f30316e5bc76b599025946f` | `154916130dcc1672a09f7b2a132127d7020713ac` | `6418222606e1af7d8ee46ab3675ffcc489004f1945eadf6a9e8041c8c8e06240` |
| beet+bulgur | `5fa8594f3423a8c796e244805cf8f8a891d3f7df` | `c93d4ceba2fca1b8065e3eb3bb65a57657b51888a0494e51708dda9801bede47` | `fa0a4515f5db75c540b1ad918da654ffe4c231f8` | `08a815ff647ce4cf89adb6dcc568e7fdaa65b47777e820c469a5f2d949db4f30` |
| cabbage+beet+bulgur | `d669f0399bd404ba457cad1b47aab23c426b5947` | `2f2843476bcc9e5a419641f7e5a24315d978ad6866be5b9fac067c851c6fdb7b` | `ba583691b23e04b1f63cc6d15e5630ab7651bdd1` | `ae5804016d7931d910047d06058d80557e85dea4c9ed689e656a01f419b687b8` |

These are the original computed exact-byte proposals. Only the beet combination is accepted and installed; all other combinations remain unauthorized. If source evidence requires any revision, or Ruff would change the actual reviewed policy bytes, re-freeze and review those changed bytes before installation. The original proposal checkpoint had no runtime changes. The installation changes only the exact accepted policy and compatibility dependency; tests/workflows unchanged.

## Cabbage acceptance

**REQUEST_CHANGES — HOLD_EXACT_FORM_AND_PROCESS_RESOURCE_REVIEW.** [Bounded review](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7638244957) at 505037a1e26112eb3c43a44c35d0293da2c2eced. The numeric source facts and target identities pass, but exact tomato puree 20% dry matter and complete process resources remain unresolved. Preserve source-specific concentration, prior R3-A/C as bounded evidence only, and actual unallocated water/butter; no inferred additional mass or energy-bearing input. No current/historical pin, no activation. Existing proposal bytes preserved.

## Beet acceptance

**ACCEPTED — bounded Data authority, 2026-12-12.** [Actual ACCEPTED review](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7638244957) at exact HEAD `505037a1e26112eb3c43a44c35d0293da2c2eced`, base `b5ed6042589117d3dea4d2f55e1aae9b492e2397`. Reviewer: ChatGPT requested by owner, not author of the three proposals; prior PR10/CI and potato Data review disclosed. The owner supplied and authorized this bounded execution, not final independent engineering/QA acceptance of the full PR.

Accepted manifest Git blob `a8624f334887ec96c93a27456f6d790928277115`, SHA-256 `48afb9ef8babe723501f1521adc86ff0c6b5052bdf688b4f4ef53458a548f1db`, 14206 bytes, target (SCHOOL2022_54_13Z_BOILED_BEET_SALAD, 1, ru-school2022:recipe:54-13з), NEW_INACTIVE_ROOT. Source 60 g/45.6 kcal, 12 available and 42 UNKNOWN. Published beet net 57 g is accepted only as source quantity, not measured raw peeled/cooked mass or AP/EP. No extra water, raw profile equivalence or household yield inference. Existing HOLD_ROLE_PORTION_SHOPPING_AP_EP_AND_EXCLUSION_REVIEW unchanged.

Exact accepted and installed beet subset policy Git blob `84b63122d5de3875063f3ebc345ba6712e87a71a`, SHA-256 `f0bce0d3426ccf01310a51347dc2164ed57d7412620c8415b18e6baa4c16a8bf`; PR10 compatibility Git blob `a2efea8349adabf8cf2bc1513f555399fc7ebf2b`, SHA-256 `c366936d6e657958a430ff9769d277b60997f9618e141cfed27db788cf662494`. All recomputed and matched. Only potato + beet in APPROVED_MANIFESTS, ACTIVE_PINS and HISTORICAL_PINS. No cabbage, bulgur or rice. Manifest bytes and potato definition unchanged. Actual review linked before installation in the same commit, as requested. No activation, consumer eligibility, deployment or merge. Ordinary runtime receipt pending.

## Bulgur acceptance

**REQUEST_CHANGES — HOLD_EXACT_FORM_REVIEW.** [Bounded review](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7638244957) at 505037a1e26112eb3c43a44c35d0293da2c2eced. Exact source facts pass, but generic dry BULGUR vs the source's selectively recommended durum procurement/form requires a bounded applicability decision. No guessed subtype, new raw nutrition profile, invented retention or pin. Existing proposal bytes preserved. HOLD activation.

## Execution evidence required after independent acceptance

After the genuine bounded review, install only its exact accepted subset. Existing ordinary production-policy smoke on fresh nonpersonal DC4 AI_ENABLED=false checks all accepted roots, not just new ones. Full proposed group plus potato: FRESH 4, EXACT_REPLAY 4, 48 available fields, 168 UNKNOWN; exact changed tables Recipe +4 / RecipeVersion +4 / Ingredient +21 / Step +14 / authority +4 / values +48; 0 writes to other tables, old rows preserved, stable IDs on replay, cold current/historical and rice absent, activation 0. These are **expected** on a fresh reproducible fixture, not actual delta. Increment over the already proven potato baseline would be +3 roots/profiles, +36 available fields, +17 ingredients and +9 steps; don't add repeat runs as new recipes. If only a subset is accepted, counts are:

| Selected new units | Fresh fixture roots / replay | Available fields | Ingredient rows | Step rows |
| --- | ---: | ---: | ---: | ---: |
| cabbage | 2 / 2 | 24 | 14 | 8 |
| beet | 2 / 2 | 24 | 7 | 8 |
| cabbage+beet | 3 / 3 | 36 | 17 | 11 |
| bulgur | 2 / 2 | 24 | 8 | 8 |
| cabbage+bulgur | 3 / 3 | 36 | 18 | 11 |
| beet+bulgur | 3 / 3 | 36 | 11 | 11 |
| cabbage+beet+bulgur | 4 / 4 | 48 | 21 | 14 |

Run existing rollback/revocation/tamper checks, full exact-head CI and frozen PR10 A/B. Distinguish the control DB receipt from deployment and household consumption. Qualified adult lunches and consumer assignments remain 0. No merge or activation; other retained groups remain in #320, including held chicken/drinks and remaining one-lead-short routes. Full independent final runtime review still required.

## Beet-only execution checkpoint

Reviewed input HEAD `505037a1e26112eb3c43a44c35d0293da2c2eced`: 32/32 CI SUCCESS, [Core](https://github.com/Mitronomik/family-food-os/actions/runs/48887838244) 11/11, backend 5672 passed, launcher 643 passed + 2 skips, V2 36 passed no skip, legacy 233, PR10 33 and historical A/B preserved. [Actual prior ordinary receipt](https://github.com/Mitronomik/family-food-os/actions/runs/48887839160/job/150346275133) 1 FRESH / 1 EXACT_REPLAY / 12 available / 0 activation. Exact accepted subset installed above. Require new-head ordinary real-policy FRESH 2 / EXACT_REPLAY 2 / 24 available / 84 UNKNOWN; six table deltas 2/2/7/8/2/24, unchanged all other rows, stable replay IDs, cold current/historical, all held roots absent, rollback/revocation/tamper, A/B and full CI. Increment over the prior demonstrated potato is only +1 root/profile and +12 values. No runtime execution result for this new commit claimed yet. Use existing disposable nonpersonal DC4 test under AI_ENABLED=false; no new infrastructure. Continue other independent groups after receipt. Cabbage/bulgur held separately; do not repeat numerical research.
