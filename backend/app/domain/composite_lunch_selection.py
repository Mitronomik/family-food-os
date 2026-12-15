"""Internal, finite selection of reviewed components and portions for one lunch.

The service owns qualification of the finite alternatives. This module has no
catalogue publishing/approval path. It never extrapolates portion factors.
"""

from collections import Counter, defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, DecimalException, Inexact, localcontext
from enum import Enum, StrEnum
from itertools import product
from uuid import UUID

from app.domain.errors import DomainValidationError
from app.domain.meal_compositions import (
    COMPONENT_SERVING_STEP,
    MAX_COMPONENT_SERVING,
    DraftMealStructureRule,
    MealComponentDraft,
    MealCourseKind,
    MealEventCompositionDraft,
    MemberComponentServingDraft,
    RequiredCourseCoverage,
    validate_assigned_courses,
    validate_persisted_component_portion,
)
from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import MealPlanDetail, MealSourceKind
from app.domain.recipe_nutrition_v2 import NUTRIENT_CODES, CanonicalNutrientAmount


class LunchSelectionStatus(StrEnum):
    PROPOSED = "PROPOSED"
    MISSING_EVIDENCE = "MISSING_EVIDENCE"
    INVALID_INPUT = "INVALID_INPUT"
    UNSUPPORTED_ROLE = "UNSUPPORTED_ROLE"
    UNSUPPORTED_REPRESENTATION = "UNSUPPORTED_REPRESENTATION"
    SEARCH_LIMIT = "SEARCH_LIMIT"
    INFEASIBLE = "INFEASIBLE"


class _PortionDomain(Enum):
    NOT_FINITE = "NOT_FINITE"


@dataclass(frozen=True)
class LunchComponentFacts:
    recipe_version_id: UUID
    course: MealCourseKind
    source_pin: str
    kcal_per_serving: Decimal | None
    present_food_ids: frozenset[UUID]
    membership_complete: bool
    # Evidence for total preparation scale when participants share this dish.
    batch_factors: frozenset[Decimal] | None
    nutrition_pin: str | None = None
    nutrients_per_serving: tuple[CanonicalNutrientAmount, ...] = ()


@dataclass(frozen=True)
class LunchPortionChoice:
    """An offered scale and independently evidenced edible mass at that scale."""

    factor: Decimal
    edible_mass_g: Decimal | None


@dataclass(frozen=True)
class LunchMassBounds:
    minimum_g: Decimal
    maximum_g: Decimal


@dataclass(frozen=True)
class JointLunchPortions:
    """Finite choices and whole-meal mass bounds under the structure's pin."""

    # None means an evidenced domain without supported discrete choices (e.g.
    # continuous only); an empty tuple means the reviewed finite set is empty.
    choices_by_member: Mapping[
        UUID, Mapping[UUID, tuple[LunchPortionChoice, ...] | None]
    ]
    mass_bounds_by_member: Mapping[UUID, LunchMassBounds | None]


@dataclass(frozen=True)
class QualifiedLunchStructure:
    """One evidence-scoped family of compatible menus for this exact event.

    qualification_pin identifies the applicable population/role and compatible
    pool of versions. It covers the physical applicability of each listed
    member/factor and of their structurally permitted combinations. If this
    scope is unknown, the adapter reports the hole instead of building a pool.
    The selector assembles the actual menu from the individual offers.
    """

    plan_id: UUID
    event_id: UUID
    rule: DraftMealStructureRule
    qualification_pin: str
    components: tuple[LunchComponentFacts, ...]
    fixed_factors_by_member: Mapping[UUID, Mapping[UUID, Decimal]]
    member_course_maxima: Mapping[UUID, Mapping[MealCourseKind, int]]
    standalone: bool = False
    joint_portions: JointLunchPortions | None = None


