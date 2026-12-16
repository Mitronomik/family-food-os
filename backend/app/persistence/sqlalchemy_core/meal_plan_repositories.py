"""SQLAlchemy Core repositories for Household MealPlan / Serving state."""

import json
from collections.abc import Mapping
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import UUID

from sqlalchemy import false, insert, or_, select, update
from sqlalchemy.engine import Connection, Row
from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError

from app.db.connection import read_snapshot
from app.db.migration_lineage import inspect_migration_lineage
from app.db.migrations import admission_receipts_migration
from app.domain.errors import DomainValidationError
from app.domain.food_ingredients import normalize_canonical_code
from app.domain.initial_admission_receipt import (
    InitialAdmissionReceipt,
    InitialAdmissionReceiptError,
    read_initial_receipt,
)
from app.domain.meal_compositions import (
    PersistedMealComponent,
    PersistedMealEventComposition,
    PersistedMemberComponentServing,
    assert_complete_revision_preservation,
    restore_rule_snapshot,
    rule_snapshot_digest,
    serialized_requirements,
)
from app.domain.meal_plans import (
    HouseholdMealEvent,
    MealPlan,
    MealPlanDetail,
    MealPlanMemberReferenceMethodologyPin,
    MealPlanMemberSelection,
    MealPlanStatus,
    MealSourceKind,
    MemberMealPatternOpportunitySnapshot,
    MemberMealPatternSelection,
    MemberMealPatternSelectionDetail,
    Serving,
    validate_complete_plan,
)
from app.persistence.sqlalchemy_core.food_composition_repository import (
    SqlAlchemyFoodCompositionRepository,
)
from app.persistence.sqlalchemy_core.food_ingredient_tables import (
    food_ingredient_allergens_table,
    food_ingredients_table,
)
from app.persistence.sqlalchemy_core.food_recipe_tables import (
    food_recipe_ingredients_table,
    food_recipe_versions_table,
    food_recipes_table,
)
from app.persistence.sqlalchemy_core.household_tables import (
    household_members_table,
    households_table,
)
from app.persistence.sqlalchemy_core.meal_pattern_tables import (
    meal_pattern_program_versions_table,
    meal_pattern_programs_table,
)
from app.persistence.sqlalchemy_core.meal_plan_tables import (
    meal_plan_component_servings_table,
    meal_plan_event_components_table,
    meal_plan_event_compositions_table,
    meal_plan_events_table,
    meal_plan_initial_admission_receipts_table,
    meal_plan_member_reference_methodology_pins_table,
    meal_plan_member_selections_table,
    meal_plans_table,
    member_meal_pattern_opportunities_table,
    member_meal_pattern_selections_table,
    servings_table,
)
from app.persistence.sqlalchemy_core.r1f_declared_chicken_input import (
    r1f_declared_chicken_input,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeIngredientCompositionBindingRepository,
)
from app.persistence.sqlalchemy_core.reference_methodology_tables import (
    member_reference_methodology_selections_table,
)
from app.persistence.sqlalchemy_core.sqlite_errors import (
    is_sqlite_concurrency_conflict,
)
from app.services.food_composition import load_dag
from app.services.initial_admission_history import (
    InitialAdmissionArchive,
    InitialAdmissionHistoryInvalid,
    verify_historical_admission,
)
from app.services.meal_plan_contracts import (
    DiagnosticIngredientFacts,
    DiagnosticRecipeFacts,
    MealPlanIngredientResolutionError,
    MealPlanPersistenceConflictError,
    MealPlanPersistenceError,
    require_active_cook_recipes,
)


class SqlAlchemyMemberMealPatternSelectionRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def add_detail(self, detail: MemberMealPatternSelectionDetail) -> None:
        selection = detail.selection
        member_household = self._connection.scalar(
            select(household_members_table.c.household_id).where(
                household_members_table.c.id == selection.member_id
            )
        )
        if member_household != selection.household_id:
            raise MealPlanPersistenceConflictError(
                "Meal-pattern selection member must belong to the selection Household."
            )
        if selection.version_number == 1:
            if selection.supersedes_selection_id is not None:
                raise MealPlanPersistenceConflictError(
                    "Selection version 1 must not supersede another selection."
                )
        elif selection.supersedes_selection_id is None:
            raise MealPlanPersistenceConflictError(
                "Selection revisions after version 1 require the previous selection."
            )
        if selection.supersedes_selection_id is not None:
            previous = (
                self._connection.execute(
                    select(member_meal_pattern_selections_table).where(
                        member_meal_pattern_selections_table.c.id
                        == selection.supersedes_selection_id
                    )
                )
                .mappings()
                .one_or_none()
            )
            if (
                previous is None
                or previous["household_id"] != selection.household_id
                or previous["member_id"] != selection.member_id
                or previous["version_number"] != selection.version_number - 1
            ):
                raise MealPlanPersistenceConflictError(
                    "supersedes_selection_id must reference the immediately previous selection version."
                )
        try:
            self._connection.execute(
                insert(member_meal_pattern_selections_table).values(
                    **_selection_values(selection)
                )
            )
            self._connection.execute(
                insert(member_meal_pattern_opportunities_table),
                [_opportunity_values(item) for item in detail.opportunities],
            )
        except IntegrityError as exc:
            raise MealPlanPersistenceConflictError(
                "Meal-pattern selection identity, version, schedule, or reference conflicts."
            ) from exc
        except OperationalError as exc:
            if is_sqlite_concurrency_conflict(exc):
                raise MealPlanPersistenceConflictError(
                    "Meal-pattern selection is concurrently being changed."
                ) from exc
            raise MealPlanPersistenceError(
                "Meal-pattern selection persistence failed."
            ) from exc
        except DBAPIError as exc:
            raise MealPlanPersistenceError(
                "Meal-pattern selection persistence failed."
            ) from exc

    def get_detail(
        self, household_id: UUID, selection_id: UUID
    ) -> MemberMealPatternSelectionDetail | None:
        row = (
            self._connection.execute(
                select(member_meal_pattern_selections_table).where(
                    member_meal_pattern_selections_table.c.id == selection_id,
                    member_meal_pattern_selections_table.c.household_id == household_id,
                )
            )
            .mappings()
            .one_or_none()
        )
        return None if row is None else self._detail_from_row(row)

    def get_current(
        self, household_id: UUID, member_id: UUID
    ) -> MemberMealPatternSelectionDetail | None:
        row = (
            self._connection.execute(
                select(member_meal_pattern_selections_table)
                .where(
                    member_meal_pattern_selections_table.c.household_id == household_id,
                    member_meal_pattern_selections_table.c.member_id == member_id,
                )
                .order_by(member_meal_pattern_selections_table.c.version_number.desc())
                .limit(1)
            )
            .mappings()
            .one_or_none()
        )
        return None if row is None else self._detail_from_row(row)

    def list_history(
        self, household_id: UUID, member_id: UUID
    ) -> list[MemberMealPatternSelection]:
        rows = self._connection.execute(
            select(member_meal_pattern_selections_table)
            .where(
                member_meal_pattern_selections_table.c.household_id == household_id,
                member_meal_pattern_selections_table.c.member_id == member_id,
            )
            .order_by(member_meal_pattern_selections_table.c.version_number)
        ).mappings()
        return [_selection_from_row(row) for row in rows]

    def _detail_from_row(
        self, row: Mapping[str, Any]
    ) -> MemberMealPatternSelectionDetail:
        opportunities = self._connection.execute(
            select(member_meal_pattern_opportunities_table)
            .where(member_meal_pattern_opportunities_table.c.selection_id == row["id"])
            .order_by(
                member_meal_pattern_opportunities_table.c.weekday,
                member_meal_pattern_opportunities_table.c.position,
            )
        ).mappings()
        return MemberMealPatternSelectionDetail(
            selection=_selection_from_row(row),
            opportunities=tuple(_opportunity_from_row(item) for item in opportunities),
        )


