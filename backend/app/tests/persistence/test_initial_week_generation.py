"""A fresh, source-backed technical week; all applicability grants are artificial."""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing, contextmanager
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from app.db.config import DatabaseConfig
from app.domain.composite_lunch_selection import LunchSelectionStatus
from app.domain.initial_admission_projection import (
    assignment_rows,
    member_snapshot_digest,
)
from app.domain.initial_admission_receipt import assignment_scope_digest
from app.domain.meal_patterns import MealRole
from app.domain.nutrition_targets import calculate_member_reference_target
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2ReadScope,
)
from app.persistence.sqlalchemy_core.reference_methodology_composition import (
    create_reference_methodology_service,
)
from app.seed.dc4_a3_russian_step_corrections import (
    seed_dc4_a3_russian_step_corrections,
)
from app.services.composite_lunch_selection import _nutrient_units
from app.services.initial_admission_history import InitialAdmissionHistoryInvalid
from app.services.initial_composite_week import InitialSlotUnavailable
from app.services.initial_week_nutrition import nutrition_fingerprint
from app.services.initial_week_qualification import (
    CurrentAdmissionUnavailable,
)
from app.services.meal_plan_contracts import (
    MealPlanIngredientResolutionError,
    MealPlanPersistenceConflictError,
)
from app.services.meal_plans import pin_member_reference
from app.services.reference_methodology import BASELINE_NUTRITION_CONFIG_VERSION
from app.tests.initial_week_qualification import (
    CHICKEN,
    GOULASH,
    SYNTHETIC_COMPLETE_FOODS,
    TechnicalEpoch,
    TechnicalWeekSource,
    issue_grants,
)
from sqlalchemy import event as sql_event

from scripts.audit_dc4_corpus_readiness_rerun import (
    _accept_custom_pattern,
    _add_member,
    _services,
)
from scripts.core_integration_recovery import _pin

WEEK = date(2027, 1, 4)


@dataclass(frozen=True)
class Seed:
    db: Path
    archive: Path
    household: UUID
    members: tuple
    versions: dict
    beef: UUID


@pytest.fixture(scope="module")
def seed(tmp_path_factory):
    directory = tmp_path_factory.mktemp("issued-initial-week")
    db = directory / "seed.sqlite"
    config = DatabaseConfig(path=db)
    seed_dc4_a3_russian_step_corrections(config)
    engine = create_sqlite_engine(config)
    try:
        _, plans, homes, catalogue, nutrition = _services(engine)
        home = homes.create_household(
            name="Техническая семья", timezone_name="Europe/Moscow", city="Москва"
        )
        members = tuple(_add_member(homes, home.id, n) for n in (1, 2))
        beef = (
            create_food_catalogue_service(engine).get_by_code("BEEF_CATEGORY_1_RAW").id
        )
        assert homes.replace_member_excluded_food_ids(
            home.id, members[0].id, expected=frozenset(), selected=frozenset({beef})
        )
        references = create_reference_methodology_service(engine)
        subjects = {}
        for m in members:
            pattern = _accept_custom_pattern(plans, home.id, m.id, (MealRole.LUNCH,))
            method = references.accept_member_selection(
                household_id=home.id,
                member_id=m.id,
                acceptance_request_id=uuid4(),
                expected_current_selection_id=None,
                nutrition_config_version=BASELINE_NUTRITION_CONFIG_VERSION,
                group_reference_methodology_version=None,
            )
            target = calculate_member_reference_target(m, as_of_date=WEEK)
            share = pattern.opportunities_for_weekday(1)[0].energy_share
            subjects[str(m.id)] = {
                "meal_kcal": str(target.reference_energy_kcal * share),
                "profile_digest": member_snapshot_digest(
                    pin_member_reference(uuid4(), m, method)
                ),
                "selection": str(pattern.selection.id),
                "method": str(method.id),
            }
        records = {}
        for code, course, synthetic_mass, batch in (
            (CHICKEN, "MAIN", "75", ["2"]),
            (GOULASH, "SECOND", "100", ["1"]),
        ):
            detail = _pin(catalogue, code)
            version = detail.version
            with SqlAlchemyMealPlanReadScope(engine) as scope:
                rows = scope.plans.get_diagnostic_recipe_facts({version.id})[
                    version.id
                ].ingredients
            with SqlAlchemyRecipeNutritionV2ReadScope(engine) as nutrition_scope:
                profile = nutrition.prepared_canonical_nutrition_in_scope(
                    nutrition_scope, version.id
                )
                nutrition_pin = nutrition_fingerprint(
                    profile,
                    recipe=detail,
                    catalogue=nutrition_scope,
                    ingredient_facts=rows,
                    units=_nutrient_units(
                        nutrition_scope.nutrient_registry, profile.registry_version
                    ),
                )
            assert rows and not any(r.optional for r in rows)
            foods = {
                food
                for r in rows
                for food in (r.food_ingredient_id, *r.nested_food_ingredient_ids)
            }
            # Material issued by the fixture, independent of observed rows.
            # Cross-check the catalogue, never upgrade its own completeness flag.
            certified = {
                create_food_catalogue_service(engine).get_by_code(c).id
                for c in SYNTHETIC_COMPLETE_FOODS[code]
            }
            assert foods == certified
            records[code] = {
                "version": str(version.id),
                "source_pin": version.source_document_sha256,
                "course": course,
                "foods": sorted(map(str, certified)),
                "synthetic_complete_codes": SYNTHETIC_COMPLETE_FOODS[code],
                "synthetic_composition_complete": True,
                "source_output_g": str(version.source_output_g),
                "catalogue_membership_complete": all(
                    r.membership_complete for r in rows
                ),
                "kcal": str(profile.per_serving_amount("ENERGY_KCAL")),
                "nutrition_pin": nutrition_pin,
                "nutrients": [
                    [r.code, None if r.amount is None else str(r.amount)]
                    for r in profile.per_base_serving
                ],
                "synthetic_mass_g": synthetic_mass,
                "synthetic_batch_factors": batch,
            }
        assert (
            records[CHICKEN]["catalogue_membership_complete"]
            and str(beef) not in records[CHICKEN]["foods"]
        )
        assert (
            not records[GOULASH]["catalogue_membership_complete"]
            and str(beef) in records[GOULASH]["foods"]
        )
        issue_grants(directory, home.id, WEEK, subjects, records)
        with SqlAlchemyMealPlanReadScope(engine) as initial:
            assert initial.plans.get_current(home.id, WEEK) is None
        return Seed(
            db,
            directory,
            home.id,
            tuple(m.id for m in members),
            {code: r["version"] for code, r in records.items()},
            beef,
        )
    finally:
        engine.dispose()


