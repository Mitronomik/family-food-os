"""PC2 dated planner core: real accepted selections, quantities and legacy seam."""

from collections import Counter
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from itertools import product
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import (
    MemberMealPatternOpportunitySnapshot, MemberMealPatternSelection,
    MemberMealPatternSelectionDetail, MemberMealPatternSourceKind,
)
from app.family_web import build
from app.persistence.sqlalchemy_core.family_week import Session
from app.persistence.sqlalchemy_core.meal_plan_repositories import SqlAlchemyMemberMealPatternSelectionRepository
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope, SqlAlchemyMealPlanUnitOfWork
from app.persistence.sqlalchemy_core.household_uow import SqlAlchemyHouseholdReadScope
from app.persistence.sqlalchemy_core.meal_pattern_uow import SqlAlchemyMealPatternCatalogueReadScope
from app.persistence.sqlalchemy_core.uow import SqlAlchemyReadOnlyScope
from app.services.family_events import EventError, compile_schedule
from app.services.family_catalogue import digest
from app.services.family_joint_selection import JointMealOffer, JointOfferSet, QuantityOffer, validate_dated_meals
from app.services.family_reference_targets import Objective
from app.services.family_week import Choice, Family, DatedPlan, Problem, calculate, solve
from app.services.meal_plans import MealPlanService

START = date(2027, 1, 6)  # Wednesday: deliberately not the strict Monday mapping.
NOW = datetime(2026, 12, 23, 12, tzinfo=timezone.utc)
B, L, R = MealRole.BREAKFAST, MealRole.LUNCH, MealRole.DINNER


def objectives(kcal):
    return (Objective(D(kcal), D(kcal)), Objective(D(50), D(100)), None, None)


def detail(h, m, roles=(B, L, R), shares=(".30", ".35", ".25"), *, days=None):
    sid = uuid4()
    selection = MemberMealPatternSelection(sid, h, m, 1, MemberMealPatternSourceKind.CUSTOM,
                                           None, None, False, NOW, None, NOW)
    return MemberMealPatternSelectionDetail(selection, tuple(
        MemberMealPatternOpportunitySnapshot(sid, weekday, pos, role,
            None if share is None else D(share))
        for weekday in range(1, 8)
        for pos, (role, share) in enumerate(days.get(weekday, tuple(zip(roles, shares))) if days else zip(roles, shares), 1)
    ))


def family(n=1):
    return Family(start=START, people=[dict(name=f"Synthetic {i}", servings=1, goals=[None]*4) for i in range(n)])


def card(cid, role, kcal, protein="60", *, qty="100"):
    # Synthetic numerical fixture only; not a production offer or physical policy.
    return dict(id=cid, title=cid, role=role, original=cid, steps="test", variant="", base=1,
                output=D(qty), batch=False, macros=[D(kcal) if kcal is not None else None, D(protein), D(5), D(20)],
                lines=[dict(stock=cid, name=cid, code=None, note="", detail="", unit="g", basis="test", buy=D(qty), qty=D(qty))])


def test_exact_allocation_partial_fixed_and_no_macro_claim():
    h, a = uuid4(), uuid4()
    sel = detail(h, a)
    obj = (objectives(2000),)
    s = compile_schedule(START, h, (a,), (sel,), obj)
    assert [x.attendees[0].energy_target for x in s.events[:3]] == [D(600), D(700), D(500)]
    assert s.allocations[0].planned_energy == 1800 and s.allocations[0].outside_energy == 200
    assert s.planned_week_energy(0) == 12600
    cards = {k: card(k, role, energy) for k, role, energy in (("b", "breakfast", 600), ("l", "main", 700), ("r", "main", 500))}
    meals = [[Choice(id={B:"b",L:"l",R:"r"}[e.role], sizes=[D(1)])] for e in s.events]
    plan = DatedPlan(**family().model_dump(), schedule=s, meals=meals)
    result, consumption = calculate(cards, plan, [], START, objectives=obj)
    assert result["day_delta"][0] == [[D(0), None, None, None]]
    assert result["week_delta"] == [[D(0), None, None, None]]
    assert not consumption and result["week"][0][0] == 12600
    fixed = frozenset((a, e.day, e.role, e.occurrence) for e in s.events if e.role == L)
    partial = compile_schedule(START, h, (a,), (sel,), obj, eat_out=fixed)
    assert partial.allocations[0].planned_energy == 1100 and partial.allocations[0].fixed_energy == 700
    assert partial.allocations[0].outside_energy == 200
    plan = DatedPlan(**family().model_dump(), schedule=partial,
                     meals=[m if e.role != L else [] for m, e in zip(meals, partial.events, strict=True)])
    result, _ = calculate(cards, plan, [], START, objectives=obj)
    assert result["week_delta"] == [[D(0), None, None, None]]
    assert result["events"][1]["members"][0]["nutrients"] is None
    assert {x["stock"] for x in result["shopping"]} == {"b", "r"}
    assert result["week"][0][0] == 7700
    plan.meals[1] = meals[1]
    with pytest.raises(Problem):
        calculate(cards, plan, [], START, objectives=obj)


