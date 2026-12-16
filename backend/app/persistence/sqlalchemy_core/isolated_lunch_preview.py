"""One private, read-only copy. No authority for publication or persistence."""

import sqlite3

from sqlalchemy import create_engine, event
from sqlalchemy.pool import NullPool

from app.persistence.sqlalchemy_core.composite_lunch_read import _LunchReadScope
from app.persistence.sqlalchemy_core.engine import _enable_sqlite_foreign_keys
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    create_recipe_nutrition_v2_service,
)
from app.seed.russian_reference_table_step5 import russian_reference_table_provider
from app.services.preview_pair import PairLunchPreviewService
from app.services.preview_pair_release import LocalPairSource


def _reader(path):
    uri = path.resolve(strict=True).as_uri() + "?mode=ro"
    engine = create_engine(
        "sqlite+pysqlite://",
        creator=lambda: sqlite3.connect(uri, uri=True, autocommit=False),
        poolclass=NullPool,
    )
    event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    return engine


def create_isolated_lunch_preview(path, *, package=None, holder=None):
    """The trusted operator supplies the disposable copy and independent holder."""
    engine = _reader(path)
    source = None
    if package is not None and holder is not None:
        source = LocalPairSource(package, holder)
    return PairLunchPreviewService(
        lambda: _LunchReadScope(engine),
        create_recipe_nutrition_v2_service(engine),
        source,
        russian_reference_tables=russian_reference_table_provider,
    )


def create_ready_product_selector(path, *, release=None, materials=(), holder=None):
    """No default release, no profile-only eligibility and no write connection."""
    from app.services.ready_product_selection import ReadyProductSelector

    engine = _reader(path)
    return ReadyProductSelector(
        lambda: _LunchReadScope(engine),
        russian_reference_table_provider,
        release,
        materials,
        holder,
    )