@contextmanager
def _fresh_db(path, seed):
    with (
        closing(sqlite3.connect(seed.db.as_uri() + "?mode=ro", uri=True)) as src,
        closing(sqlite3.connect(path)) as dest,
    ):
        src.backup(dest)
    engine = create_sqlite_engine(DatabaseConfig(path=path))
    try:
        yield engine
    finally:
        engine.dispose()


def _generate(engine, source, seed, *, extras=None):
    from app.persistence.sqlalchemy_core.initial_week import (
        create_initial_composite_week_service,
    )

    service = create_initial_composite_week_service(engine, source)
    return service.generate(
        household_id=seed.household,
        week_start=WEEK,
        additional_exclusions=(
            {m: frozenset() for m in seed.members} if extras is None else extras
        ),
    )


def _receipt(engine, source, household, plan_id):
    with SqlAlchemyMealPlanReadScope(engine, initial_admission_archive=source) as scope:
        return scope.plans.get_initial_admission_receipt(household, plan_id)


def _assert_fresh_graph(saved, seed):
    assert saved.plan.revision_number == 1 and saved.plan.supersedes_plan_id is None
    assert len(saved.events) == 7 and len(saved.compositions) == 1
    assert len(saved.servings) == 12 and len(saved.reference_methodology_pins) == 2
    monday = [r for r in assignment_rows(saved) if r["day"] == WEEK.isoformat()]
    first, second = map(str, seed.members)
    assert {(r["member_id"], r["recipe_version_id"]) for r in monday} == {
        (first, seed.versions[CHICKEN]),
        (second, seed.versions[CHICKEN]),
        (second, seed.versions[GOULASH]),
    }
    assert len(monday) == 3 and all(
        r["portion"] == "1.000000" for r in assignment_rows(saved)
    )
    for row in assignment_rows(saved):
        if row["day"] != WEEK.isoformat():
            assert (
                row["source_kind"] == "COOK_RECIPE"
                and row["recipe_version_id"] == seed.versions[CHICKEN]
            )


