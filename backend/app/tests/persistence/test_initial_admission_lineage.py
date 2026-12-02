"""Cold MealPlan replay against damaged and pre-0047 synthetic histories."""

import json
import sqlite3
from dataclasses import replace
from uuid import UUID, uuid4

import pytest
from app.db import migrations
from app.db.config import DatabaseConfig
from app.domain.initial_admission_receipt import make_initial_receipt
from app.domain.meal_plans import MemberMealPatternSourceKind
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.household_uow import SqlAlchemyHouseholdUnitOfWork
from app.persistence.sqlalchemy_core.meal_plan_repositories import (
    SqlAlchemyMealPlanRepository,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import (
    SqlAlchemyMealPlanReadScope,
    SqlAlchemyMealPlanUnitOfWork,
)
from app.seed.meal_patterns import seed_meal_patterns
from app.services.initial_admission_history import (
    InitialAdmissionHistoryInvalid,
    InitialAdmissionHistoryUnavailable,
)
from app.services.meal_plan_contracts import (
    MealPlanPersistenceConflictError,
    MealPlanPersistenceError,
)
from app.tests.persistence.test_initial_admission_history import (
    TechnicalArchive,
    _evidence,
    _technical_graph,
)
from app.tests.persistence.test_meal_plan_composition_persistence import (
    _compose,
    _setup,
    _write,
)
from app.tests.persistence.test_meal_plan_repository import (
    _household,
    _member,
    _plan,
    _seed_household,
)
from sqlalchemy import event


def test_pre_0047_legacy_composed_successor_reads_without_creating_receipt_table(
    tmp_path, monkeypatch
):
    with monkeypatch.context() as patch:
        assert migrations.MIGRATION_MODULES[-1].endswith(
            "0047_meal_plan_initial_admission_receipts"
        )
        patch.setattr(
            migrations, "MIGRATION_MODULES", migrations.MIGRATION_MODULES[:-1]
        )
        config, engine, home, people, prior, recipes, selections = _setup(tmp_path)
    try:
        composed = _compose(prior, people, recipes, selections)
        _write(engine, composed, people)
        with SqlAlchemyMealPlanReadScope(engine) as scope:
            assert scope.plans.get_detail(home.id, prior.plan.id) == prior
            assert scope.plans.get_current(home.id, prior.plan.week_start) == composed
            assert scope.plans.get_detail(uuid4(), composed.plan.id) is None
        with sqlite3.connect(config.path) as db:
            assert (
                db.execute(
                    "SELECT 1 FROM sqlite_master WHERE name='meal_plan_initial_admission_receipts'"
                ).fetchone()
                is None
            )
    finally:
        engine.dispose()


@pytest.mark.parametrize("damage", ["table", "trigger", "marker"])
def test_damaged_receipt_schema_cannot_be_read_as_ordinary_history(tmp_path, damage):
    config, engine, home, _, prior, _, _ = _setup(tmp_path)
    try:
        with sqlite3.connect(config.path) as db:
            if damage == "table":
                db.execute("DROP TABLE meal_plan_initial_admission_receipts")
            elif damage == "trigger":
                db.execute(
                    "DROP TRIGGER trg_meal_plan_initial_admission_receipts_no_update"
                )
                db.execute(
                    "CREATE TRIGGER trg_meal_plan_initial_admission_receipts_no_update "
                    "BEFORE UPDATE ON meal_plan_initial_admission_receipts BEGIN SELECT 1; END"
                )
            else:
                db.execute(
                    "DELETE FROM schema_migrations WHERE migration_id=?",
                    (migrations.admission_receipts_migration.MIGRATION_ID,),
                )
        with (
            SqlAlchemyMealPlanReadScope(engine) as scope,
            pytest.raises(MealPlanPersistenceError, match="known schema"),
        ):
            scope.plans.get_detail(home.id, prior.plan.id)
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    "damage",
    ["self", "missing", "skipped", "another_week", "another_household", "cycle"],
)
def test_legacy_replay_validates_same_week_and_strict_predecessor(tmp_path, damage):
    config, engine, home, people, prior, recipes, selections = _setup(tmp_path)
    try:
        successor = _compose(prior, people, recipes, selections)
        _write(engine, successor, people)
        with sqlite3.connect(config.path) as db:
            db.execute("DROP TRIGGER trg_meal_plans_no_update")
            if damage == "another_week":
                db.execute(
                    "UPDATE meal_plans SET week_start=date(week_start,'+7 days') WHERE id=?",
                    (prior.plan.id.hex,),
                )
            elif damage == "another_household":
                db.execute(
                    "UPDATE meal_plans SET household_id=? WHERE id=?",
                    (uuid4().hex, prior.plan.id.hex),
                )
            elif damage == "skipped":
                db.execute(
                    "UPDATE meal_plans SET revision_number=3 WHERE id=?",
                    (successor.plan.id.hex,),
                )
            elif damage == "cycle":
                db.execute(
                    "UPDATE meal_plans SET supersedes_plan_id=? WHERE id=?",
                    (successor.plan.id.hex, prior.plan.id.hex),
                )
            else:
                db.execute(
                    "UPDATE meal_plans SET supersedes_plan_id=? WHERE id=?",
                    (
                        successor.plan.id.hex if damage == "self" else uuid4().hex,
                        successor.plan.id.hex,
                    ),
                )
        with (
            SqlAlchemyMealPlanReadScope(engine) as scope,
            pytest.raises(MealPlanPersistenceError, match="previous revision"),
        ):
            scope.plans.get_detail(home.id, successor.plan.id)
    finally:
        engine.dispose()