class SqlAlchemyMealPlanRepository:
    def __init__(
        self,
        connection: Connection,
        *,
        allow_internal_composition_write: bool = False,
        initial_admission_archive: InitialAdmissionArchive | None = None,
    ) -> None:
        self._connection = connection
        self._allow_composition_write = allow_internal_composition_write
        self._initial_admission_archive = initial_admission_archive

    def add_detail(self, detail: MealPlanDetail) -> None:
        # The generic repository method has no authority to persist composites,
        # even when the test-only UoW write capability is enabled.
        if detail.compositions or any(
            event.source_kind is MealSourceKind.COOK_COMPOSITION
            for event in detail.events
        ):
            raise MealPlanPersistenceConflictError(
                "Use the validated diagnostic composition revision writer."
            )
        if detail.plan.supersedes_plan_id is not None:
            parent = self.get_detail(
                detail.plan.household_id, detail.plan.supersedes_plan_id
            )
            if (
                parent is not None
                and parent.plan.revision_number == 1
                and parent.compositions
            ):
                raise MealPlanPersistenceConflictError(
                    "A MealPlan successor cannot inherit an initial admission."
                )
        self._insert_detail(detail)

    def _has_accepted_reference_selection(
        self, plan: MealPlan, pin: MealPlanMemberReferenceMethodologyPin
    ) -> bool:
        selections = member_reference_methodology_selections_table
        accepted_at = self._connection.scalar(
            select(selections.c.accepted_at).where(
                selections.c.id == pin.reference_methodology_selection_id,
                selections.c.household_id == plan.household_id,
                selections.c.member_id == pin.member_id,
            )
        )
        return accepted_at is not None and accepted_at <= plan.created_at

    def _guard_cook_recipes(self, events: tuple[HouseholdMealEvent, ...]) -> None:
        pinned: set[UUID] = set()
        for event in events:
            if event.source_kind is MealSourceKind.COOK_RECIPE:
                # UUID equality uses int, while SQLAlchemy binds hex. Reject
                # overrides of either representation before deduplication.
                pin = event.recipe_version_id
                if type(pin) is not UUID or type(pin.int) is not int:
                    raise MealPlanPersistenceConflictError("Invalid COOK_RECIPE pin.")
                pinned.add(pin)
        if not pinned:
            return
        versions = food_recipe_versions_table.c
        recipes = food_recipes_table.c
        try:
            # Even a manual revision with no optional member guards must own
            # SQLite's writer reservation before reading activity. Touch no rows.
            self._connection.execute(
                update(meal_plans_table).where(false()).values(id=meal_plans_table.c.id)
            )
            rows = self._connection.execute(
                select(versions.id, recipes.is_active.is_(True))
                .join(food_recipes_table, recipes.id == versions.recipe_id)
                .where(versions.id.in_(pinned))
            )
            require_active_cook_recipes(pinned, {key: active for key, active in rows})
        except DBAPIError as exc:
            if isinstance(exc, OperationalError) and is_sqlite_concurrency_conflict(
                exc
            ):
                raise MealPlanPersistenceConflictError(
                    "Concurrent COOK_RECIPE activity check."
                ) from exc
            raise MealPlanPersistenceError(
                "COOK_RECIPE activity check failed."
            ) from exc

    def _insert_detail(self, detail: MealPlanDetail) -> None:
        """Low-level shared insertion; diagnostic caller validates first."""
        events = tuple(detail.events)
        # Admission uses enum identity, storage uses its value. A foreign enum
        # with the same spelling must not skip the guard and serialize as COOK_RECIPE.
        if any(
            type(event) is not HouseholdMealEvent
            or type(event.source_kind) is not MealSourceKind
            for event in events
        ):
            raise MealPlanPersistenceConflictError(
                "MealPlan contains an untyped event."
            )
        composite_ids = {
            event.id
            for event in events
            if event.source_kind is MealSourceKind.COOK_COMPOSITION
        }
        registered_ids = {composition.event_id for composition in detail.compositions}
        if composite_ids != registered_ids:
            raise MealPlanPersistenceConflictError(
                "Each COOK_COMPOSITION event must have exactly one typed composition."
            )
        if composite_ids and (
            detail.plan.status is not MealPlanStatus.DRAFT
            or any(serving.event_id in composite_ids for serving in detail.servings)
        ):
            raise MealPlanPersistenceConflictError(
                "Composed events must be DRAFT and cannot carry legacy Servings."
            )
        self._guard_cook_recipes(events)
        plan = detail.plan
        for pin in detail.member_selections:
            member_household = self._connection.scalar(
                select(household_members_table.c.household_id).where(
                    household_members_table.c.id == pin.member_id
                )
            )
            selection = (
                self._connection.execute(
                    select(member_meal_pattern_selections_table).where(
                        member_meal_pattern_selections_table.c.id == pin.selection_id
                    )
                )
                .mappings()
                .one_or_none()
            )
            if (
                member_household != plan.household_id
                or selection is None
                or selection["household_id"] != plan.household_id
                or selection["member_id"] != pin.member_id
            ):
                raise MealPlanPersistenceConflictError(
                    "MealPlan member selection pins must remain inside one Household."
                )
        for pin in detail.reference_methodology_pins:
            member_row = (
                self._connection.execute(
                    select(household_members_table).where(
                        household_members_table.c.id == pin.member_id
                    )
                )
                .mappings()
                .one_or_none()
            )
            if (
                member_row is None
                or member_row["household_id"] != plan.household_id
                or not self._has_accepted_reference_selection(plan, pin)
            ):
                raise MealPlanPersistenceConflictError(
                    "MealPlan reference-methodology pins must reference an "
                    "accepted selection for the same Household/member."
                )
            snapshot = (
                member_row["birth_date"],
                member_row["sex"],
                member_row["height_cm"],
                member_row["weight_kg"],
                member_row["activity_level"],
                member_row["goal"],
                member_row["updated_at"],
            )
            pin_snapshot = (
                pin.birth_date,
                pin.sex,
                pin.height_cm,
                pin.weight_kg,
                pin.activity_level,
                pin.goal,
                pin.member_updated_at,
            )
            if snapshot != pin_snapshot:
                raise MealPlanPersistenceConflictError(
                    "MealPlan reference-methodology snapshot must match the "
                    "authoritative HouseholdMember state."
                )
        if plan.revision_number == 1:
            if plan.supersedes_plan_id is not None:
                raise MealPlanPersistenceConflictError(
                    "MealPlan revision 1 must not supersede another plan."
                )
        elif plan.supersedes_plan_id is None:
            raise MealPlanPersistenceConflictError(
                "MealPlan revisions after revision 1 require the previous plan."
            )
        if plan.supersedes_plan_id is not None:
            previous = (
                self._connection.execute(
                    select(
                        meal_plans_table.c.household_id,
                        meal_plans_table.c.week_start,
                        meal_plans_table.c.revision_number,
                    ).where(meal_plans_table.c.id == plan.supersedes_plan_id)
                )
                .mappings()
                .one_or_none()
            )
            if (
                previous is None
                or previous["household_id"] != plan.household_id
                or previous["week_start"] != plan.week_start
                or previous["revision_number"] != plan.revision_number - 1
            ):
                raise MealPlanPersistenceConflictError(
                    "supersedes_plan_id must reference the immediately previous MealPlan revision."
                )
        try:
            self._connection.execute(
                insert(meal_plans_table).values(**_plan_values(plan))
            )
            if detail.member_selections:
                self._connection.execute(
                    insert(meal_plan_member_selections_table),
                    [_pin_values(item) for item in detail.member_selections],
                )
            if detail.reference_methodology_pins:
                self._connection.execute(
                    insert(meal_plan_member_reference_methodology_pins_table),
                    [
                        _reference_pin_values(item)
                        for item in detail.reference_methodology_pins
                    ],
                )
            if events:
                self._connection.execute(
                    insert(meal_plan_events_table),
                    [_event_values(item) for item in events],
                )
            if detail.servings:
                self._connection.execute(
                    insert(servings_table),
                    [_serving_values(item) for item in detail.servings],
                )
            if detail.compositions:
                for comp in detail.compositions:
                    self._connection.execute(
                        insert(meal_plan_event_compositions_table).values(
                            event_id=comp.event_id,
                            structure_rule_code=comp.rule.code,
                            structure_rule_version=comp.rule.version,
                            required_coverage=comp.rule.coverage.value,
                            rule_snapshot_schema_version=1,
                            requirements_json=serialized_requirements(comp.rule),
                            rule_snapshot_sha256=rule_snapshot_digest(comp.rule),
                            admission_status=comp.admission_status,
                            created_at=comp.created_at,
                        )
                    )
                    self._connection.execute(
                        insert(meal_plan_event_components_table),
                        [
                            {
                                "id": part.id,
                                "event_id": part.event_id,
                                "position": part.position,
                                "course_kind": part.course.value,
                                "recipe_version_id": part.recipe_version_id,
                                "created_at": part.created_at,
                            }
                            for part in comp.components
                        ],
                    )
                    self._connection.execute(
                        insert(meal_plan_component_servings_table),
                        [
                            {
                                "component_id": item.component_id,
                                "member_id": item.member_id,
                                # The domain enforces at most six fractional places;
                                # 0044 requires all six to be present in SQLite text.
                                "portion_servings": Decimal(
                                    format(item.portion_servings, ".6f")
                                ),
                                "created_at": item.created_at,
                            }
                            for item in comp.servings
                        ],
                    )
        except IntegrityError as exc:
            raise MealPlanPersistenceConflictError(
                "MealPlan revision identity, order, source, or Serving conflicts."
            ) from exc
        except DBAPIError as exc:
            raise MealPlanPersistenceError("MealPlan persistence failed.") from exc

    def resolve_diagnostic_food_inputs(
        self,
        *,
        codes: frozenset[str],
        ids: frozenset[UUID],
        persisted_ids: frozenset[UUID] = frozenset(),
    ) -> dict[str, UUID]:
        """Check all stored identities; only additional inputs require active foods."""
        foods = food_ingredients_table.c
        all_ids = ids | persisted_ids
        try:
            if any(normalize_canonical_code(code) != code for code in codes) or any(
                not isinstance(food_id, UUID) for food_id in all_ids
            ):
                raise ValueError("Invalid food identity.")
            stored_found = set()
            resolved = {}
            rows = self._connection.execute(
                select(foods.canonical_code, foods.id, foods.is_active).where(
                    or_(foods.canonical_code.in_(codes), foods.id.in_(all_ids))
                )
            )
            for code, food_id, active in rows:
                if normalize_canonical_code(code) != code:
                    raise ValueError("Invalid canonical catalogue code.")
                if food_id in persisted_ids:
                    stored_found.add(food_id)
                if (code in codes or food_id in ids) and active:
                    if code in resolved:
                        raise ValueError("Duplicate canonical catalogue identity.")
                    resolved[code] = food_id
            if (
                stored_found != persisted_ids
                or not codes.issubset(resolved)
                or not ids.issubset(resolved.values())
            ):
                raise ValueError("Missing or unavailable food selection.")
        except (ValueError, TypeError) as exc:
            raise MealPlanIngredientResolutionError(
                "Food restrictions must resolve to allowed canonical identities."
            ) from exc
        return resolved

    def get_diagnostic_recipe_facts(
        self, version_ids: set[UUID]
    ) -> dict[UUID, DiagnosticRecipeFacts]:
        versions = food_recipe_versions_table.c
        recipes = food_recipes_table.c
        facts = {}
        try:
            if any(not isinstance(key, UUID) for key in version_ids):
                raise ValueError("Invalid recipe version identity.")
            rows = self._connection.execute(
                select(
                    versions.id,
                    versions.version_number,
                    versions.source_name,
                    versions.source_recipe_id,
                    versions.source_version,
                    versions.verification_status,
                    versions.rights_review_status,
                    versions.source_document_sha256,
                    versions.base_servings,
                    versions.source_original_servings,
                    versions.source_output_g,
                    versions.source_output_text,
                    recipes.canonical_code,
                    recipes.is_active,
                )
                .outerjoin(food_recipes_table, recipes.id == versions.recipe_id)
                .where(versions.id.in_(version_ids))
            )
            for version in rows:
                if version.is_active is None:
                    raise ValueError("Recipe version has no owning recipe.")
                facts[version.id] = DiagnosticRecipeFacts(
                    verification_status=version.verification_status,
                    rights_review_status=version.rights_review_status,
                    source_document_sha256=version.source_document_sha256,
                    is_active=version.is_active,
                    ingredients=self._diagnostic_ingredients(version),
                )
            if facts.keys() != version_ids:
                raise ValueError("A pinned recipe version is missing.")
        except (ValueError, TypeError, InvalidOperation) as exc:
            raise MealPlanIngredientResolutionError(
                "Pinned recipe or ingredient facts are invalid or incomplete."
            ) from exc
        return facts

    def _diagnostic_ingredients(
        self, version: Row
    ) -> tuple[DiagnosticIngredientFacts, ...]:
        ingredients = food_recipe_ingredients_table.c
        # The source rows own cardinality: a broken food FK must remain visible.
        rows = self._connection.execute(
            select(
                ingredients.id,
                ingredients.food_ingredient_id,
                ingredients.position,
                ingredients.quantity,
                ingredients.unit,
                ingredients.optional,
                ingredients.source_amount_text,
                ingredients.normalization_note,
                ingredients.prep_note,
            )
            .where(ingredients.recipe_version_id == version.id)
            .order_by(ingredients.position)
        ).all()
        declared_input_id = r1f_declared_chicken_input(self._connection, version, rows)
        bindings = SqlAlchemyRecipeIngredientCompositionBindingRepository(
            self._connection
        )
        compositions = SqlAlchemyFoodCompositionRepository(self._connection)
        nested_by_row: dict[UUID, frozenset[UUID]] = {}
        food_ids = set()
        for position, row in enumerate(rows, start=1):
            if (
                row.position != position
                or not isinstance(row.id, UUID)
                or not isinstance(row.food_ingredient_id, UUID)
                or row.id in nested_by_row
            ):
                raise ValueError("Invalid pinned recipe ingredient row.")
            nested: frozenset[UUID] = frozenset()
            binding = bindings.get(row.id)
            if binding is not None:
                # The excerpt applies only to its unbound source row.
                if row.id == declared_input_id:
                    declared_input_id = None
                # The sealed repository checks node/step counts and digests.
                # Postorder traversal checks exact child pins and rejects cycles.
                graph = load_dag(binding.composition_version_id, compositions)
                if graph[-1].food_ingredient_id != row.food_ingredient_id:
                    raise ValueError("Composition root belongs to a different food.")
                nested = frozenset(node.food_ingredient_id for node in graph[:-1])
            nested_by_row[row.id] = nested
            food_ids.add(row.food_ingredient_id)
            food_ids.update(nested)
        if not rows:
            raise ValueError("Recipe version has no ingredient rows.")

        foods = food_ingredients_table.c
        catalogue = {
            food.id: food
            for food in self._connection.execute(
                select(
                    foods.id,
                    foods.canonical_code,
                    foods.default_unit,
                    foods.is_active,
                    foods.allergens_reviewed,
                ).where(foods.id.in_(food_ids))
            )
        }
        if catalogue.keys() != food_ids or any(
            normalize_canonical_code(food.canonical_code) != food.canonical_code
            for food in catalogue.values()
        ):
            raise ValueError("Incomplete canonical food resolution.")

        allergens = food_ingredient_allergens_table.c
        codes_by_food: dict[UUID, set[str]] = {}
        for food_id, code in self._connection.execute(
            select(allergens.food_ingredient_id, allergens.allergen_code).where(
                allergens.food_ingredient_id.in_(food_ids)
            )
        ):
            codes_by_food.setdefault(food_id, set()).add(code)
        result = []
        for row in rows:
            food = catalogue[row.food_ingredient_id]
            nested = nested_by_row[row.id]
            applicable = nested.union((food.id,))
            result.append(
                DiagnosticIngredientFacts(
                    recipe_ingredient_id=row.id,
                    food_ingredient_id=food.id,
                    nested_food_ingredient_ids=nested,
                    membership_complete=row.id == declared_input_id,
                    canonical_code=food.canonical_code,
                    quantity=row.quantity,
                    unit=row.unit,
                    default_unit=food.default_unit,
                    optional=row.optional,
                    is_active=all(catalogue[key].is_active for key in applicable),
                    allergens_reviewed=all(
                        catalogue[key].allergens_reviewed for key in applicable
                    ),
                    allergen_codes=tuple(
                        sorted(
                            {
                                code
                                for key in applicable
                                for code in codes_by_food.get(key, ())
                            }
                        )
                    ),
                )
            )
        return tuple(result)

    def get_diagnostic_rule_digests(
        self, identities: set[tuple[str, int]]
    ) -> dict[tuple[str, int], tuple[str, ...]]:
        """Read persisted rule fingerprints in the same write transaction."""
        result = {}
        for code, version in sorted(identities):
            result[(code, version)] = tuple(
                self._connection.execute(
                    select(
                        meal_plan_event_compositions_table.c.rule_snapshot_sha256
                    ).where(
                        meal_plan_event_compositions_table.c.structure_rule_code
                        == code,
                        meal_plan_event_compositions_table.c.structure_rule_version
                        == version,
                    )
                )
                .scalars()
                .all()
            )
        return result

    def _insert_validated_diagnostic_detail(self, detail: MealPlanDetail) -> None:
        """Insert only after service validation; same guarded internal UoW."""
        if not self._allow_composition_write:
            raise MealPlanPersistenceConflictError(
                "Composition writes are disabled outside internal test UoW."
            )
        self._insert_detail(detail)

    def _read_by_id(
        self, household_id: UUID, plan_id: UUID
    ) -> tuple[MealPlanDetail | None, InitialAdmissionReceipt | None]:
        return self._read_plan(
            select(meal_plans_table).where(
                meal_plans_table.c.id == plan_id,
                meal_plans_table.c.household_id == household_id,
            )
        )

    def get_detail(self, household_id: UUID, plan_id: UUID) -> MealPlanDetail | None:
        detail, _ = self._read_by_id(household_id, plan_id)
        return detail

    def get_initial_admission_receipt(
        self, household_id: UUID, plan_id: UUID
    ) -> InitialAdmissionReceipt | None:
        _, receipt = self._read_by_id(household_id, plan_id)
        return receipt

    def get_current(
        self, household_id: UUID, week_start: date
    ) -> MealPlanDetail | None:
        detail, _ = self._read_plan(
            select(meal_plans_table)
            .where(
                meal_plans_table.c.household_id == household_id,
                meal_plans_table.c.week_start == week_start,
            )
            .order_by(meal_plans_table.c.revision_number.desc())
            .limit(1)
        )
        return detail

    def _read_plan(
        self, statement
    ) -> tuple[MealPlanDetail | None, InitialAdmissionReceipt | None]:
        db = self._connection.connection.driver_connection
        with read_snapshot(db):
            row = self._connection.execute(statement).mappings().one_or_none()
            if row is None:
                return None, None
            lineage = inspect_migration_lineage(db)
            if not lineage.is_known_prefix:
                raise MealPlanPersistenceError("MealPlan read requires a known schema.")
            return self._replay_history(row, lineage.applied_ids)

    def _replay_history(
        self, target: Mapping[str, Any], applied: tuple[str, ...]
    ) -> tuple[MealPlanDetail, InitialAdmissionReceipt | None]:
        plans = meal_plans_table
        composed_event = (
            select(meal_plan_events_table.c.id)
            .where(
                meal_plan_events_table.c.plan_id == plans.c.id,
                meal_plan_events_table.c.source_kind
                == MealSourceKind.COOK_COMPOSITION.value,
            )
            .exists()
        )
        statement = (
            select(plans, composed_event.label("has_composed_event"))
            .where(
                plans.c.household_id == target["household_id"],
                plans.c.week_start == target["week_start"],
                plans.c.revision_number <= target["revision_number"],
            )
            .order_by(plans.c.revision_number)
        )
        # A true pre-0047 schema has no receipt table. A false marker or
        # partially removed table already failed the read-only lineage check.
        if admission_receipts_migration.MIGRATION_ID in applied:
            receipts = meal_plan_initial_admission_receipts_table
            statement = statement.outerjoin(
                receipts, receipts.c.plan_id == plans.c.id
            ).add_columns(receipts.c.payload_json, receipts.c.payload_sha256)
        rows = self._connection.execute(statement).mappings().all()
        previous_id = None
        first_needed = 0
        for index, row in enumerate(rows):
            if (
                row["revision_number"] != index + 1
                or row["supersedes_plan_id"] != previous_id
            ):
                raise MealPlanPersistenceError("Invalid MealPlan previous revision.")
            previous_id = row["id"]
            receipt_present = row.get("payload_json") is not None
            if receipt_present and (
                index != 0
                or row["id"] != target["id"]
                or not row["has_composed_event"]
                or row["status"] != MealPlanStatus.DRAFT.value
            ):
                raise InitialAdmissionHistoryInvalid(
                    "Invalid initial MealPlan receipt or successor."
                )
            if index == 0 and row["has_composed_event"] and not receipt_present:
                raise InitialAdmissionHistoryInvalid(
                    "Missing initial MealPlan admission receipt."
                )
            if not row["has_composed_event"]:
                first_needed = index
        latest = rows[-1]
        if latest.get("payload_json") is not None:
            try:
                detail = self._read_complete_detail(latest, applied, initial=True)
                receipt = read_initial_receipt(
                    detail, latest["payload_json"], latest["payload_sha256"]
                )
                self._validate_initial_parents(detail, receipt)
            except InitialAdmissionHistoryInvalid:
                raise
            except (
                ValueError,
                TypeError,
                InvalidOperation,
                MealPlanPersistenceError,
            ) as exc:
                raise InitialAdmissionHistoryInvalid(
                    "Invalid initial MealPlan admission graph or receipt."
                ) from exc
            verify_historical_admission(
                detail, receipt, self._initial_admission_archive
            )
            return detail, receipt

        # Only the last ordinary base and its consecutive composed successors
        # need full graph replay. The header/receipt checks above cover even
        # intermediate ordinary revisions without recursively following bad IDs.
        previous = None
        try:
            for row in rows[first_needed:]:
                detail = self._read_complete_detail(row, applied)
                if detail.compositions:
                    self._validate_composed_successor(previous, detail)
                previous = detail
        except DomainValidationError as exc:
            raise MealPlanPersistenceError(
                "Persisted diagnostic composition week failed complete replay."
            ) from exc
        assert previous is not None  # The target row belongs to this snapshot.
        return previous, None

    def _read_complete_detail(
        self, row: Mapping[str, Any], applied: tuple[str, ...], *, initial: bool = False
    ) -> MealPlanDetail:
        detail = self._detail_from_row(row, applied)
        if detail.compositions:
            selections = SqlAlchemyMemberMealPatternSelectionRepository(
                self._connection
            )
            accepted = {
                pin.selection_id: selections.get_detail(
                    detail.plan.household_id, pin.selection_id
                )
                for pin in detail.member_selections
            }
            validate_complete_plan(detail, accepted)
            if initial:
                self._validate_initial_selections(detail, accepted)
        return detail

    def _validate_initial_selections(self, detail, accepted) -> None:
        if any(
            pattern.selection.accepted_at > detail.plan.created_at
            for pattern in accepted.values()
        ) or not all(
            self._has_accepted_reference_selection(detail.plan, pin)
            for pin in detail.reference_methodology_pins
        ):
            raise InitialAdmissionHistoryInvalid(
                "Initial MealPlan member selections must have been accepted by its creation."
            )
        programs = {
            pattern.selection.program_version_id
            for pattern in accepted.values()
            if pattern.selection.program_version_id is not None
        }
        versions = meal_pattern_program_versions_table
        catalogue = meal_pattern_programs_table
        if programs and programs != set(
            self._connection.scalars(
                select(versions.c.id)
                .join(catalogue, catalogue.c.id == versions.c.program_id)
                .where(versions.c.id.in_(programs))
            )
        ):
            raise InitialAdmissionHistoryInvalid(
                "Missing historical MealPatternProgram parent."
            )

    def _validate_initial_parents(
        self, detail: MealPlanDetail, receipt: InitialAdmissionReceipt
    ) -> None:
        # These identities belong to the local catalogue/Household. External policy,
        # candidates, evidence and qualified decisions are resolved by the archive.
        members = {pin.member_id for pin in detail.member_selections}
        people = household_members_table
        households = households_table
        found = self._connection.scalars(
            select(people.c.id)
            .join(households, households.c.id == people.c.household_id)
            .where(
                households.c.id == detail.plan.household_id, people.c.id.in_(members)
            )
        )
        if members != set(found):
            raise InitialAdmissionHistoryInvalid(
                "Missing historical Household/member parent."
            )

        recipes = {
            event.recipe_version_id
            for event in detail.events
            if event.recipe_version_id is not None
        }
        recipes.update(
            part.recipe_version_id
            for meal in detail.compositions
            for part in meal.components
        )
        versions = food_recipe_versions_table
        catalogue = food_recipes_table
        found = self._connection.scalars(
            select(versions.c.id)
            .join(catalogue, catalogue.c.id == versions.c.recipe_id)
            .where(versions.c.id.in_(recipes))
        )
        if recipes != set(found):
            raise InitialAdmissionHistoryInvalid(
                "Missing historical RecipeVersion or Recipe parent."
            )

        ingredients = food_recipe_ingredients_table
        foods = set(
            self._connection.scalars(
                select(ingredients.c.food_ingredient_id)
                .distinct()
                .where(ingredients.c.recipe_version_id.in_(recipes))
            )
        )
        for member in json.loads(receipt.payload_json)["inputs"]["members"]:
            foods.update(
                UUID(value) for key in ("stored", "additional") for value in member[key]
            )
        if foods and foods != set(
            self._connection.scalars(
                select(food_ingredients_table.c.id).where(
                    food_ingredients_table.c.id.in_(foods)
                )
            )
        ):
            raise InitialAdmissionHistoryInvalid(
                "Missing historical FoodIngredient parent."
            )

    @staticmethod
    def _validate_composed_successor(
        prior: MealPlanDetail | None, detail: MealPlanDetail
    ) -> None:
        if prior is None:
            raise MealPlanPersistenceError(
                "Persisted composition previous week is unavailable."
            )
        new_slots = {(e.local_date, e.position): e for e in detail.events}
        targets = [
            event.id
            for event in prior.events
            if event.source_kind is MealSourceKind.COOK_RECIPE
            and (event.local_date, event.position) in new_slots
            and new_slots[(event.local_date, event.position)].source_kind
            is MealSourceKind.COOK_COMPOSITION
        ]
        if len(targets) != 1:
            raise MealPlanPersistenceError(
                "Persisted composition revision has no unique target."
            )
        assert_complete_revision_preservation(prior, detail, targets[0])

    def list_history(self, household_id: UUID, week_start: date) -> list[MealPlan]:
        rows = self._connection.execute(
            select(meal_plans_table)
            .where(
                meal_plans_table.c.household_id == household_id,
                meal_plans_table.c.week_start == week_start,
            )
            .order_by(meal_plans_table.c.revision_number)
        ).mappings()
        return [_plan_from_row(row) for row in rows]

    def _detail_from_row(
        self, row: Mapping[str, Any], applied: tuple[str, ...]
    ) -> MealPlanDetail:
        plan_id = row["id"]
        pins = self._connection.execute(
            select(meal_plan_member_selections_table)
            .where(meal_plan_member_selections_table.c.plan_id == plan_id)
            .order_by(meal_plan_member_selections_table.c.member_id)
        ).mappings()
        reference_pins = ()
        if "0037_meal_plan_reference_methodology_pins" in applied:
            pins_table = meal_plan_member_reference_methodology_pins_table
            reference_pins = self._connection.execute(
                select(pins_table)
                .where(pins_table.c.plan_id == plan_id)
                .order_by(pins_table.c.member_id)
            ).mappings()
        events = list(
            self._connection.execute(
                select(meal_plan_events_table)
                .where(meal_plan_events_table.c.plan_id == plan_id)
                .order_by(
                    meal_plan_events_table.c.local_date,
                    meal_plan_events_table.c.position,
                )
            ).mappings()
        )
        event_ids = [event["id"] for event in events]
        servings: list[Mapping[str, Any]] = []
        if event_ids:
            servings = list(
                self._connection.execute(
                    select(servings_table).where(
                        servings_table.c.event_id.in_(event_ids)
                    )
                ).mappings()
            )
            event_order = {event_id: index for index, event_id in enumerate(event_ids)}
            servings.sort(
                key=lambda item: (
                    event_order[item["event_id"]],
                    item["member_id"].hex,
                )
            )
        compositions = (
            self._read_compositions(event_ids, {event["id"]: event for event in events})
            if "0044_meal_plan_components" in applied
            else ()
        )
        return MealPlanDetail(
            plan=_plan_from_row(row),
            member_selections=tuple(_pin_from_row(item) for item in pins),
            events=tuple(_event_from_row(item) for item in events),
            servings=tuple(_serving_from_row(item) for item in servings),
            reference_methodology_pins=tuple(
                _reference_pin_from_row(item) for item in reference_pins
            ),
            compositions=compositions,
        )

    def _read_compositions(self, event_ids, events):
        if not event_ids:
            return ()
        headers = (
            self._connection.execute(
                select(meal_plan_event_compositions_table)
                .where(meal_plan_event_compositions_table.c.event_id.in_(event_ids))
                .order_by(meal_plan_event_compositions_table.c.event_id)
            )
            .mappings()
            .all()
        )
        result = []
        for header in headers:
            parent = events.get(header["event_id"])
            if parent is None:
                raise MealPlanPersistenceError("Orphan composed meal header.")
            try:
                rule = restore_rule_snapshot(
                    code=header["structure_rule_code"],
                    version=header["structure_rule_version"],
                    meal_role=parent["role_code"],
                    coverage=header["required_coverage"],
                    schema_version=header["rule_snapshot_schema_version"],
                    requirements_json=header["requirements_json"],
                    sha256_hex=header["rule_snapshot_sha256"],
                )
                parts = (
                    self._connection.execute(
                        select(meal_plan_event_components_table)
                        .where(
                            meal_plan_event_components_table.c.event_id
                            == header["event_id"]
                        )
                        .order_by(meal_plan_event_components_table.c.position)
                    )
                    .mappings()
                    .all()
                )
                components = tuple(
                    PersistedMealComponent(
                        id=part["id"],
                        event_id=part["event_id"],
                        position=part["position"],
                        course=part["course_kind"],
                        recipe_version_id=part["recipe_version_id"],
                        created_at=part["created_at"],
                    )
                    for part in parts
                )
                ids = [item.id for item in components]
                raw_servings = (
                    self._connection.execute(
                        select(meal_plan_component_servings_table)
                        .where(
                            meal_plan_component_servings_table.c.component_id.in_(ids)
                        )
                        .order_by(
                            meal_plan_component_servings_table.c.component_id,
                            meal_plan_component_servings_table.c.member_id,
                        )
                    )
                    .mappings()
                    .all()
                    if ids
                    else []
                )
                # Replay canonical course order, not random component UUID order.
                component_positions = {part.id: part.position for part in components}
                raw_servings = sorted(
                    raw_servings,
                    key=lambda item: (
                        component_positions[item["component_id"]],
                        item["member_id"].hex,
                    ),
                )
                result.append(
                    PersistedMealEventComposition(
                        event_id=header["event_id"],
                        rule=rule,
                        components=components,
                        servings=tuple(
                            PersistedMemberComponentServing(
                                component_id=item["component_id"],
                                member_id=item["member_id"],
                                portion_servings=item["portion_servings"],
                                created_at=item["created_at"],
                            )
                            for item in raw_servings
                        ),
                        created_at=header["created_at"],
                        admission_status=header["admission_status"],
                    )
                )
            except (ValueError, TypeError) as exc:
                raise MealPlanPersistenceError(
                    "Persisted composition rule/servings cannot be replayed."
                ) from exc
        return tuple(result)