def test_fresh_week_edition_replay_and_conflict(seed, tmp_path):
    source = TechnicalWeekSource(seed.archive)
    other_edition = TechnicalWeekSource(seed.archive, "2")
    path = tmp_path / "week.sqlite"
    with _fresh_db(path, seed) as engine:
        saved = _generate(engine, source, seed)
        _assert_fresh_graph(saved, seed)
        receipt = _receipt(engine, source, seed.household, saved.plan.id)
        assert receipt is not None
        assert _generate(engine, source, seed) == saved
        with pytest.raises(MealPlanPersistenceConflictError):
            _generate(engine, other_edition, seed)
        assert _receipt(engine, other_edition, seed.household, saved.plan.id) == receipt
        with SqlAlchemyMealPlanReadScope(
            engine, initial_admission_archive=source
        ) as scope:
            assert scope.plans.list_history(seed.household, WEEK) == [saved.plan]

    # Reconstruct the authorized read from disk in a fresh Python process.
    root = Path(__file__).resolve().parents[4]
    program = """
import sys
from pathlib import Path
from uuid import UUID
from app.db.config import DatabaseConfig
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope
from app.tests.initial_week_qualification import TechnicalWeekSource
engine = create_sqlite_engine(DatabaseConfig(path=Path(sys.argv[1])))
with SqlAlchemyMealPlanReadScope(engine, initial_admission_archive=TechnicalWeekSource(sys.argv[2], '2')) as scope:
    receipt = scope.plans.get_initial_admission_receipt(UUID(sys.argv[3]), UUID(sys.argv[4]))
    assert receipt.payload_sha256 == sys.argv[5]
engine.dispose()
"""
    subprocess.run(
        [
            sys.executable,
            "-c",
            program,
            str(path),
            str(seed.archive),
            str(seed.household),
            str(saved.plan.id),
            receipt.payload_sha256,
        ],
        cwd=root,
        env={
            **os.environ,
            "PYTHONPATH": os.pathsep.join((str(root / "backend"), str(root))),
        },
        check=True,
    )

    # Same graph on a separately empty DB, different preissued qualification.
    with _fresh_db(tmp_path / "edition2.sqlite", seed) as engine:
        second = _generate(engine, other_edition, seed)
        _assert_fresh_graph(second, seed)
        revised = _receipt(engine, other_edition, seed.household, second.plan.id)
        assert revised.result_digest == receipt.result_digest
        assert revised.input_digest != receipt.input_digest
        assert revised.payload_sha256 != receipt.payload_sha256


def test_rejected_assigned_beef_keeps_first_week_empty(seed, tmp_path):
    with _fresh_db(tmp_path / "blocked.sqlite", seed) as engine:
        extras = {m: frozenset({seed.beef}) for m in seed.members}
        with pytest.raises(MealPlanPersistenceConflictError):
            _generate(engine, TechnicalWeekSource(seed.archive), seed, extras=extras)
        with SqlAlchemyMealPlanReadScope(engine) as scope:
            assert scope.plans.get_current(seed.household, WEEK) is None


def test_withdrawn_test_grant_keeps_first_week_empty(seed, tmp_path):
    archive = tmp_path / "changed"
    archive.mkdir()
    original = seed.archive / "edition-1.json"
    changed = json.loads(original.read_bytes())
    # Withdraw the actual portion grant before Planner starts. Its axis name
    # and all other valid grants still exist.
    changed["PORTION"]["granted"] = False
    (archive / "edition-1.json").write_text(json.dumps(changed), encoding="utf-8")
    shutil.copyfile(seed.archive / "edition-2.json", archive / "edition-2.json")
    with _fresh_db(tmp_path / "withdrawn.sqlite", seed) as engine:
        with pytest.raises(MealPlanPersistenceConflictError):
            _generate(engine, TechnicalWeekSource(archive), seed)
        with SqlAlchemyMealPlanReadScope(engine) as scope:
            assert not scope.plans.list_history(seed.household, WEEK)


