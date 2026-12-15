"""One real catalogue and synthetic independent documents, never real applicability."""

from dataclasses import replace
from decimal import Decimal as D

import pytest
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.persistence.sqlalchemy_core.isolated_lunch_preview import (
    create_isolated_lunch_preview,
)
from app.seed.school2022_corpus_prepared import publish_one
from app.services.single_lunch_preview import LunchPreviewUnavailable, PreviewFailure
from app.tests.persistence.pair_fixture import Holder, issue
from app.tests.persistence.test_initial_week_generation import WEEK, _fresh_db
from app.tests.persistence.test_initial_week_generation import (
    seed as seed,  # noqa: PLC0414
)
from app.tests.test_initial_admission_receipt_migration import _data_rows
from sqlalchemy import event
from sqlalchemy.engine import Engine

MASH = "SCHOOL2022_54_11G_MASHED_POTATO"


@pytest.fixture
def scenario(seed, tmp_path):
    path = tmp_path / "test ? #.sqlite"
    with _fresh_db(path, seed) as engine:
        assert publish_one(engine, MASH, 1).status == "FRESH"
        yield engine, path


def preview(path, seed, package, holder, additional=None):
    service = create_isolated_lunch_preview(path, package=package, holder=holder)
    return service.preview_lunch(seed.household, WEEK, 1, additional)


def test_positive_and_cold_replay_with_no_writes(seed, scenario):
    engine, path = scenario
    slot, pkg = issue(engine, seed)
    assert len(pkg.grants) == 24
    holder = Holder(pkg.release.pin())
    before = _data_rows(path)
    sql = []

    def record(conn, cursor, statement, *_):
        sql.append(
            statement
            if statement.upper().startswith("PRAGMA")
            else statement.split()[0].upper()
        )

    event.listen(Engine, "before_cursor_execute", record)
    try:
        result = preview(path, seed, pkg, holder)
        assert result == preview(path, seed, pkg, holder)
    finally:
        event.remove(Engine, "before_cursor_execute", record)
    assert "SELECT" in sql and set(sql) <= {
        "SELECT",
        'PRAGMA main.table_xinfo("food_recipe_versions")',
    }
    assert _data_rows(path) == before
    assert {p.member_id for p in result.portions} == set(seed.members)
    assert pkg.release.pin() in result.bases
    assert len(result.portions) == 4 and len(result.nutrition) == 2
    assert len(result.batch_factors) == 2 and all(
        f == D(2) for _, f in result.batch_factors
    )
    assert slot.exclusions_by_member[seed.members[0]] == {seed.beef}
    assert [slot.targets_kcal[m] for m in seed.members] == [D("827.673"), D("961.331")]
    for p in result.portions:
        assert p.edible_mass_g == {"MAIN": 75, "SIDE": 150}[p.course] and p.factor == 1
    for row in result.nutrition:
        amounts = {a.code: (a.amount, unit) for a, unit in row.amounts}
        assert (
            row.edible_mass_g == 225
            and row.target_kcal == slot.targets_kcal[row.member_id]
        )
        assert amounts["ENERGY_KCAL"] == (D("307.1"), "kcal")
        assert row.deviation_kcal == D("307.1") - row.target_kcal
        assert sum(v[0] is not None for v in amounts.values()) == 1
        assert amounts["FAT_TOTAL"] == (None, "g")


@pytest.mark.parametrize(
    "defect",
    [
        "policy_collision",
        "batch_conflict",
        "hidden",
        "incomplete",
        "identity",
        "unknown-uuid",
        "extra",
        "transfer",
        "batch",
        "scale",
        "cut",
        "missing",
        "expired",
    ],
)
def test_reissued_bad_evidence(seed, scenario, defect):
    engine, path = scenario
    _, pkg = issue(engine, seed, defect=defect, alternate=defect == "batch_conflict")
    with pytest.raises(LunchPreviewUnavailable) as err:
        preview(path, seed, pkg, Holder(pkg.release.pin()))
    assert err.value.reason is PreviewFailure.EVIDENCE


