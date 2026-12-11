# FamilyFoodOS — Artifact Recovery & Handoff

**Status:** owner-directed operational amendment candidate, 2026-12-11. Review and merge pending.
**Base:** `0c604ef8d86d3d5921ed8869797926467d0f8ca3`. **Related:** [#320](https://github.com/Mitronomik/family-food-os/issues/320), [#380](https://github.com/Mitronomik/family-food-os/pull/380).

## Goal and scope

Eliminate dependency on any previous agent's temporary workspace. A new authorized
operator can locate exact input/output artifacts, verify their bytes, and replay the
existing supported procedure against a clean checkout and a non-personal catalogue.
This implements the existing durable-source requirement in
[corpus v0.3 integration](corpus-v03-integration-plan.md) and generalizes the
[DC1 source availability contract](../../data/curation/data-corpus-v1-dc1/README.md#source-availability-contract).
It does not replace the per-source manifests, rights decisions, scientific authority,
accepted production versions or repository delivery rules.

**Non-goals:** a new ingestion platform, runtime dependency on Drive, new schema,
migration, API, UI, source authority, safety/medical rules, changed release gates,
automatic access grants, a public archive upload or user-database backup workflow.
D3/Gate 2 and independent authorized work retain their existing prerequisites.

## Durable storage and access

1. Git is the durable home of code, accepted publishable data, versioned manifests,
   verification commands and redacted receipts. Keep existing input locks as the
   canonical source identities; the recovery ledger links to them.
2. Use the existing owner-controlled Google Drive folder
   `FamilyFoodOS/source-artifacts` for authorized non-public artifacts. Keep
   actual restricted file identifiers, authenticated retrieval instructions and
   access control in the private operator inventory. A logical folder name is not
   proof of availability. Do not make the folder public or grant additional
   permissions without authorization. If a license forbids cloud retention, use
   an approved owner-controlled alternative and record its authorized access path.
3. Keep immutable copies by source version and digest. Do not replace an old
   edition or silently use a new file under an old name. For public-source
   reacquisition, verify the recorded digest; a different digest requires a
   separately identified edition and existing source-review rules. Restricted
   source bytes and derivatives, personal/health records, credentials, local
   databases and development environments must not enter the public repository.
   Non-personal catalogue snapshots may be retained privately only when rights
   and absence of household data are verified. Prefer reconstruction by existing
   migration/seed/writer commands with accepted input pins.
4. Maintain an independent backup for non-reacquirable permitted artifacts in
   an authorized storage location, with separate failure domain. No paid service
   or new external destination is authorized by this document. Do not depend
   solely on expiring GitHub Actions artifacts, temporary URLs, chat attachments,
   or a machine path. Store credentials outside Git. Existing DC1 manual CI
   uses an authenticated HTTPS delivery secret; do not expose its value or broaden
   that workflow's permitted input/output scope.

For each required artifact record: stable artifact ID, edition, exact filename,
SHA-256, byte length, source and rights/use decision reference, classification,
owner/custodian role, private durable object locator or exact approved public
retrieval method, backup/reacquisition path, last verified retrieval date,
consumer command and code revision, dependency scope, and recovery status.
Unknown fields remain explicitly unknown; never invent a locator or receipt.
Public manifests may point to a stable non-secret artifact ID in a restricted
inventory; an authorized operator must be able to resolve it without the former
agent. Record access failures without leaking authenticated links or payloads.

## Artifact Recovery Gate (engineering handoff, not a release gate)

For a data-delivery or handoff that depends on external artifacts:

- Before processing, resolve and authenticate required inputs against the existing
  manifest. A hash recorded by an earlier agent is a pin, not a current retrieval.
- Before a data producer ends its task, preserve authorized durable originals,
  required derivative packages and reproducible scripts/configuration; read them
  back from the durable location and validate byte count, SHA-256 and relevant
  manifest/member checks. Store a sanitized receipt and versioned retrieval
  procedure. Check rights separately. Do not treat a successful upload as a
  successful restore.
- From a fresh checkout and empty cache, retrieve the needed immutable artifact
  versions under the intended next operator identity, verify before parsing,
  run existing rebuild/validator commands, and compare expected outputs.
  For publication work, replay on a separate non-personal catalogue through the
  existing writer; verify cold read, replay/rollback and relevant consumers
  according to the accepted data contract. Never test destructive recovery
  against a live household database.
- Record exact revision, artifact digests, commands, actual results and failures.
  Use `RECOVERED_VERIFIED` only after successful retrieval and identity checks;
  `REPLAY_VERIFIED` only after actual clean reproduction; `NOT_LOCATED`,
  `ACCESS_BLOCKED`, `HASH_MISMATCH`, `RIGHTS_HOLD` or `NOT_RUN` otherwise.
  Availability, rights, scientific applicability and runtime qualification are
  independent dimensions.
- Missing required inputs or review stop only the affected delivery, not all
  independent work. Do not claim COMPLETE, publish an unqualified recipe or
  weaken acceptance because a source is absent. Record the smallest next action,
  responsible role and scope; continue other independently authorized work.

## Recovery backlog for #380 (observed 2026-12-11)

The public repository contains the prior pin/evidence, not the original bytes.
Initial text searches of Library and the empty Drive source-artifacts folder
missed the binary files. A metadata listing sorted by size located four exact
archives in the owner's Library; all four were re-materialized, hashed and
passed ZIP CRC verification. Original bytes remain in Library. A second copy
is now in private Google Drive `FamilyFoodOS/source-artifacts`: three original
ZIPs and eight bytewise segments of the 206692075-byte v0.3 ZIP (the connector
rejected uploading the whole file due to its size). The private
`artifact-recovery-index-2026-12-11.json` records precise object IDs, versions,
digests, recovery instructions, rights boundaries and remaining blockers.
All eleven Drive data objects and both JSON manifests have matching provider
SHA-256 and size metadata; every file was reported not shared. No public links,
permissions changes or private object IDs are committed. The v0.3 segment
manifest is in `corpus-v03-segments/corpus-v03-segment-manifest.json`.
Fresh byte download from Drive and reconstruction in a new local directory
were verified in the continuation session. Independent operator review and
application runtime replay remain NOT_RUN. Git contents access works, but direct
`git ls-remote` failed DNS in this environment. FNS-430 originals/derived
curation package and a clean application catalogue replay are still open.

| ID / expected file | Exact prior SHA-256 / size bytes | Pin and use | Recovery state |
| --- | --- | --- | --- |
| FOODOS_V7 / FoodOS_v7.zip | `61cd80113b926561c4cb4bb89173c58c4566553207c1dac3f1da508be2a4a24c` / 27890628 | [FoodOS-first contract](scientific-data-authority-2026-12-04.md); internal source, retain only within authorized scope | RECOVERED_VERIFIED |
| CORPUS_V03 / FamilyFoodOS-corpus-0.3.0-2026-09-20.zip | `c0d90020798b2998e841328b9081f06f8197efda084b852aa8457fd41a5ce8ea` / 206692075 | [input lock](../../data/curation/corpus-v03-reconciliation/input-lock.json); 1320 manifest files, nine pinned inputs; includes School2022, MR and retained USSR82 materials | RECOVERED_VERIFIED |
| FNS430_CURATION / FNS430-curation-batch.zip | `3cd582c5774f70571f886519a58739717c29f7dd421a8c3b34b92b167f58df1a` / unknown | [#320 checkpoint](https://github.com/Mitronomik/family-food-os/issues/320#issuecomment-7593229428); internal derivative package including scripts and SHA256SUMS; preserve rights boundary | NOT_LOCATED |
| FNS430_PDF / HarvestofRecipes.pdf | `36582eae02afef1fbb3e9b5ae3e1a2409c73bb84a60e8c40d53e486fad56169e` / unknown | [#378 inventory](corpus-v03-integration-plan.md); [official source](https://fns-prod.azureedge.us/sites/default/files/resource-files/HarvestofRecipes.pdf); [GovInfo locator](https://www.govinfo.gov/app/details/GOVPUB-A98-PURL-gpo93692) is an alternative retrieval candidate, not an accepted digest | NOT_LOCATED |
| USDA_FOUNDATION_20261029_V2 / official corrected CSV ZIP | `c3158a5d1b758f56ef20ec76d93603d2bf872e739d51f5f3079e3ef46181351a` / 4209875 | [scientific source contract](scientific-data-authority-2026-12-04.md); [official releases](https://fdc.nal.usda.gov/download-datasets/) | RECOVERED_VERIFIED |
| USDA_SR_LEGACY_201804 / official CSV ZIP | `b80817294b8850530aaedf2e515c02593b1824f763a0ff356e5c2081643e6fd0` / 6074592 | same source contract; official releases | RECOVERED_VERIFIED |
| DC1_XLSX_SET / eight required exact XLSX | per-file SHA-256 in [source-artifacts.json](../../data/curation/data-corpus-v1-dc1/source-artifacts.json) | existing DC1 full rebuild; do not conflate with missing v22.13 relationship shards or an archive container hash | RECOVERED_VERIFIED |
| USSR82_V22_13_CHECKPOINT | `a42beb529d9e3f4d219908f37fdb2ed430229cee43c18d414ff817ed1ac81b97` / unknown | [existing PR39 mapping](../../data/curation/v22-13-map-a/README.md); verified nested v0.3 checkpoint; separate edition/row semantics still require review | RECOVERED_VERIFIED |
| CATALOGUE_REPLAY | no exact snapshot pin established in this pass | reconstruct non-personal DC4 and PR4-DATA2 bases separately using existing versioned seed/writer instructions and accepted receipts; avoid household data | NOT_RUN |
| OTHER_RETAINED_SOURCES | individual editions/locators to reconcile | CACFP, FSS, SPKC, Livsmedelsverket, CNPP-11, DASH, ГИС ЗПП, ВШЭ, DGE, ФИЦ 2023 and remaining dossiers; [prior inventory](corpus-v03-integration-plan.md) | NOT_RUN |

FoodOS inner SQLite is pinned separately: 146116608 bytes,
SHA-256 `f7b5617948aae454046a9ee74a2ca89ebbe01bfc13bdac4c396cc56cdac8c0b4`.
This is supplier source data, not the FamilyFoodOS application database.

### Recovery receipt — 2026-12-11

- Four exact archives recovered from Library, totaling 244867170 bytes.
  Original Library locations: v0.3 in `FamilyFoodOS/source-artifacts`; FoodOS v7
  and both named USDA ZIPs at Library root. Search/browse binary metadata rather
  than relying on extracted-text search. Keep original Library copies intact.
- v0.3: 1320/1320 internal manifest paths match length and SHA-256; FoodOS v7:
  54/54 SHA256SUMS entries match, including pinned SQLite member.
- Nested v22.13 ZIP matches its accepted SHA-256, CRC passes on all seven XLSX.
  Eight required DC1 source files are present in nested v22.5/v22.13 checkpoints
  and match all eight previously pinned file digests. The additional four
  v22.13 row shards were found; this is evidence availability, not a decision
  about their edition or semantics.
- Drive: three original ZIP objects and all eight v0.3 parts verified through
  provider byte count and SHA-256 metadata, all non-shared. Segment order
  concatenated locally reproduces original SHA-256. Manifest digest:
  `4e4ca8d43e565e776f007179f1bd05bd5aa631db35b07f8b0a282ec14b02e384`.
  Private inventory digest:
  `608d1642772506271ccc81bf0151dcb7c55e48800a20cb75769d0e5d281fc5c3`.
- FNS430_CURATION and FNS430_PDF were not located after available Drive/Library
  searches and recent-file metadata enumeration. Do not equate search absence
  with deletion. Other corpus source identities still need individual checks.

### Fresh Drive retrieval and source validation — continuation receipt

All eight parts, three original ZIPs, segment manifest and private index were
downloaded directly from Drive in the continuation session. No earlier local
artifact bytes were used as input. All sizes and pinned SHA-256 values matched;
four reconstructed/retrieved archives (244867170 bytes) passed CRC checks.
The private index and segment manifest match the digests above. The recovered
corpus manifest and all 1320 members, nine repository input-lock files, nested
USSR82 v22.13 ZIP, FoodOS 54 checksum entries and inner SQLite hash matched.
Read-only SQLite integrity_check returned ok; 8291 catalog rows, 169 paths,
276 card routes, 8937 facets, 54120 search terms and 670868 nutrient values
were counted without changing the source. Direct corpus inspection reproduced
1473 distinct routes and 479 cards (265 School2022, 214 MR); 377/376 material/
procurement routes, respectively 228/227 cards, and zero production-ready
routes under the retained historical source contract. This is source-level
recovery and validation, not current application runtime qualification.

The operator helper [restore_segmented_artifact.py](../../scripts/restore_segmented_artifact.py)
uses independently pinned manifest and archive hashes, streams and validates
each segment, handles the connector's appended .bin suffix, rejects ambiguous
or missing files and never overwrites an existing destination. It leaves no
published output on invalid input. It was executed on the actual eight freshly
downloaded parts and reproduced the exact 206692075-byte archive. Twelve
synthetic tests passed, including bad pins, missing/duplicate/reordered parts,
tampering, short/oversized parts, path escape, ambiguous suffix, and existing
output preservation. No application runtime or database writer was executed.
The existing docs verification workflow runs the synthetic helper tests when
its files change; no restricted inputs are needed in CI.

From a checkout, download the segment manifest and the eight parts into an
empty private directory. Use a separate existing private output directory:

```bash
python -m scripts.restore_segmented_artifact \
  --manifest /private/download/corpus-v03-segment-manifest.json \
  --parts-dir /private/download \
  --output /private/restored/FamilyFoodOS-corpus-0.3.0-2026-09-20.zip \
  --manifest-sha256 4e4ca8d43e565e776f007179f1bd05bd5aa631db35b07f8b0a282ec14b02e384 \
  --archive-sha256 c0d90020798b2998e841328b9081f06f8197efda084b852aa8457fd41a5ce8ea
python -m unittest scripts.test_restore_segmented_artifact
```

Check the output against the existing input-lock before further processing.
The manifest is independently pinned in this document; do not substitute a
digest obtained only from the file being checked.

FNS430 PDF: both official USDA and GovInfo web text are accessible (98 pages,
41 listed recipes), but raw file download and page rendering failed in this
session. No PDF bytes or exact hash were verified; original internal derivative
ZIP was not found. Use an authorized local download, verify the existing
digest, preserve the PDF and recover the original derivative. A newly generated
package must carry its own revision and digest, not claim the old ZIP identity.

## Concrete recovery runbook

1. Authorized owner/operator: locate originals in the previous workspace/downloads,
   private source archives, prior task attachments and backups. Search by expected
   names and digests before reacquiring. Transfer only permitted files into the
   private durable store and record the restricted object locators; preserve
   distinct editions. No public shares or anonymous links for restricted data.
   If a file is missing, record its exact dependent scope and reacquisition route.
2. New authorized operator: retrieve the exact files into a local cache outside
   the checkout. Verify with a streaming SHA-256 calculation (for example
   `sha256sum /path/to/file` or `shasum -a 256 /path/to/file`); check lengths and
   member manifests against the authoritative locks. Do not unpack or import
   unverified bytes. For FNS430_CURATION run its existing verification only in
   an isolated environment after verifying the package, inspecting code and
   confirming rights. Preserve the package and its reproducible sources.
3. Reuse [DC1 manual workflow](../../.github/workflows/dc1-verification.yml):
   `DC1_SOURCE_BUNDLE_URL` is an existing secret name, not evidence that the
   secret is configured or its URL valid. Owner/operator supplies an authorized
   short-lived authenticated HTTPS delivery URL through GitHub settings, then
   manually runs DC1 corpus verification with exact target_ref. Review the
   full-rebuild-from-source-bundle job (not merely package-verification); check
   the twice-generated outputs. Never expose the source URL or upload raw
   archives as public Actions artifacts. For other sources use the existing
   local adapters/validators and their source-specific procedures; no blanket
   permission for sending restricted data to public CI.
4. For FoodOS use [existing import/publish contracts](scientific-data-authority-2026-12-04.md)
   and the documented commands. For v0.3 use its input-lock and
   [existing reconciliation workflow](../../.github/workflows/corpus-v03-reconciliation.yml)
   plus the full source validation in its plan; metadata CI alone is not a
   fresh restore. Reuse the FNS package rather than screening again.
5. For #380, once verified source bytes and applicable authority are available,
   continue each eligible independent batch through existing RecipeVersion,
   Nutrition and UoW, verify historical preservation and consumption, and
   reconcile remaining source families. The draft's acceptance criteria stay
   intact. Do not represent a new recovery receipt as a publication receipt.

## Acceptance and current limitations

The operational amendment is ready only after independent exact-diff review,
applicable docs verification and accepted merge under the existing Git/PR
contract. The incident is closed only when the necessary input/output artifacts
have usable authorized permanent locators, verified readback, documented backup
or reproducible reacquisition, and a clean replay receipt for each dependent
catalogue path. Unrecoverable inputs require explicit disposition under existing
source authority; they cannot be silently removed from the backlog.

This amendment makes no runtime, API, persistence or UI changes. No restricted
source data or application runtime files are introduced. It cannot certify rights, access, recovery or
publication absent actual verification. Independent review and clean full application
runtime rebuild remain pending.
Four archive recovery receipts and direct Drive retrieval are verified; FNS
artifacts and application replay remain open. No milestone or PR #380 publication is advanced.
