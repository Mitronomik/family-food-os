# Recovered source qualification — 2026-12-11 (#380)

**Status:** source verification; bounded runtime replay pending. Base `0c604ef8d86d3d5921ed8869797926467d0f8ca3`; input inventory HEAD `07987fd4e5861edbbabbe5ddbefcd0d2336a3c9f`.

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
  Pinned original PDF still missing; GovInfo text exists but download and
  screenshot failed. Do not equate transcript with visual/hash verification.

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
FNS primary evidence, new parent qualification and new production publications
remain pending. No new milestone or authority change is implied.