@pytest.mark.parametrize("kind", ["stored", "additional", "nested", "nested_allowed"])
def test_direct_and_nested_exclusions(seed, scenario, kind):
    engine, path = scenario
    milk = create_food_catalogue_service(engine).get_by_code("MILK_2_5").id
    _, second = seed.members
    additional = {second: frozenset({milk})} if kind == "additional" else {}
    if kind == "stored":
        assert create_household_service(engine).replace_member_excluded_food_ids(
            seed.household, second, expected=frozenset(), selected=frozenset({milk})
        )
    nested = seed.beef if kind == "nested" else None
    if kind == "nested_allowed":
        nested = create_food_catalogue_service(engine).get_by_code("WATER").id
    _, pkg = issue(engine, seed, nested=nested, additional=additional)
    holder = Holder(pkg.release.pin())
    if kind == "nested_allowed":
        assert len(preview(path, seed, pkg, holder).portions) == 4
        return
    with pytest.raises(LunchPreviewUnavailable) as err:
        preview(path, seed, pkg, holder, additional)
    assert err.value.reason is PreviewFailure.INFEASIBLE
    assert err.value.stage == "selection"


def test_no_grant_on_missing_busy_release_failure_revoked_or_swapped_source(
    seed, scenario
):
    engine, path = scenario
    _, pkg = issue(engine, seed)
    holder = Holder(pkg.release.pin())

    def denied(reason, source=holder, package=pkg):
        with pytest.raises(LunchPreviewUnavailable) as err:
            preview(path, seed, package, source)
        assert err.value.reason is reason

    denied(PreviewFailure.NO_SOURCE, None)
    with holder.lock:
        denied(PreviewFailure.BUSY)
    denied(PreviewFailure.EVIDENCE, package=replace(pkg, technology=pkg.portions))
    holder.fail = True
    denied(PreviewFailure.EVIDENCE)
    holder.fail = False
    assert len(preview(path, seed, pkg, holder).portions) == 4
    holder.pin = None
    denied(PreviewFailure.EVIDENCE)
    assert not holder.lock.locked()


def test_status_lost_before_return_or_reopened_at_later_release(seed, scenario):
    engine, path = scenario
    _, pkg = issue(engine, seed)

    class RevokingHolder(Holder):
        def current_pin(self):
            value, self.pin = self.pin, None
            return value

    holder = RevokingHolder(pkg.release.pin())
    for _ in range(2):
        with pytest.raises(LunchPreviewUnavailable) as err:
            preview(path, seed, pkg, holder)
        assert err.value.reason is PreviewFailure.EVIDENCE
        assert not holder.lock.locked()
    other = replace(pkg.release, revision="newer")
    with pytest.raises(LunchPreviewUnavailable) as err:
        preview(path, seed, pkg, Holder(other.pin()))
    assert err.value.reason is PreviewFailure.EVIDENCE


@pytest.mark.parametrize("which", ["side", "main"])
def test_uncommitted_catalogue_change_and_cold_recheck(seed, scenario, which):
    # Simulate a competing catalogue writer only in a disposable copy.
    from app.persistence.sqlalchemy_core.food_recipe_tables import (
        food_recipes_table as recipes,
    )
    from app.tests.initial_week_qualification import CHICKEN

    engine, path = scenario
    _, pkg = issue(engine, seed)
    holder = Holder(pkg.release.pin())
    first = preview(path, seed, pkg, holder)
    with engine.begin() as writer:
        code = MASH if which == "side" else CHICKEN
        result = writer.execute(
            recipes.update()
            .where(recipes.c.canonical_code == code)
            .values(is_active=which == "side")
        )
        assert result.rowcount == 1
        assert preview(path, seed, pkg, holder) == first
    with pytest.raises(LunchPreviewUnavailable) as err:
        preview(path, seed, pkg, holder)
    assert err.value.reason is PreviewFailure.EVIDENCE
    assert not holder.lock.locked()


