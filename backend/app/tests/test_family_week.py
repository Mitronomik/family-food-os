from datetime import date, timedelta
from decimal import Decimal as D
from uuid import uuid4

from fastapi.testclient import TestClient

from app.family_web import build


def client(path):
    return TestClient(build(path), base_url="http://127.0.0.1", headers={"x-family-week": "1"})


def test_week(tmp_path):
    path = tmp_path / "week.db"
    api = client(path)
    state = api.get("/family-api/state").json()
    print({k: (v["found"], v["imported"], v["duplicates"], len(v["skipped"]))
           for k, v in state["report"].items()})
    assert sum(r["found"] for r in state["retained"].values()) == 1039
    print({k: (v["found"], v["matched"], v["duplicates"], len(v["missing"]))
           for k, v in state["retained"].items()})
    assert state["report"]["МР-2019"]["cards"] == 214
    assert state["report"]["FNS430"]["found"] == 41
    assert state["report"]["FNS430"]["duplicates"] == 2
    assert state["report"]["PR70"]["cards"]==68
    assert state["report"]["PR70"]["lines"]==991
    assert state["retained"]["USSR82_PR70_historical"]["matched"]>=66
    salad = next(x for x in state["cards"].values() if x["ref"]=="USSR82-55")
    assert [D(x["qty"]) for x in salad["lines"]]==[810,200]
    assert len(state["cards"]) > 500
    assert not any(line["name"].lower() in {"привар", "варка крупным куском",
                                            "филе без кожи, костей", "мясо бескостное"}
                   for c in state["cards"].values() for line in c["lines"])
    person = dict(name="А", servings="1", goals=[2100, None, None, None], avoid="рыба")
    family = dict(start=str(date.today()), people=[person, dict(person, name="Б", servings=".5")])
    preview = api.post("/family-api/preview", json=dict(family=family)).json()
    plan = preview["plan"]
    assert len(plan["meals"]) == 21
    assert len(preview["result"]["days"]) == 7
    assert not preview["result"]["unknown"]
    import copy
    override = copy.deepcopy(plan)
    override["meals"][0][0]["supplied"] = {"0":"100"}
    assert api.post("/family-api/preview", json=dict(family=family,plan=override)).status_code==409
    assert all("рыб" not in state["cards"][d["id"]]["title"].lower()
               for d in preview["result"]["dishes"])
    url = "/family-api/commit"

    def command(revision, action, **data):
        return dict(revision=revision, key=str(uuid4()), action=action, **data)

    rev = state["revision"]
    save = command(rev, "save", plan=plan)
    assert api.post(url, json=save).status_code == 200
    assert api.post(url, json=dict(save, action="buy")).status_code == 409
    assert api.post(url, json=command(rev, "buy")).status_code == 409
    api = client(path)
    assert api.get("/family-api/state").json()["plan"] == plan
    row = preview["result"]["shopping"][0]
    stock = command(rev+1, "stock", amount="0.5", stock=row["stock"])
    assert api.post(url, json=dict(stock, expires=str(date.today()-timedelta(days=1)))).status_code == 409
    assert api.post(url, json=stock).is_success
    updated = api.get("/family-api/state").json()["result"]["shopping"]
    assert any(x["stock"] == row["stock"] and D(x["covered"]) > 0 for x in updated)
    buy = command(rev+2, "buy")
    assert api.post(url, json=buy).is_success
    assert api.post(url, json=buy).is_success
    assert not any(D(x["buy"]) for x in api.get("/family-api/state").json()["result"]["shopping"])
    close = command(rev+3, "close")
    assert api.post(url, json=close).is_success
    assert api.post(url, json=close).is_success
    assert api.get("/family-api/state").json()["closed"]
    assert api.post(url, json=command(rev+4, "close")).status_code == 409
    assert not client(tmp_path / "other.db").get("/family-api/state").json()["inventory"]
    assert api.get("/family-api/state", headers={"origin": "http://example.org"}).status_code == 403
    assert api.post(url, json=command(rev+4, "profile", family=family)).status_code == 409
    plan["people"][0]["allergies"] = "арахис"
    assert api.post("/family-api/preview", json={"family": dict(family, people=plan["people"])}).status_code == 409



def test_legacy_to_family_and_scaling(tmp_path):
    from app.db.config import DatabaseConfig, REPOSITORY_ROOT
    from app.db.migrations import apply_migrations, current_migrations
    from app.services.family_catalogue import Catalogue
    from app.services.family_week import Plan, calculate

    cfg = DatabaseConfig(tmp_path / "upgrade.db")
    assert apply_migrations(cfg)[-1] == "0047_meal_plan_initial_admission_receipts"
    assert apply_migrations(cfg, family_week=True) == ["0048_family_week"]
    assert apply_migrations(cfg, family_week=True) == []
    assert "0048_family_week" in current_migrations(cfg)
    c = Catalogue(REPOSITORY_ROOT / "data")
    c.seeds()
    code = "POTATO"
    c.foods[code] = dict(c.foods[code], edible_fraction="0.8")
    assert c.line("Картофель", D(80), net=True, code=code)["buy"] == 100
    assert c.line("Картофель", D(80), net=True, gross=D(110), code=code)["buy"] == 110
    card = next(x for x in c.cards.values() if x["base"] == 6)
    person = dict(name="А",servings=1,goals=[None]*4)
    plan = Plan(start=date.today(), people=[person], meals=[[dict(id=card["id"], sizes=["2.4"])]
                                                         for _ in range(21)])
    out, _ = calculate(c.cards, plan, [], date.today())
    assert out["dishes"][0]["quantities"][0] == card["lines"][0]["qty"] * D(4)/10


