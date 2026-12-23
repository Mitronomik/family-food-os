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


def test_household_source_data_and_reload(tmp_path):
    api = client(tmp_path/"family.db")
    s = api.get("/family-api/state").json()
    cards = list(s["cards"].values())
    broccoli = next(x for x in cards if x["ref"]=="R3-01" and not x["variant"])
    fajita = next(c for c in cards if c["ref"]=="CACFP6-CHICKEN-FAJITA")
    lime = next(x for x in fajita["lines"] if x["code"]=="LIME_JUICE")
    assert D(lime["buy"])==60 and lime["unit"]=="ml"
    oatmeal = next(c for c in cards if c["ref"]=="CACFP6-SPICED-OATMEAL")
    margarine = next(x for x in oatmeal["lines"] if x["code"]=="MARGARINE")
    assert D(margarine["buy"])==D("28.349523125") and margarine["unit"]=="g"
    burrito = next(c for c in cards if c["ref"]=="CACFP6-BEAN-BURRITO-BOWL")
    assert all("authoritative source subrecipe" not in x["note"] for x in burrito["lines"])
    assert any(D(x["qty"])==750 and x["unit"]=="ml" for x in burrito["lines"])
    sandwich = next(x for x in cards if x["source"]=="R4")
    assert sandwich["lines"][1]["stock"] == broccoli["lines"][-1]["stock"]
    eggs = next(x for x in cards if x["ref"]=="R1-23")
    assert eggs["steps"] and eggs["role"]=="breakfast" and D(eggs["macros"][0])==149
    assert D(broccoli["base"])==100
    assert D(broccoli["lines"][0]["qty"]) == D("13.5")*D("453.59237")
    assert D(broccoli["lines"][0]["buy"]) == D("22.125")*D("453.59237")
    assert s["retained"]["RECIPE_ASSEMBLY_R3_review"]["matched"] == 7
    family = dict(start=str(date.today()),people=[dict(name="А",servings=".5",goals=[2100,None,None,None])])
    plan = api.post("/family-api/preview",json=dict(family=family)).json()["plan"]
    assert api.post("/family-api/commit",json=dict(action="save",key=str(uuid4()),
                    revision=s["revision"],plan=plan)).is_success
    assert api.get("/family-api/state").json()["family"]["people"]==plan["people"]


def test_private_catalogue_if_provided(tmp_path):
    import os
    from pathlib import Path
    import pytest
    if not os.getenv("FAMILY_TEST_SOURCES"):
        pytest.skip("Optional private archives not supplied")
    sources = Path(os.environ["FAMILY_TEST_SOURCES"])
    path = tmp_path/"local.db"
    api = TestClient(build(path,sources),base_url="http://127.0.0.1",headers={"x-family-week":"1"})
    state = api.get("/family-api/state").json()
    cards = list(state["cards"].values())
    for name,total in [("СССР-1982",350),("МР-2019",214),("School2022",265),("ДОУ-25",54),("ЭКОДИЕТ",21)]:
        direct = {c["ref"] for c in cards if c["source"]==name}
        aliases = {x[1] for c in cards for x in c["aliases"] if x[0]==name}
        assert len(direct|aliases)==total
        assert len(direct)==(128 if name=="МР-2019" else total)
    assert state["retained"]["v03_RU-MR-2019"]["duplicates"]==86
    assert state["report"]["PR70"]["duplicates"]==367
    assert state["report"]["СССР-1982"]["lines"]==6179
    assert sum(len(c.get("routes",[])) for c in cards)==471
    assert all(len(c["lines"])>2 for c in cards if c["ref"] in ("USSR82-506","USSR82-671"))
    assert not any("Масса запеченных макарон" in x["note"] for c in cards for x in c["lines"])
    assert not any(x["name"]=="готовая лапша" for c in cards if c["ref"]=="DOU25-09" for x in c["lines"])
    originals = [c for c in cards if c.get("pdf_sha256")]
    assert len(originals)==28
    assert all(c["steps"] and None not in c["macros"] for c in originals)
    tuna = next(c for c in originals if c["ref"]=="CACFP6-TUNA-SALAD-SANDWICH")
    assert list(map(D,tuna["macros"]))==[208,17,7,23]
    assert all(x["buy"] is not None for c in originals for x in c["lines"])
    borscht = next(c for c in cards if c["ref"] == "USSR82-175" and c["panels"])
    assert borscht["macros"] == [None]*4
    assert all(p["kind"] == "input" for p in borscht["panels"])
    assert state["profiles"]==8291
    assert api.get("/family-api/foods?q=169986").json()[0]["id"]==169986
    data = api.post("/family-api/technology",json={"route":"PATH_FY00081","grams":1000}).json()
    assert D(data["output"])==468 and D(data["macros"][0])==D("107.64")
    assert any(k=="Витамин C" and D(v)==D("187.98") for k,v,u in data["retained"])
    assert api.post("/family-api/technology",json={"route":"unknown","grams":1000}).status_code==409
    assert build(path,sources).state.store.read()["revision"]==state["revision"]
    print(len(cards),len(set(x["title"] for x in cards)),sum(bool(x["steps"]) for x in cards),
          sum(all(y is not None for y in x["macros"]) for x in cards))
    print({k:(r["matched"],r["duplicates"],r["missing"]) for k,r in state["retained"].items()})


