"""Internal composition root. The public Planner has no registration for this writer."""

from sqlalchemy.engine import Engine

from app.persistence.sqlalchemy_core.meal_plan_uow import (
    SqlAlchemyInitialMealPlanUnitOfWork,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2ReadScope,
    create_recipe_nutrition_v2_service,
)
from app.seed.russian_reference_table_step5 import russian_reference_table_provider
from app.services.initial_composite_week import InitialCompositeWeekService
from app.services.initial_week_qualification import InitialWeekAuthority


def create_initial_composite_week_service(
    engine: Engine, authority: InitialWeekAuthority | None = None
) -> InitialCompositeWeekService:
    return InitialCompositeWeekService(
        lambda: SqlAlchemyInitialMealPlanUnitOfWork(
            engine, initial_admission_archive=authority
        ),
        lambda: SqlAlchemyRecipeNutritionV2ReadScope(engine),
        create_recipe_nutrition_v2_service(engine),
        authority,
        russian_reference_tables=russian_reference_table_provider,
    )
