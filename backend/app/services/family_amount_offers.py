"""Server-owned, finite operational amount decisions for local PC2.

This is deliberately not a physical portion policy or catalogue publisher.
Numeric completeness and native child/large-batch declarations do not admit a
quantity. Only explicitly reviewed rules can produce an operational offer.
"""

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from decimal import Decimal as D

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


# Only independently reviewed, owner-authorized decision records belong here.
# The available public/native facts do not currently establish such a record.
# In particular, do not promote the FNS research package or age-column data.
APPROVED_LOCAL_DECISIONS: tuple[MealDecision, ...] = ()


def audit_amount_candidates(cards):
    """Measure source classes, distinguishing numeric coverage from admission."""
    groups = defaultdict(list)
    for c in cards.values():
        if not c.get("historical"):
            groups[c["source"]].append(c)
    report = {}
    for source, rows in sorted(groups.items()):
        complete = [c for c in rows if c.get("output") and D(c["output"]) > 0
                    and all(x is not None for x in c["macros"])
                    and all(x["buy"] is not None for x in c["lines"])]
        report[source] = dict(cards=len(rows), numeric_complete=len(complete),
                              roles=dict(Counter(c["role"] for c in rows)),
                              eligible_review_records=sum(any(d.card_id == c["id"] and d.card_pin == digest(c)
                                  for rule in APPROVED_LOCAL_DECISIONS for d in rule.components) for c in rows))
    return report


def _decimal(value):
    return isinstance(value, D) and value.is_finite()


def _component(decision, cards, indices, count):
    c = cards.get(decision.card_id)
    if (not c or c.get("historical") or c["source"] != decision.source
            or c["ref"] != decision.ref or digest(c) != decision.card_pin
            or c["batch"] or D(c["base"]) != 1 or not c["steps"] or not c["lines"]
            or c["output"] is None or D(c["output"]) != decision.output_g
            or not decision.source_evidence or not decision.scale_evidence
            or len(decision.factors) != len(indices) or len(decision.member_grams) != len(indices)
            or c["macros"][0] is None or c["macro_basis"][0] != "published"
            or any(x["buy"] is None or x["qty"] is None or x.get("opaque") for x in c["lines"])):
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
    decisions = APPROVED_LOCAL_DECISIONS if decisions is None else tuple(decisions)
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