def test_old_stock_keys_and_changed_exclusion(tmp_path,monkeypatch):
    from app.services.family_catalogue import compatible_stock, digest, stock_id, legacy_targets
    from app.services.family_week import Problem
    import app.persistence.sqlalchemy_core.family_week as persistence
    old = dict(name="Вода",unit="g",basis="нетто",stock=digest(["вода","g","нетто"])[:32])
    assert compatible_stock(old)==stock_id("Вода питьевая","g","нетто")
    assert compatible_stock(old)!=stock_id("Вода питьевая","g","брутто")
    assert compatible_stock(old)!=stock_id("Вода питьевая","g","по карте")
    assert compatible_stock(dict(old,stock="different-package"))=="different-package"
    stocks = {old["stock"]: old}
    assert legacy_targets(stocks, [{"lines": [old]}]) == {old["stock"]: compatible_stock(old)}
    assert not legacy_targets(stocks, [{"lines": [old, dict(old, note="иная форма")]}])
    api = client(tmp_path/"older.db")
    s = api.get("/family-api/state").json()
    family = dict(start=str(date.today()),people=[dict(name="А",servings="1",goals=[None]*4)])
    plan = api.post("/family-api/preview",json=dict(family=family)).json()["plan"]
    url = "/family-api/commit"
    result = api.post(url,json=dict(action="save",key=str(uuid4()),revision=s["revision"],plan=plan))
    assert result.is_success
    def conflict(*args):
        raise Problem("Блюдо недоступно с текущими исключениями.")
    monkeypatch.setattr(persistence,"calculate",conflict)
    recovery = api.get("/family-api/state").json()
    assert recovery["warning"] and "plan" not in recovery and recovery["family"]["people"]==plan["people"]
    assert api.post(url,json=dict(action="buy",key=str(uuid4()),revision=recovery["revision"])).status_code==409


def test_required_exclusion_wins_over_favourite_and_edited_meal(tmp_path):
    api = client(tmp_path/"exclusions.db")
    cards = api.get("/family-api/state").json()["cards"]
    fish = next(k for k,c in cards.items() if c["ref"]=="FNS4-OVEN-FRIED-FISH")
    family = dict(start="2026-12-23",people=[dict(name="А",servings=1,goals=[None]*4,
                                               avoid="глютен",like="Рыба в духовке")])
    data = api.post("/family-api/preview",json={"family":family}).json()
    assert fish not in data["allowed"]
    assert all(not any(term in x["name"].lower() for term in ("сухар","паниров","булгур","ячнев"))
               for k in data["allowed"] for x in cards[k]["lines"])
    plan = data["plan"]
    assert all(d["id"] != fish for meal in plan["meals"] for d in meal)
    plan["meals"][1][0]["id"] = fish
    assert api.post("/family-api/preview",json=dict(family=family,plan=plan)).status_code==409
    assert api.post("/family-api/commit",json=dict(action="save",key=str(uuid4()),
                    revision=data["revision"],plan=plan)).status_code==409


