"""One held preview snapshot only. Never change active flags or Nutrition facts."""

from uuid import UUID

from app.domain.meal_compositions import MealCourseKind
from app.services.initial_week_recipe_facts import (
    _profile_facts,
    _validate_option_facts,
)
from app.services.meal_plan_composition_admission import (
    _validate_ingredients,
    _validate_recipe,
    _validate_source,
)
from app.services.preview_pair_roles import PAIR_FORMS
from app.services.school2022_corpus_prepared import (
    POTATO_REVIEWED_PIN,
    food_identity_snapshot,
)


def _resolve(foods, node, path, seen):
    """Match every declared path, including an explicit finding for each leaf."""
    if (
        not isinstance(node, dict)
        or set(node) != {"id", "identity", "complete", "children"}
        or node["complete"] is not True
        or not isinstance(node["children"], list)
        or not isinstance(node["id"], str)
    ):
        raise ValueError("Incomplete ingredient finding")
    key = UUID(node["id"])
    if str(key) != node["id"] or key.version != 4 or key in path:
        raise ValueError("Invalid or cyclic ingredient path")
    food = foods.get(key)
    if (
        food is None
        or food.id != key
        or food.is_active is not True
        or foods.get_by_code(food.canonical_code) != food
        or node["identity"] != food_identity_snapshot(food)
        or seen.setdefault(key, node) != node
    ):
        raise ValueError("Ingredient identity or form mismatch")
    children = [
        _resolve(foods, child, path | {key}, seen) for child in node["children"]
    ]
    if len(set(children)) != len(children):
        raise ValueError("Duplicate ingredient path")
    return key


def _read(scope, nutrition, course, record):
    _, code, digest = PAIR_FORMS[course]
    main = course is MealCourseKind.MAIN
    root = scope.recipes.get_by_code(code)
    if root is None or root.is_active is not main:
        raise ValueError("Wrong preview recipe activity")
    detail = scope.versions.get_current_verified(root.id)
    if detail is None or detail.recipe != root:
        raise ValueError("Missing current verified version")
    version = detail.version
    if (
        version.version_number != 1
        or version.recipe_id != root.id
        or version.source_document_sha256 != digest
        or scope.versions.list_for_recipe(root.id) != [version]
        or scope.prepared.get_authority(version.id) is None
        or type(record["version"]) is not int
        or record
        != {
            "recipe_id": str(root.id),
            "version_id": str(version.id),
            "code": code,
            "version": 1,
            "source_sha256": digest,
            "rows": record["rows"],
        }
    ):
        raise ValueError("Wrong recipe, version or prepared source")
    raw = scope.plans.get_diagnostic_recipe_facts({version.id})[version.id]
    if raw.is_active is not main:
        raise ValueError("Inconsistent activity in snapshot")
    if main:
        _validate_recipe(raw)
    else:
        _validate_source(raw)
        _validate_ingredients(raw)
    # Current V2 rechecks the approved manifest, steps, forms and absence of
    # bindings. Keep the original ingredient rows intact in the fingerprint.
    profile = _profile_facts(scope, nutrition, detail, raw)
    rows = record["rows"]
    if (
        profile.locally_complete is not main
        or not isinstance(rows, list)
        or len(rows) != (1 if main else 4)
    ):
        raise ValueError("Unexpected declared-input scope")
    seen = {}
    for local, row in zip(detail.ingredients, rows, strict=True):
        if (
            type(row["position"]) is not int
            or row
            != {
                "row_id": str(local.id),
                "position": local.position,
                "food": row["food"],
            }
            or _resolve(scope.food_ingredients, row["food"], set(), seen)
            != local.food_ingredient_id
            or (main and row["food"]["children"])
        ):
            raise ValueError("Wrong local ingredient row or chicken input")
    return version.id, profile, frozenset(seen)


def verify_pair_facts(scope, nutrition, slot, options, composition):
    """After verify_preview_roles and independent authentication of composition."""
    versions = composition["versions"]
    if (
        composition
        != {"manifest_sha256": POTATO_REVIEWED_PIN.sha256, "versions": versions}
        or not isinstance(versions, dict)
        or set(versions) != {"MAIN", "SIDE"}
        or not options
    ):
        raise ValueError("Wrong composition edition")
    checked = {
        course: _read(scope, nutrition, course, versions[course.value])
        for course in PAIR_FORMS
    }
    for option in options:
        if (option.plan_id, option.event_id) != (slot.plan_id, slot.event_id):
            raise ValueError("Foreign offer")
        for part in option.components:
            version, profile, foods = checked[part.course]
            if (
                part.recipe_version_id != version
                or part.membership_complete is not True
                or part.present_food_ids != foods
            ):
                raise ValueError("Offered ingredient closure mismatch")
            _validate_option_facts(scope, part, profile)
    return {version: (foods, True) for version, _, foods in checked.values()}