class _SqlAlchemyInitialMealPlanRepository(SqlAlchemyMealPlanRepository):
    """Bound exclusively by the internal UoW after it acquires the writer reservation."""

    def _insert_validated_initial_detail(
        self, detail: MealPlanDetail, receipt: InitialAdmissionReceipt
    ) -> MealPlanDetail:
        plan = detail.plan
        if (
            plan.status is not MealPlanStatus.DRAFT
            or plan.revision_number != 1
            or plan.supersedes_plan_id is not None
            or not detail.compositions
            or not isinstance(receipt, InitialAdmissionReceipt)
        ):
            raise MealPlanPersistenceConflictError(
                "An initial composite DRAFT and receipt are required."
            )
        try:
            requested = read_initial_receipt(
                detail, receipt.payload_json, receipt.payload_sha256
            )
        except InitialAdmissionReceiptError as exc:
            raise MealPlanPersistenceConflictError(
                "Initial receipt does not bind the requested MealPlan."
            ) from exc
        if requested != receipt:
            raise MealPlanPersistenceConflictError(
                "Initial receipt digests do not match its canonical payload."
            )
        if self.get_current(plan.household_id, plan.week_start) is not None:
            raise MealPlanPersistenceConflictError(
                "This Household week already has a plan."
            )
        # Savepoint also protects callers that catch a rejected insert and then commit.
        try:
            with self._connection.begin_nested():
                self._insert_detail(detail)
                self._connection.execute(
                    insert(meal_plan_initial_admission_receipts_table).values(
                        plan_id=plan.id,
                        payload_json=receipt.payload_json,
                        payload_sha256=receipt.payload_sha256,
                    )
                )
                restored, checked = self._read_by_id(plan.household_id, plan.id)
                if restored is None or restored.plan != plan or checked != receipt:
                    raise InitialAdmissionHistoryInvalid(
                        "Stored initial MealPlan failed canonical readback."
                    )
                return restored
        except IntegrityError as exc:
            raise MealPlanPersistenceConflictError(
                "Initial MealPlan storage conflict."
            ) from exc
        except DBAPIError as exc:
            if isinstance(exc, OperationalError) and is_sqlite_concurrency_conflict(
                exc
            ):
                raise MealPlanPersistenceConflictError(
                    "Concurrent initial MealPlan write."
                ) from exc
            raise MealPlanPersistenceError(
                "Could not store the initial MealPlan."
            ) from exc


