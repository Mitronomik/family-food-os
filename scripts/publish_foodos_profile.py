"""Publish the first FoodOS profile in an explicitly selected FamilyFoodOS catalogue."""

import argparse
import json
import time
from pathlib import Path

from app.db.config import DatabaseConfig
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.nutrition_publication import (
    create_nutrition_batch_publication_service,
)
from app.persistence.sqlalchemy_core.sqlite_errors import is_sqlite_concurrency_conflict
from app.services.nutrition_publication import (
    NutritionPublicationConflictError,
    NutritionPublicationResult,
    ReviewedNutritionPublicationBundle,
)
from app.services.nutrition_publication_contracts import (
    NutritionPublicationPersistenceError,
)
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from scripts.foodos_publication_bundle import build_bundle
from scripts.foodos_publication_source import load_profile_source


def _publish_verified_bundle(
    engine: Engine, bundle: ReviewedNutritionPublicationBundle
) -> NutritionPublicationResult:
    writer = create_nutrition_batch_publication_service(engine)
    # A deferred SQLite writer can lose its read-to-write upgrade. The service
    # has left that UoW before this handler; retry its immutable preflight too.
    delays = (0.05, 0.15)
    for attempt in range(len(delays) + 1):
        try:
            return writer.publish_batch((bundle,)).results[0]
        except OperationalError as error:
            if not is_sqlite_concurrency_conflict(error):
                raise
            if attempt == len(delays):
                raise NutritionPublicationConflictError(
                    "Каталог занят другой записью. Повторите публикацию после её завершения."
                ) from error
            time.sleep(delays[attempt])


def publish_profile(archive: Path, database: Path) -> NutritionPublicationResult:
    """Resolve the pinned source before opening the destination for writing."""
    database = database.resolve(strict=True)
    if not database.is_file() or database.samefile(archive):
        raise ValueError("Выберите отдельный файл действующего каталога FamilyFoodOS.")
    bundle = build_bundle(load_profile_source(archive))
    engine = create_sqlite_engine(DatabaseConfig(path=database))
    try:
        return _publish_verified_bundle(engine, bundle)
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(
        description="Публикация проверенного профиля FoodOS в каталоге FamilyFoodOS."
    )
    parser.add_argument(
        "--foodos-zip", type=Path, required=True, help="Закреплённый архив FoodOS v7."
    )
    parser.add_argument(
        "--database",
        type=Path,
        required=True,
        help="Существующая база FamilyFoodOS с инициализированным каталогом.",
    )
    args = parser.parse_args()
    try:
        result = publish_profile(args.foodos_zip, args.database)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Публикация не выполнена. {exc}\n")
    except (NutritionPublicationPersistenceError, SQLAlchemyError):
        parser.exit(
            1,
            "Ошибка чтения или записи каталога FamilyFoodOS. Проверьте путь, версию схемы и доступ к базе.\n",
        )
    print(
        json.dumps(
            {
                "ingredient_id": str(result.ingredient_id),
                "profile_id": str(result.profile_id),
                "composition_version_id": str(result.composition_version_id),
                "created": result.bundle_created,
                "nutrient_value_count": result.nutrient_value_count,
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