def test_first_composed_graph_requires_a_receipt_and_rejects_successors(tmp_path):
    config, engine, first = _technical_graph(tmp_path)
    try:
        with engine.begin() as connection:
            SqlAlchemyMealPlanRepository(connection)._insert_detail(first)
        with (
            SqlAlchemyMealPlanReadScope(engine) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid, match="Missing"),
        ):
            scope.plans.get_current(first.plan.household_id, first.plan.week_start)
        with sqlite3.connect(config.path) as db:
            # Even an ordinary revision between a fresh first graph and the
            # requested revision must not conceal that first graph's lineage.
            db.execute(
                "INSERT INTO meal_plan_initial_admission_receipts VALUES (?, '{}', ?)",
                (first.plan.id.hex, "0" * 64),
            )
            previous = first.plan.id
            for number in (2, 3):
                child = uuid4()
                db.execute(
                    "INSERT INTO meal_plans "
                    "(id, household_id, week_start, revision_number, status, config_version, "
                    " supersedes_plan_id, created_at) "
                    "SELECT ?, household_id, week_start, ?, status, config_version, ?, created_at "
                    "FROM meal_plans WHERE id=?",
                    (child.hex, number, previous.hex, first.plan.id.hex),
                )
                previous = child
        with (
            SqlAlchemyMealPlanReadScope(engine) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid, match="successor"),
        ):
            scope.plans.get_detail(first.plan.household_id, previous)
    finally:
        engine.dispose()


def test_receipt_lookup_is_independent_of_compositions_and_shares_plan_snapshot(
    tmp_path,
):
    config, engine, home, _, prior, _, _ = _setup(tmp_path)
    try:
        with sqlite3.connect(config.path) as db:
            assert db.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
        fired = False

        def attach_receipt_after_header(
            connection, cursor, statement, params, context, many
        ):
            nonlocal fired
            if fired or "FROM meal_plans" not in statement:
                return
            fired = True
            with sqlite3.connect(config.path) as writer:
                writer.execute(
                    "INSERT INTO meal_plan_initial_admission_receipts VALUES (?, '{}', ?)",
                    (prior.plan.id.hex, "0" * 64),
                )

        event.listen(engine, "after_cursor_execute", attach_receipt_after_header)
        try:
            with SqlAlchemyMealPlanReadScope(engine) as scope:
                assert scope.plans.get_detail(home.id, prior.plan.id) == prior
        finally:
            event.remove(engine, "after_cursor_execute", attach_receipt_after_header)
        assert fired
        with (
            SqlAlchemyMealPlanReadScope(engine) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid),
        ):
            scope.plans.get_detail(home.id, prior.plan.id)
    finally:
        engine.dispose()


