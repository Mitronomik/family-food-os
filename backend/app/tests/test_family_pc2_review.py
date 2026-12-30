"""PC2 review regressions. Public runtime scenarios use the real local amount registry.

The API tests use the real public catalogue and disposable SQLite. Test-only
operational decisions are not evidence of physical or production admission.
"""

from copy import deepcopy
from dataclasses import asdict, replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
import sqlite3
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import MemberMealPatternSourceKind
from app.family_web import build
from app.persistence.sqlalchemy_core.family_week import Session
from app.persistence.sqlalchemy_core.household_uow import SqlAlchemyHouseholdReadScope
from app.persistence.sqlalchemy_core.meal_pattern_uow import SqlAlchemyMealPatternCatalogueReadScope
from app.persistence.sqlalchemy_core.meal_plan_uow import SqlAlchemyMealPlanReadScope, SqlAlchemyMealPlanUnitOfWork
from app.persistence.sqlalchemy_core.uow import SqlAlchemyReadOnlyScope
from app.services import family_amount_offers as authority
from app.services.family_catalogue import digest
from app.services.family_week import Family, solve
from app.services.family_profiles_v3 import CommandV3
from app.services.meal_plans import MealPlanService

START = date(2027, 1, 6)
B, L, R = MealRole.BREAKFAST, MealRole.LUNCH, MealRole.DINNER


def schedule(roles=(B,L,R), shares=(".3",".35",".25"), token=None, **kw):
    return dict(kind="custom", expected_token=token, weekdays=[[
        dict(role=r.value, share=s) for r,s in zip(roles,shares,strict=True)] for _ in range(7)], **kw)


def adult(**kw):
    return dict(name="Synthetic A", servings="1", mode="reference", confirm=True,
                birth_date="1987-01-04", sex="male", height_cm="180", weight_kg="80",
                activity_level="inactive", goal="maintain", schedule=schedule()) | kw


def state(api):
    response = api.get("/family-api/state")
    assert response.is_success, response.text
    return response.json()


def cmd(api, action, version=3, **data):
    return dict(action=action, revision=state(api)["revision"], key=str(uuid4()),
                **({"schema_version":version} if version else {}), **data)


def write(api, action, version=3, **data):
    command = cmd(api,action,version,**data)
    response = api.post("/family-api/commit", json=command)
    assert response.is_success, response.text
    return command,response.json()


def preview(api, **data):
    return api.post("/family-api/preview", json=dict(schema_version=3,revision=state(api)["revision"],**data))


def candidate(result):
    return {k:result["plan"][k] for k in ("schema_version","token","meals")}


