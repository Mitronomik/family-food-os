# PR10 — Recipe Diff: сравнение снимка с проектом изменения

Scope [Issue #315](https://github.com/Mitronomik/family-food-os/issues/315).
Accepted input: [Candidate A receipt V2](pr10-candidate-a-receipt-operation.md).
The tool is offline, developer-only and read-only with respect to the input.
It does not publish a successor, assign new identities or decide culinary equivalence.

## Interpretation

The owner considers the two Step 4 formulations descriptions of the same
cooking operation. The comparison records **textual change**, not an established
change of technology. It neither confirms nor rejects this equivalence; the
existing [review-only witness](pr10-core-candidate-a-immutable-correction-decision-2026-11-03.md)
and all [publication prerequisites](pr10-candidate-a-successor-publication-contract-gate-2026-11-03.md)
remain. Nutrition/output, qualified whole-process review and explicit owner
current-version consent are separate decisions. No D3 authority transfers.

## Input and command

Use the original private receipt directory (`snapshot.json`, `review.md`,
`complete.json`) and an explicitly prepared UTF-8 JSON proposal. The proposal is
not an approved RecipeVersion. Bind its base digest and predecessor UUID to
the actual receipt, never use guessed identifiers. The first adapter supports
the exact review-only Step 4 witness or no change. Example creation of a proposal
for review, from a private receipt (the comparator still verifies the receipt):

```python
import json
from pathlib import Path

from scripts.recipe_diff import (
    EVIDENCE, PROCESS_SHA256, PROPOSAL_SCHEMA, PROPOSED_PROCESS_SHA,
    PROPOSED_STEP, PROPOSED_STEP_SHA, STEP4_SHA256,
)

base = json.loads(Path("/path/to/receipt/snapshot.json").read_bytes())
proposal = {
    "schema": PROPOSAL_SCHEMA,
    "mode": "REVIEW_ONLY",
    "recipe_code": base["recipe_code"],
    "base_content_sha256": base["content_sha256"],
    "predecessor_version_id": base["predecessor"]["version"]["id"],
    "expected_old_process_sha256": PROCESS_SHA256,
    "proposed_process_sha256": PROPOSED_PROCESS_SHA,
    "operations": [{
        "op": "REPLACE_STEP_INSTRUCTION",
        "position": 4,
        "expected_old_instruction": base["predecessor"]["steps"][3]["instruction"],
        "expected_old_step_sha256": STEP4_SHA256,
        "proposed_instruction": PROPOSED_STEP,
        "proposed_step_sha256": PROPOSED_STEP_SHA,
        "evidence_reference": EVIDENCE,
    }],
}
with Path("/path/to/new-private-proposal.json").open("x", encoding="utf-8") as file:
    json.dump(proposal, file, ensure_ascii=False, indent=2)
```

For a no-change proposal, use an empty operations array and PROCESS_SHA256 as
proposed_process_sha256. Run from the repository root with installed backend:

```sh
AI_ENABLED=false python -m scripts.read_pr10_candidate_a_diff \
  --receipt-dir /path/to/receipt \
  --proposal /path/to/new-private-proposal.json \
  --output-dir /path/to/new-private-diff
```

Exit 0 = valid NO_CHANGES or CHANGES_DETECTED; 2 = BLOCKED. The JSON is the
machine-readable result; Russian Markdown is a review aid. It explicitly labels
DISPOSABLE_TEST as a synthetic test snapshot and OPERATOR_DECLARED_TARGET_SNAPSHOT
as a target snapshot declared by the operator, not independently authenticated.
A blocked report does not claim a verified context. A complete output
requires both files and a matching final `complete.json` marker. Compare their
SHA-256 values before using a result. The comparison seal is the canonical
JSON SHA-256 of report fields excluding comparison_sha256, receipt_scope,
operator_metadata and input_file_sha256. Raw file digests are recorded separately.
Blocked reports have no comparison seal. The proposal digest is the SHA-256 of
canonical sorted UTF-8 JSON without spaces. Nonfinite numbers, floats and
duplicate keys are rejected; amounts are exact Decimal strings.

Input file checks do not prove operator authority, authenticity or actual
database identity. The V2 receipt contains FoodIngredient UUIDs but not their
canonical codes; their mapping is supported by the accepted exporter receipt,
not independently resolved from files by Diff. It validates their shape,
distinctness, row linkage and pinned ingredient facts. No new DB seam is
introduced. A general two-persisted-version comparison needs a separately
approved input adapter. Do not upload real receipts, proposal or diff containing
private identifiers to public CI/GitHub. Use a new private directory with
appropriate permissions and verify outputs locally. The CLI has no network
or database actions. No gate or publication permission follows from a diff.
