"""Public Shopping V1 keeps an internal initial week opaque without an archive."""

from datetime import UTC, datetime, time
from uuid import uuid4

from app.db.config import DATABASE_PATH_ENV
from app.main import create_app
from app.persistence.sqlalchemy_core.initial_week import (
    create_initial_week_shopping_service,
)
from app.tests.initial_week_qualification import TechnicalWeekSource
from app.tests.persistence.test_initial_week_generation import (
    WEEK,
    _fresh_db,
    _generate,
)
from app.tests.persistence.test_initial_week_generation import (
    seed as seed,  # noqa: PLC0414
)
from app.tests.test_initial_admission_receipt_migration import _data_rows
from fastapi.testclient import TestClient


def test_public_routes_hide_initial_shopping_without_access_to_its_archive(
    tmp_path, seed, monkeypatch
):
    path = tmp_path / "public-shopping.sqlite"
    monkeypatch.setenv(DATABASE_PATH_ENV, str(path))
    authority = TechnicalWeekSource(seed.archive)
    with _fresh_db(path, seed) as engine:
        plan = _generate(engine, authority, seed)
        diagnostic = create_initial_week_shopping_service(
            engine, authority, clock=lambda: datetime.combine(WEEK, time(9), tzinfo=UTC)
        )
        stored = diagnostic.generate_diagnostic(seed.household, plan.plan.id)
        with TestClient(create_app(), raise_server_exceptions=False) as client:
            before = _data_rows(path)
            root = f"/api/households/{seed.household}"
            lists = f"{root}/meal-plans/{plan.plan.id}/shopping-lists"
            hidden = client.get(f"{root}/shopping-lists/{stored.shopping_list.id}")
            missing = client.get(f"{root}/shopping-lists/{uuid4()}")
            assert hidden.status_code == missing.status_code == 404
            assert hidden.json() == missing.json()
            history = client.get(lists)
            assert history.status_code == 200 and history.json() == {
                "shopping_lists": []
            }
            for response in (
                client.get(lists + "/current"),
                client.post(lists),
                client.post(lists + "/regenerate"),
            ):
                assert response.status_code == 409
                assert response.json()["detail"]["code"] == "SHOPPING_CONFLICT"
            foreign_lists = lists.replace(str(seed.household), str(uuid4()))
            assert client.get(foreign_lists).status_code == 404
            assert _data_rows(path) == before
