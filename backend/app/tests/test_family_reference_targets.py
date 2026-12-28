"""PC1 calculation seam: real canonical members, existing solver and Pantry reads."""

from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal as D
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.db.config import DatabaseConfig
from app.domain.households import HouseholdMember
from app.domain.nutrition_targets import calculate_member_reference_target
from app.family_web import build
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.family_week import Session
from app.persistence.sqlalchemy_core.household_composition import create_household_service
from app.persistence.sqlalchemy_core.household_repositories import SqlAlchemyHouseholdMemberRepository
from app.persistence.sqlalchemy_core.uow import SqlAlchemyReadOnlyScope
from app.services.family_reference_targets import Objective, select_objectives, update_confirmation
from app.services.family_week import Family, Person, Problem, calculate, solve

DAY = date(2027, 1, 4)
NOW = datetime(2026, 12, 28, tzinfo=timezone.utc)
EMPTY = (None,) * 4


def member(**changes):
    fields = dict(id=uuid4(), household_id=uuid4(), name="Synthetic", active=True,
                  birth_date=date(1987, 1, 4), sex="male", height_cm=D(180), weight_kg=D(80),
                  activity_level="inactive", goal="maintain", created_at=NOW, updated_at=NOW)
    return HouseholdMember(**(fields | changes))


def confirmation(m):
    return update_confirmation(m, None, previous_mode=None, mode="reference", confirm=True, now=NOW)


def selected(m, c=None, mode="reference", manual=EMPTY, day=DAY):
    return select_objectives(m, as_of_date=day, mode=mode, manual=manual, confirmation=c)


def test_interval_loss_and_distance():
    obj = Objective(D(10), D(20))
    for value, loss, distance in ((5, ".25", -5), (10, "0", 0), (15, "0", 0),
                                  (20, "0", 0), (30, ".25", 10)):
        assert obj.loss(D(value)) == D(loss)
        assert obj.distance(D(value)) == D(distance)
    assert obj.distance(D(145), 7) == 5
    assert obj.distance(D(100), 7) == 0
    assert Objective(D(20), D(20)).loss(D(10)) == D(".25")
    for lo, hi in ((0, 1), (2, 1), ("NaN", 1), (1, "Infinity")):
        with pytest.raises(ValueError):
            Objective(D(lo), D(hi))


def test_reference_mapping_and_independent_changes():
    a, b = member(), member(sex="female", height_cm=D(165), weight_kg=D(60))
    ca, cb = confirmation(a), confirmation(b)
    aa, bb = selected(a, ca), selected(b, cb)
    assert aa.status == bb.status == "REFERENCE_ESTIMATE"
    assert aa.objectives[0] == Objective(D("2617.870000"), D("2617.870000"))
    assert bb.objectives[0] == Objective(D("1950.900000"), D("1950.900000"))
    raw = calculate_member_reference_target(a, as_of_date=DAY)
    assert aa.reference == raw
    for objective, bounds in zip(aa.objectives[1:], (raw.protein, raw.fat, raw.carbohydrate), strict=True):
        assert objective == Objective(bounds.min_g, bounds.max_g)
    changed = replace(a, weight_kg=D(90))
    carried = update_confirmation(changed, ca, previous_mode="reference", mode="reference",
                                  confirm=None, now=NOW)
    assert carried == ca
    assert selected(changed, carried).objectives[0].lower == D("2758.870000")
    assert selected(b, cb) == bb
    assert selected(a, ca, day=date(2027, 1, 11)).reference.as_of_date == date(2027, 1, 11)


@pytest.mark.parametrize("change,expected", [
    ({"birth_date": date(2010, 1, 4)}, "UNSUPPORTED_AGE"),
    ({"birth_date": None}, "UNSUPPORTED_AGE"),
    ({"goal": "lose_weight"}, "UNSUPPORTED_GOAL"),
    ({"height_cm": None}, "REFERENCE_UNAVAILABLE"),
    ({"activity_level": "unspecified"}, "REFERENCE_UNAVAILABLE"),
    ({"sex": None}, "REFERENCE_UNAVAILABLE"),
    ({"active": False}, "INACTIVE_MEMBER"),
])
def test_reference_unavailable_never_uses_manual_implicitly(change, expected):
    m = member(**change)
    result = selected(m, confirmation(m), manual=(D(100), None, None, None))
    assert result.status == expected
    assert result.reference is None and result.objectives == EMPTY