def facts(path):
    with sqlite3.connect(path) as db:
        names = [x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        return {n: sorted(db.execute('SELECT * FROM "'+n+'"').fetchall(),key=repr) for n in names}


def profile(api, people, mode="manual"):
    return dict(schema_version=3,start=state(api).get("family",{}).get("start",START.isoformat()),people=people,serving_mode=mode)


def current(row, **kw):
    return dict(kind="current",expected_token=row["schedule"]["token"],eat_out=row["schedule"]["eat_out"]) | kw


@pytest.fixture
def api_db(tmp_path, monkeypatch):
    class Clock(datetime):
        offset=0
        @classmethod
        def now(cls,tz=None):
            return (datetime(2027,1,6,12,tzinfo=timezone.utc)+timedelta(days=cls.offset)).astimezone(tz)
    monkeypatch.setattr("app.persistence.sqlalchemy_core.family_week.datetime",Clock)
    path=tmp_path/"week.sqlite"
    app=build(path)
    with TestClient(app,base_url="http://127.0.0.1",headers={"x-family-week":"1"}) as api:
        yield api,path,Clock
    app.state.store.engine.dispose()


def external_two_meals(api, mid, clock):
    engine=api.app.state.store.engine
    with SqlAlchemyReadOnlyScope(engine) as scope:
        h=Session(scope.adapter_connection,load_week=False).h
    service=MealPlanService(lambda:SqlAlchemyMealPlanUnitOfWork(engine),lambda:SqlAlchemyMealPlanReadScope(engine),
                            lambda:SqlAlchemyHouseholdReadScope(engine),lambda:SqlAlchemyMealPatternCatalogueReadScope(engine),clock=lambda:clock.now(timezone.utc))
    service.accept_member_pattern(household_id=h,member_id=UUID(mid),source_kind=MemberMealPatternSourceKind.CUSTOM,
        schedule={d:(B,R) for d in range(1,8)},energy_shares={d:(D(".4"),D(".5")) for d in range(1,8)})


def test_external_schedule_never_moves_old_eat_out_to_new_role(api_db):
    api,path,clock=api_db
    away=[dict(weekday=d,position=2) for d in range(1,8)]
    original,receipt=write(api,"profile",family=profile(api,[adult(),adult(name="Synthetic B",sex="female",height_cm="165",weight_kg="60",schedule=schedule(eat_out=away))]))
    response=preview(api);assert response.is_success,response.text
    write(api,"save",plan=candidate(response.json()));write(api,"buy",version=None)
    before_state=state(api);a,b=before_state["family"]["people"]
    external_two_meals(api,b["member_id"],clock)
    view=state(api);a,b=view["family"]["people"]
    assert view["revision"]==before_state["revision"] and view["schedule_pending"]
    assert view["plan"]["schedule"]==before_state["plan"]["schedule"]
    assert b["schedule"]["fixed_review_required"] is True
    assert b["schedule"]["eat_out"]==[]
    assert b["schedule"]["weekdays"][0][1]["role"]=="DINNER"
    before=facts(path)
    # The old UI sent every row, including old fixed positions with a fresh token.
    for payload in ({a["member_id"]:current(a),b["member_id"]:current(b,eat_out=away)},
                    {a["member_id"]:current(a)},
                    {a["member_id"]:current(a),b["member_id"]:current(b)}):
        denied=api.post("/family-api/commit",json=cmd(api,"schedule",schedule=dict(schema_version=3,people=payload)))
        assert denied.status_code==409,denied.text
        assert facts(path)==before
    # Explicit choice clears the stale old lunch flag, not a silent remap.
    write(api,"schedule",schedule=dict(schema_version=3,people={a["member_id"]:current(a),b["member_id"]:current(b,confirm_eat_out=True)}))
    assert state(api)["plan"]["schedule"]==before_state["plan"]["schedule"]
    assert not state(api)["family"]["people"][1]["schedule"]["fixed_review_required"]
    assert api.post("/family-api/commit",json=original).json()==receipt
    clock.offset=6
    write(api,"close",version=None)
    result=preview(api);assert result.is_success,result.text
    events=result.json()["plan"]["schedule"]["events"]
    assert all(t["source"]=="COOK_RECIPE" for e in events for t in e["attendees"] if t["member_id"]==b["member_id"])
    assert sum(t["member_id"]==b["member_id"] for e in events for t in e["attendees"])==14


def _test_rules(cards):
    # The card facts are real. The batch/compatibility decisions are intentionally
    # synthetic engineering fixtures; this function is never used in runtime.
    def rule(role, selections, factor):
        parts=[]
        for c in selections:
            out=D(c["output"]);f=tuple(map(D,factor))
            grams=tuple(x*out for x in f)
            parts.append(authority.ComponentDecision(c["id"],c["source"],c["ref"],digest(c),out,f,grams,sum(f),sum(grams),"TEST_ONLY_SOURCE","TEST_ONLY_SCALE"))
        return authority.MealDecision(role,tuple(parts),"TEST_ONLY_COMBINATION","TEST_ONLY_NOT_PRODUCTION")
    complete=[c for c in cards.values() if not c.get("native_partition") and not c["batch"] and D(c["base"])==1 and c["steps"] and c["output"] and D(c["output"])>0
              and c["macros"][0] is not None and c["macro_basis"][0]=="published"
              and c["lines"] and all(x["buy"] is not None and x["qty"] is not None and not x.get("opaque") for x in c["lines"])]
    # Two distinct recipes and two optional drinks for the mixing attack.
    breakfast=[c for c in complete if c["role"]=="breakfast"][:2]
    drinks=[c for c in complete if c["role"]=="drink"][:2]
    main=[c for c in complete if c["role"]=="main"][:2]
    assert len(breakfast)==len(drinks)==len(main)==2
    return tuple([rule("BREAKFAST",(b,d),("1",".5")) for b,d in zip(breakfast,drinks,strict=True)] +
                 [rule(role,(m,),("1",".5")) for role in ("LUNCH","DINNER") for m in main])


def test_automatic_combination_pins_trace_and_revocation(api_db,monkeypatch):
    api,path,clock=api_db
    monkeypatch.setattr(authority, "APPROVED_LOCAL_CLASSES", ())
    write(api,"profile",family=profile(api,[adult(),adult(name="Synthetic B",sex="female",height_cm="165",weight_kg="60")],"automatic"))
    before=facts(path)
    assert preview(api).status_code==409 and facts(path)==before
    rules=_test_rules(state(api)["cards"])
    monkeypatch.setattr(authority,"APPROVED_LOCAL_DECISIONS",rules)
    r=preview(api);assert r.is_success,r.text
    data=r.json();plan=candidate(data)
    trace=data["plan"]["trace"]
    assert trace["origin"]=="GENERATED" and trace["evaluated"]>0
    assert trace["offer_set_pin"] and len(trace["selected_offers"])==21
    assert facts(path)==before
    # Each individual component is offered, but the crossed breakfast is not.
    opts=data["joint_alternatives"][0];assert len(opts)==2
    attack=deepcopy(plan);attack["meals"][0]=[opts[0][0],opts[1][1]]
    assert preview(api,plan=attack).status_code==409
    assert api.post("/family-api/commit",json=cmd(api,"save",plan=attack)).status_code==409
    assert facts(path)==before
    # Reject a changed source basis, a bad batch sum, and a missing compatibility pin.
    bad=replace(rules[0],components=(replace(rules[0].components[0],batch_output_g=D(999999)),*rules[0].components[1:]))
    monkeypatch.setattr(authority,"APPROVED_LOCAL_DECISIONS",(bad,*rules[1:]))
    assert api.post("/family-api/commit",json=cmd(api,"save",plan=plan)).status_code==409
    assert facts(path)==before
    monkeypatch.setattr(authority,"APPROVED_LOCAL_DECISIONS",rules)
    save,receipt=write(api,"save",plan=plan)
    assert state(api)["plan"]["trace"]==trace
    buy,bought=write(api,"buy",version=None)
    before=facts(path)
    # Revoke the registry; old exact receipts are history, never new permissions.
    monkeypatch.setattr(authority,"APPROVED_LOCAL_DECISIONS",())
    held=state(api)["held_week"]
    assert held["reason"]=="AUTOMATIC_OFFER_UNAVAILABLE"
    for action in ("buy","close"):
        assert api.post("/family-api/commit",json=cmd(api,action,version=None)).status_code==409
    assert api.post("/family-api/commit",json=save).json()==receipt
    assert api.post("/family-api/commit",json=buy).json()==bought
    assert facts(path)==before
    write(api,"settle_held_week",settlement=dict(schema_version=3,intent="held",confirm=True,open_revision=held["open_revision"],plan_digest=held["plan_digest"],pantry_token=held["pantry_token"],all_unchanged=True))
    assert state(api)["family"]["start"]=="2027-01-13"


def test_preferences_break_equal_dated_scores(api_db):
    api,_,_=api_db
    write(api,"profile",family=profile(api,[adult(mode="unscored",confirm=None,like="любимое",schedule=schedule((B,), ("1",)))]))
    # Use actual compiled canonical schedule but a small deterministic solver fixture.
    from app.persistence.sqlalchemy_core.family_pc1 import session_for
    with SqlAlchemyReadOnlyScope(api.app.state.store.engine) as scope:
        session=session_for(scope.adapter_connection)
        _,_,compiled,objectives=session._snapshot_inputs()
    def card(cid,title):
        return dict(id=cid,title=title,role="breakfast",original=title,steps="test",variant="",base=1,output=D(100),batch=False,macros=[D(300),D(10),D(10),D(40)],lines=[dict(stock=cid,name=title,code=None,note="",detail="",unit="g",basis="test",buy=D(100),qty=D(100))])
    cards={"a":card("a","Обычное"),"z":card("z","Любимое")}
    f=Family(start=START,people=[dict(name="Synthetic",servings=1,goals=[None]*4,like="любимое")])
    plan=solve(cards,f,schedule=compiled,objectives=objectives).plan
    assert plan.meals[0][0].id=="z"


def test_stale_selection_concurrent_schedule_and_rollback(api_db,monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from app.persistence.sqlalchemy_core import family_week as store

    api,path,clock=api_db
    write(api,"profile",family=profile(api,[adult()]))
    old=preview(api);assert old.is_success,old.text
    row=state(api)["family"]["people"][0]
    external_two_meals(api,row["member_id"],clock)
    before=facts(path)
    assert api.post("/family-api/commit",json=cmd(api,"save",plan=candidate(old.json()))).status_code==409
    assert facts(path)==before
    row=state(api)["family"]["people"][0]
    changed=dict(schema_version=3,people={row["member_id"]:schedule(token=row["schedule"]["token"])})
    request=cmd(api,"schedule",schedule=changed)
    actual_query=store.query
    def fail_before_receipt(db,sql,**params):
        if sql.startswith("INSERT INTO family_receipt"):
            raise RuntimeError("Injected before receipt")
        return actual_query(db,sql,**params)
    with monkeypatch.context() as patch:
        patch.setattr(store,"query",fail_before_receipt)
        with pytest.raises(RuntimeError,match="Injected before receipt"):
            api.post("/family-api/commit",json=request)
    assert facts(path)==before
    second={**request,"key":str(uuid4())}
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda q:api.post("/family-api/commit",json=q), (request,second)))
    assert sorted(x.status_code for x in results)==[200,409]
    after=facts(path)
    assert len(after["family_receipt"])==len(before["family_receipt"])+1
    assert after["pantry_movements"]==before["pantry_movements"]
    assert after["family_history"]==before["family_history"]
    successful=request if results[0].is_success else second
    response=results[0] if results[0].is_success else results[1]
    assert api.post("/family-api/commit",json=successful).json()==response.json()
    assert facts(path)==after