@pytest.mark.parametrize("offset", [0, 1], ids=["composed", "standalone"])
def test_selected_role_grant_cannot_be_substituted_after_ranking(
    seed, tmp_path, monkeypatch, offset
):
    # The geometry and source rows of editions A/1 and A/2 coincide. Present
    # A/1 for selection on one slot, then return valid A/2 decisions for it.
    first, second = (TechnicalWeekSource(seed.archive, rev) for rev in ("1", "2"))
    with (
        first.hold_current(seed.household, WEEK) as a,
        second.hold_current(seed.household, WEEK) as b,
    ):
        role_a, role_b = (epoch.material("ROLE_COMPATIBILITY") for epoch in (a, b))
        assert role_a.id == role_b.id and role_a.content == role_b.content
        assert role_a.revision != role_b.revision
        assert a.material("evidence").content == b.material("evidence").content
    original = TechnicalEpoch.options_for_slot

    def switched(epoch, slot):
        if slot.day == WEEK + timedelta(days=offset):
            with first.hold_current(seed.household, WEEK) as selected:
                return original(selected, slot)
        return original(epoch, slot)

    monkeypatch.setattr(TechnicalEpoch, "options_for_slot", switched)
    with _fresh_db(tmp_path / "substituted.sqlite", seed) as engine:
        with pytest.raises(MealPlanPersistenceConflictError):
            _generate(engine, second, seed)
        with SqlAlchemyMealPlanReadScope(engine) as scope:
            assert scope.plans.get_current(seed.household, WEEK) is None


def test_synthetic_composition_grant_preserves_local_nested_exclusion_guard(
    seed, tmp_path
):
    with _fresh_db(tmp_path / "unknown-nested.sqlite", seed) as engine:
        source = TechnicalWeekSource(seed.archive)
        potato = create_food_catalogue_service(engine).get_by_code("POTATO").id
        with source.hold_current(seed.household, WEEK) as epoch:
            candidate = epoch.recipes[GOULASH]
            assert (
                candidate["synthetic_composition_complete"]
                and str(potato) not in candidate["foods"]
            )
            assert not candidate["catalogue_membership_complete"]
        extras = {seed.members[0]: frozenset(), seed.members[1]: frozenset({potato})}
        with pytest.raises(MealPlanIngredientResolutionError):
            _generate(engine, source, seed, extras=extras)
        with SqlAlchemyMealPlanReadScope(engine) as scope:
            assert scope.plans.get_current(seed.household, WEEK) is None


def _assert_empty_plan_and_shopping(path):
    tables = (
        "meal_plans",
        "meal_plan_events",
        "meal_plan_member_selections",
        "meal_plan_member_reference_methodology_pins",
        "servings",
        "meal_plan_event_compositions",
        "meal_plan_event_components",
        "meal_plan_component_servings",
        "meal_plan_initial_admission_receipts",
        "shopping_lists",
        "shopping_list_items",
        "shopping_unresolved_obligations",
    )
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        for table in tables:
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0, table


@pytest.mark.parametrize("covered_days", [1, 6])
def test_partial_lunch_coverage_identifies_first_gap_without_partial_write(
    seed, tmp_path, monkeypatch, covered_days
):
    source = TechnicalWeekSource(seed.archive)
    path = tmp_path / "partial.sqlite"
    original = TechnicalEpoch.options_for_slot
    visited = []
    gap = WEEK + timedelta(days=covered_days)

    def limited(epoch, slot):
        visited.append(slot.day)
        return original(epoch, slot) if slot.day < gap else ()

    with _fresh_db(path, seed) as engine:
        with monkeypatch.context() as patch:
            patch.setattr(TechnicalEpoch, "options_for_slot", limited)
            with pytest.raises(InitialSlotUnavailable) as failure:
                _generate(engine, source, seed)
        assert visited == [WEEK + timedelta(days=i) for i in range(covered_days + 1)]
        error = failure.value
        assert (error.day, error.position) == (gap, 1)
        assert error.status is LunchSelectionStatus.MISSING_EVIDENCE
        assert error.reasons == ("NO_QUALIFIED_STRUCTURE",)
        assert str(error) == (
            f"{gap:%d.%m.%Y}, приём пищи №1. "
            "Источник не предоставил ни одного подтверждённого варианта."
        )
        _assert_empty_plan_and_shopping(path)
        saved = _generate(engine, source, seed)
        _assert_fresh_graph(saved, seed)
        assert _generate(engine, source, seed) == saved


