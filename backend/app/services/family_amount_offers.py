"""Server-owned, finite operational amount decisions for local PC2.

This is deliberately not a physical portion policy or catalogue publisher.
Numeric completeness and native child/large-batch declarations do not admit a
quantity. Only explicitly reviewed rules can produce an operational offer.
"""

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from decimal import Decimal as D
from itertools import product
from math import prod

from app.services.family_catalogue import digest
from app.services.family_week import eligible
from app.services.family_joint_selection import (
    JointMealOffer, JointOfferSet, QuantityOffer, STRUCTURES,
)

POLICY = "LOCAL_SOURCE_AMOUNT_OFFERS_V1"


@dataclass(frozen=True)
class ComponentDecision:
    card_id: str
    source: str
    ref: str
    card_pin: str
    # First supported basis: one declared output for one base serving.
    output_g: D
    factors: tuple[D, ...]
    member_grams: tuple[D, ...]
    batch_factor: D
    batch_output_g: D
    source_evidence: str
    scale_evidence: str


@dataclass(frozen=True)
class MealDecision:
    role: str
    components: tuple[ComponentDecision, ...]
    compatibility_evidence: str
    # Exact approved local operational decision, never a request parameter.
    decision_ref: str
    context: str = "ADULT_MAINTENANCE_CONTEXT_V1"


@dataclass(frozen=True)
class MealDecisionClass:
    """One reviewed compatibility scope, applied to all its pinned alternatives.

    Each slot contains explicitly evidenced quantities; None means the class
    specifically permits omission of that slot. No implicit scale, substitution,
    or compatibility is inferred from card metadata. All cross-slot combinations
    must be authorized by the class evidence, not by independent component approval.
    """
    role: str
    slots: tuple[tuple[ComponentDecision | None, ...], ...]
    compatibility_evidence: str
    decision_ref: str
    context: str = "ADULT_MAINTENANCE_CONTEXT_V1"


# Both inputs are repository-owned reviewed authority. The class path removes
# the need to enumerate each compatible combination in a separate code change.
# Neither an empty class registry nor numeric coverage grants new authority.
APPROVED_LOCAL_DECISIONS: tuple[MealDecision, ...] = ()
APPROVED_LOCAL_CLASSES: tuple[MealDecisionClass, ...] = ()
MAX_CLASS_COMBINATIONS = 4096


def compile_decision_classes(classes):
    """Expand finite class decisions deterministically, without invented amounts.

    Explicitly reject a malformed/oversized class, rather than silently truncate
    its authority domain or admit an unapproved subset of combinations.
    """
    result = {}
    for cls in classes:
        structure = STRUCTURES.get(cls.role)
        if (not cls.decision_ref or not cls.compatibility_evidence or not structure
                or cls.context != "ADULT_MAINTENANCE_CONTEXT_V1"
                or not cls.slots or len(cls.slots) > len(structure)
                or any(not slot for slot in cls.slots) or None in cls.slots[0]
                or prod(len(slot) for slot in cls.slots) > MAX_CLASS_COMBINATIONS):
            raise ValueError("Invalid or oversized reviewed meal decision class")
        for combination in product(*cls.slots):
            parts = tuple(d for d in combination if d is not None)
            rule = MealDecision(cls.role, parts, cls.compatibility_evidence,
                                cls.decision_ref, cls.context)
            result[digest(asdict(rule))] = rule
    return tuple(result[k] for k in sorted(result))


def reviewed_decisions():
    return (*APPROVED_LOCAL_DECISIONS, *compile_decision_classes(APPROVED_LOCAL_CLASSES))


def _technical_holds(card):
    """Common card-level prerequisites, shared by qualification and audit."""
    issues = []
    if card.get("historical"):
        issues.append("HISTORICAL_REVISION")
    if card["batch"] or D(card["base"]) != 1:
        issues.append("UNSUPPORTED_AMOUNT_BASIS")
    if not card["steps"] or not card["lines"]:
        issues.append("MISSING_PROCESS_OR_COMPOSITION")
    if card["output"] is None or D(card["output"]) <= 0:
        issues.append("MISSING_POSITIVE_OUTPUT")
    if card["macros"][0] is None or card["macro_basis"][0] != "published":
        issues.append("MISSING_PUBLISHED_ENERGY")
    if any(x["buy"] is None or x["qty"] is None or x.get("opaque") for x in card["lines"]):
        issues.append("MISSING_PURCHASE_OR_FORM")
    return tuple(issues)


