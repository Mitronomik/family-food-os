"""Assess a real recipe-backed lunch and its source-pinned nutrient quantities."""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, replace
from decimal import Decimal, localcontext
from functools import cache
from uuid import UUID

from app.domain.composite_lunch_selection import (
    LunchSelection,
    LunchSelectionStatus,
    select_composite_lunch,
)
from app.domain.food_recipes import MealTypeCode, RightsReviewStatus, VerificationStatus
from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import MealSourceKind
from app.domain.nutrient_vector import NutrientVectorUnavailableError
from app.domain.nutrition_config import calculation_context
from app.domain.nutrition_targets import calculate_member_reference_target
from app.domain.recipe_nutrition_v2 import (
    NUTRIENT_CODES,
    CanonicalNutrientAmount,
    CanonicalRecipeVersionNutrition,
)
from app.services.canonical_lunch_inputs import (
    CanonicalInput,
    requirements,
    reviewed_salt,
)
from app.services.declared_macros import DeclaredPortion
from app.services.meal_plan_contracts import (
    DiagnosticIngredientFacts,
    MealPlanIngredientResolutionError,
)
from app.services.recipe_fic_inputs import IngredientInput, PreparedRecipeReader
from app.services.recipe_nutrition_v2 import RecipeNutritionV2UnavailableError


class CompositeLunchInputError(ValueError):
    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True)
class LunchAttendee:
    member_id: UUID
    selection_id: UUID
    reference_methodology_selection_id: UUID | None
    nutrition_config_version: str | None
    group_reference_methodology_version: str | None
    energy_share: Decimal | None
    target_kcal: Decimal | None
    excluded_food_ids: frozenset[UUID]
    persisted_excluded_food_ids: frozenset[UUID]
    limitations: tuple[str, ...]


@dataclass(frozen=True)
class LunchCandidate:
    canonical_code: str
    recipe_version_id: UUID
    source_document_sha256: str
    source_version: str
    source_recipe_id: str
    verification_status: VerificationStatus
    meal_type_code: MealTypeCode
    rights_review_status: RightsReviewStatus
    source_output_g: Decimal | None
    known_nutrient_codes: tuple[str, ...]
    unknown_nutrient_codes: tuple[str, ...]
    kcal_per_serving: Decimal | None
    nutrition_method_version: str | None
    excluded_members: tuple[UUID, ...]
    unresolved_members: tuple[UUID, ...]
    limitations: tuple[str, ...]
    nutrition_registry_version: str | None
    nutrient_set_version: str | None
    composition_calculation_version: str | None
    nutrients_per_serving: tuple[CanonicalNutrientAmount, ...]
    nutrient_units: tuple[tuple[str, str], ...]
    declared_portion: DeclaredPortion | None = None
    ingredient_inputs: tuple[IngredientInput, ...] = ()

    # From the same snapshot as the decision, including optional and nested facts.
    # An empty tuple cannot establish disjointness.
    ingredient_facts: tuple[DiagnosticIngredientFacts, ...] = ()
    # Separate from observed binding/allergen facts and historical SKU reviews.
    canonical_inputs: tuple[CanonicalInput, ...] = ()

    @property
    def open_membership_rows(self) -> tuple[DiagnosticIngredientFacts, ...]:
        covered = {item.recipe_ingredient_id for item in self.canonical_inputs}
        return tuple(
            row
            for row in self.ingredient_facts
            if not row.membership_complete and row.recipe_ingredient_id not in covered
        )


@dataclass(frozen=True)
class MembershipReviewGroup:
    """One direct ingredient and exact row pins to investigate, never an approval."""

    food_ingredient_id: UUID
    canonical_code: str
    rows: tuple[tuple[UUID, UUID], ...]

    @property
    def version_count(self) -> int:
        return len({version for version, _ in self.rows})


@dataclass(frozen=True)
class CompositeLunchAssessment:
    household_id: UUID
    plan_id: UUID
    event_id: UUID
    attendees: tuple[LunchAttendee, ...]
    candidates: tuple[LunchCandidate, ...]
    selection: LunchSelection

    def catalogue_baseline(self) -> "CompositeLunchAssessment":
        """Reproduce the original SKU review queue without planning requirements."""
        return replace(
            self,
            candidates=tuple(
                _membership(c, self.attendees, ()) if c.canonical_inputs else c
                for c in self.candidates
            ),
        )

    def shared_membership_review(self) -> tuple[MembershipReviewGroup, ...]:
        """Prioritize source checks for a common dish, never select a serving.

        A known intersection for any recipient rules out sharing. Optional choices
        and missing identities remain separate candidate limitations. Neither
        counts as a set of mandatory products that can resolve the whole recipe.
        """
        groups = defaultdict(list)
        for candidate in sorted(self.candidates, key=lambda c: c.canonical_code):
            if candidate.excluded_members or not candidate.unresolved_members:
                continue
            if any(row.optional for row in candidate.ingredient_facts):
                continue
            for row in candidate.open_membership_rows:
                groups[row.food_ingredient_id, row.canonical_code].append(
                    (candidate.recipe_version_id, row.recipe_ingredient_id)
                )
        result = (
            MembershipReviewGroup(food_id, code, tuple(pins))
            for (food_id, code), pins in groups.items()
        )
        return tuple(
            sorted(
                result,
                key=lambda g: (
                    -g.version_count,
                    g.canonical_code,
                    g.food_ingredient_id,
                ),
            )
        )