def _store_admitted_graph(tmp_path):
    config, engine, first = _technical_graph(tmp_path)
    archive_path = tmp_path / "qualification.json"
    receipt = _evidence(archive_path, first, "1", config)
    _insert_receipted_graph(engine, first, receipt)
    return config, engine, first, TechnicalArchive(archive_path)


def _insert_receipted_graph(engine, first, receipt):
    with engine.begin() as connection:
        SqlAlchemyMealPlanRepository(connection)._insert_detail(first)
        connection.exec_driver_sql(
            "INSERT INTO meal_plan_initial_admission_receipts VALUES (?, ?, ?)",
            (first.plan.id.hex, receipt.payload_json, receipt.payload_sha256),
        )


def test_generic_ordinary_successor_cannot_inherit_initial_admission(tmp_path):
    config, engine, first, archive = _store_admitted_graph(tmp_path)
    member = first.member_selections[0]
    child = _plan(
        first.plan.household_id,
        member.member_id,
        member.selection_id,
        revision=2,
        supersedes=first.plan.id,
    )
    shift = first.plan.week_start - child.plan.week_start
    child = replace(
        child,
        plan=replace(child.plan, week_start=first.plan.week_start),
        events=tuple(replace(e, local_date=e.local_date + shift) for e in child.events),
    )
    try:
        for available_archive, reason in (
            (None, InitialAdmissionHistoryUnavailable),
            (archive, MealPlanPersistenceConflictError),
        ):
            with engine.begin() as connection:
                plans = SqlAlchemyMealPlanRepository(
                    connection, initial_admission_archive=available_archive
                )
                with pytest.raises(reason):
                    plans.add_detail(child)
        with sqlite3.connect(config.path) as db:
            assert db.execute(
                "SELECT id FROM meal_plans WHERE household_id=? AND week_start=?",
                (first.plan.household_id.hex, first.plan.week_start.isoformat()),
            ).fetchall() == [(first.plan.id.hex,)]
            assert db.execute(
                "SELECT count(*) FROM meal_plan_events WHERE plan_id=?",
                (child.plan.id.hex,),
            ).fetchone() == (0,)
    finally:
        engine.dispose()


def test_receipt_cannot_replay_after_last_composition_header_disappears(tmp_path):
    config, engine, first, archive = _store_admitted_graph(tmp_path)
    try:
        assert len(first.compositions) == 1
        with sqlite3.connect(config.path) as db:
            db.execute("DROP TRIGGER trg_meal_plan_event_compositions_no_delete")
            db.execute(
                "DELETE FROM meal_plan_event_compositions WHERE event_id=?",
                (first.compositions[0].event_id.hex,),
            )
        with (
            SqlAlchemyMealPlanReadScope(
                engine, initial_admission_archive=archive
            ) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid),
        ):
            scope.plans.get_detail(first.plan.household_id, first.plan.id)
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    "damage", ["missing", "foreign_household", "foreign_member", "later"]
)
def test_initial_history_requires_exact_preexisting_member_reference_selection(
    tmp_path, damage
):
    config, engine, first, archive = _store_admitted_graph(tmp_path)
    pin = first.reference_methodology_pins[0]
    selection_id = pin.reference_methodology_selection_id.hex
    try:
        if damage == "foreign_household":
            foreign_home = _household("Other home")
            _seed_household(engine, foreign_home)
        elif damage == "foreign_member":
            other = _member(first.plan.household_id, "Other member")
            with SqlAlchemyHouseholdUnitOfWork(engine) as scope:
                scope.members.add_member(other)
                scope.commit()
        # Only the referred 0036 record changes; 0037 pins, plan and receipt stay intact.
        with sqlite3.connect(config.path) as db:
            if damage == "missing":
                db.execute("DROP TRIGGER trg_member_reference_methodology_no_delete")
                db.execute(
                    "DELETE FROM member_reference_methodology_selections WHERE id=?",
                    (selection_id,),
                )
            else:
                db.execute("DROP TRIGGER trg_member_reference_methodology_no_update")
                if damage == "foreign_household":
                    db.execute(
                        "UPDATE member_reference_methodology_selections SET household_id=? WHERE id=?",
                        (foreign_home.id.hex, selection_id),
                    )
                elif damage == "foreign_member":
                    db.execute(
                        "UPDATE member_reference_methodology_selections SET member_id=? WHERE id=?",
                        (other.id.hex, selection_id),
                    )
                else:
                    db.execute(
                        "UPDATE member_reference_methodology_selections SET accepted_at=?, created_at=? WHERE id=?",
                        (
                            "2099-01-01 00:00:00.000000",
                            "2099-01-01 00:00:00.000000",
                            selection_id,
                        ),
                    )
        with (
            SqlAlchemyMealPlanReadScope(
                engine, initial_admission_archive=archive
            ) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid),
        ):
            scope.plans.get_detail(first.plan.household_id, first.plan.id)
    finally:
        engine.dispose()