def audit_amount_candidates(cards):
    """Batch audit of every active card; technical readiness is not admission."""
    groups = defaultdict(list)
    pins = defaultdict(set)
    for rule in reviewed_decisions():
        for part in rule.components:
            pins[part.card_id].add(part.card_pin)
    for c in cards.values():
        if not c.get("historical"):
            groups[c["source"]].append(c)
    report = {}
    for source, rows in sorted(groups.items()):
        complete = [c for c in rows if c.get("output") and D(c["output"]) > 0
                    and all(x is not None for x in c["macros"])
                    and all(x["buy"] is not None for x in c["lines"])]
        holds = Counter()
        ready_roles = Counter()
        review_roles = Counter()
        for c in rows:
            issues = _technical_holds(c)
            if not issues:
                ready_roles[c["role"]] += 1
            # Exact reviewed component presence is not whole-event admission.
            if c["id"] not in pins or digest(c) not in pins[c["id"]]:
                issues += ("MISSING_REVIEWED_QUANTITY_COMPATIBILITY",)
            elif not issues:
                review_roles[c["role"]] += 1
            holds.update(issues)
        report[source] = dict(cards=len(rows), numeric_complete=len(complete),
                              roles=dict(Counter(c["role"] for c in rows)),
                              technical_ready_by_role=dict(ready_roles),
                              eligible_review_records=sum(review_roles.values()),
                              reviewed_component_roles=dict(review_roles),
                              hold_reasons=dict(holds))
    return report


def _decimal(value):
    return isinstance(value, D) and value.is_finite()


def _component(decision, cards, indices, count):
    c = cards.get(decision.card_id)
    if (not c or _technical_holds(c) or c["source"] != decision.source
            or c["ref"] != decision.ref or digest(c) != decision.card_pin
            or D(c["output"]) != decision.output_g
            or not decision.source_evidence or not decision.scale_evidence
            or len(decision.factors) != len(indices) or len(decision.member_grams) != len(indices)):
        return None
    if not all(_decimal(x) for x in (decision.output_g, decision.batch_factor,
                                     decision.batch_output_g, *decision.factors, *decision.member_grams)):
        return None
    if (decision.output_g <= 0 or decision.batch_factor <= 0 or decision.batch_output_g <= 0
            or any(x < 0 or x > 100 or x != x.quantize(D(".001")) for x in decision.factors)
            or not any(decision.factors)
            or tuple(x * decision.output_g for x in decision.factors) != decision.member_grams
            or sum(decision.factors, D(0)) != decision.batch_factor
            or sum(decision.member_grams, D(0)) != decision.batch_output_g):
        return None
    sizes = [D(0)] * count
    for i, size in zip(indices, decision.factors, strict=True):
        sizes[i] = size
    return QuantityOffer(decision.card_id, tuple(sizes), digest(asdict(decision)))


def resolve_local_offers(cards, schedule, members, family, *, decisions=None):
    """Resolve exact current revisions and complete combinations, not a Cartesian
    product of independently permitted dishes. Decisions are trusted repository
    inputs, never sourced from a Preview/Save request or mutable card metadata.
    """
    decisions = reviewed_decisions() if decisions is None else tuple(decisions)
    records = {}
    for event in schedule.events:
        indices = schedule.cooking_indices(event)
        qualified = []
        if not indices:
            records[event.key] = ()
            continue
        for rule in decisions:
            if (rule.role != event.role.value or not rule.decision_ref
                    or not rule.compatibility_evidence or not rule.components
                    or rule.context != "ADULT_MAINTENANCE_CONTEXT_V1"
                    or event.role not in STRUCTURES):
                continue
            if any(members[i].member.id != schedule.member_ids[i]
                   or not members[i].member.active
                   or members[i].selection.status != "REFERENCE_ESTIMATE"
                   or not members[i].selection.confirmation
                   or not members[i].selection.confirmation.applies_to(members[i].member)
                   or members[i].selection.reference is None
                   or members[i].selection.reference.age_years < 19 for i in indices):
                continue
            components = tuple(_component(d, cards, indices, len(schedule.member_ids))
                               for d in rule.components)
            if any(x is None for x in components):
                continue
            roles = tuple(cards[x.card_id]["role"] for x in components)
            structure = STRUCTURES[event.role]
            if (roles[0] != structure[0] or len(set(roles)) != len(roles)
                    or any(role not in structure for role in roles)
                    or roles != tuple(sorted(roles, key=structure.index))
                    or any(not components[0].sizes[i] for i in indices)
                    or ("side" in roles and "-garnish" in cards[components[0].card_id]["variant"])):
                continue
            if any(o.card_id not in eligible(
                    {o.card_id: cards[o.card_id]},
                    family.model_copy(update={"people": [p for p, q in zip(family.people, o.sizes, strict=True) if q]}))
                   for o in components):
                continue
            scope = [(str(schedule.member_ids[i]), members[i].selection.confirmation.basis)
                     for i in indices]
            authority = dict(policy=POLICY, decision=asdict(rule), day=str(event.day),
                             role=event.role.value, occurrence=event.occurrence, recipients=scope)
            qualified.append(JointMealOffer(components, digest(authority), authority))
        records[event.key] = tuple(sorted({o.evidence_pin: o for o in qualified}.values(),
                                          key=lambda x: x.evidence_pin))
    # Scope and policy changes invalidate fresh candidates even when the pool is empty.
    return JointOfferSet(POLICY, records, digest([asdict(x) for x in decisions]))
