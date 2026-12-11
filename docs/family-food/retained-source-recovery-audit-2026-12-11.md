# Recovered source qualification — 2026-12-11 (#380)

**Status:** source verification and accepted V1 runtime replay complete; new corpus qualification and independent gate review open. Base `0c604ef8d86d3d5921ed8869797926467d0f8ca3`; input inventory HEAD `07987fd4e5861edbbabbe5ddbefcd0d2336a3c9f`.

[Recovery receipt](../../data/curation/full-retained-recipe-catalogue-v1/recovered-source-audit.json)
and [265 per-card dispositions](../../data/curation/full-retained-recipe-catalogue-v1/school2022-source-disposition.jsonl).
No private source text, supplier candidate links, archive or database is committed.

- School2022 primary PDF: 4102547 bytes, SHA-256 `c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d`.
  Direct pdftotext -layout finds 265 card identifiers, exact source-ID digest
  equal to #380. The 38-card printed projection reproduces #379 SHA-256
  `7238f94b51ef0781098beecb8a5a412a97a680808ae1c8464e20e7b81f8bcfcc`.
  For 244 cards, exactly one named five-number macro output and one named
  fourteen-number micro output agree lexeme-for-lexeme with retained normalized
  tables; 21 do not pass that strict unique-pair check. This is source text
  verification, not full visual review or adult applicability.
- USSR82: exact v22.13 archive hash; four actual XLSX shards 1550/1550/1550/1529
  rows, 345 IDs with calculation rows, 1144 ID/variant pairs, 350 coverage IDs
  with exact ID-set digest equal to #380. 292 READY_RAW, 53 PARTIAL_RAW, four
  NO_RELATIONSHIPS, one NO_CALC_INPUTS. Legacy MacroComplete is not canonical
  prepared nutrition or current physical output authority.
- MR: all 214 retained normalized source IDs (appendices 5/6/7/8: 76/45/33/60)
  match #380 ID-set digest; 642 source age variants, 559 unverified nutrient
  records. Retained mirror data, not official-primary verification for all
  214 or household applicability.
- FNS430 exact recovered curation archive: [verified recovery](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7614324096).
  The owner supplied the original PDF; SHA-256 matches the historical pin,
  4367674 bytes. All 533 panel values and 41 masses/servings matched; the
  missing salt on printed p87 was restored (370 listed ingredient rows).
  The extra bullet on p81 is the continuation of the turnip alternative.
  Exact p68 volume is 1 1/4 cups, 449 g. Full ingredient/form/variant and
  method/rights qualification remains open. See the continuation below.

## Common School2022 qualification queue

| Independent class | Cards | Procurement routes | Positive printed candidate fields among the 11 |
| --- | ---: | ---: | ---: |
| Accepted #379 existing named parents | 37 | 71 | 407 |
| Outside #379, named pair and retained nonclinical procurement | 169 | 270 | 1760 |
| Outside #379, named pair but no retained nonclinical procurement | 38 | 0 | 362 |
| No unique named pair, including held 54-1т | 21 | 35 | Not counted |
| Total | 265 | 376 | 2529 counted |

