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
from app.services.family_week import eligible, whole_preparations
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
    # Published output per serving, independently of ingredient batch size.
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
# Source revision, complete installed card digest, original party size, grams per serving.
# An edited source must be reviewed again. Never derive these pins from the live database.
NATIVE_PINS = {
    'breakfast-eggs-avocado-and-black-beans': ('070d37dc5941ee43313c40f8e0a72af52bc10b49c697e3e9678bca399e3c3e74', 'a5a45e37fe2e0b8f77d032ffba5a49e26bef8f3fd26102e83341906c9b194882', 2, 322),
    'welsh-leek-rarebit': ('a0d60b8e760448915468a5e69cdfc225b932297ea9d96b0d3239bf6116f96ce6', '629fec44219768d7373c91f1d7bf32236ede45d820fcd2e5950af5cf474a8fa3', 2, 164),
    'apple-and-muesli-smoothie': ('72fb1cba2933fc609673593c9ac6e581bf26333b5cb1f1b8d72bdeb015d06c53', 'bd95c6b2c2a21c027607f581b67eec7eae5752b3eeea5622214c7f7d6e589c0c', 1, 345),
    'chicken-and-spinach-burritos': ('e375aecd99bb17129c1c7dd751113a582be374b2c87c51787ad318dd807a49ae', 'a9b81559dfa1c6d2d8c46c9cad89e326ac4c1bfaa025c488d9428d7594801056', 2, 360),
    'spiced-mince-and-lentil-stuffed-peppers': ('9c9de86caa7078698aea9af5ede2d7de1ba2cab13ced8c0656325ffb262771e9', '5962bd00d9532f9843b8a4c428408ddb8122272a7f4a89fae833ca80c9ee3200', 2, 418),
    'quinoa-stuffed-butternut-squash': ('6b08b7bbb81ce8643d935b874032bab5cd737e4bfe97186cfe4172a723f57bfa', '3f103cbf160aa86a6b6bdad1fa8eb303db9eabe970560152205cb7446e7fffcf', 2, 414),
    'open-sardine-sandwich-chilli': ('ebf5d9927ee2ab80a52e756019a41bda9c727049db7575ece989f52875811061', '1504765ccb7ef04cbb74d046a66c6e8626acb33621479da5354ea75c4f3a07c9', 1, 190),
    'chicken-and-soya-bean-salad': ('df1ca93cf6b1e1749c632427a5fc26504f45b70c11d880003b72d54923cbfdac', 'baf44bbdce8b11b5f2a10493d379706b5143273193e6da6e67488ea8ed23af6b', 1, 452),
    'mint-pea-and-creme-fraiche-soup': ('bdec1d283eb06bec5d3985341d13ad12f7f4848bb7c76a1fd6315070bb0e118b', 'a8bf57d114a90f8c513397e3e3541bd5991dcd2271d7542408e7be7b10250150', 2, 499),
    'chickpea-and-tuna-salad': ('0e51d17d547874e9a02fcb17ce83a000c0ba3d9dde7c7f1c0ee0e2bef4243c9c', 'cd29c9368dd016e5d884e35aa7bce5aa414733435504ea3d039fdf0c8cc3c68f', 2, 458),
    'SR28-11674-299': ('0348558bdf786c5aee603061c22e89d229eb9ba3fa0bef94ff7256764ac1b139', 'bfe8b448fe892fbeb28ea7ddd0a239967f5e262a0ebb3b251ace4127721ab87f', 1, 299),
    'SR28-11674-173': ('11c3352fe1c9d850a056e60e229999d5a401ed11507e25554accf64dc79a4e03', '97086647599be553fc261c94d1a044e42deb976b22eca3cdb4d6211b369c0b44', 1, 173),
}


