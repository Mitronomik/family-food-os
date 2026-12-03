"""Internal composition root. The public Planner has no registration for this writer."""

from collections.abc import Callable
from datetime import datetime
from uuid import UUID

from sqlalchemy.engine import Connection, Engine

from app.persistence.sqlalchemy_core.household_repositories import (
    SqlAlchemyHouseholdMemberRepository,
)
from app.persistence.sqlalchemy_core.meal_plan_repositories import (
    SqlAlchemyMemberMealPatternSelectionRepository,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import (
    SqlAlchemyInitialMealPlanUnitOfWork,
    read_scoped_member_exclusions,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2ReadScope,
    create_recipe_nutrition_v2_service,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    _Repositories as NutritionRepositories,
)
from app.persistence.sqlalchemy_core.reference_methodology_repositories import (
    SqlAlchemyMemberReferenceMethodologySelectionRepository,
)
from app.persistence.sqlalchemy_core.shopping_uow import (
    SqlAlchemyShoppingReadScope,
    SqlAlchemyShoppingUnitOfWork,
)
from app.seed.russian_reference_table_step5 import russian_reference_table_provider
from app.services.initial_composite_week import InitialCompositeWeekService
from app.services.initial_week_qualification import InitialWeekAuthority
from app.services.shopping_diagnostic import DiagnosticCompositionShoppingService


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


class _ShoppingAdmissionCatalogue(NutritionRepositories):
    """Reuse the Nutrition adapters on the connection held by Shopping."""

    def __init__(self, connection: Connection) -> None:
        self.adapter_connection = connection


class _InitialWeekShoppingUnitOfWork(SqlAlchemyShoppingUnitOfWork):
    """Read admission inputs on the connection holding Shopping's writer reservation."""

    def __init__(self, engine: Engine, authority: InitialWeekAuthority | None):
        super().__init__(engine)
        self._authority = authority

    def _bind(self, connection: Connection) -> None:
        super()._bind(connection, archive=self._authority)
        self.admission_catalogue = _ShoppingAdmissionCatalogue(connection)
        self.members = SqlAlchemyHouseholdMemberRepository(connection)
        self.selections = SqlAlchemyMemberMealPatternSelectionRepository(connection)
        self.reference_methodologies = (
            SqlAlchemyMemberReferenceMethodologySelectionRepository(connection)
        )

    def read_member_exclusions(
        self, *, household_id: UUID, member_ids: frozenset[UUID]
    ) -> dict[UUID, frozenset[UUID]]:
        return read_scoped_member_exclusions(
            self.members, household_id=household_id, member_ids=member_ids
        )

    def _cleanup(self) -> None:
        self.admission_catalogue = None
        self.members = self.selections = self.reference_methodologies = None
        super()._cleanup()


def create_initial_week_shopping_service(
    engine: Engine,
    authority: InitialWeekAuthority | None = None,
    *,
    clock: Callable[[], datetime] | None = None,
) -> DiagnosticCompositionShoppingService:
    return DiagnosticCompositionShoppingService(
        write_scope_factory=lambda: _InitialWeekShoppingUnitOfWork(engine, authority),
        read_scope_factory=lambda: SqlAlchemyShoppingReadScope(
            engine, initial_admission_archive=authority
        ),
        initial_week_service=create_initial_composite_week_service(engine, authority),
        clock=clock,
    )