def _selection_values(value: MemberMealPatternSelection) -> dict[str, object]:
    return {
        "id": value.id,
        "household_id": value.household_id,
        "member_id": value.member_id,
        "version_number": value.version_number,
        "source_kind": value.source_kind.value,
        "program_version_id": value.program_version_id,
        "recommender_version": value.recommender_version,
        "has_user_overrides": value.has_user_overrides,
        "accepted_at": value.accepted_at,
        "supersedes_selection_id": value.supersedes_selection_id,
        "created_at": value.created_at,
    }


def _selection_from_row(row: Mapping[str, Any]) -> MemberMealPatternSelection:
    return MemberMealPatternSelection(
        id=row["id"],
        household_id=row["household_id"],
        member_id=row["member_id"],
        version_number=row["version_number"],
        source_kind=row["source_kind"],
        program_version_id=row["program_version_id"],
        recommender_version=row["recommender_version"],
        has_user_overrides=row["has_user_overrides"],
        accepted_at=row["accepted_at"],
        supersedes_selection_id=row["supersedes_selection_id"],
        created_at=row["created_at"],
    )


def _opportunity_values(
    value: MemberMealPatternOpportunitySnapshot,
) -> dict[str, object]:
    return {
        "selection_id": value.selection_id,
        "weekday": value.weekday,
        "position": value.position,
        "role_code": value.role.value,
        "energy_share": value.energy_share,
    }