@pytest.mark.parametrize(
    ("second_role", "occurrence", "status", "reason", "message"),
    [
        (
            MealRole.LUNCH,
            2,
            LunchSelectionStatus.MISSING_EVIDENCE,
            "NO_QUALIFIED_STRUCTURE",
            "Источник не предоставил ни одного подтверждённого варианта.",
        ),
        (
            MealRole.SNACK,
            1,
            LunchSelectionStatus.UNSUPPORTED_ROLE,
            "LUNCH_ONLY",
            "Этот вид приёма пищи пока не поддерживается.",
        ),
    ],
)
def test_second_slot_reports_daily_position_not_role_occurrence(
    seed, tmp_path, monkeypatch, second_role, occurrence, status, reason, message
):
    path = tmp_path / "second-slot.sqlite"
    source = TechnicalWeekSource(seed.archive)
    original = TechnicalEpoch.options_for_slot
    visited = []

    def observe(epoch, slot):
        visited.append((slot.day, slot.position, slot.role, slot.occurrence))
        return original(epoch, slot)

    with _fresh_db(path, seed) as engine:
        _, plans, _, _, _ = _services(engine)
        for member in seed.members:
            _accept_custom_pattern(
                plans, seed.household, member, (MealRole.LUNCH, second_role)
            )
        monkeypatch.setattr(TechnicalEpoch, "options_for_slot", observe)
        with pytest.raises(InitialSlotUnavailable) as failure:
            _generate(engine, source, seed)
        assert visited == [
            (WEEK, 1, MealRole.LUNCH, 1),
            (WEEK, 2, second_role, occurrence),
        ]
        error = failure.value
        assert (error.day, error.position) == (WEEK, 2)
        assert error.status is status
        assert error.reasons == (reason,)
        assert str(error) == f"{WEEK:%d.%m.%Y}, приём пищи №2. {message}"
        _assert_empty_plan_and_shopping(path)


def test_archived_portion_must_cover_even_the_last_standalone_recipient(
    seed, tmp_path, monkeypatch
):
    source = TechnicalWeekSource(seed.archive)
    original = source.restore_qualification
    path = tmp_path / "partial-archive.sqlite"

    def incomplete(home, week, policy, candidates, decision, context, assignments):
        grant = original(home, week, policy, candidates, decision, context, assignments)
        if decision.id != "PORTION":
            return grant
        (omitted,) = (
            assignment_scope_digest(row)
            for row in assignments
            if row["day"] == (WEEK + timedelta(days=6)).isoformat()
            and row["member_id"] == str(seed.members[1])
            and row["source_kind"] == "COOK_RECIPE"
        )
        assert omitted in grant.applicable_assignments
        return replace(
            grant, applicable_assignments=grant.applicable_assignments - {omitted}
        )

    monkeypatch.setattr(source, "restore_qualification", incomplete)
    with _fresh_db(path, seed) as engine:
        with pytest.raises(InitialAdmissionHistoryInvalid, match="Архивное решение"):
            _generate(engine, source, seed)
        _assert_empty_plan_and_shopping(path)


def test_default_factory_without_current_authority_keeps_plan_and_shopping_empty(
    seed, tmp_path
):
    from app.persistence.sqlalchemy_core.initial_week import (
        create_initial_composite_week_service,
    )

    path = tmp_path / "without-source.sqlite"
    with _fresh_db(path, seed) as engine:
        with pytest.raises(CurrentAdmissionUnavailable):
            create_initial_composite_week_service(engine).generate(
                household_id=seed.household, week_start=WEEK
            )
        _assert_empty_plan_and_shopping(path)


@pytest.mark.parametrize("first_composed", [True, False], ids=["composed", "ordinary"])
@pytest.mark.parametrize("selected", [True, False], ids=["selected", "omitted"])
def test_source_cannot_resolve_optional_recipe_row(
    seed, tmp_path, first_composed, selected
):
    # Inject a catalogue fault only in this test's disposable copy. The external
    # source knows the exact extra egg UUID and explicitly claims a selection.
    path = tmp_path / "optional.sqlite"
    archive = tmp_path / "optional-source"
    archive.mkdir()
    with _fresh_db(path, seed) as engine:
        code = GOULASH
        version = UUID(seed.versions[code])
        egg = create_food_catalogue_service(engine).get_by_code("EGG").id
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(
                "INSERT INTO food_recipe_ingredients (id,recipe_version_id,food_ingredient_id,"
                "position,quantity,unit,source_amount_text,optional,created_at) "
                "SELECT ?, ?, ?, max(position)+1, '1','g','1 г', 1,CURRENT_TIMESTAMP "
                "FROM food_recipe_ingredients WHERE recipe_version_id=?",
                (uuid4().hex, version.hex, egg.hex, version.hex),
            )
        with TechnicalWeekSource(seed.archive).hold_current(
            seed.household, WEEK
        ) as original:
            candidates = original.recipes
            if not first_composed:
                # The R1-F chicken card has a stricter one-row guard. Use an
                # ordinary goulash for this control to exercise general optional-row admission.
                _, _, households, _, _ = _services(engine)
                assert households.replace_member_excluded_food_ids(
                    seed.household,
                    seed.members[0],
                    expected=frozenset({seed.beef}),
                    selected=frozenset(),
                )
                candidates[GOULASH].update(course="MAIN", synthetic_batch_factors=["2"])
                candidates[CHICKEN].update(
                    course="SECOND", synthetic_batch_factors=["1"]
                )
            candidates[code]["synthetic_optional_selected"] = {str(egg): selected}
            if selected:
                candidates[code]["foods"].append(str(egg))
            issue_grants(
                archive,
                seed.household,
                WEEK,
                original.scope["subjects"],
                candidates,
                composed_offsets=(0,) if first_composed else (1,),
            )
        with pytest.raises(
            MealPlanIngredientResolutionError, match="Optional ingredient selection"
        ):
            _generate(engine, TechnicalWeekSource(archive), seed)
        _assert_empty_plan_and_shopping(path)


