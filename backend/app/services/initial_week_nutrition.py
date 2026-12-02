"""Fingerprint the in-scope authorities used for a qualified initial week's canonical Nutrition."""

import hashlib
import json
from dataclasses import asdict
from decimal import Decimal
from uuid import UUID

from app.domain.food_composition import snapshot_digest
from app.domain.recipe_nutrition_v2 import (
    CanonicalPreparedRecipeVersionNutrition,
    CanonicalRecipeVersionNutrition,
)
from app.services.food_composition import load_dag
from app.services.initial_week_qualification import CurrentAdmissionUnavailable


def _fields(record, *keys):
    return {key: getattr(record, key) for key in keys}


def _encode(value):
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, Decimal):
        amount = format(value, "f")
        if value.is_zero():
            return "0"
        return amount.rstrip("0").rstrip(".") if "." in amount else amount
    raise TypeError("Unexpected value in the initial-week Nutrition pin.")


def _prepared_source(version, prepared):
    if prepared is None or (
        prepared.recipe_version_id != version.id
        or prepared.source_name != version.source_name
        or prepared.source_id != version.source_recipe_id
        or prepared.source_version != version.source_version
        or prepared.source_locator != version.source_url
        or prepared.source_document_sha256 != version.source_document_sha256
        or prepared.output_mass_g != version.source_output_g
        or prepared.rights_basis != version.rights_basis
        or prepared.rights_review_status
        not in {"REVIEWED", "BOUNDED_FACTUAL_USE_REVIEWED"}
        or version.rights_review_status.value != "REVIEWED"
    ):
        raise CurrentAdmissionUnavailable(
            "Источник, права или выход готового блюда не совпадают с его рецептурой."
        )
    authority = asdict(prepared)
    # Publication time is not the edition of the source or the sealed values.
    del authority["created_at"]
    return authority


def _composition_source(profile, recipe, catalogue):
    required = {
        r.id: r.food_ingredient_id for r in recipe.ingredients if not r.optional
    }
    if set(required) != {binding.recipe_ingredient_id for binding in profile.bindings}:
        raise CurrentAdmissionUnavailable(
            "Неполные привязки состава для расчёта нутриентов."
        )
    graphs, vectors = {}, {}
    bindings = []
    for binding in sorted(profile.bindings, key=lambda pin: pin.recipe_ingredient_id):
        graph = load_dag(binding.composition_version_id, catalogue.compositions)
        if graph[-1].food_ingredient_id != required[binding.recipe_ingredient_id]:
            raise CurrentAdmissionUnavailable(
                "Версия состава принадлежит другому ингредиенту."
            )
        bindings.append(
            _fields(
                binding,
                "recipe_ingredient_id",
                "composition_version_id",
                "registry_version",
                "nutrient_set_version",
                "composition_calculation_version",
                "recipe_calculation_version",
            )
        )
        for node in graph:
            graphs[str(node.id)] = snapshot_digest(node)
            if node.profile_id is not None and str(node.profile_id) not in vectors:
                vector = catalogue.nutrient_vectors.get(node.profile_id)
                vectors[str(node.profile_id)] = {
                    "source": _fields(
                        vector.profile,
                        "id",
                        "food_ingredient_id",
                        "source_name",
                        "source_id",
                        "source_version",
                        "source_data_type",
                        "basis_grams",
                        "estimated",
                    ),
                    "values": [asdict(v) for v in vector.values],
                    "observations": json.loads(vector.observations_json),
                }
    return {
        "bindings": bindings,
        "compositions": graphs,
        "vectors": vectors,
        "composition_method": profile.composition_calculation_version,
    }


def _recipe_source(recipe, ingredient_facts):
    version = recipe.version
    return {
        "recipe": _fields(
            version,
            "id",
            "recipe_id",
            "version_number",
            "meal_type_code",
            "source_name",
            "source_recipe_id",
            "source_version",
            "source_url",
            "source_document_sha256",
            "verification_status",
            "rights_review_status",
            "rights_basis",
            "base_servings",
            "source_original_servings",
            "source_output_g",
            "source_output_text",
        ),
        "code": recipe.recipe.canonical_code,
        "ingredients": [
            _fields(
                row,
                "id",
                "position",
                "food_ingredient_id",
                "quantity",
                "unit",
                "optional",
                "source_amount_text",
                "normalization_note",
                "prep_note",
            )
            for row in recipe.ingredients
        ],
        "process": [[step.position, step.instruction] for step in recipe.steps],
        "food_identity": [
            [
                row.recipe_ingredient_id,
                row.canonical_code,
                row.default_unit,
                row.membership_complete,
                sorted(row.nested_food_ingredient_ids),
            ]
            for row in sorted(
                ingredient_facts, key=lambda item: item.recipe_ingredient_id
            )
        ],
    }


def nutrition_fingerprint(
    profile, *, recipe, catalogue, ingredient_facts, units
) -> str:
    """Compare published evidence with the exact canonical profile and its pinned source."""
    if profile.recipe_version_id != recipe.version.id:
        raise CurrentAdmissionUnavailable(
            "Нутриентный профиль принадлежит другой версии рецепта."
        )
    prepared = catalogue.prepared.get_authority(profile.recipe_version_id)
    if isinstance(profile, CanonicalPreparedRecipeVersionNutrition):
        authority = _prepared_source(recipe.version, prepared)
    elif isinstance(profile, CanonicalRecipeVersionNutrition) and prepared is None:
        authority = _composition_source(profile, recipe, catalogue)
    else:
        raise CurrentAdmissionUnavailable(
            "Вид нутриентного профиля не совпадает с закреплённым основанием."
        )
    content = {
        "source": _recipe_source(recipe, ingredient_facts),
        "profile": _fields(
            profile,
            "registry_version",
            "nutrient_set_version",
            "recipe_calculation_version",
            "status",
        ),
        "authority": authority,
        "units": dict(units),
        "total": [[item.code, item.amount] for item in profile.required_total],
        "per_serving": [[item.code, item.amount] for item in profile.per_base_serving],
    }
    encoded = json.dumps(
        content,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=_encode,
    ).encode()
    return hashlib.sha256(
        b"FamilyFoodOS.initial-week.nutrition.v2\0" + encoded
    ).hexdigest()