@dataclass(frozen=True)
class LunchSelection:
    status: LunchSelectionStatus
    reasons: tuple[str, ...] = ()
    proposal: MealEventCompositionDraft | None = None
    rule: DraftMealStructureRule | None = None
    standalone_servings: tuple[MemberComponentServingDraft, ...] = ()
    residuals_kcal: tuple[tuple[UUID, Decimal], ...] = ()
    evidence_pins: tuple[str, ...] = ()
    standalone_recipe_version_id: UUID | None = None
    edible_mass_g_by_member: tuple[tuple[UUID, Decimal], ...] = ()
    nutrients_by_member: tuple[
        tuple[UUID, tuple[CanonicalNutrientAmount, ...]], ...
    ] = ()


def _positive(value):
    return isinstance(value, Decimal) and value.is_finite() and value > 0


def _uuid4(value):
    return isinstance(value, UUID) and value.version == 4


def _failure(status, reason):
    return LunchSelection(status, (reason,))


def _portion_space(structure, members, facts):
    """One dimension per recipient/version, with 'omit' plus its exact offers."""
    joint = structure.joint_portions
    if not all(
        isinstance(row, Mapping) for row in structure.fixed_factors_by_member.values()
    ):
        raise ValueError("Invalid fixed offer map")
    if joint is None:
        offered = {
            m: {v: (LunchPortionChoice(f, None),) for v, f in row.items()}
            for m, row in structure.fixed_factors_by_member.items()
        }
    else:
        if (
            not isinstance(joint, JointLunchPortions)
            or any(structure.fixed_factors_by_member.values())
            or not isinstance(joint.choices_by_member, Mapping)
            or joint.choices_by_member.keys() != set(members)
            or not isinstance(joint.mass_bounds_by_member, Mapping)
            or not joint.mass_bounds_by_member.keys() <= set(members)
        ):
            raise ValueError("Invalid joint portion scope")
        for bound in joint.mass_bounds_by_member.values():
            if bound is not None and (
                not isinstance(bound, LunchMassBounds)
                or not isinstance(bound.minimum_g, Decimal)
                or not bound.minimum_g.is_finite()
                or not _positive(bound.maximum_g)
                or not 0 <= bound.minimum_g <= bound.maximum_g
            ):
                raise ValueError("Invalid evidenced mass interval")
        offered = joint.choices_by_member
    dimensions = []
    masses = {}
    for member in members:
        row = offered[member]
        if not isinstance(row, Mapping) or not row.keys() <= facts.keys():
            raise ValueError("Invalid member offer map")
        for version in sorted(row):
            choices = row[version]
            if choices is None:
                dimensions.append((member, version, (None, _PortionDomain.NOT_FINITE)))
                continue
            if not isinstance(choices, tuple):
                raise TypeError("Portion choices must be a finite tuple")
            factors = []
            for choice in choices:
                if not isinstance(choice, LunchPortionChoice):
                    raise TypeError("Invalid portion choice")
                validate_persisted_component_portion(choice.factor)
                key = (member, version, choice.factor)
                if key in masses or (
                    choice.edible_mass_g is not None
                    and not _positive(choice.edible_mass_g)
                ):
                    raise ValueError("Duplicate factor or invalid edible mass")
                masses[key] = choice.edible_mass_g
                factors.append(choice.factor)
            if factors:
                dimensions.append((member, version, (None, *sorted(factors))))
    return dimensions, masses


def _member_nutrients(menus, members, facts):
    """Only sums with every assigned term known have a total in Registry V2."""
    rows = []
    for member, menu in zip(members, menus, strict=True):
        known = None
        for version, factor in menu:
            item = facts[version]
            terms = {
                n.code: n.amount
                for n in item.nutrients_per_serving
                if n.amount is not None
            }
            terms["ENERGY_KCAL"] = item.kcal_per_serving
            if known is None:
                known = {code: amount * factor for code, amount in terms.items()}
            else:
                known = {
                    code: total + terms[code] * factor
                    for code, total in known.items()
                    if code in terms
                }
        rows.append(
            (
                member,
                tuple(
                    CanonicalNutrientAmount(code, known.get(code))
                    for code in NUTRIENT_CODES
                ),
            )
        )
    return tuple(rows)


