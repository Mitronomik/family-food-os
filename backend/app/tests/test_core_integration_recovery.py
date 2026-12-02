"""Real catalogue admission, persisted preferences and historical #322 bypass regression."""

import json
from decimal import Decimal

import pytest
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.services.meal_plan_contracts import MealPlanFoodExclusionConflictError
from app.tests.persistence.test_meal_plan_composition_persistence import (
    _compose,
    _setup,
)

from scripts.core_integration_recovery import (
    CODES,
    EXCLUDED,
    build_report,
    commit_draft,
    database_snapshot,
)


def test_real_catalogue_core_recovery(monkeypatch, tmp_path):
    monkeypatch.setenv("AI_ENABLED", "false")
    report = build_report()
    assert report["baseline_events"] == report["draft_events"] == 7
    assert report["baseline_servings"] == 14
    assert report["draft_component_servings"] == 4
    assert report["planner_persisted_exclusion_union"] == "PASS"
    assert report["planner_member_a_checked_events"] == 7
    assert report["unreviewed_ingredient_rows"] == 14
    assert len(report["unreviewed_food_codes"]) == 12
    admitted = report["admission_empty_saved_and_additional"]
    assert admitted["status"] == "COMMITTED"
    assert admitted["fresh_readback"] == "EXACT"
    assert admitted["nested_completeness"] == "UNKNOWN"
    assert admitted["admission_status"] == "DIAGNOSTIC_ONLY"
    assert admitted["non_mealplan_data_unchanged"] is True
    assert admitted["prior_revisions_preserved"] is True
    for key in (
        "admission_saved_beef_empty_additional",
        "admission_saved_beef_explicit_code",
    ):
        denied = report[key]
        assert denied["status"] == "BLOCKED"
        assert denied["error_type"] == "MealPlanFoodExclusionConflictError"
        assert denied["database_unchanged"] is True
    unresolved = report["admission_saved_egg_unresolved"]
    assert unresolved["status"] == "BLOCKED"
    assert unresolved["error_type"] == "MealPlanIngredientResolutionError"
    assert unresolved["database_unchanged"] is True
    assert report["shopping_v2"] == "NOT_RUN_SEPARATE_INTEGRATION_STEP"
    assert report["consumer_activation"] == "NO_GO"
    assert report["migration_head"] == "0047_meal_plan_initial_admission_receipts"
    rows = [r for part in report["components"] for r in part["ingredients"]]
    assert any(r["code"] == EXCLUDED and r["member_a_intersection"] for r in rows)
    assert not any(r["member_b_intersection"] for r in rows)
    assert all(r["nested_resolution"] == "NO_RECIPE_COMPOSITION_BINDING" for r in rows)
    assert tuple(c["recipe_code"] for c in report["components"]) == CODES
    assert [c["course"] for c in report["components"]] == ["FIRST", "SECOND"]
    for component in report["components"]:
        assert component["version"] == 1
        assert component["source_status"] == "SOURCE_VERIFIED"
        assert component["rights_status"] == "REVIEWED"
        assert component["source_document_sha256"]
        assert {k: Decimal(v) for k, v in component["member_scales"].items()} == {
            "A": Decimal(1),
            "B": Decimal(1),
        }
        assert component["physical_member_portion"] == "NOT_PROVEN"
        assert component["role_suitability"] == "UNKNOWN"
        assert component["nutrition"]["required_vector"] == "INCOMPLETE"
        assert component["nutrition"]["available"] == 1
    assert [
        Decimal(c["nutrition"]["energy_kcal_per_base_serving"])
        for c in report["components"]
    ] == [Decimal(112), Decimal("185.6")]
    (tmp_path / "report.json").write_text(json.dumps(report, ensure_ascii=False))


def test_synthetic_control_empty_caller_cannot_bypass_persisted_exclusion(tmp_path):
    # Existing reviewed test fixture, NOT a real recipe/source or new flag edit.
    config, engine, home, people, prior, recipes, selections = _setup(
        tmp_path, members=2
    )
    try:
        draft = _compose(prior, people, recipes, selections)
        food = create_food_catalogue_service(engine).get_by_code("TEST_POTATO")
        homes = create_household_service(engine)
        a, b = (p.id for p in people)
        assert homes.replace_member_excluded_food_ids(
            home.id, a, expected=frozenset(), selected=frozenset({food.id})
        )
        assert homes.list_member_excluded_food_ids(home.id, a) == frozenset({food.id})
        assert homes.list_member_excluded_food_ids(home.id, b) == frozenset()
        before = database_snapshot(config.path)
        for extras in (frozenset(), frozenset({"TEST_POTATO"})):
            with pytest.raises(MealPlanFoodExclusionConflictError):
                commit_draft(engine, draft, {a: extras, b: frozenset()})
        assert database_snapshot(config.path) == before
    finally:
        engine.dispose()