def test_initial_history_uses_pinned_profile_after_member_changes(tmp_path):
    config, engine, first, archive = _store_admitted_graph(tmp_path)
    pin = first.reference_methodology_pins[0]
    try:
        with sqlite3.connect(config.path) as db:
            cursor = db.execute(
                "UPDATE household_members SET active=0, weight_kg='90.000', updated_at=? WHERE id=?",
                ("2099-01-01 00:00:00.000000", pin.member_id.hex),
            )
            assert cursor.rowcount == 1
            db.execute("UPDATE food_recipes SET is_active=0")
            db.execute("UPDATE food_ingredients SET is_active=0")
        with SqlAlchemyMealPlanReadScope(
            engine, initial_admission_archive=archive
        ) as scope:
            restored = scope.plans.get_detail(first.plan.household_id, first.plan.id)
            assert (
                restored.reference_methodology_pins == first.reference_methodology_pins
            )
    finally:
        engine.dispose()


def test_0032_confirmed_plan_replays_before_reference_pins_exist(tmp_path, monkeypatch):
    config = DatabaseConfig(tmp_path / "0032.sqlite")
    end = (
        migrations.MIGRATION_MODULES.index(
            "app.migrations.versions.0032_meal_plan_serving"
        )
        + 1
    )
    with monkeypatch.context() as patch:
        patch.setattr(
            migrations, "MIGRATION_MODULES", migrations.MIGRATION_MODULES[:end]
        )
        migrations.apply_migrations(config)
    engine = create_sqlite_engine(config)
    try:
        home = _household()
        member = _member(home.id)
        _seed_household(engine, home, member)
        selection_id = uuid4()
        expected = _plan(home.id, member.id, selection_id)
        # Seed the actual 0032 pattern shape, before opportunity energy shares.
        with sqlite3.connect(config.path) as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute(
                "INSERT INTO member_meal_pattern_selections "
                "(id, household_id, member_id, version_number, source_kind, has_user_overrides, accepted_at, created_at) "
                "VALUES (?, ?, ?, 1, 'CUSTOM', 0, ?, ?)",
                (
                    selection_id.hex,
                    home.id.hex,
                    member.id.hex,
                    home.created_at.isoformat(),
                    home.created_at.isoformat(),
                ),
            )
            db.executemany(
                "INSERT INTO member_meal_pattern_opportunities (selection_id, weekday, position, role_code) "
                "VALUES (?, ?, 1, 'DINNER')",
                [(selection_id.hex, day) for day in range(1, 8)],
            )
        with SqlAlchemyMealPlanUnitOfWork(engine) as scope:
            scope.plans.add_detail(expected)
            scope.commit()
        with SqlAlchemyMealPlanReadScope(engine) as scope:
            assert scope.plans.get_detail(home.id, expected.plan.id) == expected
        with sqlite3.connect(config.path) as db:
            assert (
                db.execute(
                    "SELECT 1 FROM sqlite_master WHERE name='meal_plan_member_reference_methodology_pins'"
                ).fetchone()
                is None
            )
    finally:
        engine.dispose()