def test_weekday_order_missing_allocation_and_repeated_roles():
    h, a, b = uuid4(), uuid4(), uuid4()
    x = detail(h, a, days={3: ((B,".2"),(B,".3"),(R,".5"))})
    y = detail(h, b, roles=(B, R), shares=(".4", ".6"))
    s = compile_schedule(START, h, (a,b), (x,y), (objectives(2000), objectives(1800)))
    assert [(e.role,e.occurrence) for e in s.events if e.day == START] == [(B,1),(B,2),(R,1)]
    assert [len(e.attendees) for e in s.events if e.day == START] == [2,1,2]
    assert s.allocations[0].planned_energy == 2000 and s.allocations[2].planned_energy == 1800
    assert s.planned_week_energy(0) == 12800
    reverse = detail(h, b, roles=(R,B), shares=(".6",".4"))
    with pytest.raises(EventError, match="INCOMPATIBLE_SLOT_ORDER"):
        compile_schedule(START, h, (a,b), (x,reverse), (objectives(2000),objectives(1800)))
    missing = detail(h, a, shares=(None,None,None))
    with pytest.raises(EventError, match="MISSING_ENERGY_ALLOCATION"):
        compile_schedule(START, h, (a,), (missing,), (objectives(2000),))
    with pytest.raises(EventError, match="INVALID_SCHEDULE_SCOPE"):
        compile_schedule(START, uuid4(), (a,), (x,), (objectives(2000),))
    unscored = compile_schedule(START, h, (a,), (x,), ((None,)*4,))
    assert unscored.planned_week_energy(0) is None


def test_finite_amounts_and_optional_component_against_exhaustive_oracle():
    h, a, b = uuid4(), uuid4(), uuid4()
    # One opportunity/day: exact finite oracle, different amounts within one joint batch.
    sa = detail(h, a, roles=(B,), shares=("1",))
    sb = detail(h, b, roles=(B,), shares=("1",))
    obj = ((Objective(D(600),D(600)),None,None,None), (Objective(D(400),D(400)),None,None,None))
    schedule = compile_schedule(START, h, (a,b), (sa,sb), obj)
    cards = {"a":card("a","breakfast",400), "b":card("b","breakfast",500), "c":card("c","drink",100)}
    primary = (QuantityOffer("a",(D(1),D(1)),"TEST"), QuantityOffer("b",(D(1),D(".8")),"TEST"))
    extra = QuantityOffer("c",(D(1),D(0)),"TEST")
    joint = []
    for first, optional in product(primary, (None, extra)):
        components = tuple(o for o in (first, optional) if o is not None)
        authority = dict(test_only=True, combination=[(o.card_id, o.sizes) for o in components])
        joint.append(JointMealOffer(components, digest(authority), authority))
    offers = JointOfferSet("TEST_ONLY", {e.key: tuple(joint) for e in schedule.events}, "TEST_ONLY")
    r = solve(cards, family(2), schedule=schedule, objectives=obj, offers=offers)
    actual = [[(c.id,tuple(c.sizes)) for c in meal] for meal in r.plan.meals]
    def score(p, optional):
        result = [cards[p.card_id]["macros"][0]*p.sizes[i] + (cards[optional.card_id]["macros"][0]*optional.sizes[i] if optional else 0) for i in range(2)]
        return sum(((result[i]/goal-1)**2 for i,goal in enumerate((D(600),D(400)))),D(0))
    best = min(product(primary,(None,extra)),key=lambda x:score(*x))
    assert best == (primary[1],extra)
    assert all(x == [(o.card_id,o.sizes) for o in best if o] for x in actual)
    assert not r.trace["limited_events"]
    assert solve(cards, family(2), schedule=schedule, objectives=obj, offers=offers).plan == r.plan
    values, _ = calculate(cards,r.plan,[],START,objectives=obj)
    assert values["week_delta"] == [[D(0),None,None,None],[D(0),None,None,None]]
    assert values["week"][0][0] == 4200 and values["week"][1][0] == 2800
    assert next(x["need"] for x in values["shopping"] if x["stock"] == "c") == 700
    r.plan.meals[0][0].sizes[0] = D(3)
    with pytest.raises(Problem, match="подтверждённые варианты"):
        validate_dated_meals(cards,r.plan,offers)
    with pytest.raises(Problem, match="вариантов количеств"):
        solve(cards,family(2),schedule=schedule,objectives=obj,offers=JointOfferSet("TEST_ONLY", {}, "TEST_ONLY"))