def _opportunity_from_row(
    row: Mapping[str, Any],
) -> MemberMealPatternOpportunitySnapshot:
    return MemberMealPatternOpportunitySnapshot(
        selection_id=row["selection_id"],
        weekday=row["weekday"],
        position=row["position"],
        role=row["role_code"],
        energy_share=row.get("energy_share"),
    )


def _plan_values(value: MealPlan) -> dict[str, object]:
    return {
        "id": value.id,
        "household_id": value.household_id,
        "week_start": value.week_start,
        "revision_number": value.revision_number,
        "status": value.status.value,
        "config_version": value.config_version,
        "supersedes_plan_id": value.supersedes_plan_id,
        "created_at": value.created_at,
    }


def _plan_from_row(row: Mapping[str, Any]) -> MealPlan:
    return MealPlan(
        id=row["id"],
        household_id=row["household_id"],
        week_start=row["week_start"],
        revision_number=row["revision_number"],
        status=row["status"],
        config_version=row["config_version"],
        supersedes_plan_id=row["supersedes_plan_id"],
        created_at=row["created_at"],
    )


def _pin_values(value: MealPlanMemberSelection) -> dict[str, object]:
    return {
        "plan_id": value.plan_id,
        "member_id": value.member_id,
        "selection_id": value.selection_id,
    }