def test_declarations_survive_duplicates_in_either_order():
    from app.db.config import REPOSITORY_ROOT
    from app.services.family_catalogue import Catalogue, record_panel
    from app.services.family_week import Plan, calculate

    original = Catalogue(REPOSITORY_ROOT / "data")
    original.mr()
    dish = next(c for c in original.cards.values() if c["ref"] == "APPENDIX_5/8.12"
                and "conflict" in c["macro_basis"])
    panels = [p for p in dish["panels"] if p["kind"] == "published"]
    assert {p["ref"]: p["values"][1] for p in panels} == {
        "APPENDIX_5/8.12": D("1"), "APPENDIX_7/8.12": D("1.1"), "APPENDIX_8/8.12": D("1.1")}
    for order in (panels, reversed(panels)):
        c = Catalogue(REPOSITORY_ROOT / "data")
        for p in order:
            card = c.add(p["source"], p["ref"], dish["title"], dish["role"], dish["lines"],
                         output=dish["output"], variant=p["variant"], url=p["url"], macros=p["values"])
        assert len(c.cards) == 1
        assert [x for x in card["panels"] if x["kind"] == "published"] == panels
        assert card["macros"] == [81, None, 5, D("6.2")]
        assert card["macro_basis"][1] == "conflict"

    # Stage precedence, independent of adapters. An input cannot fill a gap.
    c = Catalogue(REPOSITORY_ROOT / "data")
    line = c.line("Рис", D(100), code="RICE_WHITE", net=True)
    raw = c.add("Тест", "1", "Рис", "side", [line], batch=True)
    assert raw["panels"][0]["kind"] == "input" and raw["panels"][0]["values"][1] > 0
    assert raw["macros"] == [None]*4
    plan = Plan(start=date.today(), people=[dict(name="А", servings=1, goals=[2000]*4)],
                meals=[[dict(id=raw["id"], sizes=[1])] for _ in range(21)])
    out, _ = calculate(c.cards, plan, [], date.today())
    assert out["week"] == out["week_delta"] == [[None]*4]
    record_panel(raw, [81, None, None, None], "A", "1")
    record_panel(raw, [82, None, 5, None], "B", "2", kind="estimated")
    assert raw["macros"] == [81, None, 5, None]
    assert raw["macro_basis"] == ["published", None, "estimated", None]


def test_stock_isolated_by_basis_form_and_unresolved_source():
    from types import SimpleNamespace
    from app.db.config import REPOSITORY_ROOT
    from app.services.family_catalogue import Catalogue, compatible_stock, digest
    from app.services.family_week import Plan, calculate

    c = Catalogue(REPOSITORY_ROOT / "data")
    c.foods["POTATO"] = dict(c.foods["POTATO"], edible_fraction="")

    def potato(**kwargs):
        return c.line("Картофель", D(80), code="POTATO", **kwargs)

    lines = [potato(gross=D(100)), potato(net=True), potato(), potato(note="очищенный", net=True)]
    c.foods["POTATO"]["edible_fraction"] = "0.8"
    lines.append(potato(net=True))
    assert lines[4]["buy"] == 100
    assert lines[0]["stock"] == lines[4]["stock"]
    assert len({x["stock"] for x in lines}) == 4
    legacy = dict(lines[0], stock=digest(["картофель", "g", "как указано"])[:32])
    assert compatible_stock(legacy) not in {x["stock"] for x in lines}
    first = c.add("Тест", "1", "Картофель", "side", lines)
    second = c.add("Тест", "2", "Картофель отварной", "side", [potato()])
    assert first["lines"][2]["stock"] != second["lines"][0]["stock"]
    plan = Plan(start=date.today(), people=[dict(name="А", servings=1, goals=[None]*4)],
                meals=[[dict(id=x["id"], sizes=[1]) for x in (first, second)] for _ in range(21)])
    initial, _ = calculate(c.cards, plan, [], date.today())
    assert len(initial["shopping"]) == 5
    for target in initial["shopping"]:
        lot = SimpleNamespace(id=uuid4(), quantity=D(5000), created_at=date.today(), expires_on=None)
        updated, spent = calculate(c.cards, plan, [(target["stock"], lot)], date.today())
        assert spent == {lot.id: target["need"]}
        for row in updated["shopping"]:
            assert row["covered"] == (row["need"] if row["stock"] == target["stock"] else 0)
    assert next(x for x in initial["shopping"] if x["stock"] == lines[0]["stock"])["need"] == 4200