@dataclass(frozen=True)
class _LunchSlot:
    plan_id: UUID
    event_id: UUID
    members: tuple[UUID, ...]
    required_recipe: UUID | None


def _evaluate(slot, structure, facts, menus, targets, exclusions, masses):
    members, event_id = slot.members, slot.event_id
    totals = defaultdict(Decimal)
    unresolved_counts = Counter()
    energies = defaultdict(Decimal)
    quantities = {}
    meal_masses = {}
    missing = set()
    for member, menu in zip(members, menus, strict=True):
        if not menu:
            return None, set()
        counts = Counter(facts[version].course for version, _ in menu)
        if any(
            count > structure.member_course_maxima[member].get(kind, 0)
            for kind, count in counts.items()
        ):
            return None, set()
        if structure.rule.coverage is RequiredCourseCoverage.PER_PARTICIPANT and any(
            counts[r.kind] < r.minimum for r in structure.rule.requirements
        ):
            return None, set()
        if structure.joint_portions is not None:
            measured = [
                masses[member, v, f]
                for v, f in menu
                if f is not _PortionDomain.NOT_FINITE
            ]
            complete_mass = len(measured) == len(menu) and None not in measured
            known_mass = sum((g for g in measured if g is not None), Decimal(0))
            bounds = structure.joint_portions.mass_bounds_by_member.get(member)
            if bounds is None:
                missing.add("MEAL_MASS_BOUNDS_UNKNOWN")
            if None in measured:
                missing.add("PORTION_EDIBLE_MASS_UNKNOWN")
            if bounds is not None and (
                known_mass > bounds.maximum_g
                or (not complete_mass and known_mass == bounds.maximum_g)
                or (complete_mass and known_mass < bounds.minimum_g)
            ):
                return None, set()
            meal_masses[member] = known_mass
        for version, factor in menu:
            item = facts[version]
            if not exclusions[member].isdisjoint(item.present_food_ids):
                return None, set()
            # Fresh menu qualification requires a declared composition for each assignment.
            # The legacy predecessor path requires completeness when a member excludes foods.
            if not item.membership_complete and (
                slot.required_recipe is None or exclusions[member]
            ):
                missing.add("INGREDIENT_MEMBERSHIP_UNRESOLVED")
            if not isinstance(item.source_pin, str) or not item.source_pin.strip():
                missing.add("SOURCE_PIN_MISSING")
            if structure.joint_portions is not None and item.nutrition_pin is None:
                missing.add("NUTRITION_METHOD_UNKNOWN")
            if item.kcal_per_serving is None:
                missing.add("ENERGY_UNKNOWN")
            elif (
                not isinstance(item.kcal_per_serving, Decimal)
                or not item.kcal_per_serving.is_finite()
                or item.kcal_per_serving < 0
            ):
                raise ValueError("Invalid energy")
            elif factor is not _PortionDomain.NOT_FINITE:
                energies[member] += item.kcal_per_serving * factor
            if factor is _PortionDomain.NOT_FINITE:
                unresolved_counts[version] += 1
                missing.add("PORTION_DOMAIN_NOT_FINITE")
            else:
                totals[version] += factor
                quantities[member, version] = factor

    versions = totals.keys() | unresolved_counts.keys()
    if (
        slot.required_recipe is not None and slot.required_recipe not in versions
    ) or structure.standalone != (len(versions) == 1):
        return None, set()
    courses = Counter(facts[v].course for v in versions)
    if any(
        not r.minimum <= courses[r.kind] <= r.maximum
        for r in structure.rule.requirements
    ):
        return None, set()
    for version in versions:
        scales = facts[version].batch_factors
        total = totals.get(version, Decimal(0))
        if scales is None:
            missing.add("BATCH_SCALE_UNKNOWN")
        elif count := unresolved_counts[version]:
            # Every unknown recipient still needs one storable positive Serving.
            # A representable remainder only keeps this assignment unresolved.
            remainders = (scale - total for scale in scales)
            if not any(
                count * COMPONENT_SERVING_STEP
                <= remainder
                <= count * MAX_COMPONENT_SERVING
                and remainder % COMPONENT_SERVING_STEP == 0
                for remainder in remainders
            ):
                return None, set()
        elif total not in scales:
            return None, set()
    if missing:
        # Attendance, anchor, course coverage, exclusions and all decidable
        # physical constraints above apply equally to symbolic assignments.
        # A non-finite domain has no proposed quantity to send to the writer.
        return None, missing
    course_order = {req.kind: i for i, req in enumerate(structure.rule.requirements)}
    ordered = sorted(
        totals,
        key=lambda v: (course_order[facts[v].course], facts[v].source_pin or "", v.hex),
    )
    parts = tuple(
        MealComponentDraft(event_id, i, facts[v].course, v)
        for i, v in enumerate(ordered, 1)
    )
    servings = tuple(
        MemberComponentServingDraft(event_id, part.position, m, quantities[m, v])
        for part, v in zip(parts, ordered, strict=True)
        for m in members
        if (m, v) in quantities
    )
    proposal = MealEventCompositionDraft(slot.plan_id, event_id, parts, servings)
    try:
        validate_assigned_courses(proposal, structure.rule, set(members))
    except DomainValidationError:
        # This combination can violate the anchor or cardinality even when a
        # different combination in the same applicable family is admissible.
        return None, set()
    residuals = tuple((m, energies[m] - targets[m]) for m in members)
    pins = (structure.qualification_pin, *(facts[v].source_pin for v in ordered))
    if structure.joint_portions is not None:
        pins += tuple(
            sorted(
                {
                    facts[v].nutrition_pin
                    for v in ordered
                    if facts[v].nutrition_pin is not None
                }
            )
        )
    return (
        LunchSelection(
            LunchSelectionStatus.PROPOSED,
            proposal=None if structure.standalone else proposal,
            rule=structure.rule,
            standalone_servings=servings if structure.standalone else (),
            residuals_kcal=residuals,
            evidence_pins=pins,
            edible_mass_g_by_member=tuple(meal_masses.items()),
            nutrients_by_member=_member_nutrients(menus, members, facts)
            if structure.joint_portions is not None
            else (),
            standalone_recipe_version_id=ordered[0] if structure.standalone else None,
        ),
        missing,
    )