def _pin_from_row(row: Mapping[str, Any]) -> MealPlanMemberSelection:
    return MealPlanMemberSelection(
        plan_id=row["plan_id"],
        member_id=row["member_id"],
        selection_id=row["selection_id"],
    )


def _reference_pin_values(
    value: MealPlanMemberReferenceMethodologyPin,
) -> dict[str, object]:
    return {
        "plan_id": value.plan_id,
        "member_id": value.member_id,
        "reference_methodology_selection_id": (
            value.reference_methodology_selection_id
        ),
        "birth_date": value.birth_date,
        "sex": value.sex,
        "height_cm": value.height_cm,
        "weight_kg": value.weight_kg,
        "activity_level": value.activity_level,
        "goal": value.goal,
        "member_updated_at": value.member_updated_at,
    }


def _reference_pin_from_row(
    row: Mapping[str, Any],
) -> MealPlanMemberReferenceMethodologyPin:
    return MealPlanMemberReferenceMethodologyPin(
        plan_id=row["plan_id"],
        member_id=row["member_id"],
        reference_methodology_selection_id=row["reference_methodology_selection_id"],
        birth_date=row["birth_date"],
        sex=row["sex"],
        height_cm=row["height_cm"],
        weight_kg=row["weight_kg"],
        activity_level=row["activity_level"],
        goal=row["goal"],
        member_updated_at=row["member_updated_at"],
    )


