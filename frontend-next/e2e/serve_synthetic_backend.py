"""Run the existing API against a fresh, loopback-only browser test database."""

import os
import signal
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID, uuid4

import uvicorn
from app.db.config import DATABASE_PATH_ENV, DatabaseConfig
from app.db.migrations import apply_migrations
from app.domain.units import UnitCode
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.household_uow import (
    SqlAlchemyHouseholdReadScope,
    SqlAlchemyHouseholdUnitOfWork,
)
from app.services.food_ingredients import TrustedFoodIngredientIdentitySeed
from app.services.households import HouseholdService
from pantry_fixture import install_pantry_controls, seed_pantry

HOUSEHOLD_ID = UUID("11111111-1111-4111-8111-111111111111")
SECOND_HOUSEHOLD_ID = UUID("22222222-2222-4222-8222-222222222222")
EMPTY_HOUSEHOLD_ID = UUID("33333333-3333-4333-8333-333333333333")


def seed(config: DatabaseConfig) -> None:
    apply_migrations(config)
    engine = create_sqlite_engine(config)
    try:
        catalogue = create_food_catalogue_service(engine)
        catalogue.reconcile_identity_seed(
            TrustedFoodIngredientIdentitySeed(code, name, category, unit)
            for code, name, category, unit in (
                ("TEST_CARROT", "Морковь", "vegetables", UnitCode.GRAM),
                ("TEST_BEEF", "Говядина", "meat", UnitCode.GRAM),
                ("TEST_BEET", "Свёкла", "vegetables", UnitCode.GRAM),
                ("TEST_MILK", "Молоко", "dairy", UnitCode.MILLILITER),
                ("TEST_EGG", "Яйцо", "eggs", UnitCode.PIECE),
            )
        )
        carrot = catalogue.get_by_code("TEST_CARROT")
        beef = catalogue.get_by_code("TEST_BEEF")
        catalogue.add_alias(beef.id, alias="тестовый мясной продукт")

        synthetic_ids = iter(
            (HOUSEHOLD_ID, uuid4(), uuid4(), SECOND_HOUSEHOLD_ID, EMPTY_HOUSEHOLD_ID)
        )
        households = HouseholdService(
            write_scope_factory=lambda: SqlAlchemyHouseholdUnitOfWork(engine),
            read_scope_factory=lambda: SqlAlchemyHouseholdReadScope(engine),
            id_factory=lambda: next(synthetic_ids),
        )
        households.create_household(
            name="Тестовая семья", timezone_name="Europe/Moscow"
        )
        anna = households.add_household_member(
            HOUSEHOLD_ID, name="Анна", activity_level="moderate", goal="maintain"
        )
        households.add_household_member(
            HOUSEHOLD_ID, name="Борис", activity_level="moderate", goal="maintain"
        )
        households.replace_member_excluded_food_ids(
            HOUSEHOLD_ID, anna.id, expected=frozenset(), selected=frozenset({carrot.id})
        )
        second = households.create_household(
            name="Вторая семья", timezone_name="Europe/Moscow"
        )
        households.create_household(name="Пустая семья", timezone_name="Europe/Moscow")
        seed_pantry(
            engine,
            HOUSEHOLD_ID,
            second.id,
            carrot.id,
            catalogue.get_by_code("TEST_MILK").id,
            catalogue.get_by_code("TEST_EGG").id,
        )
        catalogue.deactivate(carrot.id)
    finally:
        engine.dispose()


def main() -> None:
    # Uvicorn re-raises captured signals after shutdown. Let the context manager
    # finish removing the database when Playwright stops the server.
    signal.signal(signal.SIGTERM, lambda *_: None)
    with TemporaryDirectory(prefix="family-food-browser-") as directory:
        config = DatabaseConfig(path=Path(directory) / "synthetic.sqlite")
        os.environ[DATABASE_PATH_ENV] = str(config.path)
        os.environ["AI_ENABLED"] = "false"
        os.environ.pop("FAMILY_FOOD_BACKEND_LIVENESS_LOCK", None)
        seed(config)
        from app.main import create_app

        app = create_app()
        install_pantry_controls(app, config.path)
        uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False)


if __name__ == "__main__":
    main()
