"""Internal fixed-portion, energy-only selection for one persisted lunch.

The service owns qualification of the finite alternatives. This module has no
catalogue publishing/approval path. It never extrapolates portion factors.
"""

from collections import Counter, defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, DecimalException, Inexact, localcontext
from enum import StrEnum
from itertools import product
from uuid import UUID

from app.domain.errors import DomainValidationError
from app.domain.meal_compositions import (
    DraftMealStructureRule,
    MealComponentDraft,
    MealCourseKind,
    MealEventCompositionDraft,
    MemberComponentServingDraft,
    validate_composition_draft,
    validate_persisted_component_portion,
)
from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import MealPlanDetail, MealSourceKind


class LunchSelectionStatus(StrEnum):
    PROPOSED = "PROPOSED"
    MISSING_EVIDENCE = "MISSING_EVIDENCE"
    INVALID_INPUT = "INVALID_INPUT"
    UNSUPPORTED_ROLE = "UNSUPPORTED_ROLE"
    UNSUPPORTED_REPRESENTATION = "UNSUPPORTED_REPRESENTATION"
    SEARCH_LIMIT = "SEARCH_LIMIT"
    INFEASIBLE = "INFEASIBLE"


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


def _positive(value):
    return isinstance(value, Decimal) and value.is_finite() and value > 0


def _uuid4(value):
    return isinstance(value, UUID) and value.version == 4


def _failure(status, reason):
    return LunchSelection(status, (reason,))


def _evaluate(plan, event_id, structure, facts, members, menus, targets, exclusions):
    totals = defaultdict(Decimal)
    energies = defaultdict(Decimal)
    quantities = {}
    missing = set()
    for member, menu in zip(members, menus, strict=True):
        if not menu:
            return None, set()
        counts = Counter(facts[version].course for version, _ in menu)
        if any(
            count > structure.member_course_maxima[member][kind]
            for kind, count in counts.items()
        ):
            return None, set()
        for version, factor in menu:
            item = facts[version]
            if not exclusions[member].isdisjoint(item.present_food_ids):
                return None, set()
            if exclusions[member] and not item.membership_complete:
                missing.add("INGREDIENT_MEMBERSHIP_UNRESOLVED")
            if not isinstance(item.source_pin, str) or not item.source_pin.strip():
                missing.add("SOURCE_PIN_MISSING")
            if item.kcal_per_serving is None:
                missing.add("ENERGY_UNKNOWN")
            elif (
                not isinstance(item.kcal_per_serving, Decimal)
                or not item.kcal_per_serving.is_finite()
                or item.kcal_per_serving < 0
            ):
                raise ValueError("Invalid energy")
            else:
                energies[member] += item.kcal_per_serving * factor
            quantities[member, version] = factor
            totals[version] += factor

    if structure.standalone != (len(totals) == 1):
        return None, set()
    for version, total in totals.items():
        scales = facts[version].batch_factors
        if scales is None:
            missing.add("BATCH_SCALE_UNKNOWN")
        elif total not in scales:
            return None, set()
    course_order = {req.kind: i for i, req in enumerate(structure.rule.requirements)}
    if any(facts[v].course not in course_order for v in totals):
        return None, set()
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
    proposal = MealEventCompositionDraft(plan.plan.id, event_id, parts, servings)
    try:
        validate_composition_draft(proposal, plan, structure.rule)
    except DomainValidationError:
        # This combination can violate the anchor or cardinality even when a
        # different combination in the same applicable family is admissible.
        return None, set()
    if missing:
        return None, missing
    residuals = tuple((m, energies[m] - targets[m]) for m in members)
    pins = (structure.qualification_pin, *(facts[v].source_pin for v in ordered))
    return (
        LunchSelection(
            LunchSelectionStatus.PROPOSED,
            proposal=None if structure.standalone else proposal,
            rule=structure.rule,
            standalone_servings=servings if structure.standalone else (),
            residuals_kcal=residuals,
            evidence_pins=pins,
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
) -> LunchSelection:
    """Rank the supplied finite supported menus by total absolute kcal residual.

    A residual records the measured difference, without claiming physiological
    adequacy. Exhaustion and unresolved evidence have distinct outcomes. No
    computed result changes a plan, Pantry or Shopping.
    """
    if (
        not isinstance(plan, MealPlanDetail)
        or not _uuid4(event_id)
        or not isinstance(targets_kcal, Mapping)
        or not isinstance(options, tuple)
        or not all(isinstance(item, QualifiedLunchStructure) for item in options)
        or not isinstance(open_evidence, tuple)
        or any(
            not isinstance(reason, str) or not reason.strip()
            for reason in open_evidence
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
    qualification_pins = {}
    recipe_pins = {}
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
                    structure.plan_id != plan.plan.id
                    or structure.event_id != event_id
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
                for row in facts.values():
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
                if any(
                    not isinstance(offers, Mapping)
                    for offers in structure.fixed_factors_by_member.values()
                ):
                    raise ValueError("Invalid member offer map")
                offers = tuple(
                    (member, version, factor)
                    for member in members
                    for version, factor in structure.fixed_factors_by_member[
                        member
                    ].items()
                )
                for _, version, factor in offers:
                    if version not in facts:
                        raise ValueError("Unknown version in member offer")
                    validate_persisted_component_portion(factor)
                qualification = (
                    structure.rule,
                    structure.standalone,
                    facts,
                    structure.fixed_factors_by_member,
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
                for selection in product((False, True), repeat=len(offers)):
                    if examined == search_limit:
                        return _failure(
                            LunchSelectionStatus.SEARCH_LIMIT, "SEARCH_LIMIT"
                        )
                    examined += 1
                    assigned = {member: [] for member in members}
                    for included, (member, version, factor) in zip(
                        selection, offers, strict=True
                    ):
                        if included:
                            assigned[member].append((version, factor))
                    menus = tuple(assigned[m] for m in members)
                    result, unresolved = _evaluate(
                        plan,
                        event_id,
                        structure,
                        facts,
                        members,
                        menus,
                        targets_kcal,
                        exclusions_by_member,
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
