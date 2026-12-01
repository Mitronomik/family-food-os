"""Exercise diagnostic composition admission on disposable copies of a real-catalogue week."""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import tempfile
from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from app.db.config import DatabaseConfig
from app.db.migrations import expected_migration_ids
from app.domain.food_recipes import RightsReviewStatus, VerificationStatus
from app.domain.meal_compositions import (
    CourseCardinality,
    DraftMealStructureRule,
    MealComponentDraft,
    MealCourseKind,
    MealEventCompositionDraft,
    MemberComponentServingDraft,
    RequiredCourseCoverage,
)
from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import MealPlanStatus, MealSourceKind
from app.domain.planner import PlannerSuccess, generate_week
from app.domain.recipe_nutrition_v2 import RecipeNutritionAuthorityKind
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import (
    SqlAlchemyMealPlanReadScope,
    SqlAlchemyMealPlanUnitOfWork,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2ReadScope,
)
from app.persistence.sqlalchemy_core.shopping_uow import SqlAlchemyShoppingReadScope
from app.seed.dc4_a3_russian_step_corrections import (
    seed_dc4_a3_russian_step_corrections,
)
from app.services.food_composition import load_dag
from app.services.meal_plan_composition_revisions import (
    make_complete_diagnostic_revision,
    persist_diagnostic_composition_revision,
)
from app.services.meal_plan_contracts import (
    MealPlanFoodExclusionConflictError,
    MealPlanIngredientResolutionError,
)
from app.services.meal_plans import MealEventDraft
from app.services.planner import (
    AuthoritativeGenerationRequest,
    GenerationMemberConstraints,
)
from app.services.recipe_nutrition_v2 import RecipeNutritionV2UnavailableError

from scripts.audit_dc4_corpus_readiness_rerun import (
    PLANNER_CONFIG,
    WEEK_START,
    _accept_custom_pattern,
    _add_member,
    _services,
)

SCHEMA = "CORE_INTEGRATION_RECOVERY_V2"
CODES = (
    "MR2019_1_2A_VEGETARIAN_CABBAGE_SOUP",
    "SCHOOL2022_54_2M_BEEF_GOULASH",
)
EXCLUDED = "BEEF_CATEGORY_1_RAW"
CAPTURED = datetime(2026, 12, 1, 10, tzinfo=UTC)


def commit_draft(engine, draft, exclusions):
    with SqlAlchemyMealPlanUnitOfWork(
        engine, enable_internal_composition_writes=True
    ) as scope:
        persist_diagnostic_composition_revision(
            scope,
            draft,
            excluded_food_codes_by_member=exclusions,
            excluded_allergen_codes_by_member={
                member: frozenset() for member in exclusions
            },
        )
        scope.commit()


def database_snapshot(path):
    with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
        return sha256(path.read_bytes()).hexdigest(), tuple(db.iterdump())


def _pin(recipes, code):
    recipe = next(x for x in recipes.list_all() if x.canonical_code == code)
    detail = recipes.get_current_verified(recipe.id)
    assert recipe.is_active and detail is not None
    assert detail.version.verification_status is VerificationStatus.SOURCE_VERIFIED
    assert detail.version.rights_review_status is RightsReviewStatus.REVIEWED
    assert detail.version.source_document_sha256
    return detail


def _nutrition(service, version_id):
    try:
        projection = service.neutral_consumption_projection(version_id)
        kind = projection.authority_kind
        if kind is RecipeNutritionAuthorityKind.PREPARED_OUTPUT_V1:
            canonical = service.prepared_canonical_nutrition(version_id)
        elif kind is RecipeNutritionAuthorityKind.COMPOSITION_V2:
            canonical = service.calculate(version_id)
        else:
            return {
                "authority": kind.value,
                "exact_energy_ready": projection.exact_energy_ready,
                "required_vector": "NOT_PROVEN",
            }
    except RecipeNutritionV2UnavailableError:
        return {"authority": "UNAVAILABLE", "required_vector": "NOT_PROVEN"}
    unknown = [x.code for x in canonical.per_base_serving if x.amount is None]
    energy = canonical.per_serving_amount("ENERGY_KCAL")
    return {
        "authority": kind.value,
        "exact_energy_ready": projection.exact_energy_ready,
        "status": canonical.status.value,
        "energy_kcal_per_base_serving": None if energy is None else str(energy),
        "available": len(canonical.per_base_serving) - len(unknown),
        "unknown_codes": unknown,
        "required_vector": "COMPLETE" if not unknown else "INCOMPLETE",
    }


