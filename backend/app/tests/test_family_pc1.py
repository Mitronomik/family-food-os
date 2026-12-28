"""PC1 actual API, canonical state, receipts and exceptional settlement."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
import json
import sqlite3
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.db.config import DatabaseConfig
from app.family_web import build
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.family_week import Session
from app.persistence.sqlalchemy_core.family_pc1 import V2Session
from app.persistence.sqlalchemy_core.household_uow import SqlAlchemyHouseholdReadScope, SqlAlchemyHouseholdUnitOfWork
from app.services.households import HouseholdService
from app.persistence.sqlalchemy_core.uow import SqlAlchemyReadOnlyScope


class Clock(datetime):
    day = 0

    @classmethod
    def now(cls, tz=None):
        value = datetime(2027, 1, 4, 12, tzinfo=timezone.utc) + timedelta(days=cls.day)
        return value.astimezone(tz)


@pytest.fixture
def api(tmp_path, monkeypatch):
    Clock.day = 0
    monkeypatch.setattr("app.persistence.sqlalchemy_core.family_week.datetime", Clock)
    path = tmp_path / "family.sqlite"
    with TestClient(build(path), base_url="http://127.0.0.1", headers={"x-family-week": "1"}) as client:
        yield client, path


def state(api):
    r = api.get("/family-api/state")
    assert r.status_code == 200, r.text
    return r.json()


def request(api, action, **data):
    return dict(action=action, revision=state(api)["revision"], key=str(uuid4()), **data)


def write(api, action, **data):
    cmd = request(api, action, **data)
    response = api.post("/family-api/commit", json=cmd)
    assert response.status_code == 200, response.text
    return cmd, response.json()


def preview(api, **data):
    return api.post("/family-api/preview", json=dict(schema_version=2, revision=state(api)["revision"], **data))


def adult(**overrides):
    return dict(dict(name="Synthetic", servings="1", mode="reference", confirm=True,
                     birth_date="1987-01-04", sex="male", height_cm="180", weight_kg="80",
                     activity_level="inactive", goal="maintain"), **overrides)


def family(api, people):
    return dict(schema_version=2, start=state(api).get("family", {}).get("start", "2027-01-04"), people=people)


def editable(row, **overrides):
    keys = ("member_id", "member_token", "name", "servings", "mode", "goals", "avoid", "like", "allergies",
            "birth_date", "sex", "height_cm", "weight_kg", "activity_level", "goal")
    return dict({k: row[k] for k in keys}, **overrides)


def candidate(result):
    return {k: result["plan"][k] for k in ("schema_version", "token", "meals")}


def facts(path):
    with sqlite3.connect(path) as db:
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        return {t: db.execute("SELECT * FROM " + t + " ORDER BY rowid").fetchall() for t in (
            "family_space", "family_history", "family_receipt", "household_members",
            "pantry_items", "pantry_movements", "household_member_excluded_food_ingredients")}


def household_service(path):
    engine = create_sqlite_engine(DatabaseConfig(path))
    with SqlAlchemyReadOnlyScope(engine) as scope:
        hid = Session(scope.adapter_connection, load_week=False).h
    return HouseholdService(lambda: SqlAlchemyHouseholdUnitOfWork(engine),
                            lambda: SqlAlchemyHouseholdReadScope(engine),
                            clock=lambda: Clock.now(timezone.utc)), hid, engine


def test_automatic_profile_snapshot_edit_and_downgrade(api):
    client, path = api
    a, b = adult(), adult(sex="female", height_cm="165", weight_kg="60", servings=".75")
    cmd, receipt = write(client, "profile", schema_version=2, family=family(client, [a, b]))
    assert client.post("/family-api/commit", json=cmd).json() == receipt
    before = facts(path)
    legacy = dict(start="2027-01-04", people=[dict(name="Old", servings=1, goals=[None]*4)])
    assert client.post("/family-api/preview", json=dict(family=legacy)).status_code == 409
    assert client.post("/family-api/preview", json=dict(schema_version=2, family=legacy, revision=2)).status_code == 422
    assert client.post("/family-api/commit", json=request(client, "profile", family=legacy)).status_code == 409
    response = preview(client)
    assert response.status_code == 200, response.text
    result = response.json()
    targets = result["plan"]["targets"]
    assert [D(x["objectives"][0]["lower"]) for x in targets] == [D("2617.87"), D("1950.9")]
    assert all(x["reference"]["config"]["eer_version"] == "NASEM_EER_2023_V1" for x in targets)
    assert len(result["plan"]["meals"]) == 21 and facts(path) == before
    plan = candidate(result)
    save, saved = write(client, "save", schema_version=2, plan=plan)
    old_history = facts(path)["family_history"]
    with TestClient(build(path), base_url="http://127.0.0.1", headers={"x-family-week": "1"}) as reopened:
        s = state(reopened)
        assert s["plan"]["token"] == plan["token"] and not s["stale_reference"]
        assert reopened.post("/family-api/commit", json=save).json() == saved
        rows = s["family"]["people"]
        write(reopened, "profile", schema_version=2,
              family=family(reopened, [editable(rows[1]), editable(rows[0], weight_kg="90")]))
        assert preview(reopened, plan=plan).status_code == 409
        newer = preview(reopened).json()
        assert [D(x["objectives"][0]["lower"]) for x in newer["plan"]["targets"]] == [D("1950.9"), D("2758.87")]
        assert newer["plan"]["targets"][0] == targets[1]
        assert facts(path)["family_history"] == old_history
        assert len(facts(path)["household_members"]) == 2
        assert reopened.post("/family-api/preview", json=dict(family=legacy)).status_code == 409
        mixed = candidate(newer) | {"schema_version": 1}
        assert preview(reopened, plan=mixed).status_code == 422
        tampered = request(reopened, "save", schema_version=2, plan=candidate(newer) | {"targets": targets})
        assert reopened.post("/family-api/commit", json=tampered).status_code == 422
        row = state(reopened)["family"]["people"][0]
        write(reopened, "profile", schema_version=2, family=family(reopened, [editable(row, confirm=False)]))
        assert preview(reopened).status_code == 409
        row = state(reopened)["family"]["people"][0]
        assert row["reference_status"] == "CONTEXT_NOT_CONFIRMED"
        write(reopened, "profile", schema_version=2, family=family(reopened, [editable(row, mode="unscored")]))
        assert preview(reopened).status_code == 200


def test_held_week_atomic_settlement_and_restart(api, monkeypatch):
    client, path = api
    _, rec = write(client, "profile", schema_version=2, family=family(client, [adult(), adult(mode="unscored")]))
    plan = candidate(preview(client).json())
    write(client, "save", schema_version=2, plan=plan)
    buy_cmd, buy_receipt = write(client, "buy")
    service, hid, engine = household_service(path)
    service.update_household_member(hid, UUID(rec["member_ids"][0]), {"active": False})
    s = state(client)
    assert "plan" not in s and "result" not in s and "allowed" not in s
    assert s["historical_plan"]["token"] == plan["token"]
    assert preview(client).status_code == 409
    for action in ("buy", "close"):
        assert client.post("/family-api/commit", json=request(client, action)).status_code == 409
    assert client.post("/family-api/commit", json=buy_cmd).json() == buy_receipt
    # Staging only the still-active member cannot remove the hold on the pinned week.
    write(client, "profile", schema_version=2, family=family(client, [editable(s["family"]["people"][1])]))
    assert preview(client).status_code == 409
    held = state(client)["held_week"]
    available = [lot for lot in held["lots"] if D(lot["quantity"]) > 0]
    one, two = available[:2]
    lots = [dict(lot_id=x["lot_id"], unit=x["unit"], kind="unchanged") for x in held["lots"]]
    next(x for x in lots if x["lot_id"] == one["lot_id"]).update(kind="consumption", amount=one["quantity"])
    next(x for x in lots if x["lot_id"] == two["lot_id"]).update(kind="count", amount="0")
    settlement = dict(schema_version=2, open_revision=held["open_revision"], plan_digest=held["plan_digest"],
                      pantry_token=held["pantry_token"], lots=lots)
    cmd = request(client, "settle_held_week", schema_version=2, settlement=settlement)
    before = facts(path)
    bad = deepcopy(cmd)
    bad["settlement"]["lots"].pop()
    assert client.post("/family-api/commit", json=bad).status_code == 409
    assert facts(path) == before
    original = V2Session.insert_history

    def fail_after_history(self, history, closed):
        original(self, history, closed)
        raise RuntimeError("Injected rollback")

    with monkeypatch.context() as patch:
        patch.setattr(V2Session, "insert_history", fail_after_history)
        with pytest.raises(RuntimeError, match="Injected rollback"):
            client.post("/family-api/commit", json=cmd)
    assert facts(path) == before
    result = client.post("/family-api/commit", json=cmd)
    assert result.status_code == 200, result.text
    receipt = result.json()
    after = facts(path)
    assert after["family_history"][:-1] == before["family_history"]
    assert after["family_receipt"][:-1] == before["family_receipt"]
    assert len(after["pantry_movements"]) == len(before["pantry_movements"]) + 2
    assert json.loads(after["family_history"][-1][1])["snapshot"] == json.loads(before["family_history"][-1][1])["snapshot"]
    assert len(receipt["settled_held"]["movement_ids"]) == 2
    s = state(client)
    assert s["family"]["start"] == "2027-01-11" and "held_week" not in s
    assert s["settled_held"]["outcome"] == "settled_held"
    assert client.post("/family-api/commit", json=request(client, "close")).status_code == 409
    assert client.post("/family-api/commit", json=dict(cmd, key=str(uuid4()), revision=s["revision"])).status_code == 409
    with TestClient(build(path), base_url="http://127.0.0.1", headers={"x-family-week": "1"}) as reopened:
        assert reopened.post("/family-api/commit", json=cmd).json() == receipt
        assert facts(path) == after
        assert preview(reopened).status_code == 200
    engine.dispose()


def test_legacy_five_receipts_and_no_open_week_upgrade(api):
    client, path = api
    old = dict(start="2027-01-04", people=[dict(name="Legacy", servings=1, goals=[None]*4)])
    receipts = [write(client, "profile", family=old)]
    plan = client.post("/family-api/preview", json=dict(family=old)).json()["plan"]
    receipts.append(write(client, "save", plan=plan))
    assert client.post("/family-api/commit", json=request(client, "profile", schema_version=2,
                       family=family(client, [adult()]))).status_code == 409
    row = next(r for r in state(client)["result"]["shopping"] if D(r["buy"]) >= 2)
    receipts.append(write(client, "stock", stock=row["stock"], amount="1"))
    receipts.append(write(client, "buy"))
    Clock.day = 6
    receipts.append(write(client, "close"))
    original = facts(path)
    write(client, "profile", schema_version=2, family=family(client, [adult()]))
    after = facts(path)
    with TestClient(build(path), base_url="http://127.0.0.1", headers={"x-family-week": "1"}) as reopened:
        for cmd, receipt in receipts:
            response = reopened.post("/family-api/commit", json=cmd)
            assert response.status_code == 200 and response.json() == receipt
        assert facts(path) == after
        assert after["family_history"] == original["family_history"]
        assert after["family_receipt"][:5] == original["family_receipt"]
        assert reopened.post("/family-api/preview", json=dict(family=old, plan=plan)).status_code == 409
        assert preview(reopened).status_code == 200


def test_canonical_exclusion_and_version_guards(api):
    client, path = api
    _, rec = write(client, "profile", schema_version=2, family=family(client, [adult(), adult(mode="unscored")]))
    plan = candidate(preview(client).json())
    write(client, "save", schema_version=2, plan=plan)
    service, hid, engine = household_service(path)
    with sqlite3.connect(path) as db:
        food = UUID(db.execute("SELECT food_id FROM family_stock ORDER BY stock LIMIT 1").fetchone()[0])
    mid = UUID(rec["member_ids"][0])
    assert service.replace_member_excluded_food_ids(hid, mid, expected=frozenset(), selected=frozenset({food}))
    s = state(client)
    assert s["held_week"]["reason"] == "CANONICAL_EXCLUSIONS_UNSUPPORTED"
    legacy = dict(start="2027-01-04", people=[dict(name="Legacy", servings=1, goals=[None]*4)])
    before = facts(path)
    assert client.post("/family-api/preview", json=dict(family=legacy)).status_code == 409
    assert client.post("/family-api/preview", json=dict(family=legacy, plan=dict(legacy, meals=plan["meals"]))).status_code == 409
    assert preview(client, plan=plan).status_code == 409
    assert client.post("/family-api/commit", json=request(client, "save", schema_version=2, plan=plan)).status_code == 409
    assert facts(path) == before
    held = s["held_week"]
    write(client, "settle_held_week", schema_version=2, settlement=dict(schema_version=2,
          open_revision=held["open_revision"], plan_digest=held["plan_digest"], pantry_token=held["pantry_token"], all_unchanged=True))
    assert state(client)["family"]["start"] == "2027-01-11"
    assert preview(client).status_code == 409
    assert service.list_member_excluded_food_ids(hid, mid) == frozenset({food})
    assert facts(path)["pantry_movements"] == before["pantry_movements"]
    engine.dispose()


def test_v2_profile_conflict_rollback_and_normal_close(api, monkeypatch):
    client, path = api
    write(client, "profile", schema_version=2, family=family(client, [adult()]))
    row = state(client)["family"]["people"][0]
    before = facts(path)
    # A new first member cannot survive a later invalid linked member in the same command.
    bad = request(client, "profile", schema_version=2, family=family(client, [adult(), editable(row, member_id=str(uuid4()))]))
    assert client.post("/family-api/commit", json=bad).status_code == 409
    assert facts(path) == before
    original = V2Session.update_profile
    def fail(self, payload):
        original(self, payload)
        raise RuntimeError("Injected profile rollback")
    edit = request(client, "profile", schema_version=2, family=family(client, [editable(row, weight_kg="90")]))
    with monkeypatch.context() as patch:
        patch.setattr(V2Session, "update_profile", fail)
        with pytest.raises(RuntimeError, match="Injected profile rollback"):
            client.post("/family-api/commit", json=edit)
    assert facts(path) == before
    plan = candidate(preview(client).json())
    write(client, "save", schema_version=2, plan=plan)
    write(client, "buy")
    Clock.day = 6
    close, receipt = write(client, "close")
    after = facts(path)
    assert client.post("/family-api/commit", json=close).json() == receipt
    assert facts(path) == after
    assert state(client)["family"]["start"] == "2027-01-11"
    assert preview(client).status_code == 200