def _attendee(scope, plan, event, member_id, additional_ids):
    household_id = plan.plan.household_id
    member = scope.members.get_member(household_id, member_id)
    if member is None or not member.active:
        raise CompositeLunchInputError("MEMBER_UNAVAILABLE")
    selection = scope.selections.get_current(household_id, member_id)
    plan_pin = next(
        (p for p in plan.member_selections if p.member_id == member_id), None
    )
    if (
        plan_pin is None
        or selection is None
        or selection.selection.id != plan_pin.selection_id
    ):
        raise CompositeLunchInputError("STALE_PATTERN_SELECTION")
    exclusions = scope.members.list_excluded_food_ids(household_id, member_id)
    try:
        scope.plans.resolve_diagnostic_food_inputs(
            codes=frozenset(), ids=additional_ids, persisted_ids=exclusions
        )
    except MealPlanIngredientResolutionError as exc:
        raise CompositeLunchInputError("EXCLUSION_IDENTITY_INVALID") from exc

    # Event positions are Household-wide; one role can split across siblings.
    # Align this member's own ordered events exactly as complete-week validation does.
    day = selection.opportunities_for_weekday(event.local_date.isoweekday())
    attended = {s.event_id for s in plan.servings if s.member_id == member_id}
    attended.update(
        c.event_id
        for c in plan.compositions
        if any(s.member_id == member_id for s in c.servings)
    )
    scheduled = sorted(
        (
            e
            for e in plan.events
            if e.local_date == event.local_date and e.id in attended
        ),
        key=lambda e: e.position,
    )
    if tuple(e.role for e in scheduled) != tuple(o.role for o in day):
        raise CompositeLunchInputError("EVENT_OUTSIDE_MEMBER_SCHEDULE")
    share = next(
        o.energy_share for e, o in zip(scheduled, day, strict=True) if e.id == event.id
    )
    limits = []
    if share is None or share <= 0:
        limits.append("ENERGY_SHARE_UNAVAILABLE")

    reference = next(
        (p for p in plan.reference_methodology_pins if p.member_id == member_id), None
    )
    target_kcal = None
    current = None
    if reference is None:
        limits.append("REFERENCE_METHODOLOGY_NOT_PINNED")
    else:
        current = scope.reference_methodologies.get_current(household_id, member_id)
        if (
            current is None
            or current.id != reference.reference_methodology_selection_id
        ):
            raise CompositeLunchInputError("STALE_REFERENCE_METHODOLOGY")
        if reference.member_updated_at != member.updated_at or any(
            getattr(reference, field) != getattr(member, field)
            for field in (
                "birth_date",
                "sex",
                "height_cm",
                "weight_kg",
                "activity_level",
                "goal",
            )
        ):
            raise CompositeLunchInputError("STALE_MEMBER_PROFILE")
        target = calculate_member_reference_target(
            member, as_of_date=plan.plan.week_start
        )
        # Optional population tables are a separate comparison method. Only the
        # pinned baseline EER may supply an individual energy target.
        if current.nutrition_config_version != target.config.version:
            limits.append("REFERENCE_METHODOLOGY_UNSUPPORTED")
        elif target.reference_energy_kcal is None:
            limits.append("REFERENCE_ENERGY_UNAVAILABLE")
        elif share is not None and share > 0:
            with localcontext(calculation_context()):
                target_kcal = target.reference_energy_kcal * share
    return LunchAttendee(
        member_id,
        plan_pin.selection_id,
        reference.reference_methodology_selection_id if reference else None,
        current.nutrition_config_version if current else None,
        current.group_reference_methodology_version if current else None,
        share,
        target_kcal,
        exclusions | additional_ids,
        exclusions,
        tuple(limits),
    )


# No existing production source qualifies these facts for a particular version,
# population, course and compatible menu. The source output field alone cannot.
_APPLICABILITY_GAPS = (
    "COURSE_APPLICABILITY_UNKNOWN",
    "MEMBER_PORTION_UNKNOWN",
    "BATCH_SCALE_UNKNOWN",
    "COMBINATION_APPLICABILITY_UNKNOWN",
)


