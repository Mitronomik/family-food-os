# School2022 #380 — bulgur/cabbage bounded form/resource R2 proposals

Status: PROPOSED / PENDING_INDEPENDENT_DATA_REVIEW. No authority installed, no activation, no merge. Owner asked to continue #380; this author is not the independent reviewer of these new bytes. #382 authorizes the mechanism, not self-approval. Old R1 artifacts and REQUEST_CHANGES remain immutable.

## Actual execution baseline

HEAD `b28c7e109f8a2af2ef50ccbcee9db5536dc2f7a3`: [ordinary DC4 job](https://github.com/Mitronomik/family-food-os/actions/runs/48897079871/job/150378268194) SUCCESS; decoded log FRESH 2 / EXACT_REPLAY 2 / 24 available / activation 0; V2 36 passed, legacy 233 passed. Actual incremental nonpersonal fixture delta over potato-only: +1 inactive beet root/profile, +12 fields; no deployment/assignments. CI 31/32, sole retained-replay formatting failure. [Independent exact format-only acceptance](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7640081433) of `d717a1d791f700450980ab855b63dada80a4b285`: exact corrected policy/compatibility installed unchanged; SHA-256 verified against accepted bytes. New CI not yet demonstrated.

## Evidence and bounds

FACT: [School2022 PDF](https://www.niig.su/images/documents/science/Sbornik_receptur_blud_i_tipovyh_menyu_dlya_organizacii_pitaniya_obuchayushchihsya.pdf), p81, p263 appendix 2: basic bulgur form is parboiled crushed wheat, durum belongs to the selective procurement recommendation column. Card 54-22г does not specify wheat class. USDA commodity specification also allows wheat classes other than durum, preferred durum is not the definition. DECISION PROPOSED: exact bounded reuse of dry BULGUR, not a global subtype equivalence. Preserve 60 g dry, 120 g water, 5 g butter, 0.5 g salt and published 150 g/201.5 kcal; no inferred washing water/retention.

FACT: same PDF §1.4 p4 fixes tomato puree 20% dry matter; p73 54-8г uses 12 g. GOST 3343-2017 distinguishes puree from paste by soluble dry solids, not evidence that the measurements are interchangeable. Existing identity-only TOMATO_PUREE_PASTE was created for School2022 tomato puree in R1-G, blob 4575303889a663255fa21ca1c3ce79ba8f510e93 (new_identity_only_foods/3). Same edition exact prior label bindings in R3-A publication-specs.json blob ab40c2b8c6a646a60d72922faea451225e875697 (54-10р and 54-11р, ingredient index 3), R3-C frozen-batch.json blob c11fd55695c655fee5add14a3416a27527771e75 (selected/7/ingredients/3). Actual DC4 owner fingerprint matches; this does not prove concentration by itself. DECISION PROPOSED: exact source occurrence only, preserve 20% as a restriction, not a generic paste equivalence, not a raw profile or purchase substitution. If independent review requires distinct canonical identity rather than this bounded occurrence, hold; no automatic seed creation.

FACT: p73 lists 204.8 g water and 6.8 g butter; uses stewing, carrot sautéing, onion blanching and flour dressing. GOST 31985-2013 terms 107/108 clarify sautéing with fat, blanching with water/steam. Published energy rows sum 113.5 (38.9+3.3+1.8+6.8+1.3+39.6+16.3+5.5) and fat rows 4.4 (0.1+4.3); no second energy-bearing resource declared. ASSUMPTION/DECISION PROPOSED: published ingredient budget is sufficient for a bounded source prepared-output reference (all fat within listed butter, no inferred extra edible ingredient); no claim of actual allocation, retention, measured yield or household process executability. Open question for independent Data reviewer: does this published closure satisfy #382 for an inactive source-only root? If no, retain HOLD, do not infer missing quantity or medium. A separately validated household recipe must not inherit this nutrition without evidence.

Source limitations: prior pinned-edition exact archive/visual/numeric receipts in R1 were reused. This session checked the public indexed source text and standard descriptions; PDF screenshots and re-download/raw archive unavailable, so no fresh byte or visual verification claimed. No change to source edition, card/process hashes, fields, unknown partition, masses, steps, identity fingerprints, rights, activation or lineage. Only revision, self review reference, the one disputed ingredient form evidence and process-resource rationale change. Intended-final format markers do not grant authority without a genuine accepted pin.

## Frozen exact R2 manifests

- [bulgur R2](../../data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-bulgur-authority-proposal-r2.json) — Git blob `2540a3523eb8db947824671db49d9e5eee751e37`.
- [cabbage R2](../../data/curation/school2022-corpus-prepared-v2/revision-2026-12-12-cabbage-authority-proposal-r2.json) — Git blob `fb15a9093485d4d472219d47107c108cb6191640`.

R2 readback SHA-256:
- Bulgur: `6506b5a3a4e8a2c66cad2e84dc36698caae66a3f7b472e9ec7c2d322d2fce8fa`.
- Cabbage: `f9ac3525df3400b21e72ef17ca5d9aa5c3f7a34f12b87138ff3b1a7cced8379c`.

## Exact prospective subset bytes (not installed)

Baseline policy `928033b33541028e00f6b67cbee7ca225fb032c8` / compatibility `9397fc82d9a4640a37011a726909ce5b205e784a` at d717a1d, rehashed after candidate commit. Potato and beet pins unchanged. Git blobs below are review-only objects, not branch file changes. Inspect via GitHub blob API; independent reviewer must accept exact selected bytes and actual review URL must be recorded here before installation. If Ruff changes bytes, re-freeze and review; no bypass.

| Subset added to potato+beet | Policy blob | Policy SHA-256 | Compatibility blob | Compatibility SHA-256 |
| --- | --- | --- | --- | --- |
| bulgur | `f8e639e634e937102079bce86dc91a85ba80f005` | `ae8c96ae20623178fed271b3494f6af3c953839013835312527fc46f240da435` | `f0384de092d28f0770562b02a97ca35aa9bbc113` | `3604e3edac599d8b33e248b2cf82ef4bc5763a6727d6f3a609e0a04646814e23` |
| cabbage | `094d81aee71b366a70b4ba494aabc3691983a3a1` | `afac77b956a31f3a4471e779e47d907e8758380f9fe00d3ffd0768f8e896403a` | `357f1924d1b6e3b3c6c4f20878440a5a8487c8ca` | `f4cdda03dce1090f55641d1255a6d07a9351b5e415821aeb4c056b35124e6e87` |
| bulgur+cabbage | `3318bcaec7b4f346abb3f05f96c11497a93b9ced` | `5e7820fc8a2781cde2b734509b83ddc2870ebc2b84737aa6c6946fa8012d8889` | `0ee58d00919cfd2bfee3bb1ee47277c4f8139bb7` | `89ff4b5d76ee4f0564c56dc84f26e7daa2b3e24860c2570f15839f840e0c2f3e` |

No runtime policy changes in the candidate commit. All three prospective subsets are unapproved; do not install them merely because frozen.

## Bulgur acceptance

PENDING_INDEPENDENT_DATA_REVIEW — no authority. Review bounded generic dry identity against exact source distinction; if rejected retain R1 HOLD.

## Cabbage acceptance

PENDING_INDEPENDENT_DATA_REVIEW — no authority. Review both restricted 20% occurrence binding and published process resource budget; if either insufficient retain HOLD.

## Acceptance tests and follow-up

Existing ordinary nonpersonal DC4 AI_ENABLED=false. Expected total fresh/replay: bulgur only 3/3, 36 available /126 UNKNOWN, six tables 3/3/11/11/3/36; cabbage only 3/3, 36/126, 3/3/17/11/3/36; both 4/4, 48/168, 4/4/21/14/4/48. Both would add +2 inactive roots/profiles and +24 fields versus demonstrated potato+beet fixture, not actual until job succeeds. Stable replay IDs, zero other writes, cold current/historical read, rollback, revocation, tamper, held rice absent, activation 0, old A/B, full CI and independent final QA. No schema/API/UI changes, no new infrastructure, no changes to source-authority rules, no household use. Keep #320 open, #380 Draft, continue independent remaining families. Local runtime not run in this session.
