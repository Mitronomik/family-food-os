"""Verify the frozen scientific fields against the entire approved School2022 recipe lineage."""

from dataclasses import replace

from app.services import school2022_prepared_source as policy
from app.services.food_recipes import (
    TrustedRecipeSeed,
    _fixture_persisted_seed,
    trusted_recipe_seed_matches,
)
from app.services.mr_prepared_mineral_decisions import (
    seed_digest,
    source_metadata_digest,
)
from app.services.pr10_ff_typed_ids import FixtureIdentityError
from app.services.recipe_nutrition_v2_contracts import sealed_prepared_amounts


def is_school_decision(detail, source, amounts):
    if detail.version.change_note.startswith(
        policy.RULE
    ) or source.review_reference.startswith(policy.PACKAGE):
        return True
    is_school = (
        "ru-school2022" in (detail.version.source_name, source.source_name)
        or policy.EDITION_SHA256
        in (detail.version.source_document_sha256, source.source_document_sha256)
        or detail.version.source_recipe_id.startswith("ru-school2022:")
        or detail.recipe.canonical_code.startswith("SCHOOL2022_")
    )
    return is_school and set(amounts) != {"ENERGY_KCAL"}


def matches_school_parent(scope, detail, card, *, historical=False) -> bool:
    editions = (
        policy.HISTORICAL_READABLE_EDITIONS if historical else policy.ACTIVE_EDITIONS
    )
    return policy.EDITION_SHA256 in editions and matches_school_parent_facts(
        scope, detail, card
    )


def matches_school_parent_facts(scope, detail, card) -> bool:
    """Check original recipe and energy receipts independently of permission for new fields."""
    if detail is None:
        return False
    recipe = detail.recipe
    if (
        recipe.canonical_code != card.recipe_code
        or recipe.canonical_name != card.recipe_name
    ):
        return False
    # In seven of the source cards the parent is itself a corrected successor.
    # Check every immutable ancestor and its energy receipt, including the root.
    for pin in reversed(card.lineage):
        if (
            detail is None
            or detail.recipe.id != recipe.id
            or detail.version.version_number != pin.version
        ):
            return False
        version = detail.version
        authority = scope.prepared.get_authority(version.id)
        if (
            authority is None
            or authority.value_sha256 != pin.energy_values_sha256
            or source_metadata_digest(authority) != pin.energy_metadata_sha256
            or authority.source_document_sha256 != policy.EDITION_SHA256
            or authority.output_mass_g != card.output_g
            or sealed_prepared_amounts(scope, detail, authority)
            != {"ENERGY_KCAL": card.energy_kcal}
        ):
            return False
        try:
            if seed_digest(_fixture_persisted_seed(scope, detail)) != pin.seed_sha256:
                return False
        except FixtureIdentityError:
            return False
        if version.created_from_version_id is None:
            return pin.version == 1
        detail = scope.versions.get_detail(version.created_from_version_id)
    return False


def matches_school_successor(
    scope, detail, source, amounts, *, historical, publishing=False
) -> bool:
    """Compare the supplied or persisted candidate against independently pinned original amounts."""
    if publishing and policy.EDITION_SHA256 not in policy.ACTIVE_EDITIONS:
        return False
    try:
        card = policy.school_card_for_recipe(detail.recipe.canonical_code)
    except (OSError, ValueError):
        return False
    version = detail.version
    if (
        card is None
        or card.hold_reason is not None
        or version.version_number != card.parent_version_number + 1
        or version.created_from_version_id is None
        or version.change_note != f"{policy.RULE} {card.review_reference}"
        or source.review_reference != card.review_reference
        or amounts != {"ENERGY_KCAL": card.energy_kcal, **card.admitted_amounts}
        or any(scope.bindings.get(row.id) is not None for row in detail.ingredients)
    ):
        return False
    parent = scope.versions.get_detail(version.created_from_version_id)
    if (
        not matches_school_parent(scope, parent, card, historical=historical)
        or parent.recipe.id != detail.recipe.id
    ):
        return False
    prior = scope.prepared.get_authority(parent.version.id)
    if (
        source_metadata_digest(replace(source, review_reference=prior.review_reference))
        != card.lineage[-1].energy_metadata_sha256
    ):
        return False
    seed = _fixture_persisted_seed(scope, parent)
    return trusted_recipe_seed_matches(
        scope,
        detail,
        TrustedRecipeSeed(
            canonical_code=card.recipe_code,
            canonical_name=card.recipe_name,
            initial_is_active=False,
            version=replace(seed, change_note=version.change_note),
        ),
    )


def sealed_school_successor_matches(scope, predecessor_id, successor_id) -> bool:
    detail = scope.versions.get_detail(successor_id)
    if detail is None or detail.version.created_from_version_id != predecessor_id:
        return False
    authority = scope.prepared.get_authority(successor_id)
    amounts = sealed_prepared_amounts(scope, detail, authority)
    return amounts is not None and matches_school_successor(
        scope, detail, authority, amounts, historical=True
    )
