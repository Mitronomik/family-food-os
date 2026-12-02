"""Contradictory claims on an otherwise real pinned catalogue and immutable test edition."""

from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from app.domain.initial_admission_projection import member_snapshot_digest
from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import MealPlan, MealPlanStatus, MealSourceKind
from app.persistence.sqlalchemy_core.meal_plan_uow import (
    SqlAlchemyInitialMealPlanUnitOfWork,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2ReadScope,
    create_recipe_nutrition_v2_service,
)
from app.services.initial_composite_week import CONFIG_VERSION, _member_inputs
from app.services.initial_week_qualification import (
    CurrentAdmissionUnavailable,
    InitialMemberScope,
    InitialWeekSlot,
)
from app.services.initial_week_recipe_facts import (
    validate_initial_assignments,
    validate_initial_options,
)
from app.services.meal_plan_contracts import (
    MealPlanFoodExclusionConflictError,
    MealPlanIngredientResolutionError,
)
from app.tests.initial_week_qualification import GOULASH, TechnicalWeekSource
from app.tests.persistence.test_initial_week_generation import (
    WEEK,
    _fresh_db,
    _generate,
)
from app.tests.persistence.test_initial_week_generation import (
    seed as issued_catalogue,  # noqa: F401
)


def test_catalogue_proof_rechecks_every_claim_despite_cached_version(request, tmp_path):
    seed = request.getfixturevalue("issued_catalogue")
    source = TechnicalWeekSource(seed.archive)
    with (
        _fresh_db(tmp_path / "test.sqlite", seed) as engine,
        source.hold_current(seed.household, WEEK) as epoch,
        SqlAlchemyInitialMealPlanUnitOfWork(
            engine, initial_admission_archive=source
        ) as writer,
        SqlAlchemyRecipeNutritionV2ReadScope(engine) as catalogue,
    ):
        plan = MealPlan(
            uuid4(),
            seed.household,
            WEEK,
            1,
            MealPlanStatus.DRAFT,
            CONFIG_VERSION,
            None,
            datetime.now(UTC),
        )
        stored = writer.read_member_exclusions(
            household_id=seed.household, member_ids=frozenset(seed.members)
        )
        members = {
            person.id: _member_inputs(
                writer, plan, person, stored[person.id], frozenset(), None
            )
            for person in writer.members.list_members(seed.household)
        }
        slot = InitialWeekSlot(
            plan.id,
            uuid4(),
            WEEK,
            1,
            1,
            MealRole.LUNCH,
            tuple(seed.members),
            {
                m: person.daily_kcal
                * person.selection.opportunities_for_weekday(1)[0].energy_share
                for m, person in members.items()
            },
            stored,
            {
                m: InitialMemberScope(
                    person.selection.selection.id,
                    person.reference_pin.reference_methodology_selection_id,
                    member_snapshot_digest(person.reference_pin),
                    tuple(
                        (r["code"], r["unit"], r["value"])
                        for r in person.receipt_row["targets"]
                    ),
                )
                for m, person in members.items()
            },
        )
        options = epoch.options_for_slot(slot)
        (pool,) = options
        nutrition = create_recipe_nutrition_v2_service(engine)
        cache = {}
        validate_initial_options(
            writer.plans, catalogue, nutrition, options, cache=cache
        )
        assert len(cache) == len(pool.components) == 2
        item = pool.components[0]
        for tampered in (
            replace(item, source_pin="f" * 64),
            replace(item, nutrition_pin="f" * 64),
            replace(item, kcal_per_serving=Decimal(0)),
            replace(
                item, nutrients_per_serving=tuple(reversed(item.nutrients_per_serving))
            ),
            replace(item, present_food_ids=item.present_food_ids | {uuid4()}),
            replace(item, present_food_ids=frozenset()),
        ):
            changed = replace(pool, components=(tampered, *pool.components[1:]))
            with pytest.raises(CurrentAdmissionUnavailable):
                validate_initial_options(
                    writer.plans, catalogue, nutrition, (changed,), cache=cache
                )


def test_standalone_recipient_requires_locally_proven_membership_on_nonempty_exclusions(
    request, tmp_path
):
    seed = request.getfixturevalue("issued_catalogue")
    source = TechnicalWeekSource(seed.archive)
    with _fresh_db(tmp_path / "standalone.sqlite", seed) as engine:
        plan = _generate(engine, source, seed)
        first, second = seed.members
        with (
            SqlAlchemyInitialMealPlanUnitOfWork(
                engine, initial_admission_archive=source
            ) as writer,
            SqlAlchemyRecipeNutritionV2ReadScope(engine) as catalogue,
        ):
            potato = catalogue.food_ingredients.get_by_code("POTATO").id
            effective = {first: frozenset({potato}), second: frozenset()}
            validate_initial_assignments(writer.plans, plan, effective=effective)
            # First receives 303/III and has no goulash component. Assign the
            # same incomplete goulash version to a regular Serving instead.
            ordinary = next(
                e for e in plan.events if e.source_kind is MealSourceKind.COOK_RECIPE
            )
            altered = replace(
                plan,
                events=tuple(
                    replace(e, recipe_version_id=UUID(seed.versions[GOULASH]))
                    if e.id == ordinary.id
                    else e
                    for e in plan.events
                ),
            )
            with pytest.raises(MealPlanIngredientResolutionError):
                validate_initial_assignments(writer.plans, altered, effective=effective)
            effective[first] = frozenset({seed.beef})
            with pytest.raises(MealPlanFoodExclusionConflictError):
                validate_initial_assignments(writer.plans, altered, effective=effective)
