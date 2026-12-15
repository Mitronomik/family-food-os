"""One rollback-only SQLite snapshot for the internal lunch assessment."""

from sqlalchemy.engine import Engine

from app.persistence.sqlalchemy_core.household_repositories import (
    SqlAlchemyHouseholdMemberRepository,
)
from app.persistence.sqlalchemy_core.meal_plan_repositories import (
    SqlAlchemyMealPlanRepository,
    SqlAlchemyMemberMealPatternSelectionRepository,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2ReadScope,
    create_recipe_nutrition_v2_service,
)
from app.persistence.sqlalchemy_core.reference_methodology_repositories import (
    SqlAlchemyMemberReferenceMethodologySelectionRepository,
)
from app.seed.russian_reference_table_step5 import russian_reference_table_provider
from app.services.composite_lunch_selection import CompositeLunchSelectionService
from app.services.single_lunch_preview import SingleLunchPreviewService


class _LunchReadScope(SqlAlchemyRecipeNutritionV2ReadScope):
    @property
    def plans(self):
        return SqlAlchemyMealPlanRepository(self.adapter_connection)

    @property
    def members(self):
        return SqlAlchemyHouseholdMemberRepository(self.adapter_connection)

    @property
    def selections(self):
        return SqlAlchemyMemberMealPatternSelectionRepository(self.adapter_connection)

    @property
    def reference_methodologies(self):
        return SqlAlchemyMemberReferenceMethodologySelectionRepository(
            self.adapter_connection
        )


def create_composite_lunch_service(engine: Engine) -> CompositeLunchSelectionService:
    return CompositeLunchSelectionService(
        lambda: _LunchReadScope(engine), create_recipe_nutrition_v2_service(engine)
    )


def create_single_lunch_preview_service(engine: Engine, authority=None):
    """Build the internal preview on the same connection as its catalogue reads."""
    return SingleLunchPreviewService(
        lambda: _LunchReadScope(engine),
        create_recipe_nutrition_v2_service(engine),
        authority,
        russian_reference_tables=russian_reference_table_provider,
    )
