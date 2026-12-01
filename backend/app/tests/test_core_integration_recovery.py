"""Real catalogue admission blocker and separate synthetic negative control."""

import json

from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.tests.persistence.test_meal_plan_composition_persistence import (
    _compose,
    _setup,
)

from scripts.core_integration_recovery import (
    EXCLUDED,
    build_report,
    database_snapshot,
    probe_admission,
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
    expected = {
        "status": "BLOCKED",
        "reason": "Component ingredient allergen review is incomplete.",
    }
    assert report["admission_empty_caller_map"] == expected
    assert report["admission_explicit_food_code"] == expected
    assert report["shopping_v2"] == "NOT_RUN_SOURCE_ADMISSION_BLOCKED"
    assert report["consumer_activation"] == "NO_GO"
    assert report["assessment_db_unchanged"] is True
    assert report["old_plan_and_current_anchor_preserved"] is True
    assert report["migration_head"] == "0046_evidence_registry_v1"
    rows = [r for part in report["components"] for r in part["ingredients"]]
    assert any(r["code"] == EXCLUDED and r["member_a_intersection"] for r in rows)
    assert not any(r["member_b_intersection"] for r in rows)
    assert all(c["physical_member_portion"] == "NOT_PROVEN" for c in report["components"])
    assert all(c["nutrition"]["required_vector"] != "COMPLETE" for c in report["components"])
    (tmp_path / "report.json").write_text(json.dumps(report, ensure_ascii=False))


def test_synthetic_control_exposes_missing_persisted_exclusion_read(tmp_path):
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
        omitted = probe_admission(engine, draft, {a: frozenset(), b: frozenset()})
        explicit = probe_admission(
            engine, draft, {a: frozenset({"TEST_POTATO"}), b: frozenset()}
        )
        assert omitted["status"] == "INSERT_BOUNDARY_REACHED"
        assert explicit == {
            "status": "BLOCKED",
            "reason": "Member hard food exclusion violated by a component.",
        }
        assert database_snapshot(config.path) == before
    finally:
        engine.dispose()