def _resolved_ids(scope, ingredient):
    """Follow exact recipe-bound composition versions, never guess from names."""
    binding = scope.bindings.get(ingredient.id)
    if binding is None:
        return set(), "NO_RECIPE_COMPOSITION_BINDING"
    graph = load_dag(binding.composition_version_id, scope.compositions)
    assert graph[-1].food_ingredient_id == ingredient.food_ingredient_id
    return {
        version.food_ingredient_id for version in graph
    }, "PINNED_COMPOSITION_GRAPH_READ"


def _draft(prior, target, members, sources, selections):
    rule = DraftMealStructureRule(
        code="CORE_RECOVERY_FIRST_SECOND_V1",
        version=1,
        meal_role=MealRole.LUNCH,
        requirements=(
            CourseCardinality(MealCourseKind.FIRST, 1, 1),
            CourseCardinality(MealCourseKind.SECOND, 1, 1),
        ),
        coverage=RequiredCourseCoverage.PER_PARTICIPANT,
    )
    proposal = MealEventCompositionDraft(
        prior.plan.id,
        target.id,
        tuple(
            MealComponentDraft(target.id, pos, course, detail.version.id)
            for pos, (detail, course) in enumerate(sources, 1)
        ),
        tuple(
            MemberComponentServingDraft(target.id, pos, member.id, Decimal(1))
            for pos in (1, 2)
            for member in members
        ),
    )
    return make_complete_diagnostic_revision(
        prior=prior,
        proposal=proposal,
        rule=rule,
        selection_details={s.selection.id: s for s in selections},
        created_at=CAPTURED,
    )


def _setup(engine):
    planner, plans, homes, recipes, nutrition = _services(engine)
    home = homes.create_household(
        name="Синтетическая семья",
        timezone_name="Europe/Moscow",
        city="Санкт-Петербург",
    )
    members = tuple(_add_member(homes, home.id, i) for i in (1, 2))
    selections = tuple(
        _accept_custom_pattern(plans, home.id, m.id, (MealRole.LUNCH,)) for m in members
    )
    command = AuthoritativeGenerationRequest(
        home.id, WEEK_START, tuple(GenerationMemberConstraints(m.id) for m in members)
    )
    generated, original = planner.generate_authoritative(command)
    assert isinstance(generated, PlannerSuccess) and original is not None
    assert len(original.events) == 7 and len(original.servings) == 14
    first, second = (_pin(recipes, code) for code in CODES)
    target = min(original.events, key=lambda e: (e.local_date, e.position))
    assert {s.member_id for s in original.servings if s.event_id == target.id} == {
        m.id for m in members
    }
    # Preserve the actual Planner week, anchor the exact goulash recipe through
    # a separate normal disposable revision BEFORE preferences are changed.
    manual = []
    for event in original.events:
        portions = {
            s.member_id: s.portion_servings
            for s in original.servings
            if s.event_id == event.id
        }
        manual.append(
            MealEventDraft(
                local_date=event.local_date,
                position=event.position,
                role=event.role,
                source_kind=MealSourceKind.COOK_RECIPE,
                servings=(
                    {mid: Decimal(1) for mid in portions}
                    if event.id == target.id
                    else portions
                ),
                recipe_version_id=(
                    second.version.id
                    if event.id == target.id
                    else event.recipe_version_id
                ),
                source_reference=None,
            )
        )
    anchored = plans.create_plan_revision(
        household_id=home.id,
        week_start=WEEK_START,
        member_selection_ids={
            m.id: s.selection.id for m, s in zip(members, selections, strict=True)
        },
        reference_methodology_selection_ids={
            pin.member_id: pin.reference_methodology_selection_id
            for pin in original.reference_methodology_pins
        },
        events=manual,
        status=original.plan.status,
        config_version="CORE_RECOVERY_ANCHOR_V1",
    )
    assert anchored.plan.supersedes_plan_id == original.plan.id
    anchor = next(
        e
        for e in anchored.events
        if (e.local_date, e.position) == (target.local_date, target.position)
    )
    sources = ((first, MealCourseKind.FIRST), (second, MealCourseKind.SECOND))
    draft = _draft(anchored, anchor, members, sources, selections)
    with SqlAlchemyShoppingReadScope(engine) as read:
        beef = next(
            read.foods.get(row.food_ingredient_id)
            for row in second.ingredients
            if read.foods.get(row.food_ingredient_id).canonical_code == EXCLUDED
        )
    return SimpleNamespace(
        home=home,
        members=members,
        command=command,
        planner=planner,
        homes=homes,
        nutrition=nutrition,
        original=original,
        anchored=anchored,
        draft=draft,
        sources=sources,
        beef=beef,
    )