def _event_values(value: HouseholdMealEvent) -> dict[str, object]:
    return {
        "id": value.id,
        "plan_id": value.plan_id,
        "local_date": value.local_date,
        "position": value.position,
        "role_code": value.role.value,
        "source_kind": value.source_kind.value,
        "recipe_version_id": value.recipe_version_id,
        "source_reference": value.source_reference,
        "created_at": value.created_at,
    }


def _event_from_row(row: Mapping[str, Any]) -> HouseholdMealEvent:
    return HouseholdMealEvent(
        id=row["id"],
        plan_id=row["plan_id"],
        local_date=row["local_date"],
        position=row["position"],
        role=row["role_code"],
        source_kind=row["source_kind"],
        recipe_version_id=row["recipe_version_id"],
        source_reference=row["source_reference"],
        created_at=row["created_at"],
    )


def _serving_values(value: Serving) -> dict[str, object]:
    return {
        "id": value.id,
        "event_id": value.event_id,
        "member_id": value.member_id,
        "portion_servings": value.portion_servings,
        "created_at": value.created_at,
    }


def _serving_from_row(row: Mapping[str, Any]) -> Serving:
    return Serving(
        id=row["id"],
        event_id=row["event_id"],
        member_id=row["member_id"],
        portion_servings=row["portion_servings"],
        created_at=row["created_at"],
    )