def select_composite_lunch(
    plan: MealPlanDetail,
    event_id: UUID,
    *,
    targets_kcal: Mapping[UUID, Decimal],
    options: tuple[QualifiedLunchStructure, ...],
    open_evidence: tuple[str, ...] = (),
    exclusions_by_member: Mapping[UUID, frozenset[UUID]] | None = None,
    search_limit: int = 4096,
    require_joint_portions: bool = False,
) -> LunchSelection:
    """Rank the supplied finite supported menus by total absolute kcal residual.

    A residual records the measured difference, without claiming physiological
    adequacy. Exhaustion and unresolved evidence have distinct outcomes. No
    computed result changes a plan, Pantry or Shopping.
    """
    if (
        not isinstance(plan, MealPlanDetail)
        or not _uuid4(event_id)
        or not _valid_selection_inputs(
            targets_kcal, options, open_evidence, require_joint_portions
        )
    ):
        return _failure(LunchSelectionStatus.INVALID_INPUT, "INVALID_SELECTION_INPUT")
    matches = [event for event in plan.events if event.id == event_id]
    if len(matches) != 1 or matches[0].plan_id != plan.plan.id:
        return _failure(LunchSelectionStatus.INVALID_INPUT, "TARGET_EVENT_INVALID")
    if matches[0].role is not MealRole.LUNCH:
        return _failure(LunchSelectionStatus.UNSUPPORTED_ROLE, "LUNCH_ONLY")
    if matches[0].source_kind is not MealSourceKind.COOK_RECIPE:
        return _failure(
            LunchSelectionStatus.UNSUPPORTED_REPRESENTATION, "RECIPE_ANCHOR_REQUIRED"
        )
    members = tuple(
        sorted(s.member_id for s in plan.servings if s.event_id == event_id)
    )
    return _select_qualified(
        _LunchSlot(plan.plan.id, event_id, members, matches[0].recipe_version_id),
        targets_kcal,
        options,
        open_evidence,
        exclusions_by_member,
        search_limit,
        require_joint_portions,
    )