def _inventory(engine, setup):
    a, b = setup.members
    assert setup.homes.replace_member_excluded_food_ids(
        setup.home.id, a.id, expected=frozenset(), selected=frozenset({setup.beef.id})
    )
    stored = {
        m.id: setup.homes.list_member_excluded_food_ids(setup.home.id, m.id)
        for m in setup.members
    }
    assert stored == {a.id: frozenset({setup.beef.id}), b.id: frozenset()}
    request = setup.planner.compose_authoritative_request(setup.command)
    assert {
        m.member_id: m.excluded_food_ingredient_ids for m in request.members
    } == stored
    regenerated = generate_week(request, PLANNER_CONFIG)
    assert isinstance(regenerated, PlannerSuccess)
    candidates = {c.recipe_version_id: c for c in request.candidates}
    checked = 0
    for event in regenerated.events:
        if a.id in event.participant_member_ids:
            assert (
                setup.beef.id
                not in candidates[event.recipe_version_id].food_ingredient_ids
            )
            checked += 1
    assert checked == 7

    components = []
    composition = setup.draft.compositions[0]
    part_ids = {part.recipe_version_id: part.id for part in composition.components}
    member_labels = {a.id: "A", b.id: "B"}
    with (
        SqlAlchemyShoppingReadScope(engine) as read,
        SqlAlchemyRecipeNutritionV2ReadScope(engine) as composition_read,
    ):
        for detail, course in setup.sources:
            rows = []
            for ingredient in detail.ingredients:
                food = read.foods.get(ingredient.food_ingredient_id)
                assert food is not None
                nested, resolution = _resolved_ids(composition_read, ingredient)
                resolved = nested | {food.id}
                rows.append(
                    {
                        "position": ingredient.position,
                        "code": food.canonical_code,
                        "food_id": str(food.id),
                        "quantity": str(ingredient.quantity),
                        "unit": str(ingredient.unit),
                        "default_unit": str(food.default_unit),
                        "active": food.is_active,
                        "optional": ingredient.optional,
                        "allergens_reviewed": food.allergens_reviewed,
                        "nested_resolution": resolution,
                        "resolved_food_ids": sorted(str(fid) for fid in resolved),
                        "member_a_intersection": bool(resolved & stored[a.id]),
                        "member_b_intersection": bool(resolved & stored[b.id]),
                    }
                )
            components.append(
                {
                    "recipe_code": detail.recipe.canonical_code,
                    "recipe_version_id": str(detail.version.id),
                    "version": detail.version.version_number,
                    "course": course.value,
                    "source_recipe_id": detail.version.source_recipe_id,
                    "source_document_sha256": detail.version.source_document_sha256,
                    "source_status": detail.version.verification_status.value,
                    "rights_status": detail.version.rights_review_status.value,
                    "independent_source_review": "NOT_PERFORMED",
                    "member_scales": {
                        member_labels[serving.member_id]: str(serving.portion_servings)
                        for serving in composition.servings
                        if serving.component_id == part_ids[detail.version.id]
                    },
                    "base_servings": str(detail.version.base_servings),
                    "source_original_servings": str(
                        detail.version.source_original_servings
                    ),
                    "source_output_g": (
                        None
                        if detail.version.source_output_g is None
                        else str(detail.version.source_output_g)
                    ),
                    "role_suitability": "UNKNOWN",
                    "physical_member_portion": "NOT_PROVEN",
                    "nutrition": _nutrition(setup.nutrition, detail.version.id),
                    "ingredients": rows,
                }
            )
        assert (
            read.plans.get_detail(setup.home.id, setup.original.plan.id)
            == setup.original
        )
        assert read.plans.get_current(setup.home.id, WEEK_START) == setup.anchored
        assert read.plans.get_detail(setup.home.id, setup.draft.plan.id) is None

    unreviewed = [
        row["code"]
        for part in components
        for row in part["ingredients"]
        if not row["allergens_reviewed"]
    ]
    return {
        "schema": SCHEMA,
        "scope": "DISPOSABLE_SYNTHETIC_HOUSEHOLD_REAL_CATALOGUE",
        "source_pairing": "MANUAL_CROSS_SOURCE_HYPOTHESIS_NOT_PUBLISHED_MENU",
        "baseline_events": len(setup.original.events),
        "baseline_servings": len(setup.original.servings),
        "draft_events": len(setup.draft.events),
        "draft_component_servings": len(setup.draft.compositions[0].servings),
        "inventory_persisted_exclusions": {"A": [EXCLUDED], "B": []},
        "planner_member_a_checked_events": checked,
        "planner_persisted_exclusion_union": "PASS",
        "unreviewed_ingredient_rows": len(unreviewed),
        "unreviewed_food_codes": sorted(set(unreviewed)),
        "components": components,
        "shopping_v2": "NOT_RUN_SEPARATE_INTEGRATION_STEP",
        "consumer_activation": "NO_GO",
        "prep_safety": "NOT_PROVEN",
    }