def _nutrient_units(registry, version):
    units = []
    for code in NUTRIENT_CODES:
        try:
            definition = registry.get(version, code)
        except NutrientVectorUnavailableError:
            continue
        if definition.code == code and definition.registry_version == version:
            units.append((code, definition.unit))
    return tuple(units)


def _membership(candidate, attendees, inputs):
    candidate = replace(candidate, canonical_inputs=inputs)
    required = tuple(row for row in candidate.ingredient_facts if not row.optional)
    present = frozenset(
        food_id
        for row in required
        for food_id in (row.food_ingredient_id, *row.nested_food_ingredient_ids)
    )
    present = present.union(
        food_id for item in inputs for food_id in item.nested_food_ingredient_ids
    )
    complete = (
        bool(required)
        and len(required) == len(candidate.ingredient_facts)
        and not candidate.open_membership_rows
    )
    excluded = tuple(a.member_id for a in attendees if present & a.excluded_food_ids)
    unresolved = tuple(
        a.member_id
        for a in attendees
        if a.excluded_food_ids and not complete and a.member_id not in excluded
    )
    return replace(candidate, excluded_members=excluded, unresolved_members=unresolved)


def _candidate(scope, nutrition, detail, attendees, units_by_registry, reader, salt_id):
    version = detail.version
    limits = list(_APPLICABILITY_GAPS)
    if version.rights_review_status is not RightsReviewStatus.REVIEWED:
        limits.append("RIGHTS_NOT_REVIEWED")
    if version.source_output_g is None:
        limits.append("SOURCE_OUTPUT_UNKNOWN")
    breakdown = None
    try:
        if scope.prepared.get_authority(version.id) is not None:
            breakdown = reader.in_scope(scope, detail)
            profile = breakdown.prepared
        else:
            profile = nutrition.calculate_in_scope(scope, version.id)
    except RecipeNutritionV2UnavailableError:
        profile = None
        limits.append("CANONICAL_NUTRITION_UNAVAILABLE")
    units = ()
    kcal_per_serving = None
    if profile is not None:
        registry = profile.registry_version
        if registry not in units_by_registry:
            units_by_registry[registry] = _nutrient_units(
                scope.nutrient_registry, registry
            )
        units = units_by_registry[registry]
        if len(units) != len(profile.per_base_serving):
            limits.append("NUTRIENT_UNIT_UNAVAILABLE")
        if dict(units).get("ENERGY_KCAL") == "kcal":
            kcal_per_serving = profile.per_serving_amount("ENERGY_KCAL")
        else:
            limits.append("KCAL_UNIT_UNCONFIRMED")
    known_codes = (
        ()
        if profile is None
        else tuple(
            row.code for row in profile.per_base_serving if row.amount is not None
        )
    )
    unknown_codes = tuple(code for code in NUTRIENT_CODES if code not in known_codes)
    try:
        facts = scope.plans.get_diagnostic_recipe_facts({version.id})[version.id]
        ingredient_facts = facts.ingredients
        required = tuple(i for i in ingredient_facts if not i.optional)
        if len(required) < len(facts.ingredients):
            limits.append("OPTIONAL_SELECTION_UNRESOLVED")
        if not required:
            limits.append("NO_REQUIRED_INGREDIENT_ROWS")
    except MealPlanIngredientResolutionError:
        ingredient_facts = ()
        required = ()
        limits.append("INGREDIENT_IDENTITY_UNRESOLVED")
    if any(
        not row.is_active or row.quantity <= 0 or row.unit != row.default_unit
        for row in required
    ):
        limits.append("INGREDIENT_FORM_OR_QUANTITY_UNSUPPORTED")
    candidate = LunchCandidate(
        detail.recipe.canonical_code,
        version.id,
        version.source_document_sha256,
        version.source_version,
        version.source_recipe_id,
        version.verification_status,
        version.meal_type_code,
        version.rights_review_status,
        version.source_output_g,
        known_codes,
        unknown_codes,
        kcal_per_serving,
        None if profile is None else profile.recipe_calculation_version,
        (),
        (),
        tuple(limits),
        nutrition_registry_version=profile.registry_version if profile else None,
        nutrient_set_version=profile.nutrient_set_version if profile else None,
        composition_calculation_version=(
            profile.composition_calculation_version
            if isinstance(profile, CanonicalRecipeVersionNutrition)
            else None
        ),
        nutrients_per_serving=profile.per_base_serving if profile else (),
        nutrient_units=units,
        declared_portion=breakdown.declared if breakdown else None,
        ingredient_inputs=breakdown.ingredient_inputs if breakdown else (),
        ingredient_facts=ingredient_facts,
    )
    inputs = requirements(
        scope, detail, candidate.declared_portion, ingredient_facts, salt_id
    )
    return _membership(candidate, attendees, inputs)