def test_real_canonical_selections_and_existing_local_calculation(tmp_path, monkeypatch):
    """Use actual persisted members/schedule/repository and 862 public cards, not mocks."""
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW.astimezone(tz)
    monkeypatch.setattr("app.persistence.sqlalchemy_core.family_week.datetime", Clock)
    path = tmp_path / "actual.sqlite"
    app = build(path)
    engine = app.state.store.engine
    with TestClient(app, base_url="http://127.0.0.1", headers={"x-family-week":"1"}) as api:
        s = api.get("/family-api/state").json()
        member = dict(name="Synthetic", servings="1", mode="reference", confirm=True,
                      birth_date="1987-01-04", sex="male", height_cm="180", weight_kg="80",
                      activity_level="inactive", goal="maintain")
        profile = dict(schema_version=2,start=START.isoformat(),people=[member,dict(member,sex="female",height_cm="165",weight_kg="60")])
        response = api.post("/family-api/commit", json=dict(schema_version=2,action="profile",revision=s["revision"],key=str(uuid4()),family=profile))
        assert response.is_success,response.text
        ids = tuple(UUID(x) for x in response.json()["member_ids"])
        with SqlAlchemyReadOnlyScope(engine) as scope:
            h = Session(scope.adapter_connection,load_week=False).h
        service = MealPlanService(lambda:SqlAlchemyMealPlanUnitOfWork(engine),lambda:SqlAlchemyMealPlanReadScope(engine),
            lambda:SqlAlchemyHouseholdReadScope(engine),lambda:SqlAlchemyMealPatternCatalogueReadScope(engine),clock=lambda:NOW)
        for mid,roles,shares in zip(ids,((B,L,R),(B,R)),((D(".3"),D(".35"),D(".25")),(D(".4"),D(".6"))),strict=True):
            service.accept_member_pattern(household_id=h,member_id=mid,source_kind=MemberMealPatternSourceKind.CUSTOM,
                schedule={d:roles for d in range(1,8)},energy_shares={d:shares for d in range(1,8)})
        # Read canonical selections and reference targets in one real read scope.
        from app.persistence.sqlalchemy_core.family_pc1 import session_for
        from app.services.family_profiles import project_family
        with SqlAlchemyReadOnlyScope(engine) as scope:
            session = session_for(scope.adapter_connection)
            members = session.resolve()
            obj = tuple(m.selection.objectives for m in members)
            repo = SqlAlchemyMemberMealPatternSelectionRepository(scope.adapter_connection)
            selections = tuple(repo.get_current(h,mid) for mid in ids)
            schedule = compile_schedule(START,h,ids,selections,obj)
            assert Counter(a.member_id for e in schedule.events for a in e.attendees) == {ids[0]:21,ids[1]:14}
            current = project_family(session.current,members)
            result = solve(session.cards,current,schedule=schedule,objectives=obj)
            plan = result.plan
            assert all(c.sizes[1] == 0 for e,meal in zip(schedule.events,plan.meals,strict=True) if e.role == L for c in meal)
            computed, movements = calculate(session.cards,plan,session.inventory(),session.today,objectives=obj)
            assert len(computed["events"]) == 21 and not movements
            assert all(row[0][1:] == [None]*3 for row in computed["day_delta"])
            assert all(x is not None for x in computed["week_delta"][0][:1])
            assert schedule.planned_week_energy(0) == D("2617.87")*D(".9")*7
            assert schedule.planned_week_energy(1) == D("1950.9")*7
            assert len(computed["shopping"]) > 0
        # No writes by the new read-only seam; old external PC1 remains identical.
        before=api.get("/family-api/state").json()
        v2=api.post("/family-api/preview",json=dict(schema_version=2,revision=before["revision"]))
        assert v2.is_success and len(v2.json()["plan"]["meals"]) == 21
        assert api.get("/family-api/state").json() == before
    engine.dispose()