def _check_rejection(engine, path, setup, extras, expected_error):
    before = database_snapshot(path)
    try:
        commit_draft(engine, setup.draft, extras)
    except expected_error as error:
        result = {
            "status": "BLOCKED",
            "error_type": type(error).__name__,
            "reason": str(error),
        }
    else:
        raise AssertionError(
            f"Expected {expected_error.__name__}; committed an invalid revision"
        )
    assert database_snapshot(path) == before
    with SqlAlchemyMealPlanReadScope(engine) as scope:
        assert (
            scope.plans.get_detail(setup.home.id, setup.original.plan.id)
            == setup.original
        )
        assert scope.plans.get_current(setup.home.id, WEEK_START) == setup.anchored
        assert scope.plans.get_detail(setup.home.id, setup.draft.plan.id) is None
        assert scope.plans.list_history(setup.home.id, WEEK_START) == [
            setup.original.plan,
            setup.anchored.plan,
        ]
    result["database_unchanged"] = True
    return result


def _check_commit(config, setup, empty):
    engine = create_sqlite_engine(config)
    try:
        homes = create_household_service(engine)
        assert {
            m.id: homes.list_member_excluded_food_ids(setup.home.id, m.id)
            for m in setup.members
        } == empty

        before = Counter(database_snapshot(config.path)[1])
        commit_draft(engine, setup.draft, empty)
        engine.dispose()
        with SqlAlchemyMealPlanReadScope(engine) as scope:
            assert (
                scope.plans.get_detail(setup.home.id, setup.original.plan.id)
                == setup.original
            )
            assert (
                scope.plans.get_detail(setup.home.id, setup.anchored.plan.id)
                == setup.anchored
            )
            saved = scope.plans.get_detail(setup.home.id, setup.draft.plan.id)
            assert saved == setup.draft
            assert saved.plan.status is MealPlanStatus.DRAFT
            assert scope.plans.get_current(setup.home.id, WEEK_START) == saved
            assert scope.plans.list_history(setup.home.id, WEEK_START) == [
                setup.original.plan,
                setup.anchored.plan,
                saved.plan,
            ]
        after = Counter(database_snapshot(config.path)[1])
        assert not before - after  # Every previous row and schema object survives.
        assert all(
            statement.startswith(('INSERT INTO "meal_plan', 'INSERT INTO "servings"'))
            for statement in after - before
        )
        return {
            "status": "COMMITTED",
            "plan_id": str(saved.plan.id),
            "supersedes_plan_id": str(saved.plan.supersedes_plan_id),
            "admission_status": saved.compositions[0].admission_status,
            "rule": saved.compositions[0].rule.code,
            "rule_version": saved.compositions[0].rule.version,
            "stored_exclusions": {"A": [], "B": []},
            "additional_exclusions": {"A": [], "B": []},
            "fresh_readback": "EXACT",
            "nested_completeness": "UNKNOWN",
            "prior_revisions_preserved": True,
            "non_mealplan_data_unchanged": True,
        }
    finally:
        engine.dispose()