def test_individual_targets_not_average_or_unconditional_rotation():
    from app.db.config import REPOSITORY_ROOT
    from app.services.family_catalogue import Catalogue
    from app.services.family_week import Family, calculate, solve

    c = Catalogue(REPOSITORY_ROOT / "data")
    c.mr()
    # With a fixed omelette, two salmon portions can match both targets.
    # Rotating to hake for variety alone cannot.
    pool = {cid: x for cid, x in c.cards.items()
            if (x["ref"], x["macros"][0]) in {("APPENDIX_5/4.2", 112),
                ("APPENDIX_5/3.1а", 168), ("APPENDIX_5/3.2", 54)}}
    assert len(pool) == 3

    def run(a, b, protein=None):
        family = Family(start=date(2026, 12, 23), people=[
            dict(name="А", servings=4, goals=[a,protein,None,None]),
            dict(name="Б", servings=2, goals=[b,None if protein is None else protein/2,None,None])])
        plan = solve(pool, family)
        assert plan == solve(dict(reversed(list(pool.items()))), family)
        return calculate(pool, plan, [], family.start)[0]

    # An unquantified nutrient in a nonessential component must not
    # invalidate the score for the whole day.
    soup = next(x for x in c.cards.values() if x["role"] == "soup"
                and all(line["buy"] is not None for line in x["lines"]))
    pool[soup["id"]] = dict(soup, macros=[None]*4)
    exact = run(1792, 896)
    assert all([x[0] for x in day] == [1792, 896] for day in exact["days"])
    assert exact["week_delta"] == [[0,None,None,None]]*2
    # Same average target per serving (448), different individual errors.
    opposed = run(2640, 472)
    assert opposed["week"] != exact["week"]
    for i, target in enumerate((2640, 472)):
        assert opposed["week_delta"][i][0] == opposed["week"][i][0] - 7*target
        assert all(delta[i][0] == day[i][0] - target
                   for delta, day in zip(opposed["day_delta"], opposed["days"]))

    # When all mains are incomplete, alternating complementary gaps would
    # make both targets unknowable. A repeated main preserves one total.
    for cid, card in tuple(pool.items()):
        if card["role"] == "main":
            values = list(card["macros"])
            values[1 if values[0] == 168 else 0] = None
            pool[cid] = dict(card, macros=values)
    partial = run(1792, 896, D(80))
    for day in partial["days"]:
        assert all(person[:2].count(None) == 1 for person in day)

    # Breakfast covers only energy. A main with protein and fat looks
    # more complete by itself, but would leave all three day totals unknown.
    for cid, card in tuple(pool.items()):
        values = list(card["macros"])
        if card["role"] == "breakfast" or values[0] == 168:
            values[1:] = [None]*3
        pool[cid] = dict(card, macros=values)
    family = Family(start=date(2026, 12, 23), people=[
        dict(name="А", servings=4, goals=[1792,80,60,None])])
    result = calculate(pool, solve(pool, family), [], family.start)[0]
    assert all(day[0][:3] == [1792, None, None] for day in result["days"])


