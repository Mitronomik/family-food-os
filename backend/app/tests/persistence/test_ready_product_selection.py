"""Artificial issue decisions on a disposable catalogue, never food-use authority."""

from dataclasses import asdict, replace
from datetime import UTC, datetime
from decimal import Decimal, localcontext
from hashlib import sha256
from uuid import uuid4

import pytest
from app.domain.meal_compositions import MealCourseKind
from app.persistence.sqlalchemy_core.composite_lunch_read import (
    _LunchReadScope,
    russian_reference_table_provider,
)
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.persistence.sqlalchemy_core.isolated_lunch_preview import (
    create_ready_product_selector,
)
from app.persistence.sqlalchemy_core.ru_food_data import SqlAlchemyRuFoodUnitOfWork
from app.seed.ru_food_data import load_ru_food_entries
from app.services.ready_product_nutrition import ready_food_facts
from app.services.ready_product_selection import ReadyProductSelector
from app.services.ru_food_data import reconcile_ru_food_data
from app.services.single_lunch_preview import (
    LunchPreviewUnavailable,
    PreviewFailure,
    _json_bytes,
    _read_slot,
    _scope_document,
)
from app.tests.persistence.pair_fixture import Holder
from app.tests.persistence.test_initial_week_generation import WEEK, _fresh_db
from app.tests.persistence.test_initial_week_generation import (
    seed as seed,  # noqa: PLC0414
)
from app.tests.test_initial_admission_receipt_migration import _data_rows
from app.tests.test_preview_pair_roles import _material

SIDE = MealCourseKind.SIDE


@pytest.fixture(scope="module")
def prepared(seed, tmp_path_factory):
    path = tmp_path_factory.mktemp("atomic") / "sample.sqlite"
    with _fresh_db(path, seed) as engine:
        entries = tuple(
            x
            for x in load_ru_food_entries()
            if x["row"]["food_code"] in ("CARROT", "RADISH", "BELL_PEPPER_RED")
        )
        reconcile_ru_food_data(lambda: SqlAlchemyRuFoodUnitOfWork(engine), entries)
    return replace(seed, db=path)


@pytest.fixture
def scenario(prepared, tmp_path):
    path = tmp_path / "test ? #.sqlite"
    with _fresh_db(path, prepared) as engine:
        with _LunchReadScope(engine) as scope:
            foods = tuple(
                scope.food_ingredients.get_by_code(code).id
                for code in ("CARROT", "RADISH", "BELL_PEPPER_RED")
            )
        yield engine, path, foods


def _issue(seed, scenario, *, extra=None, change=None, expiry="2099-01-01T00:00:00Z"):
    engine, _, foods = scenario
    materials = []
    with _LunchReadScope(engine) as scope:
        slot = _read_slot(
            scope,
            seed.household,
            WEEK,
            WEEK,
            1,
            extra or {},
            lambda: datetime.now(UTC),
            russian_reference_table_provider,
        )
        context = _scope_document(seed.household, WEEK, slot, rule=ReadyProductSelector)
        context["course"] = "SIDE"
        evidence = _material(
            "test-only-records", {"origin": "artificial test, no real authority"}
        )
        for i, member in enumerate(seed.members):
            for j, food in enumerate(foods):
                data = ready_food_facts(scope, food, 1)
                row = {
                    "scope_sha256": sha256(_json_bytes(context)).hexdigest(),
                    "reviewer": "synthetic-review",
                    "evidence": asdict(evidence.pin()),
                    "food": str(food),
                    "composition_version": 1,
                    "fingerprint": data.fingerprint,
                    "member": str(member),
                    "edible_g": ("31.125", "41.75")[i],
                    "composition": [str(food)],
                    "form": "UNCHANGED_EDIBLE",
                    "ready": "APPROVED",
                    "safe_use": "APPROVED",
                    "rights": "APPROVED",
                    "role": "APPROVED",
                    "portion": "APPROVED",
                    "nutrition": "APPROVED",
                }
                if change:
                    change(i, j, row)
                materials.append(_material(f"test-{i}-{j}", row))
    release = _material(
        "test-release",
        {
            "scope": context,
            "expires_at": expiry,
            "decisions": [asdict(d.pin()) for d in materials],
        },
    )
    return release, tuple(materials) + (evidence,)


def _select(
    seed, scenario, package, *, extra=None, holder=None, course=SIDE, home=None
):
    release, materials = package
    selector = create_ready_product_selector(
        scenario[1],
        release=release,
        materials=materials,
        holder=holder or Holder(release.pin()),
    )
    return selector.select(home or seed.household, WEEK, 1, course, extra)


