"""Deterministic offline comparison; no database or publication capability."""

import json
import re
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
from uuid import UUID

from app.domain.nutrient_vector_backfill_v1 import canonical_json, value_set_digest
from app.domain.recipe_nutrition_v2 import (
    NUTRIENT_SET_VERSION,
    PREPARED_RECIPE_CALCULATION_VERSION,
    REGISTRY_VERSION,
)
from app.seed.r2c_breakfast_grain_diversity import (
    BUCKWHEAT_RECIPE_CODE,
    PUBLICATION_SPECS_GIT_BLOB_SHA,
    _load_contract,
)
from app.services.pr10_ff_manifest_loader import process_steps_sha256

from scripts.read_pr10_candidate_a_predecessor import (
    CONTENT_SCHEMA,
    PROCESS_SHA256,
    SCHEMA,
    STEP4_SHA256,
)

PROPOSAL_SCHEMA = "PR10_CANDIDATE_A_REVIEW_PROPOSAL_V1"
DIFF_SCHEMA = "RECIPE_DIFF_REPORT_V1"
MARKER_SCHEMA = "PR10_CANDIDATE_A_RECEIPT_ARTIFACTS_V1"
TARGET_SCHEMA = "0045_household_member_food_exclusions"
PUBLICATION_GATE = "NO_GO_TO_CORRECTION_PUBLICATION"
PROPOSED_STEP = (
    "За 2–3 минуты до готовности добавить растопленное сливочное масло, "
    "перемешать и упарить под закрытой крышкой."
)
PROPOSED_STEP_SHA = "bc3ae87475b4e12b4c54582f65899641d043e7dacc6619558e73258086cda48d"
PROPOSED_PROCESS_SHA = (
    "f5dfab46d1e6f98cbb48ba9dae43afd97c7821ea8c76762548be35128344de19"
)
EVIDENCE = (
    "docs/family-food/pr10-core-candidate-a-immutable-correction-decision-2026-11-03.md"
    "#3-review-only-beforeafter-and-hash-receipt"
)
MAX_INPUT_BYTES = 1024 * 1024
REVIEW_DECISIONS = {
    "source_process": "NOT_PROVIDED",
    "successor_nutrition_output": "NOT_PROVIDED",
    "owner_current_version_consent": "NOT_PROVIDED",
}


class DiffBlocked(ValueError):
    """Fixed, privacy-safe diagnostic code."""


def require(condition, reason):
    if not condition:
        raise DiffBlocked(reason)


def digest_bytes(raw):
    return sha256(raw).hexdigest()


def canonical_bytes(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def fingerprint(value):
    return digest_bytes(canonical_bytes(value))


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def _reject_number(_):
    raise DiffBlocked("UNSUPPORTED_JSON_NUMBER")


def parse_json(raw):
    require(len(raw) <= MAX_INPUT_BYTES, "INPUT_TOO_LARGE")
    try:
        return json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_pairs,
            parse_float=_reject_number,
            parse_constant=_reject_number,
        )
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise DiffBlocked("INVALID_JSON") from exc


def _keys(value, expected, reason="INVALID_STRUCTURE"):
    require(type(value) is dict and set(value) == set(expected), reason)


def _uuid(value):
    require(type(value) is str, "INVALID_IDENTIFIER")
    try:
        parsed = UUID(value)
    except ValueError as exc:
        raise DiffBlocked("INVALID_IDENTIFIER") from exc
    require(parsed.version == 4 and str(parsed) == value, "INVALID_IDENTIFIER")
    return value


def _instant(value):
    require(type(value) is str, "INVALID_TIMESTAMP")
    try:
        result = datetime.fromisoformat(value)
    except ValueError as exc:
        raise DiffBlocked("INVALID_TIMESTAMP") from exc
    require(result.utcoffset() is not None, "INVALID_TIMESTAMP")
    return result


def _decimal(value):
    require(
        type(value) is str and re.fullmatch(r"[0-9]{1,32}(?:\.[0-9]{1,32})?", value),
        "INVALID_DECIMAL",
    )
    return Decimal(value)