def test_all_v1_v2_week_receipts_replayed_after_v3_upgrade(api_db):
    api,path,clock=api_db
    receipts=[]
    def recorded(action,version=None,**data):
        result=write(api,action,version=version,**data)
        receipts.append(result)
        return result
    v1=dict(start=START.isoformat(),people=[dict(name="Synthetic A",servings="1",goals=[None]*4)])
    recorded("profile",family=v1)
    generated=api.post("/family-api/preview",json=dict(family=v1))
    assert generated.is_success,generated.text
    recorded("save",plan=generated.json()["plan"])
    stock=next(x["stock"] for x in state(api)["result"]["shopping"] if D(x["buy"])>0)
    recorded("stock",stock=stock,amount="0.001")
    recorded("buy")
    clock.offset=6
    recorded("close")
    clock.offset=7
    member=adult();member.pop("schedule")
    recorded("profile",version=2,family=dict(schema_version=2,start="2027-01-13",people=[member]))
    generated=api.post("/family-api/preview",json=dict(schema_version=2,revision=state(api)["revision"]))
    assert generated.is_success,generated.text
    recorded("save",version=2,plan=candidate(generated.json()))
    stock=next(x["stock"] for x in state(api)["result"]["shopping"] if D(x["buy"])>0)
    recorded("stock",stock=stock,amount="0.001")
    recorded("buy")
    clock.offset=13
    recorded("close")
    clock.offset=14
    row=state(api)["family"]["people"][0]
    linked=adult(member_id=row["member_id"],member_token=row["member_token"])
    write(api,"profile",family=profile(api,[linked]))
    assert state(api)["schema_version"]==3
    generated=preview(api);assert generated.is_success,generated.text
    write(api,"save",plan=candidate(generated.json()))
    before=facts(path)
    with TestClient(build(path),base_url="http://127.0.0.1",headers={"x-family-week":"1"}) as reopened:
        assert state(reopened)["schema_version"]==3
        for command,receipt in receipts:
            assert reopened.post("/family-api/commit",json=command).json()==receipt
        assert facts(path)==before
    assert len(receipts)==10


def test_equal_scope_comparison_fixture_not_production_evidence(api_db,monkeypatch):
    """The acceptance comparison must use identical reference and planned scope.

    This is a measurement harness only: the finite rules remain synthetic.
    No direction of product improvement or real feasibility is asserted.
    """
    from app.persistence.sqlalchemy_core.family_pc1 import session_for
    from app.services.family_profiles import project_family
    from app.services.family_week import calculate

    api,path,_=api_db
    full=schedule(shares=(".3",".4",".3"))
    monkeypatch.setattr(authority, "APPROVED_LOCAL_CLASSES", ())
    write(api,"profile",family=profile(api,[adult(schedule=full),adult(name="Synthetic B",sex="female",height_cm="165",weight_kg="60",schedule=full)],"automatic"))
    before=facts(path)
    with SqlAlchemyReadOnlyScope(api.app.state.store.engine) as scope:
        session=session_for(scope.adapter_connection)
        settings,members,dated,objectives=session._snapshot_inputs()
        family=project_family(settings,members)
        legacy=solve(session.cards,family,objectives=objectives)
        baseline,_=calculate(session.cards,legacy,session.inventory(),session.today,objectives=objectives)
        assert len(legacy.meals)==len(dated.events)==21
        assert all(a.full_day for a in dated.allocations)
        for i in range(len(members)):
            assert dated.planned_week_energy(i)==objectives[i][0].lower*7
    monkeypatch.setattr(authority,"APPROVED_LOCAL_DECISIONS",_test_rules(state(api)["cards"]))
    generated=preview(api);assert generated.is_success,generated.text
    result=generated.json()["result"]
    metrics=[]
    for i,member in enumerate(members):
        def measure(row):
            signed=[D(day[i][0]) for day in row["day_delta"]]
            return dict(weekly_signed=str(row["week_delta"][i][0]),daily_abs_sum=str(sum(map(abs,signed),D(0))),
                        weekly_nutrient_distances=[str(x) if x is not None else None for x in row["week_delta"][i][1:]])
        metrics.append(dict(member=i,planned_week_kcal=str(objectives[i][0].lower*7),pc1=measure(baseline),pc2_test_only=measure(result)))
    assert facts(path)==before
    print("PC1/PC2 TEST_ONLY comparison (not production quality)",metrics)