def test_restrictions_and_rollback(tmp_path, monkeypatch):
    from app.persistence.sqlalchemy_core.family_week import Session
    import pytest
    api = client(tmp_path / "limits.db")
    s = api.get("/family-api/state").json()
    url = "/family-api/commit"
    profile = dict(start=s["today"], people=[dict(name="А", servings=1, goals=[None]*4, avoid="лук")])
    data = api.post("/family-api/preview", json=dict(family=profile)).json()
    assert not any(s["cards"][cid]["ref"] in {"FNS430:p14","R1-22","R1-15"}
                   for cid in data["allowed"])
    plan = data["plan"]
    save = dict(action="save",key=str(uuid4()),revision=s["revision"],plan=plan)
    assert api.post(url,json=save).is_success
    rev = s["revision"]+1
    buy = dict(action="buy",key=str(uuid4()),revision=rev)
    original = Session.movement

    def fail(self,*args):
        original(self,*args)
        raise RuntimeError("after movement")

    with monkeypatch.context() as m:
        m.setattr(Session,"movement",fail)
        with pytest.raises(RuntimeError, match="after movement"):
            api.post(url,json=buy)
    assert api.get("/family-api/state").json()["inventory"] == []
    profile["people"][0]["allergies"]="рыба"
    update = dict(action="profile",family=profile,key=str(uuid4()),revision=rev)
    assert api.post(url,json=update).is_success
    assert api.post(url,json=buy).status_code==409
    assert api.post(url,json=dict(buy,revision=rev+1)).status_code==409
    assert api.post(url,json=dict(save,revision=rev+1,key=str(uuid4()))).status_code==409
    assert "plan" not in api.get("/family-api/state").json()



def test_catalogue_expiry_and_held_versions(tmp_path):
    from app.persistence.sqlalchemy_core.family_week import query
    from app.persistence.sqlalchemy_core.uow import SqlAlchemyUnitOfWork
    api = client(tmp_path / "age.db")
    s = api.get("/family-api/state").json()
    assert s["report"]["СССР-1982"]["cards"] == 350
    assert len(s["report"]["СССР-1982"]["skipped"]) == 347
    assert s["report"]["School2022"]["imported"] >= 40
    url = "/family-api/commit"
    profile = dict(start=str(date.today()+timedelta(days=2)),
                   people=[dict(name="А",servings="1",goals=[None]*4)])
    data = api.post("/family-api/preview",json={"family":profile}).json()
    plan = data["plan"]
    def write(action, **args):
        body = dict(action=action,revision=s["revision"],key=str(uuid4()),**args)
        result = api.post(url,json=body)
        assert result.is_success, result.text
        s["revision"] = result.json()["revision"]
    write("save", plan=plan)
    row = data["result"]["shopping"][0]
    write("stock",stock=row["stock"],amount=10,expires=s["today"])
    expired = api.get("/family-api/state").json()
    assert D(expired["result"]["shopping"][0]["covered"]) == 0
    write("stock",stock=row["stock"],amount=row["buy"])
    write("stock",stock=row["stock"],amount=row["buy"],
          expires=str(date.today()+timedelta(days=10)))
    cid = plan["meals"][0][0]["id"]
    with SqlAlchemyUnitOfWork(api.app.state.store.engine) as u:
        query(u.adapter_connection, "UPDATE family_recipe SET active=0 WHERE id=:key",
              key=next(k for k,b in query(u.adapter_connection,"SELECT id,body FROM family_recipe") if cid in b))
        u.commit()
    assert api.get("/family-api/state").json()["cards"][cid]["historical"]
    write("buy")
    write("close")
    stock = api.get("/family-api/state").json()["inventory"]
    assert any(x["stock"]==row["stock"] and not x["expires"] and D(x["quantity"])==D(row["buy"])
               for x in stock)



def test_invalid_private_files_do_not_publish_partial_data(tmp_path):
    (tmp_path / "russian_normative_recipes_v22_13_checkpoint.zip").write_bytes(b"")
    (tmp_path / "FamilyFoodOS-corpus-0.3.0-2026-09-20.zip").write_bytes(b"")
    api = TestClient(build(tmp_path/"new.db",tmp_path), base_url="http://127.0.0.1",
                     headers={"x-family-week":"1"})
    state = api.get("/family-api/state").json()
    assert "архив" in state["report"]["СССР-1982"]["skipped"]
    assert "архив" in state["report"]["School2022"]["skipped"]
    assert state["report"]["СССР-1982"]["imported"] == 9
    assert state["report"]["R4"]["imported"] == 1
    assert state["report"]["R1"]["imported"] >= 6