def test_exact_choice_and_replay(seed, scenario):
    package = _issue(seed, scenario)
    before = _data_rows(scenario[1])
    selected = _select(seed, scenario, package)
    by_member = {p.member_id: p for p in selected.portions}
    assert {p.food_id for p in selected.portions} == {scenario[2][2]}
    assert tuple(by_member[m].grams for m in seed.members) == (
        Decimal("31.125"),
        Decimal("41.75"),
    )
    with _LunchReadScope(scenario[0]) as scope:
        for member in seed.members:
            part = by_member[member]
            values = scope.nutrient_vectors.get(part.profile_id).values
            raw = {x.definition.code: x.amount for x in values}
            assert len(part.nutrients) == 5
            for code, unit, amount in part.nutrients:
                assert unit and amount == raw[code] * part.grams / 100
    with localcontext() as ctx:
        ctx.prec = 3
        assert (
            _select(seed, scenario, (package[0], tuple(reversed(package[1]))))
            == selected
        )
    assert _data_rows(scenario[1]) == before


def test_member_exclusions_and_local_failure(seed, scenario):
    engine, path, foods = scenario
    a, b = seed.members
    carrot, radish, pepper = foods
    original = _issue(seed, scenario)
    homes = create_household_service(engine)
    assert homes.replace_member_excluded_food_ids(
        seed.household,
        a,
        expected=frozenset({seed.beef}),
        selected=frozenset({pepper, seed.beef}),
    )
    before = _data_rows(path)
    with pytest.raises(LunchPreviewUnavailable):
        _select(seed, scenario, original)
    empty = {a: frozenset()}
    common = _select(seed, scenario, _issue(seed, scenario), extra=empty)
    assert {p.food_id for p in common.portions} == {carrot}
    extra = {b: frozenset({carrot, radish})}
    selected = _select(seed, scenario, _issue(seed, scenario, extra=extra), extra=extra)
    assert {p.member_id: p.food_id for p in selected.portions} == {a: carrot, b: pepper}
    assert [why for _, why in selected.held] == ["EXCLUDED"] * 3
    extra[a] = frozenset({radish, carrot})
    denied = _select(seed, scenario, _issue(seed, scenario, extra=extra), extra=extra)
    assert (
        denied.status.value == "INFEASIBLE"
        and not denied.portions
        and len(denied.held) == 5
    )
    assert _data_rows(path) == before


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("edible_g", "0"),
        ("edible_g", "-2"),
        ("edible_g", "NaN"),
        ("edible_g", "031.125"),
        ("edible_g", "31.125e0"),
        ("edible_g", "Infinity"),
        ("edible_g", False),
        ("edible_g", 1.5),
        ("edible_g", "0.1 g"),
        ("rights", "HOLD"),
        ("ready", True),
        ("role", "HOLD"),
        ("safe_use", "UNKNOWN"),
        ("portion", "UNKNOWN"),
        ("nutrition", None),
        ("composition", []),
        ("composition_version", True),
        ("composition_version", 2),
        ("scope_sha256", "invalid"),
        ("fingerprint", "0" * 64),
        ("form", "COOKED"),
        ("member", str(uuid4())),
        ("evidence", {}),
        ("reviewer", ""),
    ],
)
def test_held_rows_cannot_win_but_independent_forms_remain(seed, scenario, key, value):
    def damage(i, j, row):
        if j == 2:
            row[key] = value

    result = _select(seed, scenario, _issue(seed, scenario, change=damage))
    assert {p.food_id for p in result.portions} == {scenario[2][0]}
    assert len(result.held) == 2


def test_wrong_release_material_and_scope(seed, scenario):
    path = scenario[1]
    package = _issue(seed, scenario)
    release, materials = package
    with pytest.raises(LunchPreviewUnavailable) as missing:
        create_ready_product_selector(path).select(seed.household, WEEK, 1, SIDE)
    assert missing.value.reason == PreviewFailure.NO_SOURCE
    for changes in (
        {"home": uuid4()},
        {"course": MealCourseKind.MAIN},
        {"extra": {uuid4(): frozenset()}},
        {"course": "SIDE"},
    ):
        with pytest.raises(LunchPreviewUnavailable):
            _select(seed, scenario, package, **changes)
    duplicate = replace(release, content=b'{"scope":{},' + release.content[1:])
    for bad in (
        (release, materials[1:]),
        (release, materials + (materials[1],)),
        (release, (replace(materials[0], content=b"{}"), *materials[1:])),
        (duplicate, materials),
        _issue(seed, scenario, expiry="2020-01-01T00:00:00Z"),
    ):
        with pytest.raises(LunchPreviewUnavailable):
            _select(seed, scenario, bad)
    changed = replace(materials[-1], content=b"other evidence")
    with pytest.raises(LunchPreviewUnavailable):
        _select(seed, scenario, (release, (*materials[:-1], changed)))
    missing = _select(seed, scenario, (release, materials[:-1]))
    assert missing.status.value == "MISSING_EVIDENCE" and not missing.portions