def test_initial_history_rejects_later_meal_pattern_selection(tmp_path):
    config, engine, first, archive = _store_admitted_graph(tmp_path)
    try:
        with sqlite3.connect(config.path) as db:
            db.execute("DROP TRIGGER trg_member_meal_pattern_selections_no_update")
            db.execute(
                "UPDATE member_meal_pattern_selections SET accepted_at=?, created_at=? WHERE id=?",
                (
                    "2099-01-01 00:00:00.000000",
                    "2099-01-01 00:00:00.000000",
                    first.member_selections[0].selection_id.hex,
                ),
            )
        with (
            SqlAlchemyMealPlanReadScope(
                engine, initial_admission_archive=archive
            ) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid),
        ):
            scope.plans.get_detail(first.plan.household_id, first.plan.id)
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    "damage",
    [
        "household",
        "member",
        "member_moved",
        "component_version",
        "recipe",
        "ingredient",
    ],
)
def test_initial_history_rejects_broken_physical_parents(tmp_path, damage):
    config, engine, first, archive = _store_admitted_graph(tmp_path)
    try:
        if damage == "member_moved":
            foreign_home = _household("Moved member home")
            _seed_household(engine, foreign_home)
        member = first.member_selections[0].member_id.hex
        ordinary_versions = {
            event.recipe_version_id for event in first.events if event.recipe_version_id
        }
        only_component = next(
            c.recipe_version_id.hex
            for c in first.compositions[0].components
            if c.recipe_version_id not in ordinary_versions
        )
        with sqlite3.connect(config.path) as db:
            if damage == "household":
                changed = db.execute(
                    "DELETE FROM households WHERE id=?", (first.plan.household_id.hex,)
                )
            elif damage == "member":
                changed = db.execute(
                    "DELETE FROM household_members WHERE id=?", (member,)
                )
            elif damage == "member_moved":
                changed = db.execute(
                    "UPDATE household_members SET household_id=? WHERE id=?",
                    (foreign_home.id.hex, member),
                )
            elif damage == "component_version":
                db.execute("DROP TRIGGER trg_food_recipe_versions_no_delete")
                changed = db.execute(
                    "DELETE FROM food_recipe_versions WHERE id=?", (only_component,)
                )
            elif damage == "recipe":
                changed = db.execute(
                    "DELETE FROM food_recipes WHERE id=(SELECT recipe_id FROM food_recipe_versions WHERE id=?)",
                    (only_component,),
                )
            else:
                changed = db.execute(
                    "DELETE FROM food_ingredients WHERE id=(SELECT food_ingredient_id FROM food_recipe_ingredients WHERE recipe_version_id=? LIMIT 1)",
                    (only_component,),
                )
            assert changed.rowcount == 1
        with (
            SqlAlchemyMealPlanReadScope(
                engine, initial_admission_archive=archive
            ) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid),
        ):
            scope.plans.get_detail(first.plan.household_id, first.plan.id)
    finally:
        engine.dispose()


@pytest.mark.parametrize("removed", ["version", "program"])
def test_initial_history_recovers_program_selected_by_member(tmp_path, removed):
    config, engine, first = _technical_graph(tmp_path)
    try:
        seed_meal_patterns(config)
        with sqlite3.connect(config.path) as db:
            program_version, program = db.execute(
                "SELECT id, program_id FROM meal_pattern_program_versions ORDER BY id LIMIT 1"
            ).fetchone()
        old_pin = first.member_selections[0]
        with SqlAlchemyMealPlanUnitOfWork(engine) as scope:
            prior = scope.selections.get_detail(
                first.plan.household_id, old_pin.selection_id
            )
            selected = replace(
                prior.selection,
                id=uuid4(),
                version_number=prior.selection.version_number + 1,
                supersedes_selection_id=old_pin.selection_id,
                source_kind=MemberMealPatternSourceKind.PROGRAM,
                program_version_id=UUID(program_version),
                has_user_overrides=True,
                accepted_at=first.plan.created_at,
                created_at=first.plan.created_at,
            )
            scope.selections.add_detail(
                replace(
                    prior,
                    selection=selected,
                    opportunities=tuple(
                        replace(o, selection_id=selected.id)
                        for o in prior.opportunities
                    ),
                )
            )
            scope.commit()
        first = replace(
            first,
            member_selections=(
                replace(old_pin, selection_id=selected.id),
                *first.member_selections[1:],
            ),
        )
        path = tmp_path / "qualification.json"
        _insert_receipted_graph(engine, first, _evidence(path, first, "1", config))
        archive = TechnicalArchive(path)
        with SqlAlchemyMealPlanReadScope(
            engine, initial_admission_archive=archive
        ) as scope:
            assert (
                scope.plans.get_detail(first.plan.household_id, first.plan.id)
                is not None
            )
        with sqlite3.connect(config.path) as db:
            if removed == "version":
                db.execute("DROP TRIGGER trg_meal_pattern_versions_no_delete")
                db.execute(
                    "DELETE FROM meal_pattern_program_versions WHERE id=?",
                    (program_version,),
                )
            else:
                db.execute("DROP TRIGGER trg_meal_pattern_programs_no_delete")
                db.execute("DELETE FROM meal_pattern_programs WHERE id=?", (program,))
        with (
            SqlAlchemyMealPlanReadScope(
                engine, initial_admission_archive=archive
            ) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid, match="MealPatternProgram"),
        ):
            scope.plans.get_detail(first.plan.household_id, first.plan.id)
    finally:
        engine.dispose()