def _equal_scalar(observed, expected, key, reason):
    if key in {
        "base_servings",
        "source_original_servings",
        "source_output_g",
        "quantity",
        "output_mass_g",
    }:
        require(_decimal(observed) == _decimal(expected), reason)
    elif key in {"verified_at", "source_retrieved_at"} and expected is not None:
        require(_instant(observed) == _instant(expected), reason)
    else:
        require(type(observed) is type(expected) and observed == expected, reason)


def _step_digest(instruction):
    require(type(instruction) is str and bool(instruction), "INVALID_STEP")
    return digest_bytes(instruction.encode("utf-8"))


def _process_digest(instructions):
    try:
        return process_steps_sha256(instructions)
    except ValueError as exc:
        raise DiffBlocked("INVALID_PROCESS") from exc


def validate_marker(snapshot, markdown, marker):
    _keys(marker, {"schema", "files"}, "INVALID_MARKER")
    require(marker["schema"] == MARKER_SCHEMA, "UNSUPPORTED_MARKER_SCHEMA")
    require(
        marker["files"]
        == {
            "snapshot.json": digest_bytes(snapshot),
            "review.md": digest_bytes(markdown),
        },
        "ARTIFACT_DIGEST_MISMATCH",
    )


def content_projection(report):
    return {
        "schema": report["content_schema"],
        "schema_revision": report["target"]["schema_revision"],
        **{
            key: report[key]
            for key in (
                "recipe_code",
                "publication_spec_git_blob",
                "recipe",
                "predecessor",
                "prepared",
            )
        },
    }


def _validate_predecessor(report, pinned):
    recipe = report["recipe"]
    pred = report["predecessor"]
    _keys(recipe, {"id", "is_active", "versions", "current_verified_version_id"})
    _keys(
        pred,
        {
            "version",
            "ingredients",
            "steps",
            "equipment",
            "process_sha256",
            "source_card",
        },
    )
    version = pred["version"]
    expected = pinned["trusted_recipe_seed"]["version"]
    seed_fields = set(expected) - {"ingredients", "steps", "equipment_codes"}
    _keys(
        version,
        seed_fields
        | {
            "id",
            "recipe_id",
            "version_number",
            "created_from_version_id",
            "created_at",
        },
    )
    rid, vid = _uuid(recipe["id"]), _uuid(version["id"])
    require(rid != vid and version["recipe_id"] == rid, "RECIPE_IDENTITY_MISMATCH")
    require(
        recipe["is_active"] is True
        and type(version["version_number"]) is int
        and version["version_number"] == 1
        and version["created_from_version_id"] is None
        and version["verification_status"] == "SOURCE_VERIFIED"
        and recipe["current_verified_version_id"] == vid,
        "PREDECESSOR_LINEAGE_MISMATCH",
    )
    refs = recipe["versions"]
    require(type(refs) is list and len(refs) == 1, "PREDECESSOR_LINEAGE_MISMATCH")
    _keys(
        refs[0],
        {"id", "version_number", "created_from_version_id", "verification_status"},
    )
    require(
        type(refs[0]["version_number"]) is int
        and refs[0] == {key: version[key] for key in refs[0]},
        "PREDECESSOR_LINEAGE_MISMATCH",
    )
    _instant(version["created_at"])
    for key in sorted(seed_fields):
        _equal_scalar(version[key], expected[key], key, "PINNED_VERSION_MISMATCH")
    require(
        pred["source_card"]
        == {
            "evidence": "R2C_PUBLICATION_MANIFEST",
            "exact_source_card_sha256": pinned["source_receipt"][
                "exact_source_card_sha256"
            ],
        },
        "PINNED_SOURCE_CARD_MISMATCH",
    )
    seen_ids = {rid, vid}
    for group, rows in (("ingredients", pred["ingredients"]), ("steps", pred["steps"])):
        require(
            type(rows) is list and len(rows) == len(expected[group]),
            "CHILD_COUNT_MISMATCH",
        )
        for position, row in enumerate(rows, 1):
            fields = (
                {
                    "food_ingredient_id",
                    "quantity",
                    "unit",
                    "source_amount_text",
                    "normalization_note",
                    "prep_note",
                    "optional",
                }
                if group == "ingredients"
                else {"instruction", "stage_code", "sha256"}
            )
            _keys(row, fields | {"id", "recipe_version_id", "position", "created_at"})
            child_id = _uuid(row["id"])
            require(
                child_id not in seen_ids
                and row["recipe_version_id"] == vid
                and type(row["position"]) is int
                and row["position"] == position,
                "CHILD_IDENTITY_OR_POSITION_MISMATCH",
            )
            seen_ids.add(child_id)
            _instant(row["created_at"])
            if group == "ingredients":
                # V2 contains the persisted food UUID, not its canonical code.
                # A file-only comparator cannot independently resolve that binding.
                _uuid(row["food_ingredient_id"])
                for key in fields - {"food_ingredient_id"}:
                    _equal_scalar(
                        row[key],
                        expected[group][position - 1][key],
                        key,
                        "PINNED_INGREDIENT_MISMATCH",
                    )
            else:
                require(
                    row["instruction"] == expected[group][position - 1]
                    and row["stage_code"] is None
                    and row["sha256"] == _step_digest(row["instruction"]),
                    "PINNED_STEP_MISMATCH",
                )
    require(
        len({row["food_ingredient_id"] for row in pred["ingredients"]})
        == len(pred["ingredients"]),
        "FOOD_IDENTITY_DUPLICATE",
    )
    require(
        pred["equipment"] == [] and expected["equipment_codes"] == [],
        "EQUIPMENT_UNSUPPORTED",
    )
    steps = [row["instruction"] for row in pred["steps"]]
    require(
        pred["process_sha256"] == PROCESS_SHA256 == _process_digest(steps)
        and pred["steps"][3]["sha256"] == STEP4_SHA256,
        "PROCESS_DIGEST_MISMATCH",
    )
    return vid