def _profile_member(**overrides):
    row=dict(name="Synthetic",servings="1",mode="reference",confirm=True,birth_date="1987-01-04",sex="male",
             height_cm="180",weight_kg="80",activity_level="inactive",goal="maintain",schedule=_schedule((B,L,R),(".3",".35",".25")))
    return row|overrides


def _schedule(roles,shares,token=None):
    return dict(kind="custom",expected_token=token,weekdays=[[dict(role=r.value,share=s) for r,s in zip(roles,shares,strict=True)] for _ in range(7)])


def _editable(row,**changes):
    keys=("name","servings","mode","goals","avoid","like","allergies","member_id","member_token","birth_date","sex","height_cm","weight_kg","activity_level","goal")
    return {**{k:row[k] for k in keys},"schedule":dict(kind="current",expected_token=row["schedule"]["token"],eat_out=row["schedule"]["eat_out"]),**changes}


def _state(api):
    response=api.get("/family-api/state")
    assert response.is_success,response.text
    return response.json()


def _cmd(api,action,version=3,**data):
    return dict(action=action,revision=_state(api)["revision"],key=str(uuid4()),**({"schema_version":version} if version else {}),**data)


def _write(api,action,version=3,**data):
    cmd=_cmd(api,action,version,**data)
    response=api.post("/family-api/commit",json=cmd)
    assert response.is_success,response.text
    return cmd,response.json()


def _preview(api,**data):
    response=api.post("/family-api/preview",json=dict(schema_version=3,revision=_state(api)["revision"],**data))
    return response


def _candidate(result):
    return {k:result["plan"][k] for k in ("schema_version","token","meals")}


