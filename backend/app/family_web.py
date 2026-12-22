"""Local-only entry point to the weekly workspace."""
from datetime import date
from decimal import Decimal
import os
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field

from app.db.config import DatabaseConfig, REPOSITORY_ROOT
from app.db.migrations import apply_migrations
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.family_week import Store, install
from app.services.family_catalogue import Catalogue
from app.services.family_week import Family, Plan, Problem, Request as Input
from app.services.family_sources import load_local


class Preview(Input):
    family: Family
    plan: Plan | None = None


class Command(Input):
    key: UUID
    revision: int
    action: Literal["save", "stock", "buy", "close", "profile"]
    family: Family | None = None
    stock: str | None = None
    expires: date | None = None
    amount: Decimal | None = Field(default=None, gt=0, le=999999999, decimal_places=3)
    plan: Plan | None = None


def build(path: Path, sources: Path | None = None):
    config = DatabaseConfig(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    apply_migrations(config, family_week=True)
    engine = create_sqlite_engine(config)
    catalogue = Catalogue(REPOSITORY_ROOT / "data")
    catalogue.mr()
    catalogue.seeds()
    catalogue.fns()
    load_local(catalogue, sources)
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
        return JSONResponse({"error": str(exc)}, 409)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"error": "Проверьте дату, имена, порции и числовые поля."}, 422)

    @app.get("/")
    def root():
        return RedirectResponse("/family/")

    @app.get("/family-api/state")
    def state():
        return jsonable_encoder(dict(store.read(), technology=catalogue.technology, retained=catalogue.retained), custom_encoder={Decimal: str})

    @app.post("/family-api/preview")
    def preview(body: Preview):
        if body.plan and (body.family.people != body.plan.people or body.family.start != body.plan.start
                          or body.family.batch_grams != body.plan.batch_grams
                          or body.family.batch_share != body.plan.batch_share):
            raise Problem("Профиль изменился. Сформируйте меню заново.")
        return jsonable_encoder(store.read(body), custom_encoder={Decimal: str})

    @app.post("/family-api/commit")
    def commit(body: Command):
        return store.write(body)

    app.mount("/family", StaticFiles(directory=REPOSITORY_ROOT / "frontend-next/public/family",
                                    html=True))
    return app


def main():
    import uvicorn
    import webbrowser
    from threading import Timer

    os.umask(0o077)
    os.environ["AI_ENABLED"] = "false"
    home = Path.home()
    app = build(home / ".family-food-os" / "family-week.sqlite",
                Path(os.getenv("FAMILY_SOURCES", home / "Downloads")))
    print("FamilyFoodOS   http://127.0.0.1:8742/family/", flush=True)
    Timer(1, webbrowser.open, args=("http://127.0.0.1:8742/family/",)).start()
    uvicorn.run(app, host="127.0.0.1", port=8742, access_log=False, proxy_headers=False)


if __name__ == "__main__":
    main()