def _validate_prepared(prepared, spec, vid):
    _keys(prepared, {"authority", "values", "available", "unknown"})
    authority = prepared["authority"]
    fields = {
        "output_mass_g": "output_mass_g",
        "source_name": "source_name",
        "source_id": "source_recipe_id",
        "source_version": "source_version",
        "source_locator": "source_locator",
        "source_document_sha256": "source_document_sha256",
        "source_data_type": "source_data_type",
        "rights_review_status": "rights_review_status",
        "rights_basis": "rights_basis",
        "review_reference": "review_reference",
    }
    _keys(
        authority,
        set(fields)
        | {
            "recipe_version_id",
            "registry_version",
            "nutrient_set_version",
            "recipe_calculation_version",
            "value_count",
            "value_sha256",
            "created_at",
        },
    )
    for key, source_key in fields.items():
        _equal_scalar(authority[key], spec[source_key], key, "PREPARED_SOURCE_MISMATCH")
    _instant(authority["created_at"])
    require(
        authority["recipe_version_id"] == vid
        and authority["registry_version"] == REGISTRY_VERSION
        and authority["nutrient_set_version"] == NUTRIENT_SET_VERSION
        and authority["recipe_calculation_version"]
        == PREPARED_RECIPE_CALCULATION_VERSION
        and type(authority["value_count"]) is int
        and authority["value_count"] == 1,
        "PREPARED_AUTHORITY_MISMATCH",
    )
    known = dict(spec["expected_available_amounts"])
    _keys(prepared["available"], known, "PREPARED_PARTITION_MISMATCH")
    require(
        prepared["unknown"] == sorted(spec["expected_unknown_codes"]),
        "PREPARED_PARTITION_MISMATCH",
    )
    values = prepared["values"]
    require(type(values) is list and len(values) == 1, "PREPARED_PARTITION_MISMATCH")
    value = values[0]
    _keys(
        value,
        {
            "recipe_version_id",
            "registry_version",
            "nutrient_code",
            "amount",
            "provenance_json",
        },
    )
    expected_provenance = canonical_json(
        {
            "schema_version": "R1F_PREPARED_OUTPUT_VALUE_V1",
            "recipe_code": spec["recipe_code"],
            "source_name": spec["source_name"],
            "source_id": spec["source_recipe_id"],
            "source_version": spec["source_version"],
            "source_locator": spec["source_locator"],
            "source_document_sha256": spec["source_document_sha256"],
            "review_reference": spec["review_reference"],
        }
    )
    require(
        value["recipe_version_id"] == vid
        and value["registry_version"] == REGISTRY_VERSION
        and value["nutrient_code"] == "ENERGY_KCAL"
        and value["provenance_json"] == expected_provenance
        and _decimal(value["amount"]) == _decimal(known["ENERGY_KCAL"])
        and _decimal(prepared["available"]["ENERGY_KCAL"]) == _decimal(value["amount"]),
        "PREPARED_VALUE_MISMATCH",
    )
    require(
        authority["value_sha256"]
        == value_set_digest([{**value, "amount": _decimal(value["amount"])}]),
        "PREPARED_VALUE_DIGEST_MISMATCH",
    )