The 169-card group is a concrete source-level queue. Of these 125 have all
eleven positive candidate fields (not complete KBJU); the remaining 44
have 6–10 positive fields. Existing [#379 contract](school2022-prepared-nutrition-contract.md)
is explicitly limited to 38 pinned active parent cards, not the other 227.
Numbers do not authorize new profiles, zero semantics, new canonical ingredients,
shopping quantities, child-to-adult serving, safety or rights. No card is
promoted to publication_ready. New parent/rights/variant and scientific
applicability must use the existing governance and writer. Review alternative,
multiple and unlabelled output rows separately rather than treating strict
extraction failure as absence of nutrition. Source counts are not current DB counts.

## Bounded runtime replay in existing public Git checkout

[Retained-catalogue replay](../../.github/workflows/retained-catalogue-replay.yml)
uses only already-approved public repository seeds and tests in an ephemeral
non-personal DC4 SQLite. It executes the existing #379 publisher and checks
37 fresh + 1 held, then 37 exact replay + 1 held and immutable version IDs.
It also exercises existing School2022 fresh/conflict/rollback/concurrency,
authority, legacy replay and diagnostic two-member Nutrition/Shopping tests.
No restricted artifacts are delivered to CI; the workflow is not an ingestion
platform. PR4-DATA2 historical corpus validation is separate. This proves
accepted catalogue reproducibility if successful, not new publication from the
169 source candidates. Independent reviews, remaining retained source families,
FNS method/variant qualification, new parent qualification and new production
publications remain pending. No new milestone or authority change is implied.

## Owner-approved continuation (11 December)

[Owner decision](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7614918521)
authorizes corpus-wide qualification with the same eleven School2022 fields,
not unconditional publication. [Independent implementation contract gate #382](https://github.com/Mitronomik/family-food-os/pull/382)
is open as Draft. V1 pins and existing runtime code are unchanged until the
gate is reviewed and merged.

The local qualification package `School2022-qualification-batch-2026-12-11.zip`
(SHA-256 `abd4342bfa69baeaaa5cc81b70a03e0f2de40312ecd9c8fdd0813fb0b65db00c`, 172762 bytes) contains 265 source-field
records, all 471 route records and 399 outside-V1 route ingredient-lead
records, scripts, reproducible inputs and hashes. The 244 named pairs give
2684 field slots: 2529 positive candidates and 155 printed zeros held.
341 nonclinical procurement routes match output mass, including 270 outside
V1 (169 cards). 85 outside-V1 routes (84 cards) have neither retained process
choices nor unquantified process-input flags. This is a conservative priority
screen, not proof of complete physical preparation. Across the 471 routes,
2818 ingredient occurrences refer to draft identities; no production UUID
binding is established by the retained archive. Prior R3-A/B/C exact-label
leads across 399 outside-V1 routes give 29 routes with unique leads for all
rows; of the 85 priority routes, six cards have unique leads for all rows.
All candidates still require exact context and rights/role/portion review.
Do not confuse label search leads with approved bindings.

The original FNS430 archive remains immutable. Corrected internal package
`FNS430-curation-batch-v2-2026-12-11.zip` (SHA-256 `a4f86a7d6dfe71b18930052e4913bb043d79f2da00f75d25190e62cd852753b1`, 387226 bytes)
was rebuilt twice using pinned read-only FoodOS. Both base outputs match
byte-for-byte; verify_batch PASS, 370 source rows, 326 form-filtered rows,
5349 form-filtered links, 278 rows with 2280 unselected reference weights,
23 direct mass conversions and 37 nominal package conversions. All 533
source-native panel fields are unchanged. The PDF and both private ZIPs are
stored in the owner-controlled source-artifacts folder; both new ZIPs were
retrieved again and every internal checksum verified. Neither private payload
nor private Drive IDs are published here. New canonical publication is zero.

[Accepted catalogue replay on previous exact HEAD](https://github.com/Mitronomik/family-food-os/actions/runs/48745247709)
completed SUCCESS, 37 fresh + 1 held, 37 exact replay + 1 held and 407 admitted
fields; focused consumer/history/rollback and authority tests passed. This
reproduces #379, not a new #380 production result. New HEAD CI and independent
review are required. No publication or merge is claimed.

## Repeat-review static acceptance correction

[Review #380](https://github.com/Mitronomik/family-food-os/pull/380#issuecomment-7615356088)
requires complete frozen-ledger validation rather than only the School/FNS
subsets. Run `python -m scripts.validate_full_retained_catalogue` and
`python -m unittest -v scripts.test_validate_full_retained_catalogue` in
an exact checkout. The verifier checks 17 independent accepted-base Git blob
pins, all 1039 cohort memberships, exact crosswalk/route joins, historic
blockers, DC4 links, USSR82 CSV shards, PR4/PR6 joins, donor references and
known overlaps, School dispositions and corrected FNS facts. Eleven tests
include duplicate keys, wrong references/counts, attempted promotion, and
input/digest substitution. Five frozen extraction blobs from static-reviewed
b4eb1a55 additionally reject same-count nutrient/ingredient/status changes;
new reviewed corrections require explicit new pins. CI executes them before accepted runtime replay.
The static scope covers the existing ledger, not the still-unreconciled
additional retained source families; it grants no new scientific authority.
Previous HEAD b4eb1a55 replay (233 focused tests) is review evidence, not
new publication. New CI and independent review remain required.