def test_confirmation_binding_withdrawal_and_modes():
    a = member()
    c = confirmation(a)
    assert selected(a).status == "CONTEXT_NOT_CONFIRMED"
    for different in (member(), replace(a, birth_date=date(1988, 1, 4)),
                      replace(a, sex="female"), replace(a, goal="gain_weight")):
        assert selected(different, c).status == "CONTEXT_NOT_CONFIRMED"
    assert selected(a, replace(c, policy="old")).status == "CONTEXT_NOT_CONFIRMED"
    assert selected(a, replace(c, confirmed_at=NOW.replace(tzinfo=None))).status == "CONTEXT_NOT_CONFIRMED"
    assert update_confirmation(a, c, previous_mode="reference", mode="reference",
                               confirm=False, now=NOW) is None
    assert update_confirmation(a, c, previous_mode="manual", mode="reference",
                               confirm=None, now=NOW) is None
    assert update_confirmation(a, c, previous_mode="reference", mode="unscored",
                               confirm=True, now=NOW) is None
    manual = (D(2000), D(90), None, D(0))
    assert selected(a, c, mode="manual", manual=manual).objectives == (
        Objective(D(2000), D(2000)), Objective(D(90), D(90)), None, None)
    assert selected(a, c, mode="unscored", manual=manual).objectives == EMPTY
    assert selected(a, c, manual=manual).reference.reference_energy_kcal != D(2000)


def test_real_canonical_members_and_existing_public_catalogue(tmp_path):
    path = tmp_path / "family.sqlite"
    app = build(path)
    api = TestClient(app, base_url="http://127.0.0.1", headers={"x-family-week": "1"})
    engine = create_sqlite_engine(DatabaseConfig(path))
    with SqlAlchemyReadOnlyScope(engine) as scope:
        household_id = Session(scope.adapter_connection).h
    service = create_household_service(engine)
    a = service.add_household_member(household_id, name="Synthetic", activity_level="inactive",
                                     goal="maintain", birth_date=date(1987, 1, 4), sex="male",
                                     height_cm=D(180), weight_kg=D(80))
    b = service.add_household_member(household_id, name="Synthetic", activity_level="inactive",
                                     goal="maintain", birth_date=date(1987, 1, 4), sex="female",
                                     height_cm=D(165), weight_kg=D(60))
    people = [Person(name=x.name, servings=amount, goals=list(EMPTY), avoid="рыба" if i == 0 else "")
              for i, (x, amount) in enumerate(((a, D(1)), (b, D(".75"))))]
    family = Family(people=people, start=DAY)
    before = api.get("/family-api/state").json()
    legacy = api.post("/family-api/preview", json={"family": family.model_dump(mode="json")})
    assert legacy.status_code == 200
    with SqlAlchemyReadOnlyScope(engine) as scope:
        session = Session(scope.adapter_connection)
        repo = SqlAlchemyHouseholdMemberRepository(scope.adapter_connection)
        members = [repo.get_member(household_id, x.id) for x in (a, b)]
        objectives = tuple(selected(m, confirmation(m)).objectives for m in members)
        actual = solve(session.cards, family, objectives=objectives)
        result, usage = calculate(session.cards, actual, session.inventory(), session.today,
                                  objectives=objectives)
        assert len(actual.meals) == 21 and not usage
        assert actual == solve(session.cards, family, objectives=objectives)
        assert actual.model_dump(mode="json")["meals"] != legacy.json()["plan"]["meals"]
        for i, row in enumerate(result["week"]):
            for k, value in enumerate(row):
                assert result["week_delta"][i][k] == (
                    None if value is None else objectives[i][k].distance(value, 7))
        with pytest.raises(Problem):
            solve(session.cards, family, objectives=objectives[:1])
    assert api.get("/family-api/state").json() == before
    # A legacy envelope must not accept an embedded v2 family or client targets.
    forged = family.model_dump(mode="json") | {"schema_version": 2}
    assert api.post("/family-api/preview", json={"family": forged}).status_code == 422
    api.close()
    engine.dispose()


def test_interval_changes_actual_solver_selection():
    family = Family(start=DAY, people=[Person(name="Synthetic", servings=D(1), goals=list(EMPTY))])
    cards = {}
    for role in ("breakfast", "main"):
        for variant, protein in (("low", 10), ("high", 40), ("unknown", None)):
            ident = role + variant
            cards[ident] = dict(role=role, batch=False, output=None, title=ident, variant="",
                                steps="Cook", macros=[100, protein, 5, 5], lines=[{"buy": "1"}])
    def run(obj):
        return solve(cards, family, objectives=((None, obj, None, None),))
    for plan, expected in ((run(Objective(D(30), D(40))), 30), (run(Objective(D(120), D(120))), 120)):
        for day in range(7):
            assert sum(cards[x.id]["macros"][1] for meal in plan.meals[day*3:day*3+3] for x in meal) == expected


def test_point_objectives_preserve_legacy_decimal_tie_break():
    # With default Decimal precision, (sum of normalized ratios - 1)^2 and
    # (sum of absolute amounts - target)^2 / target^2 resolve a tie differently.
    goal = D("4.5")
    family = Family(start=DAY, people=[Person(name="Synthetic", servings=D(1),
                                              goals=[goal, None, None, None])])
    cards = {}
    for role in ("breakfast", "main"):
        for variant, energy in (("low", 1), ("high", 2)):
            ident = role + variant
            cards[ident] = dict(role=role, batch=False, output=None, title=ident, variant="",
                                steps="Cook", macros=[energy, None, None, None], lines=[{"buy": "1"}])
    legacy = solve(cards, family)
    point = solve(cards, family, objectives=((Objective(goal, goal), None, None, None),))
    assert point == legacy