def test_presplit_open_week_upgrade_preserves_snapshot_and_receipt(tmp_path):
    import json
    from types import SimpleNamespace
    from app.persistence.sqlalchemy_core.family_week import install, query
    from app.persistence.sqlalchemy_core.uow import SqlAlchemyReadOnlyScope
    from app.services.family_catalogue import digest

    path = tmp_path / "existing.db"
    api = client(path)
    engine = api.app.state.store.engine
    state = api.get("/family-api/state").json()
    old = next(c for c in state["cards"].values() if c["ref"] == "USSR82-323")
    for field in ("macro_basis", "panels"):
        old.pop(field)
    old.update(macros=["100", None, None, None], from_ingredients=[False]*4)
    for line in old["lines"]:
        line.pop("detail")
        line["stock"] = digest([line["name"].casefold(), line["unit"], "как указано"])[:32]
    net = old["lines"][1]
    net.update(basis="нетто", note="", buy=net["qty"],
               stock=digest([net["name"].casefold().replace("ё", "е"), net["unit"], "нетто"])[:32])
    old["id"] = digest(old)
    install(engine, SimpleNamespace(cards={old["id"]: old}, stats={}, technology=[]))
    person = dict(name="А", servings=1, goals=[None]*4)
    plan = dict(start=state["today"], people=[person], meals=[
        [dict(id=old["id"], sizes=["1"])] for _ in range(21)])
    rev = api.get("/family-api/state").json()["revision"]
    url = "/family-api/commit"
    save = dict(action="save", key=str(uuid4()), revision=rev, plan=plan)
    receipt = api.post(url, json=save)
    assert receipt.is_success
    stock = dict(action="stock", key=str(uuid4()), revision=rev+1,
                 stock=old["lines"][0]["stock"], amount="100")
    assert api.post(url, json=stock).is_success
    net_stock = dict(stock, key=str(uuid4()), revision=rev+2, stock=net["stock"], amount="1")
    assert api.post(url, json=net_stock).is_success
    upgraded = client(path)
    restored = upgraded.get("/family-api/state").json()
    assert restored["plan"]["meals"][0][0]["id"] == old["id"]
    assert restored["result"]["week"] == [[None]*4]
    assert stock["stock"] in {x["stock"] for x in restored["inventory"]}
    rows = {x["name"]: x for x in restored["result"]["shopping"]}
    assert D(rows[old["lines"][0]["name"]]["covered"]) == 0
    assert D(rows[net["name"]]["covered"]) == 1
    assert rows[net["name"]]["stock"] != net["stock"]
    assert upgraded.post(url, json=save).json() == receipt.json()
    buy = dict(action="buy", key=str(uuid4()), revision=restored["revision"])
    assert upgraded.post(url, json=buy).is_success
    assert upgraded.post(url, json=buy).is_success
    assert upgraded.post(url, json=dict(action="close", key=str(uuid4()),
                                        revision=restored["revision"]+1)).is_success
    with SqlAlchemyReadOnlyScope(engine) as scope:
        saved = query(scope.adapter_connection, "SELECT body FROM family_recipe WHERE id=:key",
                      key=digest(old)).scalar_one()
        assert json.loads(saved) == old