def _native_classes():
    """Only whole, independent preparations or one unscaled two-way partition."""
    from app.services.family_native_cards import DUK, USDA

    def option(ref, mask):
        cid, pin, count, grams = NATIVE_PINS[ref]
        factors = tuple(map(D, mask))
        portions = sum(factors, D(0))
        if not portions or portions % count or any(x not in (0, 1) for x in factors):
            raise ValueError("Incomplete native preparation")
        return ComponentDecision(
            cid, USDA if ref.startswith("SR28-") else DUK, ref, pin, D(grams), factors,
            tuple(x * grams for x in factors), portions, portions * grams,
            "PC2_NATIVE_V1/" + ref, f"WHOLE_BATCHES:{int(portions) // count}:SERVES:{count}",
        )

    def optional(*refs):
        return (None, *(option(ref, mask) for ref in refs
                        for mask in ("10", "01", "11") if mask.count("1") % NATIVE_PINS[ref][2] == 0))

    def group(role, scope, mains, *extras, mask="11"):
        return MealDecisionClass(role, (tuple(option(ref, mask) for ref in mains), *extras),
                                 "PC2_NATIVE_V1/" + scope, "LOCAL_NATIVE_" + scope + "_V1")

    breakfast = ("breakfast-eggs-avocado-and-black-beans", "welsh-leek-rarebit")
    lunch = ("open-sardine-sandwich-chilli",)
    stuffed = ("spiced-mince-and-lentil-stuffed-peppers",)
    burrito = ("chicken-and-spinach-burritos",)
    squash = ("quinoa-stuffed-butternut-squash",)
    potato = ("SR28-11674-173", "SR28-11674-299")
    side = optional(*potato)
    soup = optional("mint-pea-and-creme-fraiche-soup")
    salad = optional("chickpea-and-tuna-salad", "chicken-and-soya-bean-salad")
    return (
        group("BREAKFAST", "SAVOURY_FRUIT", breakfast, optional("apple-and-muesli-smoothie")),
        group("LUNCH", "INDIVIDUAL_LUNCH", lunch, (None, *(option(p, "1") for p in potato)), mask="1"),
        group("LUNCH", "SAVOURY_LUNCH", (*lunch, *stuffed), side, soup),
        group("LUNCH", "RICE_WRAP", burrito, (None,), soup),
        group("DINNER", "PEPPERS", stuffed, side, salad),
        group("DINNER", "FILLED_MAINS", (*burrito, *squash), (None,), salad),
    )


APPROVED_LOCAL_CLASSES = _native_classes()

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
    pin = NATIVE_PINS.get(card["ref"])
    if card["batch"] or (D(card["base"]) != 1 and not (
            pin and card["id"] == pin[0] and digest(card) == pin[1] and D(card["base"]) == pin[2])):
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
    if c.get("native_partition"):
        pin = NATIVE_PINS.get(c["ref"])
        base = D(c["base"])
        if (not pin or pin[0] != c["id"] or pin[1] != decision.card_pin
                or not whole_preparations(c, decision.factors)
                or decision.scale_evidence != f"WHOLE_BATCHES:{int(decision.batch_factor / base)}:SERVES:{int(base)}"):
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
    # Only reuse validation inside this immutable household/card snapshot.
    # Dated evidence and the actual participants remain part of each receipt.
    checked = {}

    def qualify(part, indices):
        key = (part, indices)
        if key not in checked:
            offer = _component(part, cards, indices, len(schedule.member_ids))
            if offer:
                recipients = [p for p, q in zip(family.people, offer.sizes, strict=True) if q]
                if offer.card_id not in eligible({offer.card_id: cards[offer.card_id]},
                                                 family.model_copy(update={"people": recipients})):
                    offer = None
            checked[key] = offer
        return checked[key]

    records = {}
    for event in schedule.events:
        indices = tuple(schedule.cooking_indices(event))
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
            components = tuple(qualify(d, indices)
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
            scope = [(str(schedule.member_ids[i]), members[i].selection.confirmation.basis)
                     for i in indices]
            authority = dict(policy=POLICY, decision=asdict(rule), day=str(event.day),
                             role=event.role.value, occurrence=event.occurrence, recipients=scope)
            qualified.append(JointMealOffer(components, digest(authority), authority))
        records[event.key] = tuple(sorted({o.evidence_pin: o for o in qualified}.values(),
                                          key=lambda x: x.evidence_pin))
    # Scope and policy changes invalidate fresh candidates even when the pool is empty.
    return JointOfferSet(POLICY, records, digest([asdict(x) for x in decisions]))