def validate_candidate_a_receipt(report):
    """Validate a supported sealed predecessor receipt, not its authenticity."""
    _keys(
        report,
        {
            "schema",
            "status",
            "target",
            "recipe_code",
            "publication_spec_git_blob",
            "publication_gate",
            "recipe",
            "predecessor",
            "prepared",
            "tool",
            "receipt_scope",
            "review_decisions",
            "content_schema",
            "content_sha256",
        },
    )
    require(
        report["schema"] == SCHEMA
        and report["content_schema"] == CONTENT_SCHEMA
        and report["status"] == "PREDECESSOR_MATCH"
        and report["recipe_code"] == BUCKWHEAT_RECIPE_CODE
        and report["publication_spec_git_blob"] == PUBLICATION_SPECS_GIT_BLOB_SHA,
        "UNSUPPORTED_RECEIPT",
    )
    require(
        report["publication_gate"] == PUBLICATION_GATE
        and report["review_decisions"] == REVIEW_DECISIONS,
        "RECEIPT_AUTHORITY_UNSUPPORTED",
    )
    target = report["target"]
    _keys(
        target,
        {
            "id",
            "operator_declared_context",
            "observed_at",
            "schema_lineage",
            "recorded_schema_revision",
            "schema_revision",
        },
    )
    require(
        target["schema_revision"] == target["recorded_schema_revision"] == TARGET_SCHEMA
        and target["schema_lineage"] == "known_prefix",
        "UNSUPPORTED_TARGET_SCHEMA",
    )
    require(
        type(target["id"]) is str
        and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", target["id"]),
        "INVALID_TARGET_LABEL",
    )
    _instant(target["observed_at"])
    scopes = {
        "target-snapshot": "OPERATOR_DECLARED_TARGET_SNAPSHOT",
        "disposable-test": "DISPOSABLE_TEST",
    }
    require(
        type(target["operator_declared_context"]) is str
        and scopes.get(target["operator_declared_context"]) == report["receipt_scope"],
        "RECEIPT_SCOPE_MISMATCH",
    )
    _keys(report["tool"], {"receipt_schema", "operator_declared_source_revision"})
    revision = report["tool"]["operator_declared_source_revision"]
    require(
        report["tool"]["receipt_schema"] == SCHEMA
        and (
            revision is None
            or (type(revision) is str and re.fullmatch(r"[0-9a-f]{40}", revision))
        ),
        "INVALID_TOOL_METADATA",
    )
    require(
        report["content_sha256"] == fingerprint(content_projection(report)),
        "CONTENT_DIGEST_MISMATCH",
    )
    _, _, specs = _load_contract()
    pinned = specs["recipes"][BUCKWHEAT_RECIPE_CODE]
    vid = _validate_predecessor(report, pinned)
    _validate_prepared(report["prepared"], pinned["prepared_spec"], vid)


def compare_ordered_instructions(before, after):
    """Pure byte-exact ordered comparison; never infer semantic equivalence."""
    require(len(before) == len(after), "UNSUPPORTED_STEP_STRUCTURE")
    return [
        {
            "path": f"steps/{position}/instruction",
            "position": position,
            "before": old,
            "after": new,
            "before_sha256": _step_digest(old),
            "after_sha256": _step_digest(new),
        }
        for position, (old, new) in enumerate(zip(before, after, strict=True), 1)
        if old != new
    ]