def test_busy_revoked_and_exit_failure_release_snapshot(seed, scenario):
    package = _issue(seed, scenario)
    pin = package[0].pin()
    holder = Holder(pin)
    before = _data_rows(scenario[1])
    with holder.try_hold_current(seed.household, WEEK):
        with pytest.raises(LunchPreviewUnavailable) as busy:
            _select(seed, scenario, package, holder=holder)
        assert busy.value.reason is PreviewFailure.BUSY
    holder.fail = True
    with pytest.raises(LunchPreviewUnavailable):
        _select(seed, scenario, package, holder=holder)
    holder.fail = False
    assert _select(seed, scenario, package, holder=holder).portions
    for series in ((None,), (pin, None), (pin, replace(pin, revision="withdrawn"))):
        checks = iter(series)
        holder.current_pin = lambda checks=checks: next(checks)
        with pytest.raises(LunchPreviewUnavailable):
            _select(seed, scenario, package, holder=holder)
    assert _data_rows(scenario[1]) == before


@pytest.mark.parametrize(
    "defect",
    [
        "hold",
        "composition",
        "missing",
        "omitted",
        "alternate_uuid",
        "leading_zero",
        "exponent",
        "number",
        "version_text",
    ],
)
def test_release_order_and_contradiction(seed, scenario, defect):
    import json

    release, materials = _issue(seed, scenario)
    body = json.loads(release.content)
    body["decisions"].reverse()
    reversed_release = _material("reordered", body)
    chosen = _select(seed, scenario, (release, materials))
    reordered = _select(seed, scenario, (reversed_release, materials))
    assert chosen.status.value == "PROPOSED" and chosen.portions == reordered.portions
    withheld = json.loads(materials[2].content)
    withheld["ready"] = "HOLD"
    withheld["edible_g"] += "0"
    if defect == "composition":
        withheld["composition"].append(str(scenario[2][0]))
    elif defect == "missing":
        withheld["evidence"]["id"] = "missing"
    elif defect == "alternate_uuid":
        withheld["food"] = withheld["food"].replace("-", "")
    elif defect == "leading_zero":
        withheld["edible_g"] = "031.125"
    elif defect == "exponent":
        withheld["edible_g"] = "31.125e0"
    elif defect == "number":
        withheld["edible_g"] = 31.125
    elif defect == "version_text":
        withheld["composition_version"] = "1"
    elif defect == "omitted":
        del withheld["reviewer"]
    for name in ("before", "zzz-after"):
        contradiction = _material(name, withheld)
        amended = {
            **body,
            "decisions": [*body["decisions"], asdict(contradiction.pin())],
        }
        with pytest.raises(LunchPreviewUnavailable):
            _select(
                seed,
                scenario,
                (_material("conflict", amended), (*materials, contradiction)),
            )
        body["decisions"].reverse()


def test_expiry_during_read_closes_connection(seed, scenario, monkeypatch):
    from app.services import ready_product_selection
    from sqlalchemy import event
    from sqlalchemy.engine import Engine

    package = _issue(seed, scenario)
    clock = iter(
        (
            datetime(2027, 1, 1, tzinfo=UTC),
            datetime(2027, 1, 1, tzinfo=UTC),
            datetime(2099, 1, 1, tzinfo=UTC),
        )
    )
    monkeypatch.setattr(ready_product_selection, "_now", lambda: next(clock))
    closed = []

    def track_close(conn, record):
        closed.append(record)

    event.listen(Engine, "close", track_close)
    try:
        with pytest.raises(LunchPreviewUnavailable) as expired:
            _select(seed, scenario, package)
        assert expired.value.reason is PreviewFailure.EDITION
        assert len(closed) == 1
    finally:
        event.remove(Engine, "close", track_close)
