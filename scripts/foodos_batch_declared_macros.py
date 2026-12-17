"""Read-only operator report on a disposable DC4 catalogue, with optional FoodOS v8."""

import argparse
import json
from dataclasses import asdict
from decimal import Decimal, localcontext
from pathlib import Path

from app.domain.food_composition import calculation_context
from app.persistence.sqlalchemy_core.isolated_lunch_preview import (
    _LunchReadScope,
    _reader,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    create_recipe_nutrition_v2_service,
)
from app.services.declared_macros import (
    PACKAGE,
    PORTIONS_SHA,
    pinned_json,
)
from app.services.recipe_fic_inputs import PreparedRecipeReader
from app.services.recipe_nutrition_v2 import RecipeNutritionV2UnavailableError

from scripts.foodos_batch_v8 import ARCHIVE, DATABASE, read_v8

LOOKUP_SHA = "13f2f8f08a6c6c1e3a7c46a7deca259eee5552e5282cb6c8b74124d57ba1318b"
CANONICAL = (
    "ENERGY_KCAL",
    "PROTEIN",
    "FAT_TOTAL",
    "CARBOHYDRATE_BY_DIFFERENCE",
    "CARBOHYDRATE_AVAILABLE",
    "FIBER_TOTAL_DIETARY",
)
KINDS = {"Foundation": "foundation_food", "SR Legacy": "sr_legacy_food"}
CURRENT = ("kcal", "protein_g", "fat_g", "carbohydrates_g", "fiber_g")


def _scale(item, grams):
    if (
        item["basis"] != "reported_edible_food"
        or not isinstance(grams, Decimal)
        or not grams.is_finite()
        or grams <= 0
    ):
        raise ValueError("Не подтверждена съедобная масса в граммах.")
    result = {}
    obs = item["observations"]
    for code in ("958" if "958" in obs else "208", "203", "204", "205", "291"):
        if code not in obs:
            continue
        row = obs[code]
        value = row["per_100g"] * grams / 100
        result[code] = dict(
            **row,
            contribution=value if value > 0 else None,
            status="DIAGNOSTIC" if value > 0 else "ZERO_REVIEW",
        )
    return result


def _control(v8):
    """Fixed positive control. A measured edible cooked output, never a recipe match."""
    [route] = [r for r in v8["routes"] if r["id"] == "PATH_FY00476"]
    if (
        route["method"],
        route["input_basis"],
        route["output_basis"],
        route["output"],
        route["yield_factor"],
        route["retention"],
    ) != ("варка", "SOURCE_U", "COOKED", 173424, "0.9", None):
        raise ValueError("Изменились условия контрольного пути.")
    item = v8["items"][route["output"]]
    return dict(
        route=route,
        mode="OUTPUT_REFERENCE_ONLY",
        cooked_edible_g=40,
        release=item["release"],
        values=_scale(item, Decimal(40)),
    )


def _line(scope, row, lookup, v8):
    food = scope.food_ingredients.get(row.food_ingredient_id)
    profile = scope.nutrition_profiles.get_current(food.id)
    decision = lookup[food.canonical_code] if lookup else None
    current = None
    if profile:
        current = dict(
            source=profile.source_name,
            version=profile.source_version,
            source_id=profile.source_id,
            type=profile.source_data_type,
            basis_g=profile.basis_grams,
            per_basis={k: getattr(profile, k) for k in CURRENT},
            net_contributions={
                k: getattr(profile, k) * row.quantity / profile.basis_grams
                if getattr(profile, k) is not None
                else None
                for k in CURRENT
            },
        )
    result = dict(
        position=row.position,
        food=food.canonical_code,
        net_g=row.quantity,
        unit=row.unit.value,
        current=current,
        lookup=decision,
        observations={},
        processed={},
    )
    if not v8:
        return dict(**result, status="NO_V8", processing="NO_V8")
    ids = decision["ids"]
    result["raw_routes"] = [r["id"] for r in v8["routes"] if r["raw"] in ids]
    result["output_routes"] = [r["id"] for r in v8["routes"] if r["output"] in ids]
    result["processing"] = (
        "NO_CONFIRMED_TRANSFORMATION"
        if result["raw_routes"]
        else "NO_ACTIVE_INPUT_ROUTE"
    )
    if not ids:
        return dict(**result, status="NO_CANDIDATE")
    if "type" not in decision:
        return dict(**result, status="CANDIDATE_ONLY")
    item = v8["items"][ids[0]]
    if (
        profile is None
        or profile.food_ingredient_id != food.id
        or not profile.is_current
        or profile.basis_grams != 100
        or profile.source_name != "USDA_FDC"
        or profile.source_id != str(item["fdc"])
        or profile.source_version != decision["version"]
        or profile.source_data_type != decision["type"]
        or item["kind"] != KINDS[decision["type"]]
        or item["basis"] != "reported_edible_food"
    ):
        return dict(**result, status="PROFILE_MISMATCH")
    result["observations"] = _scale(item, row.quantity)
    result["product"] = {k: v for k, v in item.items() if k != "observations"}
    return dict(**result, status="INPUT_LOOKUP_ONLY")