def _facts(path):
    import sqlite3
    with sqlite3.connect(path) as db:
        names=[x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
        return {name:sorted(db.execute('SELECT * FROM "'+name+'"').fetchall(),key=repr) for name in names}


@pytest.fixture
def v3_api(tmp_path,monkeypatch):
    class Clock(datetime):
        offset=0
        @classmethod
        def now(cls,tz=None):
            return (datetime(2027,1,6,12,tzinfo=timezone.utc)+timedelta(days=cls.offset)).astimezone(tz)
    monkeypatch.setattr("app.persistence.sqlalchemy_core.family_week.datetime",Clock)
    path=tmp_path/"v3.sqlite"
    with TestClient(build(path),base_url="http://127.0.0.1",headers={"x-family-week":"1"}) as api:
        yield api,path,Clock


def _v3_family(api,people,mode="manual"):
    return dict(schema_version=3,start=_state(api).get("family",{}).get("start",START.isoformat()),people=people,serving_mode=mode)


def test_v3_manual_reference_and_monotonic_upgrade(v3_api, monkeypatch):
    # Reproduce a missing evidence registry independently of installed editions.
    monkeypatch.setattr("app.services.family_amount_offers.APPROVED_LOCAL_CLASSES", ())
    api,path,_=v3_api
    first=_profile_member()
    second=_profile_member(sex="female",height_cm="165",weight_kg="60",servings=".75",schedule=_schedule((B,R),(".4",".6")))
    # Valid commit with missing automatic offers; failed preview is not a downgrade.
    profile,receipt=_write(api,"profile",family=_v3_family(api,[first,second],"automatic"))
    assert api.post("/family-api/commit",json=profile).json()==receipt
    before=_facts(path)
    response=_preview(api)
    assert response.status_code==409 and "подтверждённых" in response.json()["error"]
    assert response.json()["code"]=="MISSING_EVIDENCE"
    assert _facts(path)==before
    assert api.post("/family-api/preview",json=dict(schema_version=2,revision=_state(api)["revision"])).status_code==409
    rows=_state(api)["family"]["people"]
    _write(api,"profile",family=_v3_family(api,[_editable(r) for r in rows]))
    assert all(r["reference_status"]=="REFERENCE_ESTIMATE" for r in _state(api)["family"]["people"])
    before=_facts(path)
    response=_preview(api);assert response.is_success,response.text
    result=response.json();plan=_candidate(result)
    assert result["plan"]["serving_mode"]=="manual" and len(plan["meals"])==21
    assert all(x["mode"]=="reference" for x in result["plan"]["targets"])
    assert _facts(path)==before
    assert all(D(c["sizes"][1])==0 for e,meal in zip(result["plan"]["schedule"]["events"],plan["meals"],strict=True) if e["role"]=="LUNCH" for c in meal)
    save,saved=_write(api,"save",plan=plan)
    with TestClient(build(path),base_url="http://127.0.0.1",headers={"x-family-week":"1"}) as reopened:
        assert _state(reopened)["plan"]["meals"]==plan["meals"]
        assert reopened.post("/family-api/commit",json=save).json()==saved
        # Same member profiles did not create duplicate canonical schedules.
        for table in ("household_members","member_meal_pattern_selections"):
            assert len(_facts(path)[table])==2


def test_v3_deferred_schedule_keeps_open_week_and_normal_close(v3_api):
    api,path,Clock=v3_api
    _write(api,"profile",family=_v3_family(api,[_profile_member()]))
    result=_preview(api);assert result.is_success,result.text
    _write(api,"save",plan=_candidate(result.json()))
    _write(api,"buy",version=None)
    original=_facts(path)
    s=_state(api);row=s["family"]["people"][0]
    _write(api,"schedule",schedule=dict(schema_version=3,people={row["member_id"]:_schedule((B,R),(".4",".5"),row["schedule"]["token"])}))
    current=_state(api)
    assert current["schedule_pending"] and current["plan"]["meals"]==s["plan"]["meals"]
    for table in ("family_history","pantry_items","pantry_movements"):
        assert _facts(path)[table]==original[table]
    Clock.offset=6
    _write(api,"close",version=None)
    after=_state(api)
    assert after["family"]["start"]=="2027-01-13" and "plan" not in after
    next_week=_preview(api);assert next_week.is_success,next_week.text
    assert len(next_week.json()["plan"]["meals"])==14
    assert len(_facts(path)["family_history"])==2


def test_v3_early_schedule_settlement_actual_only(v3_api):
    api,path,Clock=v3_api
    _write(api,"profile",family=_v3_family(api,[_profile_member()]))
    response=_preview(api);assert response.is_success,response.text
    _write(api,"save",plan=_candidate(response.json()));_write(api,"buy",version=None)
    Clock.offset=3
    row=_state(api)["family"]["people"][0]
    _write(api,"schedule",schedule=dict(schema_version=3,people={row["member_id"]:_schedule((B,R),(".4",".5"),row["schedule"]["token"])}))
    s=_state(api);held=s["schedule_settlement"];lots=[dict(lot_id=x["lot_id"],unit=x["unit"],kind="unchanged") for x in held["lots"]]
    first=next(x for x in held["lots"] if D(x["quantity"])>0)
    next(x for x in lots if x["lot_id"]==first["lot_id"]).update(kind="consumption",amount=str(min(D(1),D(first["quantity"]))))
    payload=dict(schema_version=3,intent="schedule_change",confirm=True,future_token=held["future_token"],open_revision=held["open_revision"],plan_digest=held["plan_digest"],pantry_token=held["pantry_token"],lots=lots)
    before=_facts(path)
    cmd,receipt=_write(api,"settle_held_week",settlement=payload)
    after=_facts(path)
    assert len(receipt["settled_held"]["movement_ids"])==1
    assert receipt["settled_held"]["reason"]=="SCHEDULE_CHANGE_REQUESTED"
    assert len(after["pantry_movements"])==len(before["pantry_movements"])+1
    assert api.post("/family-api/commit",json=cmd).json()==receipt and _facts(path)==after
    assert _state(api)["family"]["start"]=="2027-01-13"
    assert api.post("/family-api/commit",json=_cmd(api,"close",version=None)).status_code==409
    assert _preview(api).is_success


def test_v2_upgrade_receipts_and_atomic_schedule_failure(v3_api):
    api,path,_=v3_api
    base=_profile_member();base.pop("schedule")
    old,receipt=_write(api,"profile",version=2,family=dict(schema_version=2,start=START.isoformat(),people=[base]))
    row=_state(api)["family"]["people"][0]
    member=_editable(dict(row,schedule=dict(token=None,eat_out=[])),schedule=_schedule((B,L,R),(".5",".5",".5")))
    before=_facts(path)
    assert api.post("/family-api/commit",json=_cmd(api,"profile",family=_v3_family(api,[member]))).status_code in (409,422)
    assert _facts(path)==before and _state(api)["schema_version"]==2
    programs=_state(api)["schedule_programs"]
    assert len(programs)==1
    assert [D(o["share"]) for o in programs[0]["opportunities"]]==[D(".30"),D(".35"),D(".25")]
    member["schedule"]=dict(kind="program",program_version_id=programs[0]["id"],expected_token=None)
    _write(api,"profile",family=_v3_family(api,[member]))
    result=_preview(api);assert result.is_success,result.text
    assert result.json()["plan"]["targets"][0]["mode"]=="reference"
    assert api.post("/family-api/commit",json=old).json()==receipt
    assert len(_facts(path)["household_members"])==1
    assert api.post("/family-api/commit",json=dict(old,key=str(uuid4()),revision=_state(api)["revision"])).status_code==409


def test_v3_external_schedule_change_defers_until_close(v3_api):
    api,path,Clock=v3_api
    _write(api,"profile",family=_v3_family(api,[_profile_member()]))
    result=_preview(api);assert result.is_success,result.text
    _write(api,"save",plan=_candidate(result.json()));_write(api,"buy",version=None)
    previous=_state(api)
    engine=api.app.state.store.engine
    with SqlAlchemyReadOnlyScope(engine) as scope:
        h=Session(scope.adapter_connection,load_week=False).h
    service=MealPlanService(lambda:SqlAlchemyMealPlanUnitOfWork(engine),lambda:SqlAlchemyMealPlanReadScope(engine),
        lambda:SqlAlchemyHouseholdReadScope(engine),lambda:SqlAlchemyMealPatternCatalogueReadScope(engine),clock=lambda:NOW)
    mid=UUID(previous["family"]["people"][0]["member_id"])
    service.accept_member_pattern(household_id=h,member_id=mid,source_kind=MemberMealPatternSourceKind.CUSTOM,
        schedule={d:(B,R) for d in range(1,8)},energy_shares={d:(D(".4"),D(".5")) for d in range(1,8)})
    state=_state(api)
    assert state["revision"]==previous["revision"] and state["schedule_pending"]
    assert state["plan"]["schedule"]==previous["plan"]["schedule"]
    assert state["plan"]["meals"]==previous["plan"]["meals"]
    Clock.offset=6
    _write(api,"close",version=None)
    response=_preview(api);assert response.is_success,response.text
    assert len(response.json()["plan"]["meals"])==14
    assert response.json()["plan"]["schedule"]["allocations"][0]["planned_share"]=="0.900000"


def test_native_fns_audit_not_automatic_authority(v3_api):
    api,_,_=v3_api
    _write(api,"profile",family=_v3_family(api,[_profile_member()],"automatic"))
    report=_state(api)["amount_audit"]
    assert report["cards"]>0 and report["numeric_complete"]>0
    assert report["admitted"]==0 and report["status"]=="MISSING_EVIDENCE"
    assert sum(report["roles"].values())==report["cards"]
    assert _preview(api).status_code==409


@pytest.mark.parametrize("weekday_offset", range(7))
def test_local_calendar_order_reuses_frozen_planner_without_shifting_weekdays(weekday_offset):
    """The Monday-relative ordering adapter is only a coordinate transform."""
    start = date(2026, 12, 28) + timedelta(days=weekday_offset)
    h, a, b = uuid4(), uuid4(), uuid4()
    x = detail(h, a, days={3: ((B, ".2"), (B, ".3"), (R, ".5")),
                           5: ((L, ".4"), (R, ".5")), 7: ((R, ".6"),)})
    y = detail(h, b, roles=(B, R), shares=(".4", ".6"),
               days={5: ((R, ".6"),), 7: ((R, ".5"),)})
    obj = (objectives(2000), objectives(1800))
    schedule = compile_schedule(start, h, (a, b), (x, y), obj)
    expected = {3: [(B, 1, (a, b)), (B, 2, (a,)), (R, 1, (a, b))],
                5: [(L, 1, (a,)), (R, 1, (a, b))], 7: [(R, 1, (a, b))]}
    for i in range(7):
        day = start + timedelta(days=i)
        wanted = expected.get(day.isoweekday(), [(B, 1, (a, b)), (L, 1, (a,)), (R, 1, (a, b))])
        actual = [(e.role, e.occurrence, tuple(t.member_id for t in e.attendees))
                  for e in schedule.events if e.day == day]
        assert actual == wanted
        for index, selection in enumerate((x, y)):
            total_share = sum((o.energy_share for o in selection.opportunities_for_weekday(day.isoweekday())), D(0))
            allocation = schedule.day_allocation(day, index)
            assert allocation.planned_share == total_share
            assert allocation.planned_energy == obj[index][0].lower * total_share
    days = [e.day for e in schedule.events]
    assert days == sorted(days) and set(days) == {start + timedelta(days=i) for i in range(7)}
    assert schedule.selections == (x, y)
    # A conflict on Friday must be rejected even when Friday is in the
    # following calendar week relative to the Monday ordering coordinates.
    conflict = detail(h, b, roles=(B, R), shares=(".4", ".6"),
                      days={5: ((R, ".6"), (L, ".4")), 7: ((R, ".5"),)})
    with pytest.raises(EventError, match="INCOMPATIBLE_SLOT_ORDER"):
        compile_schedule(start, h, (a, b), (x, conflict), obj)


@pytest.mark.parametrize("full,unavoidable", [(True, False), (False, False), (False, True)])
def test_joint_day_energy_guard_and_soft_intervals(full, unavoidable):
    """Two-way exhaustive counterexamples. A small gain cannot cost B 900 kcal."""
    h, a, b = uuid4(), uuid4(), uuid4()
    share = ".5" if full else ".25"
    selections = tuple(detail(h, m, roles=(B, R), shares=(share, share)) for m in (a, b))
    goals = tuple(Objective(D(x), D(y)) for x, y in ((2000, 2000), (50, 100), (5, 20), (40, 80)))
    obj = (goals, goals)
    schedule = compile_schedule(START, h, (a, b), selections, obj)
    cards = {
        "usual": card("usual", "breakfast", 1000 if full else 500, "24.9"),
        "other": card("other", "breakfast", 1900 if full else 500, "25"),
        "main": card("main", "main", 1000 if full else 500, "25"),
    }

    def option(cid, x="1", y="1"):
        component = QuantityOffer(cid, (D(x), D(y)), "TEST")
        evidence = dict(test_only=cid, sizes=component.sizes)
        return JointMealOffer((component,), digest(evidence), evidence)

    choices = (option("usual"), option("other")) if full else (
        option("usual", "1.002"), option("other", "1", "1.65" if unavoidable else "2.8"))
    # An unavoidable excess for A must not fund B's avoidable 325 kcal error.
    dinner = option("main", "2" if unavoidable else "1")
    results = []
    for order in (choices, choices[::-1]):
        offers = JointOfferSet("TEST_ONLY", {
            e.key: order if e.role == B else (dinner,) for e in schedule.events
        }, "TEST_ONLY")
        r = solve(cards, family(2), schedule=schedule, objectives=obj, offers=offers)
        assert not r.trace["joint_days"]["omitted"]
        assert all(m[0].id == "usual" for e, m in zip(schedule.events, r.plan.meals, strict=True) if e.role == B)
        values, _ = calculate(cards, r.plan, [], START, objectives=obj)
        assert values["week_delta"][1][0] == 0
        assert values["week_delta"][0][0] == (0 if full else 3507 if unavoidable else 7)
        assert values["week_delta"][0][1] == (D("-0.7") if full else None)
        results.append(r)
    assert results[0] == results[1]


def test_day_interval_index_and_frontier_against_exhaustive_oracle():
    from app.services.family_joint_selection import _interval_index, _pareto_pairs

    values = [D(x) for x in ("4.1", "1", "3", "3", "3.01", "0")]
    index = _interval_index(values)
    for lower, upper in product(values, repeat=2):
        if lower <= upper:
            assert index(lower, upper) == sum(1 << i for i, x in enumerate(values) if lower <= x <= upper)
    pairs = [(x, y) for x, y in product(values, repeat=2) if x + y >= 4]
    expected = {i for i, (x, y) in enumerate(pairs)
                if not any(a <= x and b <= y and (a, b) != (x, y) for a, b in pairs)}
    assert {i for _, i in _pareto_pairs((v, i) for i, v in enumerate(pairs))} == expected


@pytest.mark.parametrize("count,overrides,code,explanation,covered", [
    (1, {}, "UNSUPPORTED_CONTEXT", "числа участников", 7),
    (2, {"mode": "unscored", "confirm": None}, "UNSUPPORTED_CONTEXT", "ориентирами", 0),
    (3, {}, "UNSUPPORTED_CONTEXT", "числа участников", 0),
    (2, {"avoid": "яйцо"}, "MISSING_EVIDENCE", "подтверждённых вариантов количеств", 0),
], ids=["one-adult", "unscored-recipient", "three-adults", "unverified-exclusions"])
def test_automatic_rejection_explains_actual_qualification(v3_api, count, overrides, code, explanation, covered):
    api, path, _ = v3_api
    members = [_profile_member(name=f"Adult {i}") for i in range(count)]
    members[-1].update(overrides)
    _write(api, "profile", family=_v3_family(api, members, "automatic"))
    before = _facts(path)
    response = _preview(api)
    assert response.status_code == 409
    failure = response.json()
    assert failure["code"] == code
    assert explanation in failure["error"] and "ручн" in failure["error"]
    view = _state(api)
    assert view["automatic_quantity_status"] == code
    assert view["automatic_quantity_message"] == failure["error"]
    coverage = view["offer_coverage"]
    assert coverage["covered_events"] == covered
    assert len(coverage["missing_events"]) == 21 - covered
    assert {row["code"] for row in coverage["missing_events"]} == {code}
    if count == 1:  # Individual lunch is still supported. Do not blanket-ban solo events.
        assert {row["role"] for row in coverage["missing_events"]} == {"BREAKFAST", "DINNER"}
    assert _facts(path) == before


def test_automatic_rejection_keeps_distinct_reasons_by_event(v3_api):
    api, _, _ = v3_api
    members = [
        _profile_member(avoid="яйцо", schedule=_schedule((L, R), (".4", ".5"))),
        _profile_member(name="B", mode="unscored", confirm=None, schedule=_schedule((R,), (".5",))),
    ]
    _write(api, "profile", family=_v3_family(api, members, "automatic"))
    view = _state(api)
    missing = view["offer_coverage"]["missing_events"]
    assert [(row["role"], row["code"]) for row in missing] == [
        ("LUNCH", "MISSING_EVIDENCE"), ("DINNER", "UNSUPPORTED_CONTEXT")
    ] * 7
    response = _preview(api)
    assert response.status_code == 409
    assert response.json()["code"] == view["automatic_quantity_status"] == "UNSUPPORTED_CONTEXT"
    assert response.json()["error"] == missing[1]["message"]


@pytest.mark.parametrize("overrides,code,explanation", [
    ({"birth_date": "2010-01-03"}, "UNSUPPORTED_CONTEXT", "19 лет"),
    ({"height_cm": None}, "MISSING_EVIDENCE", "рост"),
], ids=["unsupported-age", "missing-height"])
def test_automatic_reference_failure_before_schedule(v3_api, overrides, code, explanation):
    api, path, _ = v3_api
    members = [_profile_member(), _profile_member(name="B", **overrides)]
    _write(api, "profile", family=_v3_family(api, members, "automatic"))
    before = _facts(path)
    response = _preview(api)
    assert response.status_code == 409
    failure = response.json()
    view = _state(api)
    assert failure["code"] == view["automatic_quantity_status"] == code
    assert explanation in failure["error"]
    assert view["automatic_quantity_message"] == failure["error"]
    assert _facts(path) == before


def test_unknown_optional_protein_does_not_break_next_day_or_become_zero():
    h, a, b = uuid4(), uuid4(), uuid4()
    details = tuple(detail(h, m, roles=(B, R), shares=(".5", ".5")) for m in (a, b))
    goals = tuple(Objective(D(x), D(y)) for x, y in ((2000, 2000), (50, 100), (5, 20), (40, 80)))
    obj = (goals, goals)
    schedule = compile_schedule(START, h, (a, b), details, obj)
    cards = {k: card(k, role, 1000, "25") for k, role in (
        ("first", "breakfast"), ("usual", "breakfast"), ("main", "main"))}
    cards["first"]["macros"][1] = None
    offers = {}
    for event in schedule.events:
        cid = "main" if event.role == R else "first" if event.day == START else "usual"
        part = QuantityOffer(cid, (D(1), D(1)), "TEST")
        evidence = dict(test_only=cid)
        offers[event.key] = (JointMealOffer((part,), digest(evidence), evidence),)
    result = solve(cards, family(2), schedule=schedule, objectives=obj,
                   offers=JointOfferSet("TEST_ONLY", offers, "TEST_ONLY"))
    values, _ = calculate(cards, result.plan, [], START, objectives=obj)
    for i in range(2):
        assert values["day_delta"][0][i][1] is None
        assert values["day_delta"][1][i][1] == 0
        assert values["week_delta"][i][:2] == [D(0), None]
