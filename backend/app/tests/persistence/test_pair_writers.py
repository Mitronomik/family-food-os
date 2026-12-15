"""Isolated writer boundaries for #391. No product grants or release claims."""

import sqlite3
from collections import Counter
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from app.domain.meal_compositions import (
    MealComponentDraft,
    MealCourseKind,
    MealEventCompositionDraft,
    MemberComponentServingDraft,
)
from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import MealPlanStatus, MealSourceKind
from app.persistence.sqlalchemy_core.isolated_lunch_preview import (
    _reader,
    create_isolated_lunch_preview,
)
from app.persistence.sqlalchemy_core.meal_plan_repositories import (
    SqlAlchemyMealPlanRepository,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope
from app.persistence.sqlalchemy_core.reference_methodology_composition import (
    create_reference_methodology_service,
)
from app.seed.school2022_corpus_prepared import _entry, publish_one
from app.services.meal_plan_composition_revisions import (
    make_complete_diagnostic_revision,
)
from app.services.meal_plan_contracts import (
    MealPlanPersistenceConflictError,
    MealPlanPersistenceError,
)
from app.services.meal_plans import (
    MealEventDraft,
    MealPlanNotFoundError,
    MealPlanValidationError,
)
from app.services.reference_methodology import BASELINE_NUTRITION_CONFIG_VERSION
from app.services.single_lunch_preview import (
    LunchPreview,
    LunchPreviewUnavailable,
    PreviewFailure,
    _rank,
)
from app.tests.persistence.pair_fixture import Holder, issue
from app.tests.persistence.test_composed_preference_guard import assert_rejected, write
from app.tests.persistence.test_composed_source_assignments import RULE
from app.tests.persistence.test_initial_week_generation import (
    CHICKEN,
    GOULASH,
    WEEK,
    TechnicalWeekSource,
    _assert_fresh_graph,
    _fresh_db,
    _generate,
    _receipt,
)
from app.tests.persistence.test_initial_week_generation import (
    seed as seed,  # noqa: PLC0414
)
from app.tests.test_initial_admission_receipt_migration import _data_rows
from sqlalchemy import event
from sqlalchemy.exc import OperationalError

from scripts.audit_dc4_corpus_readiness_rerun import (
    _accept_custom_pattern,
    _add_member,
    _services,
)

MASH = "SCHOOL2022_54_11G_MASHED_POTATO"
INSERTS = {
    "meal_plans": 1,
    "meal_plan_events": 7,
    "meal_plan_member_selections": 2,
    "meal_plan_member_reference_methodology_pins": 2,
    "servings": 14,
}


def _direct_week(engine, seed, path, monday_code):
    """No preview credentials, Planner, composition grant or unconfirmed predecessor."""
    _, plans, homes, catalogue, _ = _services(engine)
    home = seed.household
    a, b = seed.members
    exclusions = {m: homes.list_member_excluded_food_ids(home, m) for m in seed.members}
    assert exclusions == {a: {seed.beef}, b: set()}
    patterns = {m: plans.get_current_member_pattern(home, m) for m in seed.members}
    methods = create_reference_methodology_service(engine)
    selection_ids = {m: p.selection.id for m, p in patterns.items()}
    method_ids = {m: methods.get_current_selection(home, m).id for m in seed.members}
    chicken = catalogue.get_by_code(CHICKEN)
    mash = catalogue.get_by_code(MASH)
    assert chicken.is_active and not mash.is_active
    assert _entry(MASH, 1)[1]["activation_status"] == (
        "HOLD_ROLE_PORTION_SHOPPING_AP_EP_AND_EXCLUSION_REVIEW"
    )
    versions = {
        r.canonical_code: catalogue.get_latest_verified(r.id).version
        for r in (chicken, mash)
    }
    assert versions[CHICKEN].id == UUID(seed.versions[CHICKEN])
    assert all(v.version_number == 1 for v in versions.values())
    with pytest.raises(MealPlanNotFoundError):
        plans.get_current_plan(home, WEEK)
    expected = {
        WEEK + timedelta(days=n): versions[CHICKEN if n else monday_code].id
        for n in range(7)
    }
    events = [
        MealEventDraft(
            day,
            1,
            MealRole.LUNCH,
            MealSourceKind.COOK_RECIPE,
            {a: Decimal(1), b: Decimal(1)},
            version,
        )
        for day, version in expected.items()
    ]
    before = Counter(_data_rows(path))
    saved = plans.create_plan_revision(
        household_id=home,
        week_start=WEEK,
        member_selection_ids=selection_ids,
        reference_methodology_selection_ids=method_ids,
        expected_member_exclusions=exclusions,
        events=events,
        status=MealPlanStatus.CONFIRMED,
    )
    engine.dispose()
    _, reopened, _, recipes, _ = _services(engine)
    current = reopened.get_current_plan(home, WEEK)
    assert reopened.get_plan(home, saved.plan.id) == current
    assert current.plan == saved.plan
    assert current.plan.revision_number == 1 and current.plan.supersedes_plan_id is None
    assert current.plan.status is MealPlanStatus.CONFIRMED
    assert {
        p.member_id: p.selection_id for p in current.member_selections
    } == selection_ids
    assert {
        p.member_id: p.reference_methodology_selection_id
        for p in current.reference_methodology_pins
    } == method_ids
    assert not current.compositions and len(current.events) == 7
    assert {e.local_date: e.recipe_version_id for e in current.events} == expected
    for e in current.events:
        assert (e.position, e.role, e.source_kind) == (
            1,
            MealRole.LUNCH,
            MealSourceKind.COOK_RECIPE,
        )
    assert len(current.servings) == 14
    assert {
        (s.event_id, s.member_id, s.portion_servings) for s in current.servings
    } == {(e.id, m, Decimal(1)) for e in current.events for m in seed.members}
    assert recipes.get_by_code(MASH) == mash
    after = Counter(_data_rows(path))
    assert not (before - after)
    added = Counter(line.split('"')[1] for line in (after - before).elements())
    assert added == INSERTS
    return current


@pytest.mark.parametrize("monday", [CHICKEN, MASH])
@pytest.mark.parametrize("stage", ["absent", "issued", "revoked"])
def test_direct_cook_recipe_activity(seed, tmp_path, monday, stage):
    # #393 previously saved 26 rows even for inactive MASH in all three states.
    path = tmp_path / "direct.sqlite"
    with _fresh_db(path, seed) as engine:
        receipt = publish_one(engine, MASH, 1)
        assert receipt.status == "FRESH"
        if stage == "absent":
            with pytest.raises(LunchPreviewUnavailable) as err:
                create_isolated_lunch_preview(path).preview_lunch(
                    seed.household, WEEK, 1
                )
            assert err.value.reason is PreviewFailure.NO_SOURCE
        else:
            _, pkg = issue(engine, seed)
            holder = Holder(pkg.release.pin())
            service = create_isolated_lunch_preview(path, package=pkg, holder=holder)
            assert len(service.preview_lunch(seed.household, WEEK, 1).portions) == 4
            if stage == "revoked":
                holder.pin = None
                engine.dispose()
                with pytest.raises(LunchPreviewUnavailable) as err:
                    create_isolated_lunch_preview(
                        path, package=pkg, holder=holder
                    ).preview_lunch(seed.household, WEEK, 1)
                assert err.value.reason is PreviewFailure.EVIDENCE
        if monday == MASH:
            before = _data_rows(path)
            with pytest.raises(
                MealPlanValidationError, match="COOK_RECIPE.*not active"
            ) as err:
                _direct_week(engine, seed, path, monday)
            assert type(err.value.__cause__) is MealPlanPersistenceConflictError
            assert engine.pool.checkedout() == 0
            assert _data_rows(path) == before
            return
        saved = _direct_week(engine, seed, path, monday)
        event = next(e for e in saved.events if e.local_date == WEEK)
        assert event.recipe_version_id != receipt.version_id


def _predecessor(engine, path, seed):
    prior = _direct_week(engine, seed, path, CHICKEN)
    _, _, homes, _, _ = _services(engine)
    assert homes.replace_member_excluded_food_ids(
        seed.household,
        seed.members[0],
        expected=frozenset({seed.beef}),
        selected=frozenset(),
    )
    for member in seed.members:
        assert (
            homes.list_member_excluded_food_ids(seed.household, member) == frozenset()
        )
    return prior


def _draft(engine, prior, rule, components, servings):
    anchor = next(e for e in prior.events if e.local_date == WEEK)
    with SqlAlchemyMealPlanReadScope(engine) as read:
        selections = {
            pin.selection_id: read.selections.get_detail(
                prior.plan.household_id, pin.selection_id
            )
            for pin in prior.member_selections
        }
    proposal = MealEventCompositionDraft(
        prior.plan.id,
        anchor.id,
        tuple(MealComponentDraft(anchor.id, *row) for row in components),
        tuple(MemberComponentServingDraft(anchor.id, *row) for row in servings),
    )
    return make_complete_diagnostic_revision(
        prior=prior,
        proposal=proposal,
        rule=rule,
        selection_details=selections,
        created_at=datetime.now(UTC),
    )


def _diagnostic(engine, seed, draft):
    empty = {member: frozenset() for member in seed.members}
    write(
        engine,
        draft,
        expected_member_exclusions=empty,
        excluded_food_ingredient_ids_by_member=empty,
    )


def _foreign_family(engine, seed):
    _, plans, homes, _, _ = _services(engine)
    home = homes.create_household(
        name="Другая семья", timezone_name="Europe/Moscow", city="Москва"
    )
    methods = create_reference_methodology_service(engine)
    ids = tuple(_add_member(homes, home.id, n).id for n in (1, 2))
    for member in ids:
        _accept_custom_pattern(plans, home.id, member, (MealRole.LUNCH,))
        methods.accept_member_selection(
            household_id=home.id,
            member_id=member,
            acceptance_request_id=uuid4(),
            expected_current_selection_id=None,
            nutrition_config_version=BASELINE_NUTRITION_CONFIG_VERSION,
            group_reference_methodology_version=None,
        )
    assert homes.replace_member_excluded_food_ids(
        home.id, ids[0], expected=frozenset(), selected=frozenset({seed.beef})
    )
    return replace(seed, household=home.id, members=ids)


@contextmanager
def _read_only(path):
    engine = _reader(path)
    connections = set()

    @event.listens_for(engine, "checkin")
    def checkin(db, *_):
        connections.remove(db)

    @event.listens_for(engine, "checkout")
    def check_fk(db, *_):
        connections.add(db)
        assert db.execute("PRAGMA foreign_keys").fetchone() == (1,)

    try:
        with engine.connect() as conn:
            assert not conn.exec_driver_sql("PRAGMA foreign_key_check").all()
            with pytest.raises(OperationalError) as err:
                conn.exec_driver_sql("CREATE TABLE forbidden_write(id INTEGER)")
            assert err.value.orig.sqlite_errorcode == sqlite3.SQLITE_READONLY
            conn.rollback()
        yield engine
        assert not connections
    finally:
        engine.dispose()


@contextmanager
def _physical_refusal(engine, path, *, initial=False):
    before = _data_rows(path)
    rejected = []
    rolled_back = []

    def on_error(context):
        rejected.append(context.connection)

    def rollback(conn):
        rolled_back.append(conn)

    event.listen(engine, "handle_error", on_error)
    event.listen(engine, "rollback", rollback)
    try:
        with pytest.raises(MealPlanPersistenceError) as err:
            yield
        cause = err.value.__cause__
        assert isinstance(cause, OperationalError), repr(cause)
        assert cause.orig.sqlite_errorcode == sqlite3.SQLITE_READONLY
        expected = "UPDATE meal_plans " if initial else "UPDATE household_members "
        assert cause.statement.startswith(expected)
        assert len(rejected) == 1 and rejected[0] in rolled_back
        assert rejected[0].closed
        assert _data_rows(path) == before
    finally:
        event.remove(engine, "handle_error", on_error)
        event.remove(engine, "rollback", rollback)


def test_initial_mixed_week_rechecks_standalone_pins_before_insert(
    tmp_path, seed, monkeypatch
):
    # Inject a catalogue fault inside this disposable UoW after qualification.
    # A separate writer cannot enter the initial BEGIN IMMEDIATE transaction.
    path = tmp_path / "initial-activity.sqlite"
    insert_detail = SqlAlchemyMealPlanRepository._insert_detail

    def deactivate_then_insert(repo, detail):
        assert detail.compositions
        assert any(e.source_kind is MealSourceKind.COOK_RECIPE for e in detail.events)
        assert (
            repo._connection.exec_driver_sql(
                "UPDATE food_recipes SET is_active=0 WHERE canonical_code=?", (CHICKEN,)
            ).rowcount
            == 1
        )
        insert_detail(repo, detail)

    with _fresh_db(path, seed) as engine:
        before = _data_rows(path)
        with monkeypatch.context() as patch:
            patch.setattr(
                SqlAlchemyMealPlanRepository, "_insert_detail", deactivate_then_insert
            )
            with pytest.raises(
                MealPlanPersistenceConflictError, match="COOK_RECIPE.*not active"
            ):
                _generate(engine, TechnicalWeekSource(seed.archive), seed)
        assert engine.pool.checkedout() == 0
        assert _data_rows(path) == before
        _assert_fresh_graph(
            _generate(engine, TechnicalWeekSource(seed.archive), seed), seed
        )


def test_physical_refusal_direct_and_initial_then_writable_controls(tmp_path, seed):
    original = _data_rows(seed.db)
    path = tmp_path / "initial.sqlite"
    with _fresh_db(path, seed) as engine:
        assert publish_one(engine, MASH, 1).status == "FRESH"
        foreign = _foreign_family(engine, seed)
        _, package = issue(engine, seed)
        service = create_isolated_lunch_preview(
            path, package=package, holder=Holder(package.release.pin())
        )
        with pytest.raises(LunchPreviewUnavailable) as err:
            service.preview_lunch(foreign.household, WEEK, 1)
        assert err.value.reason is PreviewFailure.EDITION
        authority = TechnicalWeekSource(seed.archive)
        before = _data_rows(path)
        for _ in range(2):
            with _read_only(path) as ro:
                for family in (seed, foreign):
                    for code in (CHICKEN, MASH):
                        with _physical_refusal(ro, path):
                            _direct_week(ro, family, path, code)
                with _physical_refusal(ro, path, initial=True):
                    _generate(ro, authority, seed)
            assert _data_rows(path) == before
        # Active control on the same disposable copy with writes enabled.
        _direct_week(engine, foreign, path, CHICKEN)
        saved = _generate(engine, authority, seed)
        _assert_fresh_graph(saved, seed)
        assert _receipt(engine, authority, seed.household, saved.plan.id) is not None
        assert _generate(engine, authority, seed) == saved
        with SqlAlchemyMealPlanReadScope(
            engine, initial_admission_archive=authority
        ) as scope:
            assert scope.plans.get_detail(foreign.household, saved.plan.id) is None
            assert scope.plans.list_history(seed.household, WEEK) == [saved.plan]
    assert _data_rows(seed.db) == original


def test_physical_refusal_diagnostic_then_writable_control(tmp_path, seed):
    original = _data_rows(seed.db)
    path = tmp_path / "diagnostic.sqlite"
    with _fresh_db(path, seed) as engine:
        assert publish_one(engine, MASH, 1).status == "FRESH"
        prior = _predecessor(engine, path, seed)
        draft = _draft(
            engine,
            prior,
            RULE,
            (
                (1, MealCourseKind.MAIN, UUID(seed.versions[CHICKEN])),
                (2, MealCourseKind.SECOND, UUID(seed.versions[GOULASH])),
            ),
            tuple(
                (pos, member, Decimal(1)) for pos in (1, 2) for member in seed.members
            ),
        )
        before = _data_rows(path)
        for _ in range(2):
            with _read_only(path) as ro:
                with _physical_refusal(ro, path):
                    _diagnostic(ro, seed, draft)
                assert_rejected(ro, seed.household, prior, draft)
            assert _data_rows(path) == before
        _diagnostic(engine, seed, draft)
        engine.dispose()
        with SqlAlchemyMealPlanReadScope(engine) as read:
            assert read.plans.get_current(seed.household, WEEK) == draft
            assert read.plans.get_detail(seed.household, prior.plan.id) == prior
    assert _data_rows(seed.db) == original


class _AttemptedWeek(TechnicalWeekSource):
    """Reuse the supported technical tail, substituting only the exact preview slot."""

    def __init__(self, seed, slot, options, policy, candidates):
        super().__init__(seed.archive)
        self.slot, self.options = slot, options
        self.policy, self.candidates = policy, candidates

    @contextmanager
    def hold_current(self, household_id, week_start):
        with super().hold_current(household_id, week_start) as control:
            # The normal writer rejects Monday during catalogue validation,
            # before resolving assignment decisions or reading Tuesday.
            offered = control.options_for_slot
            for offset in range(1, 7):
                assert offered(replace(self.slot, day=WEEK + timedelta(days=offset)))

            def options_for_slot(actual):
                if actual.day != WEEK:
                    return offered(actual)
                ids = {"plan_id": actual.plan_id, "event_id": actual.event_id}
                assert replace(self.slot, **ids) == actual
                return tuple(replace(option, **ids) for option in self.options)

            control.options_for_slot = options_for_slot
            control.policy, control.candidates = self.policy, self.candidates
            yield control


@contextmanager
def _inactive_refusal(engine, path, validator):
    before = _data_rows(path)
    with pytest.raises(MealPlanPersistenceConflictError) as error:
        yield
    assert type(error.value) is MealPlanPersistenceConflictError
    assert str(error.value) == "Component source Recipe is not active."
    assert error.traceback[-1].name == "_validate_recipe"
    assert validator in [frame.name for frame in error.traceback]
    assert engine.pool.checkedout() == 0
    engine.dispose()
    assert _data_rows(path) == before


def _check_domain(engine, path, seed, source, selected):
    with _inactive_refusal(engine, path, "validate_initial_options"):
        _generate(engine, source, seed)
    with SqlAlchemyMealPlanReadScope(engine) as read:
        assert read.plans.get_current(seed.household, WEEK) is None
        assert read.plans.list_history(seed.household, WEEK) == []

    prior = _predecessor(engine, path, seed)
    proposal = selected.proposal
    draft = _draft(
        engine,
        prior,
        selected.rule,
        tuple((c.position, c.course, c.recipe_version_id) for c in proposal.components),
        tuple(
            (s.component_position, s.member_id, s.portion_servings)
            for s in proposal.servings
        ),
    )
    with _inactive_refusal(engine, path, "validate_diagnostic_components"):
        _diagnostic(engine, seed, draft)
    assert_rejected(engine, seed.household, prior, draft)


def assert_preview_writers_rejected(engine, path, seed, slot, options, preview):
    """Call after successful technical preview on the disposable writable copy."""
    assert isinstance(preview, LunchPreview)
    assert (preview.day, preview.position) == (slot.day, slot.position) == (WEEK, 1)
    assert dict(preview.member_scopes) == slot.member_scopes
    rule = options[0].rule
    assert (rule.code, rule.version) == ("BOILED_CHICKEN_MASHED_POTATO", 1)
    assert all(
        o.rule == rule and (o.plan_id, o.event_id) == (slot.plan_id, slot.event_id)
        for o in options
    )
    assert {o.qualification_pin for o in options} == {
        pin.reference() for pin in preview.bases if pin.id == rule.code
    }
    selected = _rank(slot, options)
    assert selected.rule == rule and selected.proposal is not None
    catalogue = _services(engine)[3]
    side = catalogue.get_by_code(MASH)
    version = catalogue.get_latest_verified(side.id).version
    assert not side.is_active and version.version_number == 1
    assert _entry(MASH, 1)[1]["activation_status"] == (
        "HOLD_ROLE_PORTION_SHOPPING_AP_EP_AND_EXCLUSION_REVIEW"
    )
    courses = {
        1: ("MAIN", UUID(seed.versions[CHICKEN])),
        2: ("SIDE", version.id),
    }
    assert {
        c.position: (c.course.value, c.recipe_version_id)
        for c in selected.proposal.components
    } == courses
    assert len(preview.portions) == 4
    assert {(p.member_id, p.component_position) for p in preview.portions} == {
        (m, pos) for m in seed.members for pos in courses
    }
    assert {
        (p.member_id, p.component_position, p.course, p.recipe_version_id, p.factor)
        for p in preview.portions
    } == {
        (
            s.member_id,
            s.component_position,
            *courses[s.component_position],
            s.portion_servings,
        )
        for s in selected.proposal.servings
    }
    source = _AttemptedWeek(seed, slot, options, preview.policy, preview.candidates)
    _check_domain(engine, path, seed, source, selected)


def test_no_composed_write_grant_on_writable_database(seed, tmp_path):
    path = tmp_path / "domain.sqlite"
    with _fresh_db(path, seed) as engine:
        assert publish_one(engine, MASH, 1).status == "FRESH"
        slot, pkg = issue(engine, seed)
        assert len(pkg.grants) == 24
        service = create_isolated_lunch_preview(
            path, package=pkg, holder=Holder(pkg.release.pin())
        )
        preview = service.preview_lunch(seed.household, WEEK, 1)
        assert_preview_writers_rejected(engine, path, seed, slot, pkg.options, preview)
