"""Measure the accepted energy-only week from existing two-process proof receipts."""

import argparse
import json
import os
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from app.db.config import DatabaseConfig
from app.domain.recipe_nutrition_v2 import NUTRIENT_CODES
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_recipe_composition import (
    create_food_recipe_catalogue_service,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    create_recipe_nutrition_v2_service,
)
from app.services.pr10_ff_typed_ids import derive_fixture_uuid

from scripts import pr10_ff_pre_generation_inputs as inputs
from scripts.pr10_ff_proof_evidence import compare_evidence
from scripts.pr10_ff_two_process_proof import INPUT_DIR, checked_inputs

# Owner-accepted normalized outputs, pr10-ff-owner-fixture-acceptance-2026-11-02.md.
ACCEPTED_DIGESTS = {
    "semantic_sha256": "45c8773b6bd51fdb9f69f8c887dc2c66ae8a7674756b4787e72995a6d84df5e2",
    "request_normalized_sha256_v2": "5f812e41de2d3f2b11526503e72a1bc1b1371345b9ea68a64f55e21d7aa27966",
    "provenance_sha256_v2": "6e03e03865ce95bcca5d61d77652b4b1c4af4243bdfca966dae4d88902c0558c",
}


def _uuid4(value, field):
    if not isinstance(value, str) or len(value) != 36:
        raise ValueError(f"Invalid canonical UUIDv4 for {field}")
    parsed = UUID(value)
    if parsed.version != 4 or str(parsed) != value:
        raise ValueError(f"Invalid canonical UUIDv4 for {field}")
    return value


def _check_selection_pins(receipt, members):
    keys = receipt["persisted_fk_witness_v2"]
    request = receipt["actual_request_normalized_v2"]
    order = receipt["uuid_order_witness_v2"]
    household_id = derive_fixture_uuid(
        "HOUSEHOLD", {"household_key": request["household_key"]}
    )
    plan_id = _uuid4(keys["plan_id"], "plan_id")
    if keys["household_id"] != str(household_id):
        raise ValueError("Persisted Household differs from the frozen fixture")

    selections = order["selection_id_by_member_ordinal"]
    if set(selections) != {str(n) for n in members} or len(
        set(selections.values())
    ) != len(members):
        raise ValueError("Incomplete or duplicate per-worker selection identity")
    expected = []
    for member in request["members"]:
        ordinal = member["ordinal"]
        if member != members[ordinal]:
            raise ValueError(
                "Member or selection version differs from frozen planner input"
            )
        expected.append(
            {
                "ordinal": ordinal,
                "member_id": member["member_id"],
                "plan_id": plan_id,
                "selection_id": _uuid4(selections[str(ordinal)], "selection_id"),
            }
        )
    # FK rows carry the selection UUID. Its version is in the accepted normalized
    # member request; the worker links that request to this UUID by ordinal.
    ordered = sorted(expected, key=lambda row: row["member_id"])
    if (
        inputs.canonical_bytes(
            sorted(keys["member_selection_rows"], key=lambda row: row["member_id"])
        )
        != inputs.canonical_bytes(ordered)
        or order["member_request_uuid_order"] != [row["member_id"] for row in ordered]
        or order["member_request_ordinal_order"] != [row["ordinal"] for row in ordered]
    ):
        raise ValueError(
            "Persisted member selections differ from this worker's request"
        )


def energy_rows(receipt, members, candidates):
    foreign_keys = receipt["persisted_fk_witness_v2"]
    _check_selection_pins(receipt, members)
    event_ids = set()
    serving_ids = set()
    shares = {
        (ordinal, slot["weekday"], slot["role"]): Decimal(slot["energy_share"])
        for ordinal, member in members.items()
        for slot in member["opportunities"]
    }
    rows = []
    for event, provenance, saved in zip(
        receipt["semantic_events"],
        receipt["provenance_semantic_v2"],
        foreign_keys["event_rows"],
        strict=True,
    ):
        event_id = _uuid4(saved["event_id"], "event_id")
        if event_id in event_ids:
            raise ValueError("Duplicate persisted event ID")
        event_ids.add(event_id)
        slot = (event["date"], event["position"])
        if (
            slot != (saved["date"], saved["position"])
            or slot != (provenance["date"], provenance["position"])
            or type(saved["position"]) is not int
            or event["source_kind"] != "COOK_RECIPE"
            or event["role"] != provenance["role"]
            or saved["plan_id"] != foreign_keys["plan_id"]
            or saved["recipe_version_id"] != provenance["recipe_version_id"]
        ):
            raise ValueError(f"Persisted event or RecipeVersion differs at {slot}")
        version_id = saved["recipe_version_id"]
        candidate = candidates[version_id]
        energy = Decimal(candidate["kcal_per_base_serving"])
        weekday = date.fromisoformat(event["date"]).isoweekday()
        for serving, pin in zip(event["servings"], saved["serving_rows"], strict=True):
            serving_id = _uuid4(pin["serving_id"], "serving_id")
            if serving_id in serving_ids:
                raise ValueError("Duplicate persisted Serving ID")
            serving_ids.add(serving_id)
            ordinal = serving["member_ordinal"]
            member = members[ordinal]
            if (
                type(pin["ordinal"]) is not int
                or pin["ordinal"] != ordinal
                or pin["member_id"] != member["member_id"]
                or pin["event_id"] != saved["event_id"]
                or pin["portion"] != serving["portion_servings"]
            ):
                raise ValueError(f"Persisted member or Serving differs at {slot}")
            share = shares[ordinal, weekday, event["role"]]
            reference = Decimal(member["reference_energy_kcal"])
            target = reference * share
            portion = Decimal(pin["portion"])
            actual = energy * portion
            rows.append(
                {
                    "date": event["date"],
                    "position": event["position"],
                    "role": event["role"],
                    "member": ordinal,
                    "daily_reference_kcal": reference,
                    "planned_share": share,
                    "recipe_code": candidate["canonical_code"],
                    "recipe_version_id": version_id,
                    "kcal_per_base_serving": energy,
                    "portion_servings": portion,
                    "target_kcal": target,
                    "actual_kcal": actual,
                    "delta_kcal": actual - target,
                }
            )
    return rows


