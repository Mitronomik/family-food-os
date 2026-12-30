"""Local-only entry point to the weekly workspace."""
import gzip
import os
import re
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import Field

from app.db.config import REPOSITORY_ROOT, DatabaseConfig
from app.db.migrations import apply_migrations
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.family_reference import Reference
from app.persistence.sqlalchemy_core.family_week import Store, install
from app.persistence.sqlalchemy_core.meal_pattern_composition import (
    create_meal_pattern_catalogue_service,
)
from app.seed.meal_patterns import load_seed_entries
from app.seed.planner_energy_allocation_v04 import load_planner_energy_allocation_seeds
from app.services.family_catalogue import Catalogue, dump
from app.services.family_local import process
from app.services.family_profiles import CommandV2, PreviewV2
from app.services.family_profiles_v3 import CommandV3, PreviewV3
from app.services.family_sources import load_local
from app.services.family_week import Family, Plan, Problem
from app.services.family_week import Request as Input


class Preview(Input):
    family: Family
    plan: Plan | None = None


class Operation(Input):
    route: str = Field(min_length=1, max_length=160)
    grams: Decimal = Field(gt=0, le=999999999, decimal_places=3, allow_inf_nan=False)


class Command(Input):
    key: UUID
    revision: int
    action: Literal["save", "stock", "buy", "close", "profile"]
    family: Family | None = None
    stock: str | None = None
    purchased_on: date | None = None
    expires: date | None = None
    amount: Decimal | None = Field(default=None, gt=0, le=999999999, decimal_places=3)
    plan: Plan | None = None


def _week_payload(data):
    # V3Session.present emits these server-resolved choices as JSON primitives
    # (string ids and sizes, empty supplied maps, string weights or null).
    # Skip recursive conversion of both positionally aligned arrays.
    if "joint_alternatives" not in data:
        return jsonable_encoder(data, custom_encoder={Decimal: str})
    payload = jsonable_encoder(dict(data, joint_alternatives=None, joint_grams=None),
                               custom_encoder={Decimal: str})
    payload["joint_alternatives"] = data["joint_alternatives"]
    payload["joint_grams"] = data["joint_grams"]
    return payload


def _accepts_gzip(request: Request) -> bool:
    # Require explicit gzip support. Respect a zero quality even when
    # another encoding or a wildcard is also present.
    for header in request.headers.getlist("accept-encoding"):
        for token in header.split(","):
            match = re.fullmatch(r"gzip(?:\s*;\s*q=(0(?:\.[0-9]{0,3})?|1(?:\.0{0,3})?))?", token.strip(), re.IGNORECASE)
            if match:
                return Decimal(match[1] or "1") > 0
    return False


def _week_response(request: Request, response: Response) -> Response:
    # Only large, fully materialized week responses. Leave other routes
    # (including errors, writes and static files) and the JSON schema alone.
    if len(response.body) < 32768:
        return response
    response.headers.add_vary_header("Accept-Encoding")
    if _accepts_gzip(request):
        response.body = gzip.compress(response.body, compresslevel=1, mtime=0)
        response.headers["Content-Encoding"] = "gzip"
        response.headers["Content-Length"] = str(len(response.body))
    return response