def _coverage(lines, key):
    # Keep FDC methods separate. Even complete inputs are not a cooked observation.
    result = {}
    for code in ("958", "208", "203", "204", "205", "291"):
        known = [
            x[key][code]["contribution"]
            for x in lines
            if code in x[key] and x[key][code]["contribution"] is not None
        ]
        complete = bool(known) and len(known) == len(lines)
        result[code] = dict(
            known=len(known),
            required=len(lines),
            partial_sum=sum(known) if known and not complete else None,
            total=sum(known) if complete else None,
        )
    return result


def _reconcile(portion, lines, v8):
    if not v8:
        reason = "NO_V8"
    elif any(x.hold == "BRANCH_UNRESOLVED" for x in portion.fields):
        reason = "BRANCH_UNRESOLVED"
    elif portion.recipe_code == "HARD_BOILED_EGG":
        reason = "SHELL_INPUT_NOT_NET"
    elif portion.recipe_code == "SAD28_SANDWICH_CHEESE_20_10":
        reason = "UNRESOLVED_ASSEMBLY_COMPONENTS"
    elif any(x["status"] != "INPUT_LOOKUP_ONLY" for x in lines):
        reason = "UNCONFIRMED_INPUTS_AND_PROCESS"
    else:
        reason = "NO_CONFIRMED_TRANSFORMATION"
    # No approved recipe-route assignments or equivalent macro methods in this edition.
    return {f.field: dict(delta=None, reason=f.hold or reason) for f in portion.fields}


def _recipe(scope, reader, detail, lookup, v8):
    version = detail.version
    result = dict(version_id=version.id, version=version.version_number)
    try:
        breakdown = reader.in_scope(scope, detail)
        profile = breakdown.prepared
    except RecipeNutritionV2UnavailableError:
        return dict(**result, status="NO_PREPARED_PROFILE")
    result["canonical"] = {code: profile.per_serving_amount(code) for code in CANONICAL}
    result["known_canonical"] = sum(
        f.amount is not None for f in profile.per_base_serving
    )
    portion = breakdown.declared
    if portion is None:
        return dict(**result, status="VERSION_MISMATCH")
    lines = [_line(scope, row, lookup, v8) for row in detail.ingredients]
    return dict(
        **result,
        status="CHECKED",
        declared=asdict(portion),
        ingredient_inputs=[asdict(item) for item in breakdown.ingredient_inputs],
        inputs=lines,
        input_diagnostics=_coverage(lines, "observations"),
        processed=_coverage(lines, "processed"),
        comparison=_reconcile(portion, lines, v8),
    )


def audit(database, archive=None):
    lookup = v8 = control = None
    with localcontext(calculation_context()):
        if archive is not None:
            lookup = pinned_json(PACKAGE / "foodos.json", LOOKUP_SHA, 54)
            v8 = read_v8(archive, lookup)
            control = _control(v8)
        engine = _reader(database)
        recipes = {}
        try:
            reader = PreparedRecipeReader(create_recipe_nutrition_v2_service(engine))
            if not reader.recipe_codes:
                raise ValueError("Недоступна проверенная выписка порций.")
            with _LunchReadScope(engine) as scope:
                active = {
                    r.canonical_code: r for r in scope.recipes.list_all() if r.is_active
                }
                for code in reader.recipe_codes:
                    detail = (
                        scope.versions.get_current_verified(active[code].id)
                        if code in active
                        else None
                    )
                    recipes[code] = (
                        _recipe(scope, reader, detail, lookup, v8)
                        if detail
                        else dict(status="NOT_CURRENT")
                    )
        finally:
            engine.dispose()
    return dict(
        package=PORTIONS_SHA,
        recipes=recipes,
        foodos=None
        if not v8
        else dict(
            archive=ARCHIVE[1],
            database=DATABASE[1],
            lookup=LOOKUP_SHA,
            active_routes=len(v8["routes"]),
            retention_codes=v8["retained"],
            control=control,
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, type=Path)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    try:
        report = audit(args.database, args.archive)
        output = json.dumps(report, ensure_ascii=False, sort_keys=True, default=str)
    except (ValueError, OSError, ArithmeticError):
        parser.error("Отчёт не выпущен. Проверьте копию каталога и исходные файлы.")
    print(output)


if __name__ == "__main__":
    main()
