"""Narrower admission than the shared publisher, within its one write scope."""

import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from sqlalchemy import select

from app.domain.nutrient_method_adapters import REGISTRY_V2
from app.persistence.sqlalchemy_core.food_composition_tables import versions
from app.persistence.sqlalchemy_core.food_ingredient_tables import (
    food_nutrition_profiles_table as profiles,
)
from app.persistence.sqlalchemy_core.household_tables import households_table
from app.persistence.sqlalchemy_core.nutrition_publication import (
    SqlAlchemyNutritionPublicationUnitOfWork,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    _Repositories,
    create_recipe_nutrition_v2_service,
)
from app.services.fic_milk_beef import require_prepared_catalogue
from app.services.nutrition_publication import NutritionPublicationConflictError


@contextmanager
def temporary_snapshot(source: Path):
    """SQLite backup includes committed WAL pages. Never open the source for writes."""
    with TemporaryDirectory(prefix="dc4-fic-") as directory:
        target = Path(directory) / "snapshot.sqlite"
        with (
            closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as src,
            closing(sqlite3.connect(target)) as dst,
        ):
            src.backup(dst)
        yield target


class _Catalogue(_Repositories):
    """Use the publication transaction for all V2 evidence and recipe reads."""

    def __init__(self, connection):
        self.adapter_connection = connection


@contextmanager
def checked_scope(engine, bundles, definitions, pins, verify_target):
    with SqlAlchemyNutritionPublicationUnitOfWork(engine) as uow:
        # The engine opens lazily. Recheck once its connection is actually open.
        verify_target()
        db = uow.adapter_connection
        # Only the PR10-FF synthetic household. Never use this ID to match food or recipes.
        homes = db.execute(
            select(households_table.c.id, households_table.c.name).limit(2)
        )
        if homes.all() != [
            (UUID("1ba81d61-3546-4c6c-8767-1bee0d68d012"), "Синтетическая семья")
        ]:
            raise NutritionPublicationConflictError(
                "Требуется синтетическая неделя DC4."
            )
        require_prepared_catalogue(
            _Catalogue(db), create_recipe_nutrition_v2_service(engine), pins
        )
        registry = uow.nutrient_registry
        if any(registry.get(REGISTRY_V2, d.code) != d for d in definitions):
            raise NutritionPublicationConflictError("Реестр DC4 расходится с выпиской.")
        for bundle in bundles:
            food = uow.ingredients.get_by_code(bundle.ingredient.canonical_code)
            if food is None:
                raise NutritionPublicationConflictError("Продукт DC4 отсутствует.")
            # Shared preflight rejects a partial pair. Its exact replay rechecks
            # every observation, profile, source, value, seal and composition.
            ids = db.scalars(
                select(profiles.c.id).where(profiles.c.food_ingredient_id == food.id)
            ).all()
            history = db.execute(
                select(versions.c.version, versions.c.profile_id).where(
                    versions.c.food_ingredient_id == food.id
                )
            ).all()
            if not ids and not history:
                continue
            if (
                len(ids) != 1
                or history != [(1, ids[0])]
                or uow.nutrition_profiles.get_current(food.id) is not None
                or uow.nutrition_profiles.get_by_provenance(
                    food.id,
                    bundle.profile.source_name,
                    bundle.profile.source_id,
                    bundle.profile.source_version,
                )
                is None
            ):
                raise NutritionPublicationConflictError("Занята история продукта DC4.")
        yield uow