def build(path: Path, sources: Path | None = None):
    config = DatabaseConfig(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    apply_migrations(config, family_week=True)
    engine = create_sqlite_engine(config)
    # Reuse the published, reviewed canonical programme versions, not UI defaults.
    patterns = create_meal_pattern_catalogue_service(engine)
    patterns.reconcile_seed(load_seed_entries())
    patterns.reconcile_target_versions(load_planner_energy_allocation_seeds())
    catalogue = Catalogue(REPOSITORY_ROOT / "data")
    catalogue.mr()
    catalogue.seeds()
    catalogue.fns()
    load_local(catalogue, sources)
    reference = None
    if sources and (sources/"FoodOS_v8_integration.zip").is_file():
        try:
            reference = Reference(sources/"FoodOS_v8_integration.zip")
            catalogue.stats["FoodOS v8"]["profiles"] = len(reference.foods)
        except Exception as exc:
            catalogue.stats["FoodOS v8"]["skipped"]["FDC"] = "Ошибка базы · "+type(exc).__name__
    install(engine, catalogue)
    store = Store(engine)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.store = store

    @app.middleware("http")
    async def local(request: Request, call_next):
        host = request.headers.get("host", "")
        origin = request.headers.get("origin")
        if (request.url.hostname != "127.0.0.1" or host != request.url.netloc
                or (origin and origin != "http://" + host)
                or (request.url.path.startswith("/family-api/") and request.headers.get("sec-fetch-site") == "cross-site")
                or (request.url.path.startswith("/family-api/")
                    and request.headers.get("x-family-week") != "1")):
            return JSONResponse({"error": "Доступ только из локального приложения."}, 403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.exception_handler(Problem)
    async def problem(request, exc):
        return JSONResponse({"error": str(exc), **({"code": exc.code} if hasattr(exc, "code") else {})}, 409)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"error": "Проверьте дату, имена, порции и числовые поля."}, 422)

    @app.get("/")
    def root():
        return RedirectResponse("/family/")

    @app.get("/family-api/state")
    def state(request: Request):
        state = dict(store.read(), technology=catalogue.technology, retained=catalogue.retained,
                     profiles=len(reference.foods) if reference else 0)
        cards = state.pop("cards")
        payload = _week_payload(state)
        return _week_response(request, Response(dump(dict(payload, cards=cards)), media_type="application/json"))

    if reference:
        @app.get("/family-api/foods")
        def foods(q: str):
            return reference.search(q[:120])

        @app.get("/family-api/foods/{ident}")
        def nutrients(ident: int):
            if not 0 < ident < 2**63:
                raise Problem("Код недоступен.")
            return reference.profile(ident)

    routes = {route["technology_id"]: route for route in catalogue.technology}

    @app.post("/family-api/technology")
    def technology(body: Operation):
        result = process(reference, body.route, body.grams, routes)
        return jsonable_encoder(result, custom_encoder={Decimal: str})

    @app.post("/family-api/preview")
    def preview(request: Request, body: Preview | PreviewV2 | PreviewV3):
        if isinstance(body, Preview) and body.plan and (body.family.people != body.plan.people or body.family.start != body.plan.start
                          or body.family.batch_grams != body.plan.batch_grams
                          or body.family.batch_share != body.plan.batch_share):
            raise Problem("Профиль изменился. Сформируйте меню заново.")
        payload = _week_payload(store.read(body))
        # A plain dict would make FastAPI traverse the alternatives again.
        return _week_response(request, JSONResponse(payload)) if "joint_alternatives" in payload else payload

    @app.post("/family-api/commit")
    def commit(body: Command | CommandV2 | CommandV3):
        return store.write(body)

    app.mount("/family", StaticFiles(directory=REPOSITORY_ROOT / "frontend-next/public/family",
                                    html=True))
    return app


def main():
    import webbrowser
    from threading import Timer

    import uvicorn

    os.umask(0o077)
    os.environ["AI_ENABLED"] = "false"
    home = Path.home()
    app = build(Path(os.getenv("FAMILY_WEEK_HOME", home / ".family-food-os")) / "family-week.sqlite",
                Path(os.getenv("FAMILY_SOURCES", home / "Downloads")))
    print("FamilyFoodOS   http://127.0.0.1:8742/family/", flush=True)
    if os.getenv("FAMILY_OPEN_BROWSER") != "false":
        Timer(1, webbrowser.open, args=("http://127.0.0.1:8742/family/",)).start()
    uvicorn.run(app, host="127.0.0.1", port=8742, access_log=False, proxy_headers=False)


if __name__ == "__main__":
    main()