def test_failure_between_two_fresh_compositions_rolls_back_then_replays(seed, tmp_path):
    archive = tmp_path / "two-slot-source"
    archive.mkdir()
    with TechnicalWeekSource(seed.archive).hold_current(
        seed.household, WEEK
    ) as original:
        subjects = {str(m): original.scope["subjects"][str(m)] for m in seed.members}
        issue_grants(
            archive,
            seed.household,
            WEEK,
            subjects,
            original.recipes,
            composed_offsets=(0, 2),
        )
    source = TechnicalWeekSource(archive)
    days = (WEEK.isoformat(), (WEEK + timedelta(days=2)).isoformat())

    def interrupt_second_slot(conn, cursor, statement, params, ctx, many):
        if not statement.startswith("INSERT INTO meal_plan_event_compositions "):
            return
        event_id = ctx.compiled_parameters[0]["event_id"]
        day = conn.exec_driver_sql(
            "SELECT local_date FROM meal_plan_events WHERE id=?",
            (event_id.hex,),
        ).scalar_one()
        if day == days[1]:
            # Same transaction: the first composition, its two components and
            # all three member assignments have actually reached SQLite.
            stored = conn.exec_driver_sql(
                "SELECT e.local_date, count(DISTINCT c.id), count(s.member_id) "
                "FROM meal_plan_event_compositions h JOIN meal_plan_events e ON e.id=h.event_id "
                "JOIN meal_plan_event_components c ON c.event_id=h.event_id "
                "JOIN meal_plan_component_servings s ON s.component_id=c.id GROUP BY e.id"
            ).all()
            assert stored == [(days[0], 2, 3)]
            raise RuntimeError("test failure before second composition insert")

    path = tmp_path / "two-slots.sqlite"
    with _fresh_db(path, seed) as engine:
        sql_event.listen(engine, "before_cursor_execute", interrupt_second_slot)
        try:
            with pytest.raises(
                RuntimeError, match="test failure before second composition insert"
            ):
                _generate(engine, source, seed)
        finally:
            sql_event.remove(engine, "before_cursor_execute", interrupt_second_slot)
        _assert_empty_plan_and_shopping(path)
        saved = _generate(engine, source, seed)
        assert saved.plan.revision_number == 1 and saved.plan.supersedes_plan_id is None
        rows = assignment_rows(saved)
        composed = [r for r in rows if r["source_kind"] == "COOK_COMPOSITION"]
        assert {r["day"] for r in composed} == set(days)
        assert len(saved.events) == 7 and len(saved.compositions) == 2
        assert len(composed) == 6 and len(rows) == 16
        receipt = _receipt(engine, source, seed.household, saved.plan.id)
        payload = json.loads(receipt.payload_json)
        (structure,) = [b for b in payload["bases"] if b["axis"] == "STRUCTURE"]
        assert set(structure["scope"]) == {assignment_scope_digest(r) for r in composed}
        assert len(payload["bindings"]) == len(rows)
        assert _generate(engine, source, seed) == saved
        with SqlAlchemyMealPlanReadScope(
            engine, initial_admission_archive=source
        ) as read:
            assert read.plans.list_history(seed.household, WEEK) == [saved.plan]