def build_report():
    if os.environ.get("AI_ENABLED") != "false":
        raise RuntimeError("Run with AI_ENABLED=false")
    with tempfile.TemporaryDirectory(prefix="core-recovery-") as directory:
        config = DatabaseConfig(path=Path(directory) / "diagnostic.sqlite")
        seed_dc4_a3_russian_step_corrections(config)
        engine = create_sqlite_engine(config)
        try:
            setup = _setup(engine)
            with sqlite3.connect(config.path.as_uri() + "?mode=ro", uri=True) as db:
                applied = {
                    x[0]
                    for x in db.execute("SELECT migration_id FROM schema_migrations")
                }
            assert applied == set(expected_migration_ids())
            # The positive and negative writers see the exact same synthetic
            # Household, immutable predecessor, RecipeVersion pins and draft.
            positive_config = DatabaseConfig(
                path=Path(directory) / "empty-preferences.sqlite"
            )
            with (
                sqlite3.connect(config.path.as_uri() + "?mode=ro", uri=True) as source,
                sqlite3.connect(positive_config.path) as destination,
            ):
                source.backup(destination)
            a, b = setup.members
            empty = {a.id: frozenset(), b.id: frozenset()}
            report = _inventory(engine, setup)
            report["admission_empty_saved_and_additional"] = _check_commit(
                positive_config, setup, empty
            )
            report["admission_saved_beef_empty_additional"] = _check_rejection(
                engine, config.path, setup, empty, MealPlanFoodExclusionConflictError
            )
            report["admission_saved_beef_explicit_code"] = _check_rejection(
                engine,
                config.path,
                setup,
                {**empty, a.id: frozenset({EXCLUDED})},
                MealPlanFoodExclusionConflictError,
            )
            egg = create_food_catalogue_service(engine).get_by_code("EGG")
            assert all(
                str(egg.id) not in row["resolved_food_ids"]
                for part in report["components"]
                for row in part["ingredients"]
            )
            assert setup.homes.replace_member_excluded_food_ids(
                setup.home.id,
                a.id,
                expected=frozenset({setup.beef.id}),
                selected=frozenset({egg.id}),
            )
            report["admission_saved_egg_unresolved"] = _check_rejection(
                engine, config.path, setup, empty, MealPlanIngredientResolutionError
            )
            report["migration_head"] = expected_migration_ids()[-1]
            return report
        finally:
            engine.dispose()


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(build_report(), ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