def test_real_selector_ranks_two_artificial_distributions_and_retains_unknown(
    seed, scenario
):
    engine, path = scenario
    _, pkg = issue(engine, seed, alternate=True)
    result = preview(path, seed, pkg, Holder(pkg.release.pin()))
    assert {
        p.member_id: p.factor for p in result.portions if p.course == "SIDE"
    } == dict(zip(seed.members, (D(1), D("1.5")), strict=True))
    assert {n.member_id: n.edible_mass_g for n in result.nutrition} == dict(
        zip(seed.members, (225, 300), strict=True)
    )
    assert {
        n.member_id: n.target_kcal + n.deviation_kcal for n in result.nutrition
    } == dict(zip(seed.members, (D("307.1"), D("376.8")), strict=True))
    assert sorted(dict(result.batch_factors).values()) == [D(2), D("2.5")]

    # Source arithmetic only. No Shopping result, stock or purchasing authority.
    from app.persistence.sqlalchemy_core.composite_lunch_read import _LunchReadScope
    from app.seed.school2022_corpus_prepared import _entry

    rows = _entry(MASH, 1)[1]["ingredients"]
    amounts = {r["food_code"]: (D(r["gross_g"]), D(r["net_g"])) for r in rows}
    amounts["CHICKEN_CATEGORY_2_RAW"] = (D(155), D(107))  # 303/III
    totals = {}
    with _LunchReadScope(engine) as scope:
        for version, factor in result.batch_factors:
            detail = scope.versions.get_detail(version)
            assert detail.version.base_servings == D(1)
            assert factor == sum(
                p.factor for p in result.portions if p.recipe_version_id == version
            )
            for row in detail.ingredients:
                code = scope.food_ingredients.get(row.food_ingredient_id).canonical_code
                gross, net = amounts[code]
                assert row.quantity == net and row.unit == "g" and code not in totals
                totals[code] = (gross * factor, net * factor)
    assert totals == {
        "CHICKEN_CATEGORY_2_RAW": (310, 214),
        "POTATO": (D("428.5"), 315),
        "MILK_2_5": (60, 60),
        "BUTTER_PEASANT_72_5_UNSALTED": (17, 17),
        "SALT_IODIZED": (D("1.25"), D("1.25")),
    }


def test_rank_only_whole_distributions_even_when_mixing_would_improve_score(
    seed, scenario
):
    engine, path = scenario
    _, pkg = issue(engine, seed, alternate=True, crossed=True)
    result = preview(path, seed, pkg, Holder(pkg.release.pin()))
    assert {
        p.course: p.factor for p in result.portions if p.member_id == seed.members[1]
    } == {"MAIN": D(1), "SIDE": D("1.5")}


def test_no_rounding_away_an_unallocated_fraction(seed, scenario):
    engine, path = scenario
    _, pkg = issue(engine, seed, defect="inexact")
    with pytest.raises(LunchPreviewUnavailable) as err:
        preview(path, seed, pkg, Holder(pkg.release.pin()))
    assert (err.value.reason, err.value.stage) == (PreviewFailure.EVIDENCE, "options")
    assert str(err.value.__cause__) == "Batch distribution not supported by technology"


def test_read_only_snapshot_releases_before_week_writer_commit(seed, scenario):
    from concurrent.futures import ThreadPoolExecutor
    from contextlib import contextmanager
    from threading import Event

    from app.tests.initial_week_qualification import TechnicalWeekSource
    from app.tests.persistence.test_initial_week_generation import _generate

    engine, path = scenario
    _, pkg = issue(engine, seed)
    reading, committing, finish = Event(), Event(), Event()

    class SharedHolder(Holder, TechnicalWeekSource):
        @contextmanager
        def hold_current(self, household_id, week_start):
            with (
                self.lock,
                TechnicalWeekSource.hold_current(
                    self, household_id, week_start
                ) as epoch,
            ):
                yield epoch

        @contextmanager
        def try_hold_current(self, household, week):
            reading.set()
            assert committing.wait(timeout=15)
            with super().try_hold_current(household, week) as lease:
                yield lease

    holder = SharedHolder(pkg.release.pin())
    TechnicalWeekSource.__init__(holder, seed.archive)
    with engine.connect() as conn:
        assert (
            conn.exec_driver_sql("PRAGMA journal_mode").scalar_one().lower() == "delete"
        )

    def pause_commit(_conn):
        committing.set()
        assert finish.wait(timeout=15)

    event.listen(engine, "commit", pause_commit)
    try:
        with ThreadPoolExecutor(2) as workers:
            pending = workers.submit(preview, path, seed, pkg, holder)
            assert reading.wait(timeout=15)
            writer = workers.submit(_generate, engine, holder, seed)
            try:
                with pytest.raises(LunchPreviewUnavailable) as err:
                    pending.result(timeout=16)
                assert err.value.reason is PreviewFailure.BUSY
            finally:
                finish.set()
            saved = writer.result(timeout=15)
    finally:
        event.remove(engine, "commit", pause_commit)
    before = _data_rows(path)
    assert _generate(engine, holder, seed) == saved
    assert len(preview(path, seed, pkg, holder).portions) == 4
    assert before == _data_rows(path)
    assert not holder.lock.locked()