def test_settlement_freshness_rollback_and_competing_terminal_writes(api_db,monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from app.persistence.sqlalchemy_core.family_pc1 import V2Session

    api,path,clock=api_db
    write(api,"profile",family=profile(api,[adult()]))
    result=preview(api);assert result.is_success,result.text
    write(api,"save",plan=candidate(result.json()));write(api,"buy",version=None)
    row=state(api)["family"]["people"][0]
    write(api,"schedule",schedule=dict(schema_version=3,people={row["member_id"]:schedule((B,R),(".4",".5"),row["schedule"]["token"])}))
    def settlement(view,**kw):
        return dict(schema_version=3,intent="schedule_change",confirm=True,open_revision=view["open_revision"],
                    plan_digest=view["plan_digest"],pantry_token=view["pantry_token"],future_token=view["future_token"],all_unchanged=True) | kw
    first=state(api)["schedule_settlement"]
    stock=state(api)["result"]["shopping"][0]["stock"]
    write(api,"stock",version=None,stock=stock,amount="0.001")
    before=facts(path)
    # Submit at the fresh family revision: the old Pantry token must itself fail.
    assert api.post("/family-api/commit",json=cmd(api,"settle_held_week",settlement=settlement(first))).status_code==409
    assert facts(path)==before
    fresh=state(api)["schedule_settlement"]
    row=state(api)["family"]["people"][0]
    # A new canonical version of the future selection must itself invalidate the token.
    external_two_meals(api,row["member_id"],clock)
    before=facts(path)
    assert api.post("/family-api/commit",json=cmd(api,"settle_held_week",settlement=settlement(fresh))).status_code==409
    assert facts(path)==before
    fresh=state(api)["schedule_settlement"]
    lots=[dict(lot_id=x["lot_id"],unit=x["unit"],kind="unchanged") for x in fresh["lots"]]
    index=next(i for i,x in enumerate(fresh["lots"]) if D(x["quantity"])>0)
    lots[index].update(kind="consumption",amount=str(min(D("0.001"),D(fresh["lots"][index]["quantity"]))))
    request=cmd(api,"settle_held_week",settlement=settlement(fresh,all_unchanged=False,lots=lots))
    actual_movement=V2Session.movement
    def fail_after_movement(self,*args,**kwargs):
        actual_movement(self,*args,**kwargs)
        raise RuntimeError("Injected after Pantry movement")
    with monkeypatch.context() as patch:
        patch.setattr(V2Session,"movement",fail_after_movement)
        with pytest.raises(RuntimeError,match="Injected after Pantry movement"):
            api.post("/family-api/commit",json=request)
    assert facts(path)==before
    clock.offset=6
    close=cmd(api,"close",version=None)
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses=list(pool.map(lambda q:api.post("/family-api/commit",json=q),(request,close)))
    assert sorted(x.status_code for x in responses)==[200,409]
    after=facts(path)
    assert len(after["family_history"])==len(before["family_history"])+1
    assert len(after["family_receipt"])==len(before["family_receipt"])+1
    successful=request if responses[0].is_success else close
    response=responses[0] if responses[0].is_success else responses[1]
    assert api.post("/family-api/commit",json=successful).json()==response.json()
    assert api.post("/family-api/commit",json={**successful,"revision":state(api)["revision"],"key":str(uuid4())}).status_code==409
    assert facts(path)==after
    assert state(api)["family"]["start"]=="2027-01-13"


def test_saved_permission_survives_equivalent_offer_expansion(api_db, monkeypatch):
    api, path, clock = api_db
    monkeypatch.setattr(authority, "APPROVED_LOCAL_CLASSES", ())
    write(api, "profile", family=profile(api, [adult(), adult(name="Synthetic B", sex="female",
          height_cm="165", weight_kg="60")], "automatic"))
    rules = _test_rules(state(api)["cards"])
    monkeypatch.setattr(authority, "APPROVED_LOCAL_DECISIONS", rules)
    response = preview(api)
    assert response.is_success, response.text
    plan = candidate(response.json())
    save, receipt = write(api, "save", plan=plan)
    saved = state(api)["plan"]["trace"]["selected_offers"]
    first = saved[0]
    original = next(rule for rule in rules
                    if digest(asdict(rule)) == digest(first["authority"]["decision"]))
    # The new equivalent authorization sorts before the saved one; the old
    # implementation would reselect it and incorrectly hold the whole week.
    for i in range(1000):
        extra = replace(original, decision_ref=f"TEST_ONLY_EQUIVALENT_{i}")
        if digest(dict(first["authority"], decision=asdict(extra))) < first["evidence_pin"]:
            break
    else:
        pytest.fail("Expected a smaller equivalent permission pin.")
    before = facts(path)
    monkeypatch.setattr(authority, "APPROVED_LOCAL_DECISIONS", (*rules, extra))
    view = state(api)
    assert "held_week" not in view
    assert view["plan"]["trace"]["selected_offers"] == saved
    assert facts(path) == before
    assert api.post("/family-api/commit", json=save).json() == receipt
    # The old plan token is intentionally stale after expansion. Request a
    # fresh preview, then explicitly retain the prior assignments.
    fresh = preview(api)
    assert fresh.is_success, fresh.text
    unchanged = {**candidate(fresh.json()), "meals": plan["meals"]}
    write(api, "save", plan=unchanged)
    assert state(api)["plan"]["trace"]["selected_offers"] == saved
    write(api, "buy", version=None)
    # Revocation of the saved permission still holds, even if a different
    # authorization would permit the same meals in a fresh generation.
    monkeypatch.setattr(authority, "APPROVED_LOCAL_DECISIONS",
                        tuple(rule for rule in (*rules, extra) if rule != original))
    before = facts(path)
    assert state(api)["held_week"]["reason"] == "AUTOMATIC_OFFER_UNAVAILABLE"
    assert api.post("/family-api/commit", json=cmd(api, "buy", version=None)).status_code == 409
    assert facts(path) == before
    # Restoration reopens the exact saved permission, not an alternative.
    monkeypatch.setattr(authority, "APPROVED_LOCAL_DECISIONS", (*rules, extra))
    assert state(api)["plan"]["trace"]["selected_offers"] == saved
    clock.offset = 6
    write(api, "close", version=None)
    assert state(api)["family"]["start"] == "2027-01-13"


def test_reviewed_classes_compile_only_explicit_alternatives(api_db, monkeypatch):
    api, _, _ = api_db
    write(api, "profile", family=profile(api, [adult(), adult(name="Synthetic B", sex="female",
          height_cm="165", weight_kg="60")], "automatic"))
    rules = _test_rules(state(api)["cards"])
    # The source records are real; the compatibility and scale decisions in
    # this test are deliberately synthetic, not a local authority publication.
    classes = tuple(authority.MealDecisionClass(r.role, tuple((p,) for p in r.components),
                    r.compatibility_evidence, r.decision_ref, r.context) for r in rules[:2])
    shared = authority.MealDecisionClass("LUNCH", ((rules[2].components[0],
              rules[3].components[0]),), "TEST_ONLY_CLASS", "TEST_ONLY_CLASS")
    dinner = tuple(authority.MealDecisionClass(r.role, tuple((p,) for p in r.components),
                   r.compatibility_evidence, r.decision_ref, r.context) for r in rules[4:])
    compiled = authority.compile_decision_classes((*classes, shared, *dinner))
    assert len(compiled) == 6
    assert {r.components for r in compiled if r.role == "BREAKFAST"} == {r.components for r in rules[:2]}
    assert compiled == authority.compile_decision_classes((*dinner, shared, *reversed(classes)))
    with pytest.raises(ValueError):
        authority.compile_decision_classes((replace(shared, slots=((None,),)),))
    monkeypatch.setattr(authority, "APPROVED_LOCAL_CLASSES", (*classes, shared, *dinner))
    response = preview(api)
    assert response.is_success, response.text
    data = response.json()
    assert len(data["joint_alternatives"][0]) == 2
    coverage = state(api)["offer_coverage"]
    assert coverage["covered_events"] == coverage["required_events"] == 21
    assert not coverage["missing_events"]
    # A stale component pin holds that exact class alternative.
    bad = replace(shared, slots=((replace(shared.slots[0][0], card_pin="STALE"),),))
    monkeypatch.setattr(authority, "APPROVED_LOCAL_CLASSES", (*classes, bad, *dinner))
    assert state(api)["offer_coverage"]["covered_events"] == 14
    assert preview(api).status_code == 409


def _household_work(cards, meals, shopping, masses):
    """Recount the native fixture directly, without calling the solver's scoring code."""
    from collections import Counter

    # Separate accompaniments only. Never infer a bread or juice from a title.
    bread = {"SR28-18001-99", "SR28-28306-68", "SR28-18029-139"}
    juice = {"SR28-09135-253", "SR28-09442-249"}
    # These source measures are served as purchased. Baking a potato, mixing
    # a smoothie or assembling a salad still counts as kitchen preparation.
    ready = bread | juice | {"SR28-01102-250", "SR28-01077-244", "SR28-12155-28",
                             "SR28-20037-202", "SR28-20445-158"}
    embedded = {"welsh-leek-rarebit", "chicken-and-spinach-burritos", "open-sardine-sandwich-chilli",
                "evesham-egg-muffins", "fruity-french-toast", "vegetable-wrap", "salmon-red-onion-and-sweet-pepper-wraps"}
    components, batches = Counter(), Counter()
    labels_units = set()
    lines = 0
    for meal in meals:
        for choice in meal:
            card = cards[choice["id"]]
            count = sum(map(D, choice["sizes"])) / D(card["base"])
            assert count == int(count) > 0
            components[card["ref"]] += 1
            batches[card["ref"]] += int(count)
            lines += len(card["lines"])
            labels_units.update((line["name"], line["unit"]) for line in card["lines"])
    # The fixture has no stock. Matching labels and units are a diagnostic
    # only, never permission to pool differently identified purchase lines.
    assert labels_units == {(row["name"], row["unit"]) for row in shopping}
    assert len(shopping) == len({row["stock"] for row in shopping})
    assert all(D(row["buy"]) > 0 for row in shopping)
    served = [g for meal in masses for g in meal if g]
    return {
        "rows": len(shopping),
        "labels_units": len(labels_units),
        "lines": lines,
        "batches": sum(batches.values()),
        "kitchen_batches": sum(batches[r] for r in batches.keys() - ready),
        "kitchen_components": sum(components[r] for r in components.keys() - ready),
        "ready_measures": sum(batches[r] for r in ready),
        "bread": sum(components[r] for r in bread),
        "juice": sum(components[r] for r in juice),
        "with_bread": sum(any(cards[c["id"]]["ref"] in bread | embedded for c in meal) for meal in meals),
        "bread_measures": sum(batches[r] for r in bread),
        "juice_measures": sum(batches[r] for r in juice),
        "peak_g": max(served),
        "total_g": sum(served),
        "ge900": sum(g >= 900 for g in served),
    }


@pytest.mark.parametrize("mixed", [False, True], ids=["full_home", "three_vs_two"])
def test_public_runtime_comparison_without_injected_authority(api_db, mixed):
    """Use the installed public catalogue. Only the household and clock are fixtures."""
    from collections import Counter
    from app.persistence.sqlalchemy_core.family_pc1 import session_for
    from app.services.family_profiles import project_family
    from app.services.family_week import calculate

    api, path, clock = api_db
    full = schedule(shares=(".3", ".4", ".3"))
    first = schedule() if mixed else full
    second = schedule(roles=(B, R), shares=(".4", ".5")) if mixed else full
    write(api, "profile", family=profile(api, [adult(schedule=first), adult(name="Synthetic B",
          sex="female", height_cm="165", weight_kg="60", schedule=second)], "automatic"))
    before = facts(path)
    view = state(api)
    coverage = view["offer_coverage"]
    assert coverage["covered_events"] == coverage["required_events"] == 21
    assert not coverage["missing_events"]
    cards = view["cards"]
    assert sum(c["eligible_review_records"] for c in view["amount_audit"]["classes"].values()) == len(authority.NATIVE_PINS) == 43
    with SqlAlchemyReadOnlyScope(api.app.state.store.engine) as scope:
        session = session_for(scope.adapter_connection)
        settings, members, dated, objectives = session._snapshot_inputs()
        legacy = solve(session.cards, project_family(settings, members), objectives=objectives)
        baseline, _ = calculate(session.cards, legacy, session.inventory(), session.today, objectives=objectives)
        assert len(legacy.meals) == len(dated.events) == 21
        assert all(a.full_day == (not mixed) for a in dated.allocations)
        if not mixed:
            for i in range(2):
                assert dated.planned_week_energy(i) == objectives[i][0].lower * 7
            original = {key: c for key, c in session.cards.items() if not c.get("native_partition")}
            pc1 = solve(original, project_family(settings, members), objectives=objectives)
            historical, _ = calculate(original, pc1, session.inventory(), session.today, objectives=objectives)
            print("PC1 pre-extension", len(original), historical["week_delta"])
        assert all(all(x > 0 for x in meal[0].sizes) for meal in legacy.meals)
    response = preview(api)
    assert response.is_success, response.text
    wire_size = int(response.headers["content-length"])
    assert response.headers["content-encoding"] == "gzip"
    assert wire_size < len(response.content) // 5
    print("PC2 Preview bytes (JSON / gzip)", len(response.content), wire_size)
    data = response.json()
    plan, result = data["plan"], data["result"]
    trace = plan["trace"]
    assert plan["serving_mode"] == "automatic" and trace["origin"] == "GENERATED"
    assert len(trace["selected_offers"]) == 21 and not trace["limited_events"]
    stats = trace["joint_days"]
    assert trace["version"] == "local-dated-finite-v6"
    assert len(stats["frontier_widths"]) == 7 and all(stats["frontier_widths"])
    assert stats["limited_days"] == 7 and trace["search"] == "BOUNDED_LOCAL"
    assert trace["event_domains"] == [682, 138 if mixed else 656, 688] * 7
    assert stats["evaluated"] + stats["omitted"] == 7 * 682 * (138 if mixed else 656) * 688
    assert stats["evaluated"] <= 7 * (16 * 16 * 2 + 4**3)
    print("Joint day search", stats)
    assert facts(path) == before
    assert not result["unknown"]
    demand = Counter()
    for event, meal in zip(plan["schedule"]["events"], plan["meals"], strict=True):
        absent = mixed and event["role"] == "LUNCH"
        assert list(map(D, meal[0]["sizes"])) == [1, int(not absent)]
        for choice in meal:
            c = cards[choice["id"]]
            sizes = list(map(D, choice["sizes"]))
            assert set(sizes) <= {0, 1} and (not absent or not sizes[1])
            batches = sum(sizes) / D(c["base"])
            assert c["native_partition"] and batches in (1, 2)
            for line in c["lines"]:
                demand[line["stock"]] += batches * D(line["buy"])
    assert demand == {x["stock"]: D(x["need"]) for x in result["shopping"]}
    assert sum(x is not None for day in result["day_delta"] for row in day for x in row) == (14 if mixed else 56)
    for label, totals in (("PC1 full only", baseline), ("PC2", result)):
        print(label, "weekly totals", totals["week"], "shopping rows", len(totals["shopping"]),
              "components", len(totals["dishes"]), "participant counts",
              [sum(bool(D(c["sizes"][i])) for c in totals["dishes"]) for i in range(2)],
              "daily signed kcal", [[str(row[0]) for row in day] for day in totals["day_delta"]],
              "evaluated", sum(x is not None for day in totals["day_delta"] for row in day for x in row))
    print("public preparation groups", sum(sum(map(D, d["sizes"])) / D(cards[d["id"]]["base"])
                                           for d in result["dishes"]))
    print("PUBLIC_RUNTIME", "3/2" if mixed else "3/3", "event domains", trace["event_domains"],
          "PC1", baseline["week_delta"], "PC2", result["week_delta"], "day", result["day_delta"][0],
          "shopping", len(demand), "mains", Counter(cards[m[0]["id"]]["ref"] for m in plan["meals"]))
    days = {}
    for event, meal in zip(plan["schedule"]["events"], plan["meals"], strict=True):
        days.setdefault(event["day"], []).append(cards[meal[0]["id"]]["ref"])
    triples = list(map(tuple, days.values()))
    print("Dated primary choices", triples)
    print("Component frequency", Counter(cards[c["id"]]["ref"] for m in plan["meals"] for c in m))
    # Compare complete servings per person, including beverages. The bounds
    # below are regressions for these two fixtures, not admission policy.
    masses, menus = [], []
    for index, meal in enumerate(plan["meals"]):
        grams = [sum(D(cards[c["id"]]["output"]) * D(c["sizes"][i]) for c in meal)
                 for i in range(2)]
        choices = data["joint_alternatives"][index]
        assert len(data["joint_grams"][index]) == len(choices)
        assert list(map(D, data["joint_grams"][index][choices.index(meal)])) == grams
        masses.append(grams)
        menus.append(tuple(cards[c["id"]]["ref"] for c in meal))
    print("Per-member meal masses", masses, "source menus", menus)
    work = _household_work(cards, plan["meals"], result["shopping"], masses)
    print("HOUSEHOLD_WORK", "3/2" if mixed else "3/3", work)
    # V4 baselines from 501f905f. Check actual independent Shopping output
    # and kitchen batches as well as total preparations and ready portions.
    before_work = {
        "rows": (179, 125), "labels_units": (144, 109),
        "batches": (83, 85), "kitchen_batches": (50, 44),
        "bread": (11, 12), "juice": (6, 5), "with_bread": (15, 18),
        "kitchen_components": (37, 33),
        "bread_measures": (17, 17), "juice_measures": (10, 8),
        "total_g": (30763, 25553),
    }
    for metric, previous in before_work.items():
        assert work[metric] < previous[int(mixed)], metric
    assert max(map(max, masses)) < 900
    assert len(set(menus[1::3])) == 7
    assert len(set(m[0] for m in menus[1::3])) >= 4
    assert all(a[0] != b[0] for a, b in zip(menus[1::3], menus[4::3]))
    assert sum(any(ref.endswith("-smoothie") for ref in m) for m in menus) <= 3
    assert sum(any(ref.startswith("SR28-11674-") for ref in m) for m in menus) <= 3
    assert all(lunch != dinner for _, lunch, dinner in triples)
    prior_week = ("121.581", "232.67") if mixed else ("675.09", "243.70")
    prior_days = ("171.083", "241.05") if mixed else ("675.09", "307.50")
    for i in range(2):
        assert abs(D(result["week_delta"][i][0])) <= D(prior_week[i])
        assert sum(abs(D(day[i][0])) for day in result["day_delta"]) <= D(prior_days[i])
    assert len(set(triples)) == 7
    if not mixed:
        assert len({b for b, _, _ in triples}) >= 3
        assert len({m for _, *mains in triples for m in mains}) >= 6
        assert all(set(today).isdisjoint(previous) for today, previous in zip(triples[1:], triples[:-1]))
        assert all(D(x) == 0 for day in [*result["day_delta"], result["week_delta"]]
                   for member in day for x in member[1:])
        # Prior public PC2 on the same complete schedule before the pool grew.
        for member, old_gap in zip(result["week_delta"], ("1084.09", "854.70"), strict=True):
            assert abs(D(member[0])) < D(old_gap)
    else:
        assert all(row[1:] == [None] * 3 for day in result["day_delta"] for row in day)
    if not mixed:
        assert any(D(c["sizes"][0]) != D(c["sizes"][1]) for m in plan["meals"] for c in m)
        for i in range(2):
            assert abs(D(result["week_delta"][i][0])) < abs(baseline["week_delta"][i][0])
            assert sum(abs(D(day[i][0])) for day in result["day_delta"]) < sum(
                abs(day[i][0]) for day in baseline["day_delta"])
    else:
        assert all(row[1:] == [None] * 3 for row in result["week_delta"])
    write(api, "save", plan=candidate(data))
    assert state(api)["plan"]["trace"]["selected_offers"] == trace["selected_offers"]
    from app.services.family_profiles_v3 import WeekSnapshotV3
    with SqlAlchemyReadOnlyScope(api.app.state.store.engine) as scope:
        snapshot = session_for(scope.adapter_connection).open_week
        fields = [snapshot.profile.effective().model_dump(mode="json"),
                  [m.model_dump(mode="json") for m in snapshot.members],
                  snapshot.schedule.model_dump(mode="json"), snapshot.catalogue_pin]
        old = snapshot.model_dump(mode="json", exclude={"solver_version"})
        for version in ("local-dated-finite-v1", "local-dated-finite-v2", "local-dated-finite-v3",
                        "local-dated-finite-v4", "local-dated-finite-v5"):
            if not version.endswith("v1"):
                old["solver_version"] = version
            restored = WeekSnapshotV3.model_validate(old)
            assert restored.token() == digest([*fields, version, snapshot.offer_pin])
            assert restored.token() != snapshot.token() == plan["token"]
    write(api, "buy", version=None)
    assert all(not D(x["buy"]) for x in state(api)["result"]["shopping"])
    clock.offset = 6
    write(api, "close", version=None)
    assert state(api)["family"]["start"] == "2027-01-13"
    assert preview(api).is_success


@pytest.mark.parametrize(
    "weights,mixed,previous_gap",
    [
        (("75", "65"), False, "607.44"),
        (("85", "55"), False, "2052.14"),
        (("75", "65"), True, "490.966"),
        (("85", "55"), True, "266.536"),
    ],
)
def test_rotation_does_not_starve_late_days(api_db, weights, mixed, previous_gap):
    """Same schedules, changed reference profiles. Prior gaps are from v4."""
    from app.persistence.sqlalchemy_core.family_pc1 import session_for
    from app.services.family_profiles import project_family
    from app.services.family_week import calculate

    api, _, _ = api_db
    full = schedule(shares=(".3", ".4", ".3"))
    first = schedule() if mixed else full
    second = schedule(roles=(B, R), shares=(".4", ".5")) if mixed else full
    people = [
        adult(schedule=first, weight_kg=weights[0]),
        adult(name="Synthetic B", sex="female", height_cm="165", weight_kg=weights[1], schedule=second),
    ]
    write(api, "profile", family=profile(api, people, "automatic"))
    cards = state(api)["cards"]
    response = preview(api)
    assert response.is_success, response.text
    data = response.json()
    plan, result = data["plan"], data["result"]
    stats = plan["trace"]["joint_days"]
    assert stats["evaluated"] + stats["omitted"] == 7 * 682 * (138 if mixed else 656) * 688
    assert stats["evaluated"] <= 7 * 2 * (16 * 16 * 2 + 4**3)
    assert stats["limited_days"] == len(stats["frontier_widths"]) == 7
    assert not result["unknown"]
    gap = sum(abs(D(row[0])) for row in result["week_delta"])
    assert gap < D(previous_gap)
    if mixed:
        assert all(row[1:] == [None] * 3 for day in [*result["day_delta"], result["week_delta"]] for row in day)
    else:
        with SqlAlchemyReadOnlyScope(api.app.state.store.engine) as scope:
            session = session_for(scope.adapter_connection)
            settings, members, _, objectives = session._snapshot_inputs()
            legacy = solve(session.cards, project_family(settings, members), objectives=objectives)
            baseline, _ = calculate(session.cards, legacy, session.inventory(), session.today, objectives=objectives)
        print("PC1 full", weights, baseline["week_delta"])
        for i in range(2):
            assert abs(D(result["week_delta"][i][0])) < abs(baseline["week_delta"][i][0])
        assert all(D(x) == 0 for day in [*result["day_delta"], result["week_delta"]] for row in day for x in row[1:])
    meals = plan["meals"]
    masses = [[sum(D(cards[c["id"]]["output"]) * D(c["sizes"][i]) for c in meal)
               for i in range(2)] for meal in meals]
    work = _household_work(cards, meals, result["shopping"], masses)
    menus = [tuple(c["id"] for c in meal) for meal in meals]
    print("SENSITIVITY", weights, "3/2" if mixed else "3/3", result["week_delta"], stats, work,
          [len(set(menus[i::3])) for i in range(3)])
    assert work["peak_g"] < 900
    assert work["bread"] < (12 if mixed else 11)
    assert work["juice"] < 4
    assert work["kitchen_batches"] < (43 if mixed else 48)
    assert work["batches"] < (82 if mixed else 81)
    assert len(set(menus[1::3])) >= 5
    assert all(a[0] != b[0] for a, b in zip(menus[1::3], menus[2::3], strict=True))
    assert len({tuple(m[0] for m in menus[i:i + 3]) for i in range(0, 21, 3)}) == 7


def test_native_amounts_fail_closed_on_drift_exclusions_and_partial_batches(api_db):
    from app.services.family_week import eligible, whole_preparations, Person

    api, _, _ = api_db
    cards = {key: c for key, c in state(api)["cards"].items() if c.get("native_partition")}
    assert len(cards) == len(authority.NATIVE_PINS)
    for name in ("молочные", "пшеница", "глютен", "грецкий орех", "рис"):
        family = Family(start=START, people=[Person(name="A", servings=1, goals=[None] * 4, avoid=name)])
        assert not eligible(cards, family)
    for ref, grams, macros in (
        ("SR28-20037-202", "202", ["248", "5.54", "1.95", "51.67"]),
        ("SR28-20445-158", "158", ["205", "4.25", "0.44", "44.51"]),
    ):
        rice = cards[authority.NATIVE_PINS[ref][0]]
        assert rice["output"] == grams and rice["macros"] == macros
        line, = rice["lines"]
        assert line["qty"] == line["buy"] == grams and line["unit"] == "g"
        assert "готовый к употреблению" in line["name"]
    seen = set()
    for rule in authority.reviewed_decisions():
        for part in rule.components:
            card = cards[part.card_id]
            indices = tuple(range(len(part.factors)))
            assert authority._component(part, cards, indices, len(indices))
            seen.add(part.ref)
            assert not authority._component(part, {part.card_id: dict(card, output="1")}, indices, len(indices))
            assert not authority._component(part, {part.card_id: dict(card, historical=True)}, indices, len(indices))
            assert not whole_preparations(card, [D(".5"), D(".5")])
            if D(card["base"]) == 2:
                assert not whole_preparations(card, [D(1), D(0)])
                partial = replace(part, factors=(D(1), D(0)), member_grams=(part.output_g, D(0)),
                                  batch_factor=D(1), batch_output_g=part.output_g,
                                  scale_evidence="WHOLE_BATCHES:1:SERVES:2")
                assert not authority._component(partial, cards, indices, len(indices))
    assert seen == set(authority.NATIVE_PINS)


def test_manual_native_meal_rejects_duplicate_side_and_incomplete_batch(api_db):
    api, path, _ = api_db
    write(api, "profile", family=profile(api, [adult(), adult(name="B")]))
    response = preview(api)
    assert response.is_success, response.text
    plan = candidate(response.json())
    cards = {c["ref"]: c for c in state(api)["cards"].values() if c.get("native_partition")}
    before = facts(path)

    def portion(ref, sizes=("1", "1")):
        return dict(id=cards[ref]["id"], sizes=list(sizes))

    # Expanded automatic structures never widen the manual contract.
    original = deepcopy(plan["meals"][0])
    plan["meals"][0] = [portion("mushroom-and-spring-onion-omelette"), portion("SR28-18001-99")]
    assert preview(api, plan=plan).status_code == 409
    plan["meals"][0] = original
    for ref in ("chicken-and-spinach-burritos", "quinoa-stuffed-butternut-squash"):
        plan["meals"][2] = [portion(ref)]
        assert preview(api, plan=plan).is_success
        plan["meals"][2].append(portion("SR28-11674-299"))
        denied = preview(api, plan=plan)
        assert denied.status_code == 409 and "Гарнир" in denied.text
        assert api.post("/family-api/commit", json=cmd(api, "save", plan=plan)).status_code == 409
        plan["meals"][2] = [portion(ref, (".5", ".5"))]
        denied = preview(api, plan=plan)
        assert denied.status_code == 409 and "целая закладка" in denied.text
    assert facts(path) == before


def _linked_person(row, **changes):
    fields = ("name", "servings", "mode", "goals", "avoid", "like", "allergies", "member_id",
              "member_token", "birth_date", "sex", "height_cm", "weight_kg", "activity_level", "goal")
    return {**{k: row[k] for k in fields}, "schedule": current(row), **changes}


def test_reinstalled_catalogue_cannot_expand_a_historical_assignment(api_db, monkeypatch):
    from app import family_web
    from app.services.family_catalogue import recipe_snapshot

    api, path, _ = api_db
    breakfast = schedule((B,), ("1",))
    write(api, "profile", family=profile(api, [adult(schedule=breakfast),
          adult(name="B", schedule=breakfast)]))
    cards = state(api)["cards"]
    refs = {c["ref"]: k for k, c in cards.items() if c.get("native_partition")}
    ref = "apple-and-muesli-smoothie"
    drink = refs[ref]
    main = refs["welsh-leek-rarebit"]
    # Also exercise a variable manual serving without the native 0/1 guard.
    other = next(k for k, c in cards.items() if c["role"] == "drink"
                 and not c.get("native_partition") and not c["batch"] and c["lines"]
                 and all(line["buy"] is not None for line in c["lines"]))
    first = candidate(preview(api).json())
    first["meals"] = [[dict(id=main, sizes=["1", "1"])] for _ in range(7)]
    first["meals"][0].append(dict(id=drink, sizes=["1", "0"]))
    first["meals"][1].append(dict(id=other, sizes=["1", ".5"]))
    save, receipt = write(api, "save", plan=first)
    original = state(api)
    load = family_web.load_local

    def withdraw(catalogue, sources):
        load(catalogue, sources)
        catalogue.cards = {k: c for k, c in catalogue.cards.items() if recipe_snapshot(c)["id"] not in (drink, other)}

    monkeypatch.setattr(family_web, "load_local", withdraw)
    with TestClient(build(path), base_url="http://127.0.0.1", headers={"x-family-week": "1"}) as reopened:
        view = state(reopened)
        assert view["cards"][drink]["historical"] and drink not in view["allowed_by_event"][0]
        assert view["result"]["week"] == original["result"]["week"]
        pinned = candidate(view)
        assert preview(reopened, plan=pinned).is_success
        assert reopened.post("/family-api/commit", json=save).json() == receipt
        before = facts(path)
        # Neither the same total assigned to B, an extra 296 kcal, a larger
        # factor, nor a move to an unpinned breakfast is authorized.
        for sizes, index in ((["1", "1"], 0), (["0", "1"], 0), (["2", "0"], 0), (["1", "0"], 1)):
            forged = deepcopy(pinned)
            forged["meals"][0].pop()
            forged["meals"][index].append(dict(id=drink, sizes=sizes))
            response = preview(reopened, plan=forged)
            assert response.status_code == 409 and "редакция" in response.json()["error"]
            denied = reopened.post("/family-api/commit", json=cmd(reopened, "save", plan=forged))
            assert denied.status_code == 409 and "редакция" in denied.json()["error"]
            assert facts(path) == before
        assert view["cards"][other]["historical"]
        redistributed = deepcopy(pinned)
        redistributed["meals"][1][1]["sizes"] = [".5", "1"]
        assert preview(reopened, plan=redistributed).status_code == 409
        assert reopened.post("/family-api/commit", json=cmd(reopened, "save", plan=redistributed)).status_code == 409
        assert facts(path) == before
        # The saved assignment remains buyable, and replacing it revokes
        # the historical position even though the catalogue has not changed.
        write(reopened, "buy", version=None)
        assert state(reopened)["result"]["week"] == original["result"]["week"]
        changed = deepcopy(pinned)
        changed["meals"][0][1] = dict(id=refs["peach-and-raspberry-smoothie"], sizes=["1", "1"])
        changed["meals"][1][1]["sizes"] = [".5", ".5"]
        assert preview(reopened, plan=changed).is_success
        write(reopened, "save", plan=changed)
        assert preview(reopened, plan=pinned).status_code == 409
        write(reopened, "buy", version=None)


def test_open_automatic_profile_reorder_preserves_ids_and_pending_schedule(api_db):
    import json

    api, path, clock = api_db
    breakfast = schedule((B,), ("1",))
    write(api, "profile", family=profile(api, [adult(schedule=breakfast),
          adult(name="B", sex="female", height_cm="165", weight_kg="60", schedule=breakfast)], "automatic"))
    generated = preview(api)
    assert generated.is_success, generated.text
    write(api, "save", plan=candidate(generated.json()))
    a, b = state(api)["family"]["people"]
    write(api, "schedule", schedule=dict(schema_version=3, people={
        b["member_id"]: schedule((B, R), (".4", ".6"), b["schedule"]["token"])}))
    before = state(api)
    old = facts(path)
    a, b = before["family"]["people"]
    command, receipt = write(api, "profile", family=profile(
        api, [_linked_person(b), _linked_person(a)], "automatic"))
    result = preview(api)
    assert result.is_success, result.text
    assert api.post("/family-api/commit", json=command).json() == receipt
    after = state(api)
    assert after["schedule_pending"] and after["family"]["people"] == [a, b]
    assert after["plan"] == before["plan"]
    assert result.json()["plan"]["trace"]["selected_offers"] == before["plan"]["trace"]["selected_offers"]
    for table in ("family_history", "member_meal_pattern_selections", "household_members"):
        assert old[table] == facts(path)[table]
    # Simulate settings already stored by the earlier implementation. A read
    # repairs only the projection, never the older receipt or persisted history.
    with sqlite3.connect(path) as db:
        raw = json.loads(db.execute("SELECT profile FROM family_space").fetchone()[0])
        assert [p["member_id"] for p in raw["people"]] == [a["member_id"], b["member_id"]]
        raw["people"].reverse()
        db.execute("UPDATE family_space SET profile=?", (json.dumps(raw),))
    legacy = facts(path)
    assert state(api)["plan"] == before["plan"]
    assert preview(api).json()["plan"]["meals"] == result.json()["plan"]["meals"]
    assert facts(path) == legacy
    write(api, "save", plan=candidate(result.json()))
    write(api, "buy", version=None)
    clock.offset = 6
    write(api, "close", version=None)
    next_week = state(api)["family"]["people"]
    assert [row["member_id"] for row in next_week] == [a["member_id"], b["member_id"]]
    assert [len(row["schedule"]["weekdays"][0]) for row in next_week] == [1, 2]


def _unstreamed_pin(offers):
    """Reference encoding from #431, including sort order and all evidence."""
    events = [
        (str(day), role, occurrence, [asdict(o) for o in sorted(rows, key=lambda x: x.evidence_pin)])
        for (day, role, occurrence), rows in sorted(offers.events.items())
    ]
    return digest([offers.policy, offers.authority_pin, events])


def test_offer_pin_uses_exact_legacy_bytes():
    from app.services.family_joint_selection import (
        JointMealOffer,
        JointOfferSet,
        QuantityOffer,
    )

    empty = JointOfferSet('Проверка "версии"', {}, "пакет")
    assert empty.pin() == _unstreamed_pin(empty)
    component = QuantityOffer("блюдо", (D("1.000"), D(0)), "порция")
    meal = JointMealOffer((component,), "z", {"масса": D("1.00"), "ref": 'abc"\\'})
    rows = (meal, replace(meal, evidence_pin="a"))
    offered = replace(empty, events={(START, B, 2): rows, (START, B, 1): ()})
    assert offered.pin() == _unstreamed_pin(offered)
    before = offered.pin()
    meal.authority["масса"] = D(1)
    assert before != offered.pin() == _unstreamed_pin(offered)


def test_repeated_evidence_fields_keep_exact_authority():
    from app.services.family_joint_selection import OfferEvidenceEncoder

    decision = {"name": 'Каша, "тест"', "grams": (D("1.000"), D("0.5"))}
    first = {"decision": decision, "day": "2027-01-06", "recipients": ["A", "B"]}
    cases = [
        first,
        dict(first, day="2027-01-07"),
        dict(first, recipients=["B", "A"]),
        dict(first, decision={**decision, "grams": (D(1), D("0.5"))}),
        {**first, 'extra"field': None},
    ]
    encoder = OfferEvidenceEncoder()
    pins = [encoder.pin(case) for case in cases]
    assert pins == [digest(case) for case in cases]
    assert len(set(pins)) == len(cases)
    decision["name"] = "Изменено"
    assert OfferEvidenceEncoder().pin(first) == digest(first) != pins[0]


def _assert_week_transport(compressed, plain):
    # TestClient transparently decodes gzip. Content-Length counts the wire bytes.
    assert compressed.status_code == plain.status_code == 200
    assert compressed.headers["content-encoding"] == "gzip"
    assert "content-encoding" not in plain.headers
    for response in (compressed, plain):
        assert response.headers["cache-control"] == "no-store"
        assert "accept-encoding" in response.headers["vary"].lower()
    assert compressed.content == plain.content
    assert int(plain.headers["content-length"]) == len(plain.content)
    assert int(compressed.headers["content-length"]) < len(plain.content) // 2


def test_week_encoding_and_legacy_receipts(api_db, monkeypatch):
    from app.services.family_joint_selection import JointOfferSet

    api, path, _ = api_db
    rules = _test_rules(state(api)["cards"])
    monkeypatch.setattr(authority, "APPROVED_LOCAL_CLASSES", ())
    monkeypatch.setattr(authority, "APPROVED_LOCAL_DECISIONS", rules)
    write(api, "profile", family=profile(api, [adult(), adult(name="B")], "automatic"))
    request = {"schema_version": 3, "revision": state(api)["revision"]}
    before = facts(path)
    with monkeypatch.context() as legacy:
        legacy.setattr(JointOfferSet, "pin", _unstreamed_pin)
        plain = api.post("/family-api/preview", json=request, headers={"Accept-Encoding": "identity"})
    encoded = api.post("/family-api/preview", json=request, headers={"Accept-Encoding": "br, GZip;q=1, identity;q=0"})
    _assert_week_transport(encoded, plain)
    assert facts(path) == before

    # A proposal from the previous encoding must still save and reopen exactly.
    data = plain.json()
    write(api, "save", plan=candidate(data))
    before = facts(path)
    reopened = api.get("/family-api/state", headers={"Accept-Encoding": "gzip"})
    opted_out = api.get("/family-api/state", headers={"Accept-Encoding": "gzip;q=0, identity"})
    _assert_week_transport(reopened, opted_out)
    assert reopened.json()["plan"] == data["plan"]
    assert reopened.json()["joint_alternatives"] == data["joint_alternatives"]
    assert reopened.json()["joint_grams"] == data["joint_grams"]
    stale = api.post("/family-api/preview", json=request, headers={"Accept-Encoding": "gzip"})
    assert stale.status_code == 409 and "content-encoding" not in stale.headers
    assert facts(path) == before


def test_automatic_offer_reuse_is_request_local(api_db, monkeypatch):
    """Count complete resolutions, not machine-dependent milliseconds."""
    from app.persistence.sqlalchemy_core import family_pc2

    api, _, _ = api_db
    monkeypatch.setattr(authority, "APPROVED_LOCAL_CLASSES", ())
    rules = _test_rules(state(api)["cards"])
    monkeypatch.setattr(authority, "APPROVED_LOCAL_DECISIONS", rules)
    write(api, "profile", family=profile(api, [adult(), adult(name="B")], "automatic"))
    revision = state(api)["revision"]
    calls = []

    def resolve(*args, **kwargs):
        offers = authority.resolve_local_offers(*args, **kwargs)
        calls.append(offers)
        return offers

    monkeypatch.setattr(family_pc2, "resolve_local_offers", resolve)
    request = dict(schema_version=3, revision=revision)
    generated = api.post("/family-api/preview", json=request)
    assert generated.is_success and len(calls) == 1
    trace = generated.json()["plan"]["trace"]
    assert calls[0].pin() == _unstreamed_pin(calls[0]) == trace["offer_set_pin"]
    assert calls[0].authority_pin == digest([asdict(rule) for rule in rules])
    assert all(o.evidence_pin == digest(o.authority) for rows in calls[0].events.values() for o in rows)
    assert len({r["evidence_pin"] for r in trace["selected_offers"]}) == 21
    save = api.post("/family-api/commit", json=dict(
        **request, action="save", key=str(uuid4()), plan=candidate(generated.json())))
    assert save.is_success and len(calls) == 2
    request["revision"] = save.json()["revision"]
    repeated = api.post("/family-api/preview", json=request)
    assert repeated.is_success and len(calls) == 3
    assert repeated.json()["plan"]["trace"]["selected_offers"] == trace["selected_offers"]
    monkeypatch.setattr(authority, "APPROVED_LOCAL_DECISIONS", ())
    assert api.post("/family-api/preview", json=request).status_code == 409


def test_v5_preserves_all_prior_whole_menu_decisions():
    old = authority.compile_decision_classes(authority.APPROVED_LOCAL_CLASSES[:11])
    assert len(old) == 621
    assert digest([asdict(d) for d in old]) == "04c4cc42769ba5647013e115ba878a9ca81112b3289c875399398be0d14b12ae"
    current = authority.reviewed_decisions()
    previous = authority.compile_decision_classes(authority.APPROVED_LOCAL_CLASSES[:23])
    assert len(previous) == 1594
    assert digest([asdict(d) for d in previous]) == "2711db1f064385745a4d876ce2bffc64156ff22128322b427b6cb8d7d59f97ad"
    assert len(current) == 2164 and set(old) <= set(previous) <= set(current)
    for rule in set(current) - set(previous):
        primary, *others = [part.ref for part in rule.components]
        if primary in {"thai-style-noodles-with-gingered-pork", "beef-chop-suey", "tomato-and-tuna-pasta"}:
            assert "vietnamese-crunchy-peanut-salad" not in others
        if any(ref in {"SR28-20037-202", "SR28-20445-158"} for ref in others):
            assert others[0] in {"SR28-20037-202", "SR28-20445-158"}
            assert not any(ref in {"SR28-18001-99", "SR28-28306-68", "SR28-18029-139"} for ref in others)
