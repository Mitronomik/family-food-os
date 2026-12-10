"""Verify the frozen MR decision at the prepared-value boundary, including historical replay."""

import hashlib
import json
from dataclasses import replace
from decimal import Decimal, localcontext
from pathlib import Path

from app.domain import mr_prepared_mineral_policy as policy
from app.domain.food_composition import calculation_context
from app.domain.nutrient_vector_backfill_v1 import value_set_digest
from app.services.food_recipes import (
    TrustedRecipeSeed,
    _fixture_persisted_seed,
    trusted_recipe_seed_matches,
)
from app.services.pr10_ff_manifest_loader import project_trusted_version_seed
from app.services.pr10_ff_typed_ids import FixtureIdentityError


def source_manifest():
    path = Path(__file__).resolve().parents[3] / policy.MANIFEST
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != policy.MANIFEST_SHA256:
        raise ValueError("Изменился закреплённый набор решений по МР.")
    return json.loads(raw)


def decision_reference(card, record):
    raw = json.dumps(
        {"rule": policy.RULE, "policy_sha256": policy.MANIFEST_SHA256, "card": record},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    return f"{policy.MANIFEST}#cards.{card}@sha256:{hashlib.sha256(raw).hexdigest()}"


def seed_digest(seed):
    # The existing pure serializer covers all source, ingredient and process fields.
    with localcontext(calculation_context()):
        return hashlib.sha256(project_trusted_version_seed(seed)).hexdigest()


def is_mineral_decision(version, reference, amounts):
    mineral_source = (
        version.source_name == "RU_MR_2_4_0162_19"
        or version.source_document_sha256 == policy.EDITION_SHA256
    )
    return (
        version.change_note.startswith(policy.RULE)
        or reference.startswith("data/curation/mr-prepared-minerals-")
        or (mineral_source and not policy.CODES.isdisjoint(amounts))
    )


def source_metadata_digest(source):
    """Stable reviewed metadata; creation timestamp and database UUID are not source facts."""
    fields = (
        "source_name",
        "source_version",
        "source_locator",
        "source_document_sha256",
        "source_data_type",
        "rights_review_status",
        "rights_basis",
        "review_reference",
    )
    record = {k: getattr(source, k) for k in fields}
    record["source_id"] = getattr(source, "source_id", None) or getattr(
        source, "source_recipe_id", None
    )
    with localcontext(calculation_context()):
        record["output_mass_g"] = format(source.output_mass_g.normalize(), "f")
    raw = json.dumps(
        record, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    return hashlib.sha256(raw).hexdigest()


def matches_mineral_decision(scope, detail, source, amounts, *, historical):
    """Ordinary prepared sources keep their contract. MR mineral evidence is exact."""
    version = detail.version
    reference = source.review_reference
    if not is_mineral_decision(version, reference, amounts):
        return True
    allowed = (
        policy.HISTORICAL_READABLE_EDITIONS if historical else policy.ACTIVE_EDITIONS
    )
    if (
        version.source_document_sha256 not in allowed
        or version.source_document_sha256 != policy.EDITION_SHA256
        or version.source_name != "RU_MR_2_4_0162_19"
        or version.version_number != 2
        or version.created_from_version_id is None
    ):
        return False
    try:
        record_map = source_manifest()["cards"]
    except (OSError, ValueError):
        return False
    matches = [
        (card, row)
        for card, row in record_map.items()
        if row["recipe_code"] == detail.recipe.canonical_code
    ]
    if len(matches) != 1:
        return False
    card, record = matches[0]
    if (
        reference != decision_reference(card, record)
        or version.change_note != f"{policy.RULE} {reference}"
    ):
        return False
    expected = {
        code: Decimal(cell["lexeme"].replace(",", "."))
        for code, cell in record["cells"].items()
        if "lexeme" in cell
    }
    if not expected:
        return False
    expected["ENERGY_KCAL"] = Decimal(record["energy_kcal"])
    if (
        amounts != expected
        or version.source_output_g != Decimal(record["output_g"])
        or version.base_servings != 1
    ):
        return False
    predecessor = scope.versions.get_detail(version.created_from_version_id)
    if (
        predecessor is None
        or predecessor.version.version_number != 1
        or predecessor.version.created_from_version_id is not None
        or predecessor.recipe.id != detail.recipe.id
        or any(
            scope.bindings.get(row.id) is not None for row in predecessor.ingredients
        )
    ):
        return False
    old = scope.prepared.get_authority(predecessor.version.id)
    if (
        old is None
        or old.review_reference != record["predecessor_review_reference"]
        or old.value_sha256 != record["predecessor_value_sha256"]
        or old.value_count != 1
        or source_metadata_digest(old) != record["predecessor_metadata_sha256"]
        or source.source_data_type != old.source_data_type
        or source.rights_review_status != old.rights_review_status
        or source.rights_basis != old.rights_basis
        or source.source_name != version.source_name
        or source.source_version != version.source_version
        or source.source_locator != version.source_url
        or source.source_document_sha256 != version.source_document_sha256
        or (
            getattr(source, "source_id", None)
            or getattr(source, "source_recipe_id", None)
        )
        != version.source_recipe_id
        or source.output_mass_g != version.source_output_g
    ):
        return False
    prior_values = scope.prepared.list_values(predecessor.version.id)
    if (
        len(prior_values) != 1
        or prior_values[0].nutrient_code != "ENERGY_KCAL"
        or prior_values[0].amount != expected["ENERGY_KCAL"]
        or value_set_digest(
            tuple(
                {
                    "nutrient_code": v.nutrient_code,
                    "amount": v.amount,
                    "provenance_json": v.provenance_json,
                }
                for v in prior_values
            )
        )
        != old.value_sha256
    ):
        return False
    try:
        parent_seed = _fixture_persisted_seed(scope, predecessor)
        seed_sha = seed_digest(parent_seed)
    except FixtureIdentityError:
        return False
    if seed_sha != record["predecessor_seed_sha256"]:
        return False
    expected_seed = TrustedRecipeSeed(
        canonical_code=record["recipe_code"],
        canonical_name=predecessor.recipe.canonical_name,
        initial_is_active=False,
        version=replace(parent_seed, change_note=version.change_note),
    )
    return trusted_recipe_seed_matches(scope, detail, expected_seed)