def compare_candidate_a(report, proposal):
    """Adapt only the supported predecessor and review-only Step 4 proposal."""
    validate_candidate_a_receipt(report)
    _keys(
        proposal,
        {
            "schema",
            "mode",
            "recipe_code",
            "base_content_sha256",
            "predecessor_version_id",
            "expected_old_process_sha256",
            "proposed_process_sha256",
            "operations",
        },
        "INVALID_PROPOSAL",
    )
    pred = report["predecessor"]
    require(
        proposal["schema"] == PROPOSAL_SCHEMA
        and proposal["mode"] == "REVIEW_ONLY"
        and proposal["recipe_code"] == report["recipe_code"]
        and proposal["base_content_sha256"] == report["content_sha256"]
        and proposal["predecessor_version_id"] == pred["version"]["id"]
        and proposal["expected_old_process_sha256"] == PROCESS_SHA256,
        "PROPOSAL_BASE_MISMATCH",
    )
    before = [row["instruction"] for row in pred["steps"]]
    after = list(before)
    operations = proposal["operations"]
    require(type(operations) is list and len(operations) <= 1, "UNSUPPORTED_OPERATIONS")
    if operations:
        operation = operations[0]
        _keys(
            operation,
            {
                "op",
                "position",
                "expected_old_instruction",
                "expected_old_step_sha256",
                "proposed_instruction",
                "proposed_step_sha256",
                "evidence_reference",
            },
            "INVALID_OPERATION",
        )
        require(
            operation["op"] == "REPLACE_STEP_INSTRUCTION"
            and type(operation["position"]) is int
            and operation["position"] == 4
            and operation["expected_old_instruction"] == before[3]
            and operation["expected_old_step_sha256"] == STEP4_SHA256,
            "OPERATION_PRECONDITION_MISMATCH",
        )
        require(
            operation["proposed_instruction"] == PROPOSED_STEP
            and operation["proposed_step_sha256"]
            == PROPOSED_STEP_SHA
            == _step_digest(PROPOSED_STEP)
            and operation["evidence_reference"] == EVIDENCE,
            "PROPOSAL_OUTSIDE_REVIEW_WITNESS",
        )
        after[3] = operation["proposed_instruction"]
    after_hash = _process_digest(after)
    require(
        proposal["proposed_process_sha256"] == after_hash
        and after_hash == (PROPOSED_PROCESS_SHA if operations else PROCESS_SHA256),
        "PROPOSED_PROCESS_DIGEST_MISMATCH",
    )
    changes = compare_ordered_instructions(before, after)
    result = {
        "schema": DIFF_SCHEMA,
        "status": "CHANGES_DETECTED" if changes else "NO_CHANGES",
        "mode": "BASE_TO_PROPOSAL",
        "recipe_code": report["recipe_code"],
        "base_content_sha256": report["content_sha256"],
        "proposal_sha256": fingerprint(proposal),
        "predecessor_version_id": pred["version"]["id"],
        "base_process_sha256": PROCESS_SHA256,
        "proposed_process_sha256": after_hash,
        "changes": changes,
        "unchanged_step_positions": [
            i for i in range(1, len(before) + 1) if before[i - 1] == after[i - 1]
        ],
        "unchanged_proposal_groups": ["equipment", "ingredients", "source_reference"],
        "predecessor_nutrition_only": {
            "output_mass_g": report["prepared"]["authority"]["output_mass_g"],
            "available": report["prepared"]["available"],
            "unknown": report["prepared"]["unknown"],
        },
        "technology_equivalence": "NOT_ASSESSED",
        "food_uuid_mapping": "OPERATOR_RECEIPT_ONLY",
        "review_decisions": dict(REVIEW_DECISIONS),
        "publication_gate": PUBLICATION_GATE,
    }
    return {
        **result,
        "comparison_sha256": fingerprint(result),
        "receipt_scope": report["receipt_scope"],
        "operator_metadata": {"target": report["target"], "tool": report["tool"]},
    }