class CompositeLunchSelectionService:
    def __init__(self, read_scope_factory, nutrition) -> None:
        self._read = read_scope_factory
        self._nutrition = nutrition

    def assess(
        self,
        household_id: UUID,
        plan_id: UUID,
        event_id: UUID,
        *,
        additional_exclusions_by_member: Mapping[UUID, frozenset[UUID]] | None = None,
    ) -> CompositeLunchAssessment:
        if not all(
            isinstance(i, UUID) and i.version == 4
            for i in (household_id, plan_id, event_id)
        ):
            raise CompositeLunchInputError("INVALID_ID")
        reader = PreparedRecipeReader(self._nutrition)
        with self._read() as scope:
            plan = scope.plans.get_detail(household_id, plan_id)
            if plan is None:
                raise CompositeLunchInputError("PLAN_NOT_FOUND")
            current = scope.plans.get_current(household_id, plan.plan.week_start)
            if current is None or current.plan.id != plan_id:
                raise CompositeLunchInputError("STALE_PLAN")
            event = next((e for e in plan.events if e.id == event_id), None)
            if event is None:
                raise CompositeLunchInputError("EVENT_NOT_FOUND")
            if (
                event.role is not MealRole.LUNCH
                or event.source_kind is not MealSourceKind.COOK_RECIPE
            ):
                selection = select_composite_lunch(
                    plan,
                    event_id,
                    targets_kcal={},
                    options=(),
                    require_joint_portions=True,
                )
                return CompositeLunchAssessment(
                    household_id, plan_id, event_id, (), (), selection
                )
            recipients = sorted(
                s.member_id for s in plan.servings if s.event_id == event_id
            )
            if not recipients or len(recipients) != len(set(recipients)):
                raise CompositeLunchInputError("INVALID_EVENT_SERVINGS")
            extras = (
                {}
                if additional_exclusions_by_member is None
                else additional_exclusions_by_member
            )
            if (
                not isinstance(extras, Mapping)
                or not set(extras).issubset(recipients)
                or any(
                    not isinstance(ids, frozenset)
                    or any(not isinstance(i, UUID) or i.version != 4 for i in ids)
                    for ids in extras.values()
                )
            ):
                raise CompositeLunchInputError("INVALID_ADDITIONAL_EXCLUSIONS")
            attendees = tuple(
                _attendee(
                    scope, plan, event, member_id, extras.get(member_id, frozenset())
                )
                for member_id in recipients
            )
            limits = {reason for a in attendees for reason in a.limitations}
            candidates = []
            # Registry definitions are shared inside this single read snapshot.
            units_by_registry = {}

            @cache
            def salt_id():
                return reviewed_salt(scope.food_ingredients)

            for recipe in sorted(
                scope.recipes.list_all(), key=lambda r: r.canonical_code
            ):
                if not recipe.is_active:
                    continue
                detail = scope.versions.get_current_verified(recipe.id)
                if detail is None:
                    limits.add("NO_CURRENT_VERIFIED_VERSION")
                    continue
                candidates.append(
                    _candidate(
                        scope,
                        self._nutrition,
                        detail,
                        attendees,
                        units_by_registry,
                        reader,
                        salt_id,
                    )
                )
            if event.recipe_version_id not in {c.recipe_version_id for c in candidates}:
                limits.add("ANCHOR_NOT_CURRENT_VERIFIED")
            if not candidates:
                limits.add("NO_CURRENT_CANDIDATES")
            limits.update(
                reason for candidate in candidates for reason in candidate.limitations
            )
            targets = {
                a.member_id: a.target_kcal
                for a in attendees
                if a.target_kcal is not None
            }
            # This read adapter inventories versions, not qualified menus. Report
            # that gap even when other evidence or personal targets are missing.
            limits.add("NO_QUALIFIED_STRUCTURE")
            if len(targets) != len(attendees):
                selection = LunchSelection(
                    LunchSelectionStatus.MISSING_EVIDENCE, tuple(sorted(limits))
                )
            else:
                selection = select_composite_lunch(
                    plan,
                    event_id,
                    targets_kcal=targets,
                    options=(),
                    require_joint_portions=True,
                    exclusions_by_member={
                        a.member_id: a.excluded_food_ids for a in attendees
                    },
                    open_evidence=tuple(sorted(limits)),
                )
            return CompositeLunchAssessment(
                household_id,
                plan_id,
                event_id,
                attendees,
                tuple(candidates),
                selection,
            )