def select_initial_lunch(
    *,
    plan_id: UUID,
    event_id: UUID,
    role: MealRole,
    member_ids: tuple[UUID, ...],
    targets_kcal: Mapping[UUID, Decimal],
    options: tuple[QualifiedLunchStructure, ...],
    exclusions_by_member: Mapping[UUID, frozenset[UUID]] | None = None,
    open_evidence: tuple[str, ...] = (),
    search_limit: int = 4096,
    distributions: frozenset[frozenset[tuple[UUID, UUID, Decimal, Decimal]]]
    | None = None,
) -> LunchSelection:
    """Choose portions for the scheduled attendees of an unpersisted slot.

    The internal caller resolves attendance and effective exclusions and supplies
    the qualified options. No prior event, recipe anchor or approval is inferred.
    """
    if (
        not _uuid4(plan_id)
        or not _uuid4(event_id)
        or not isinstance(role, MealRole)
        or not isinstance(member_ids, tuple)
        or not all(_uuid4(member) for member in member_ids)
        or not _valid_selection_inputs(targets_kcal, options, open_evidence, True)
    ):
        return _failure(LunchSelectionStatus.INVALID_INPUT, "INVALID_SELECTION_INPUT")
    if role is not MealRole.LUNCH:
        return _failure(LunchSelectionStatus.UNSUPPORTED_ROLE, "LUNCH_ONLY")
    return _select_qualified(
        _LunchSlot(plan_id, event_id, tuple(sorted(member_ids)), None),
        targets_kcal,
        options,
        open_evidence,
        exclusions_by_member,
        search_limit,
        True,
        distributions,
    )


def _valid_selection_inputs(targets, options, open_evidence, require_joint):
    return (
        isinstance(targets, Mapping)
        and type(require_joint) is bool
        and isinstance(options, tuple)
        and all(isinstance(item, QualifiedLunchStructure) for item in options)
        and isinstance(open_evidence, tuple)
        and all(isinstance(reason, str) and reason.strip() for reason in open_evidence)
    )