def energy_totals(rows, *dimensions):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[field] for field in dimensions)].append(row)
    totals = []
    for key, group in sorted(groups.items()):
        totals.append(
            {
                **dict(zip(dimensions, key, strict=True)),
                "servings": len(group),
                **{
                    field: sum(row[field] for row in group)
                    for field in ("target_kcal", "actual_kcal", "delta_kcal")
                },
            }
        )
    return totals


def read_profiles(pin, manifest, candidates, selected):
    provider = inputs.load_pinned_publication_manifest(
        INPUT_DIR / "publication-A-PROPOSED.json",
        expected_sha256=pin["raw_artifacts"]["publication_a"]["raw_sha256"],
        expected_source_commit=pin["source_commit"],
        expected_stage_membership=manifest["stages"],
        correction_path=inputs.dc4.CORRECTIONS_PATH,
        expected_correction_sha256=inputs.CORRECTION_SHA256,
        expected_correction_blob_sha1=inputs.CORRECTION_GIT_BLOB,
    )
    profiles = {}
    with TemporaryDirectory(prefix="weekly-quality-source-") as directory:
        config = DatabaseConfig(path=Path(directory) / "source.sqlite")
        inputs.dc4.seed_dc4_a3_russian_step_corrections(config, id_provider=provider)
        engine = create_sqlite_engine(config)
        try:
            recipes = create_food_recipe_catalogue_service(engine)
            nutrition = create_recipe_nutrition_v2_service(engine)
            for version_id in sorted(selected):
                identity = UUID(version_id)
                candidate = candidates[version_id]
                detail = recipes.get_version_detail(identity)
                if detail is None:
                    raise ValueError(f"Missing pinned version {version_id}")
                version = detail.version
                source = {
                    "recipe_version_id": str(version.id),
                    "canonical_code": detail.recipe.canonical_code,
                    "version_number": version.version_number,
                    "source_name": version.source_name,
                    "source_recipe_id": version.source_recipe_id,
                    "source_version": version.source_version,
                    "source_document_sha256": version.source_document_sha256,
                    "verification_status": version.verification_status.value,
                    "rights_review_status": version.rights_review_status.value,
                }
                if any(candidate[key] != value for key, value in source.items()):
                    raise ValueError(f"Regenerated source differs for {version_id}")
                projection = nutrition.neutral_consumption_projection(identity)
                profile = nutrition.prepared_canonical_nutrition(identity)
                amounts = {item.code: item.amount for item in profile.per_base_serving}
                if (
                    not projection.exact_energy_ready
                    or amounts["ENERGY_KCAL"]
                    != Decimal(candidate["kcal_per_base_serving"])
                    or profile.recipe_version_id != identity
                    or set(amounts) != set(NUTRIENT_CODES)
                ):
                    raise ValueError(
                        f"Pinned nutrition profile differs for {version_id}"
                    )
                profiles[version_id] = {
                    **source,
                    "authority": projection.authority_kind.value,
                    "status": profile.status.value,
                    "nutrient_set_version": profile.nutrient_set_version,
                    "per_base_serving": amounts,
                }
        finally:
            engine.dispose()
    return profiles


def measure(proof_dir):
    if os.environ.get("AI_ENABLED") != "false":
        raise ValueError("Run with AI_ENABLED=false")
    pin, manifest, planner = checked_inputs()
    first, second = (
        json.loads((proof_dir / f"process-{index}.json").read_bytes())
        for index in (1, 2)
    )
    comparison = json.loads((proof_dir / "comparison.json").read_bytes())
    findings = compare_evidence(first, second, pin=pin)
    if (
        any(findings[key] != value for key, value in ACCEPTED_DIGESTS.items())
        or any(comparison.get(key) != value for key, value in findings.items())
        or comparison.get("status") != "MATCH_PENDING_INDEPENDENT_REVIEW"
        or comparison.get("two_independent_processes") is not True
        or first["persisted_fk_witness_v2"]["plan_id"]
        == second["persisted_fk_witness_v2"]["plan_id"]
    ):
        raise ValueError("Proof differs from the accepted two-process week")
    members = {member["ordinal"]: member for member in planner["members"]}
    candidates = {c["recipe_version_id"]: c for c in planner["candidate_inputs"]}
    rows = energy_rows(first, members, candidates)
    if rows != energy_rows(second, members, candidates):
        raise ValueError("Persisted member energy differs between processes")
    return {
        "fixture_id": planner["fixture_id"],
        "scope": "TECHNICAL_ENERGY_ONLY",
        "input_sha256": first["input_sha256"],
        **ACCEPTED_DIGESTS,
        "servings": rows,
        "daily_by_member": energy_totals(rows, "date", "member"),
        "weekly_by_member_role": energy_totals(rows, "member", "role"),
        "weekly_by_member": energy_totals(rows, "member"),
        "nutrition_by_version": read_profiles(
            pin, manifest, candidates, {row["recipe_version_id"] for row in rows}
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proof-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = measure(args.proof_dir)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Weekly baseline unavailable: {exc}\n")
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2, default=str))


if __name__ == "__main__":
    main()