@pytest.mark.parametrize("excluded_by", ["stored", "additional"])
def test_initial_history_requires_canonical_foods_only_in_exclusions(
    tmp_path, excluded_by
):
    config, engine, first = _technical_graph(tmp_path)
    archive_path = tmp_path / "qualification.json"
    archived = _evidence(archive_path, first, "1", config)
    food = uuid4()
    body = json.loads(archived.payload_json)
    body["inputs"]["members"][0][excluded_by] = [str(food)]
    receipt = make_initial_receipt(
        first, inputs=body["inputs"], bases=body["bases"], bindings=body["bindings"]
    )
    try:
        with sqlite3.connect(config.path) as db:
            db.execute(
                "INSERT INTO food_ingredients "
                "(id,canonical_code,canonical_name,canonical_name_key,category_code,default_unit,"
                "allergens_reviewed,is_active,created_at,updated_at) VALUES "
                "(?,'TEST_UNUSED','Контрольный продукт','контрольный продукт','vegetables','g',0,0,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)",
                (food.hex,),
            )
        _insert_receipted_graph(engine, first, receipt)
        archive = TechnicalArchive(archive_path)
        with SqlAlchemyMealPlanReadScope(
            engine, initial_admission_archive=archive
        ) as scope:
            assert (
                scope.plans.get_detail(first.plan.household_id, first.plan.id)
                is not None
            )
        with sqlite3.connect(config.path) as db:
            db.execute("DELETE FROM food_ingredients WHERE id=?", (food.hex,))
        with (
            SqlAlchemyMealPlanReadScope(
                engine, initial_admission_archive=archive
            ) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid, match="FoodIngredient"),
        ):
            scope.plans.get_detail(first.plan.household_id, first.plan.id)
    finally:
        engine.dispose()


def test_initial_history_checks_recipe_used_only_by_ordinary_servings(tmp_path):
    config, engine, first = _technical_graph(tmp_path)
    meal = first.compositions[0]
    dessert = meal.components[-1]
    # Keep the optional dessert version exclusively in the ordinary event slots.
    composed = replace(
        meal,
        components=meal.components[:-1],
        servings=tuple(s for s in meal.servings if s.component_id != dessert.id),
    )
    first = replace(
        first,
        compositions=(composed,),
        events=tuple(
            replace(e, recipe_version_id=dessert.recipe_version_id)
            if e.recipe_version_id is not None
            else e
            for e in first.events
        ),
    )
    path = tmp_path / "qualification.json"
    try:
        _insert_receipted_graph(engine, first, _evidence(path, first, "1", config))
        archive = TechnicalArchive(path)
        with SqlAlchemyMealPlanReadScope(
            engine, initial_admission_archive=archive
        ) as scope:
            assert (
                scope.plans.get_detail(first.plan.household_id, first.plan.id)
                is not None
            )
        with sqlite3.connect(config.path) as db:
            db.execute("DROP TRIGGER trg_food_recipe_versions_no_delete")
            db.execute(
                "DELETE FROM food_recipe_versions WHERE id=?",
                (dessert.recipe_version_id.hex,),
            )
        with (
            SqlAlchemyMealPlanReadScope(
                engine, initial_admission_archive=archive
            ) as scope,
            pytest.raises(InitialAdmissionHistoryInvalid, match="RecipeVersion"),
        ):
            scope.plans.get_detail(first.plan.household_id, first.plan.id)
    finally:
        engine.dispose()
