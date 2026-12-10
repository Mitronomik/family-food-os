"""Admission of a pinned MR prepared profile and its immutable mineral predecessor."""

from dataclasses import replace

from app.domain import mr_prepared_portion_policy as policy
from app.domain.nutrient_vector_backfill_v1 import value_set_digest
from app.services.food_recipes import (
    TrustedRecipeSeed,
    _fixture_persisted_seed,
    trusted_recipe_seed_matches,
)
from app.services.mr_prepared_mineral_decisions import (
    is_mineral_decision,
    matches_mineral_decision,
    source_metadata_digest,
)
from app.services.mr_prepared_portion_source import (
    admitted_amounts,
    decision_reference,
    source_manifest,
)
from app.services.pr10_ff_typed_ids import FixtureIdentityError
from app.services.recipe_nutrition_v2_contracts import prepared_value_provenance


def _is_portion_decision(version, source, amounts):
    if version.change_note.startswith(
        policy.RULE
    ) or source.review_reference.startswith("data/curation/mr-prepared-fat-thiamin-"):
        return True
    is_mr = "RU_MR_2_4_0162_19" in (
        version.source_name,
        source.source_name,
    ) or policy.EDITION_SHA256 in (
        version.source_document_sha256,
        source.source_document_sha256,
    )
    return is_mr and not policy.CODES.isdisjoint(amounts)


def is_prepared_mr_decision(version, source, amounts):
    return _is_portion_decision(version, source, amounts) or is_mineral_decision(
        version, source.review_reference, amounts
    )


def matches_prepared_mr_decision(scope, detail, source, amounts, *, historical):
    if not _is_portion_decision(detail.version, source, amounts):
        return matches_mineral_decision(
            scope, detail, source, amounts, historical=historical
        )
    editions = (
        policy.HISTORICAL_READABLE_EDITIONS if historical else policy.ACTIVE_EDITIONS
    )
    return (
        detail.version.source_document_sha256 in editions
        and _matches_portion_lineage(
            scope, detail, source, amounts, historical=historical
        )
    )


def _sealed_amounts(scope, detail, authority):
    if authority is None or authority.recipe_version_id != detail.version.id:
        return None
    if any(scope.bindings.get(row.id) is not None for row in detail.ingredients):
        return None
    values = scope.prepared.list_values(detail.version.id)
    provenance = prepared_value_provenance(
        detail.recipe.canonical_code, authority, authority.source_id
    )
    if len(values) != authority.value_count or any(
        v.recipe_version_id != detail.version.id or v.provenance_json != provenance
        for v in values
    ):
        return None
    rows = tuple(
        {
            "nutrient_code": v.nutrient_code,
            "amount": v.amount,
            "provenance_json": v.provenance_json,
        }
        for v in values
    )
    if value_set_digest(rows) != authority.value_sha256:
        return None
    return {v.nutrient_code: v.amount for v in values}


def _matches_portion_lineage(scope, detail, source, amounts, *, historical):
    version = detail.version
    if (
        version.version_number != 3
        or version.created_from_version_id is None
        or version.source_name != "RU_MR_2_4_0162_19"
        or version.source_document_sha256 != policy.EDITION_SHA256
    ):
        return False

    try:
        records = source_manifest()["cards"]
        selected = [
            (k, r)
            for k, r in records.items()
            if r["recipe_code"] == detail.recipe.canonical_code
        ]
        if len(selected) != 1:
            return False
        card, record = selected[0]
        reference = decision_reference(card)
        additions = admitted_amounts(card)
    except (OSError, ValueError):
        return False
    if (
        source.review_reference != reference
        or version.change_note != f"{policy.RULE} {reference}"
    ):
        return False

    parent = scope.versions.get_detail(version.created_from_version_id)
    if (
        parent is None
        or parent.version.version_number != 2
        or parent.recipe.id != detail.recipe.id
    ):
        return False
    prior = scope.prepared.get_authority(parent.version.id)
    inherited = _sealed_amounts(scope, parent, prior)
    if (
        inherited is None
        or prior.review_reference != record["predecessor_review_reference"]
        or not matches_mineral_decision(
            scope, parent, prior, inherited, historical=historical
        )
        or amounts != inherited | additions
        or source_metadata_digest(
            replace(source, review_reference=prior.review_reference)
        )
        != source_metadata_digest(prior)
    ):
        return False
    try:
        parent_seed = _fixture_persisted_seed(scope, parent)
    except FixtureIdentityError:
        return False
    expected = TrustedRecipeSeed(
        canonical_code=parent.recipe.canonical_code,
        canonical_name=parent.recipe.canonical_name,
        initial_is_active=False,
        version=replace(parent_seed, change_note=version.change_note),
    )
    return trusted_recipe_seed_matches(scope, detail, expected)


def sealed_portion_successor_matches(scope, predecessor_id, successor_id) -> bool:
    """Identify a sealed v3 child while replaying v2, without exposing v3 nutrition."""
    detail = scope.versions.get_detail(successor_id)
    if detail is None or detail.version.created_from_version_id != predecessor_id:
        return False
    authority = scope.prepared.get_authority(successor_id)
    amounts = _sealed_amounts(scope, detail, authority)
    return amounts is not None and _matches_portion_lineage(
        scope, detail, authority, amounts, historical=True
    )