def test_open_week_pins_declaration_across_catalogue_updates(tmp_path, monkeypatch):
    from copy import deepcopy
    from app.persistence.sqlalchemy_core.family_week import install, query
    from app.persistence.sqlalchemy_core.uow import SqlAlchemyReadOnlyScope
    from app.services.family_catalogue import record_panel

    # Import the same MR-2019 salad with the declarations from two appendices.
    # Only the input set is reduced. Use the actual installer, store and API.
    appendix = "APPENDIX_5/8.12"
    inputs = []

    def load_edition(c, sources):
        salad = next(x for x in c.cards.values() if x["ref"] == "APPENDIX_5/8.12"
                     and "conflict" in x["macro_basis"])
        panel = next(p for p in salad["panels"] if p["ref"] == appendix)
        salad.update(panels=[], macros=[None]*4, macro_basis=[None]*4)
        record_panel(salad, panel["values"], panel["source"], panel["ref"],
                     panel["variant"], panel["url"])
        c.cards = {k: v for k, v in c.cards.items() if v is salad or
                   (v["ref"], v["macros"][0]) in {("APPENDIX_5/4.2", 112),
                                                 ("APPENDIX_5/3.1а", 168)}}
        c.retained = {}
        assert len(c.cards) == 3
        inputs.append(c)

    monkeypatch.setattr("app.family_web.load_local", load_edition)
    path = tmp_path / "editions.db"
    api = client(path)
    url = "/family-api/commit"

    def state():
        return api.get("/family-api/state").json()

    def rows():
        with SqlAlchemyReadOnlyScope(api.app.state.store.engine) as scope:
            return dict(query(scope.adapter_connection, "SELECT id,body FROM family_recipe").all())

    def commit(action, **data):
        cmd = dict(action=action, revision=state()["revision"], key=str(uuid4()), **data)
        response = api.post(url, json=cmd)
        assert response.is_success, response.text
        return cmd, response.json()

    first = state()
    family = dict(start=first["today"], people=[dict(name="А", servings=1, goals=[None]*4)])
    plan = api.post("/family-api/preview", json=dict(family=family)).json()["plan"]
    old = plan["meals"][2][-1]["id"]
    assert D(first["cards"][old]["macros"][1]) == 1
    save, saved = commit("save", plan=plan)
    stock = first["cards"][old]["lines"][0]["stock"]
    commit("stock", stock=stock, amount="1")
    buy, bought = commit("buy", stock=stock)
    before, initial = state(), rows()
    assert len(initial) == 3 and len(before["inventory"]) == 2
    install(api.app.state.store.engine, inputs[-1])
    assert rows() == initial and state()["revision"] == before["revision"]
    api = client(path)
    assert rows() == initial and state()["revision"] == before["revision"]

    appendix = "APPENDIX_7/8.12"
    api = client(path)
    restored = state()
    current = next(k for k, c in restored["cards"].items()
                   if c["role"] == "salad" and not c.get("historical"))
    assert inputs[0].cards.keys() == inputs[-1].cards.keys()
    assert current != old
    assert restored["cards"][old] == dict(first["cards"][old], historical=True)
    assert D(restored["cards"][current]["macros"][1]) == D("1.1")
    assert restored["plan"] == before["plan"]
    assert restored["result"] == before["result"]
    assert restored["inventory"] == before["inventory"]
    updated = rows()
    assert len(updated) == 4 and initial.items() <= updated.items()
    api = client(path)
    assert rows() == updated and state()["revision"] == restored["revision"]
    assert api.post(url, json=save).json() == saved
    assert api.post(url, json=buy).json() == bought
    assert state()["inventory"] == before["inventory"]

    # Explicitly replace a single occurrence, keeping the other six frozen.
    changed = deepcopy(restored["plan"])
    changed["meals"][2][-1]["id"] = current
    preview = api.post("/family-api/preview", json=dict(family=family, plan=changed)).json()
    assert (D(preview["result"]["week"][0][1]) -
            D(before["result"]["week"][0][1])) == D("0.1")
    commit("save", plan=changed)
    api = client(path)
    assert state()["plan"] == changed
    commit("buy")
    assert all(D(x["buy"]) == 0 for x in state()["result"]["shopping"])
    commit("close")
    next_family = state()["family"]
    assert date.fromisoformat(next_family["start"]) == date.fromisoformat(first["today"]) + timedelta(days=7)
    next_plan = api.post("/family-api/preview", json=dict(family=next_family)).json()["plan"]
    assert all(meal[-1]["id"] == current for meal in next_plan["meals"][2::3])
    commit("save", plan=next_plan)
    api = client(path)
    assert state()["plan"] == next_plan and old not in state()["cards"]
    assert rows() == updated
    with SqlAlchemyReadOnlyScope(api.app.state.store.engine) as scope:
        history = query(scope.adapter_connection,
                        "SELECT plan FROM family_history ORDER BY revision").scalars().all()
        assert len(history) == 4 and old in history[0] and current not in history[0]