def _select_qualified(
    slot,
    targets_kcal,
    options,
    open_evidence,
    exclusions_by_member,
    search_limit,
    require_joint_portions,
    distributions=None,
):
    members = slot.members
    if (
        not members
        or len(members) != len(set(members))
        or set(members) != targets_kcal.keys()
        or not all(_positive(value) for value in targets_kcal.values())
        or type(search_limit) is not int
        or search_limit < 1
    ):
        return _failure(LunchSelectionStatus.INVALID_INPUT, "INVALID_TARGET_OR_LIMIT")
    missing = set(open_evidence)
    if not options:
        return LunchSelection(
            LunchSelectionStatus.MISSING_EVIDENCE,
            tuple(sorted(missing or {"NO_QUALIFIED_STRUCTURE"})),
        )
    if exclusions_by_member is None:
        return _failure(LunchSelectionStatus.MISSING_EVIDENCE, "EXCLUSIONS_NOT_READ")
    if (
        not isinstance(exclusions_by_member, Mapping)
        or exclusions_by_member.keys() != set(members)
        or any(
            not isinstance(ids, frozenset) or not all(_uuid4(i) for i in ids)
            for ids in exclusions_by_member.values()
        )
    ):
        return _failure(
            LunchSelectionStatus.INVALID_INPUT, "INVALID_EXCLUSION_SNAPSHOT"
        )
    joint_search = require_joint_portions or any(
        s.joint_portions is not None for s in options
    )
    qualification_pins = {}
    spaces = []
    recipe_pins = {}
    nutrition_pins = {}
    rule_pins = {}
    best = None
    best_key = None
    examined = 0
    try:
        with localcontext() as arithmetic:
            arithmetic.prec = 50
            arithmetic.traps[Inexact] = True
            for structure in options:
                if (
                    structure.plan_id != slot.plan_id
                    or structure.event_id != slot.event_id
                    or not isinstance(structure.rule, DraftMealStructureRule)
                    or type(structure.standalone) is not bool
                    or structure.rule.meal_role is not MealRole.LUNCH
                    or not isinstance(structure.fixed_factors_by_member, Mapping)
                    or not isinstance(structure.member_course_maxima, Mapping)
                    or structure.fixed_factors_by_member.keys() != set(members)
                    or structure.member_course_maxima.keys() != set(members)
                ):
                    return _failure(
                        LunchSelectionStatus.INVALID_INPUT, "SCOPE_MISMATCH"
                    )
                rule_identity = (structure.rule.code, structure.rule.version)
                if (
                    rule_pins.setdefault(rule_identity, structure.rule)
                    != structure.rule
                ):
                    return _failure(
                        LunchSelectionStatus.INVALID_INPUT, "CONFLICTING_RULE_VERSION"
                    )
                if (
                    not isinstance(structure.qualification_pin, str)
                    or not structure.qualification_pin.strip()
                ):
                    missing.add("APPLICABILITY_UNKNOWN")
                    continue
                permitted = {r.kind: r.maximum for r in structure.rule.requirements}
                if any(
                    not isinstance(limits, Mapping)
                    or limits.keys() != permitted.keys()
                    or any(
                        type(n) is not int or not 0 <= n <= permitted[k]
                        for k, n in limits.items()
                    )
                    for limits in structure.member_course_maxima.values()
                ):
                    raise ValueError("Invalid member-specific course maxima")
                if any(
                    not isinstance(row, LunchComponentFacts)
                    for row in structure.components
                ):
                    raise ValueError("Invalid component fact record")
                facts = {row.recipe_version_id: row for row in structure.components}
                if len(facts) != len(structure.components) or any(
                    not _uuid4(row.recipe_version_id)
                    or not isinstance(row.course, MealCourseKind)
                    or type(row.membership_complete) is not bool
                    or not isinstance(row.present_food_ids, frozenset)
                    or not all(_uuid4(v) for v in row.present_food_ids)
                    or (row.membership_complete and not row.present_food_ids)
                    or (
                        row.batch_factors is not None
                        and not all(_positive(v) for v in row.batch_factors)
                    )
                    for row in structure.components
                ):
                    raise ValueError("Invalid qualified recipe facts")
                profiles = {}
                for row in facts.values():
                    if (
                        not isinstance(row.nutrients_per_serving, tuple)
                        or any(
                            not isinstance(n, CanonicalNutrientAmount)
                            for n in row.nutrients_per_serving
                        )
                        or (
                            row.nutrition_pin is not None
                            and (
                                not isinstance(row.nutrition_pin, str)
                                or not row.nutrition_pin.strip()
                            )
                        )
                    ):
                        raise ValueError("Malformed nutrient vector or method pin")
                    nutrients = {n.code: n.amount for n in row.nutrients_per_serving}
                    if len(nutrients) != len(row.nutrients_per_serving) or (
                        "ENERGY_KCAL" in nutrients
                        and nutrients["ENERGY_KCAL"] != row.kcal_per_serving
                    ):
                        raise ValueError("Inconsistent canonical nutrient vector")

                    # Role and physical batch applicability belong to the pool;
                    # identities and pinned ingredient/energy facts belong to the version.
                    signature = (
                        row.source_pin,
                        row.kcal_per_serving,
                        row.present_food_ids,
                        row.membership_complete,
                    )
                    if (
                        recipe_pins.setdefault(row.recipe_version_id, signature)
                        != signature
                    ):
                        return _failure(
                            LunchSelectionStatus.INVALID_INPUT,
                            "CONFLICTING_RECIPE_VERSION",
                        )
                    profile = (row.nutrition_pin, nutrients)
                    profiles[row.recipe_version_id] = profile
                    # Legacy B1's absent projection asserts nothing about the
                    # frozen C vector. Distinct asserted profiles must agree.
                    if (row.nutrition_pin is not None or nutrients) and (
                        nutrition_pins.setdefault(row.recipe_version_id, profile)
                        != profile
                    ):
                        return _failure(
                            LunchSelectionStatus.INVALID_INPUT,
                            "CONFLICTING_RECIPE_VERSION",
                        )
                offers, masses = _portion_space(structure, members, facts)
                joint = structure.joint_portions
                qualification = (
                    structure.rule,
                    structure.standalone,
                    {v: (r.course, r.batch_factors) for v, r in facts.items()},
                    offers,
                    masses,
                    profiles,
                    joint.mass_bounds_by_member if joint is not None else None,
                    structure.member_course_maxima,
                )
                if structure.qualification_pin in qualification_pins:
                    if qualification_pins[structure.qualification_pin] != qualification:
                        return _failure(
                            LunchSelectionStatus.INVALID_INPUT,
                            "CONFLICTING_QUALIFICATION_PIN",
                        )
                    continue
                qualification_pins[structure.qualification_pin] = qualification
                if joint_search and joint is None:
                    missing.add("JOINT_PORTION_EVIDENCE_MISSING")
                    continue
                spaces.append((structure, facts, offers, masses))
            for structure, facts, offers, masses in spaces:
                for selection in product(*(axis for _, _, axis in offers)):
                    if examined == search_limit:
                        return _failure(
                            LunchSelectionStatus.SEARCH_LIMIT, "SEARCH_LIMIT"
                        )
                    examined += 1
                    assigned = {member: [] for member in members}
                    for factor, (member, version, _) in zip(
                        selection, offers, strict=True
                    ):
                        if factor is not None:
                            assigned[member].append((version, factor))
                    # A reviewed batch can restrict combinations beyond the
                    # individual factors. Keep the original search budget.
                    if (
                        distributions is not None
                        and frozenset(
                            (v, m, f, masses[m, v, f])
                            for m in members
                            for v, f in assigned[m]
                        )
                        not in distributions
                    ):
                        continue
                    menus = tuple(assigned[m] for m in members)
                    result, unresolved = _evaluate(
                        slot,
                        structure,
                        facts,
                        menus,
                        targets_kcal,
                        exclusions_by_member,
                        masses,
                    )
                    missing.update(unresolved)
                    if result is None:
                        continue
                    key = (
                        sum(abs(r) for _, r in result.residuals_kcal),
                        len({version for menu in menus for version, _ in menu}),
                        structure.rule.code,
                        structure.rule.version,
                        tuple(
                            tuple(
                                sorted(
                                    (facts[v].source_pin, facts[v].course.value, v, f)
                                    for v, f in menu
                                )
                            )
                            for menu in menus
                        ),
                        result.evidence_pins,
                    )
                    if best_key is None or key < best_key:
                        best_key, best = key, result
    except (ValueError, KeyError, TypeError, DecimalException, DomainValidationError):
        return _failure(LunchSelectionStatus.INVALID_INPUT, "INVALID_QUALIFIED_INPUT")
    if best is not None:
        return best
    if missing:
        return LunchSelection(
            LunchSelectionStatus.MISSING_EVIDENCE, tuple(sorted(missing))
        )
    return _failure(LunchSelectionStatus.INFEASIBLE, "NO_ADMISSIBLE_FIXED_COMBINATION")
