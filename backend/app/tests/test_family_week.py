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
    assert state["report"]["МР-2019"]["cards"] == 214
    assert state["report"]["FNS430"]["found"] == 41
    assert state["report"]["FNS430"]["duplicates"] == 2
    assert len(state["cards"]) > 300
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
    assert D(api.get("/family-api/state").json()["result"]["shopping"][0]["covered"]) > 0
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
    plan["people"][0]["allergies"] = "арахис"
    assert api.post("/family-api/preview", json={"family": dict(family, people=plan["people"])}).status_code == 409
