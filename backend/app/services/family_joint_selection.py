"""Finite component/quantity selection inside the existing local family solver.

The caller resolves canonical schedules and supplies server-qualified automatic
alternatives. No amount is obtained by dividing calories by recipe energy. The
manual mode uses existing user-selected serving factors, not automatic evidence.
"""

import hashlib
import json
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from decimal import Decimal as D
from itertools import product
from math import prod
from typing import Mapping

from app.domain.meal_patterns import MealRole
from app.services.family_catalogue import digest, dump, key
from app.services.family_events import DatedSchedule
from app.services.family_reference_targets import Objective
from app.services.family_week import (
    Choice,
    DatedPlan,
    Problem,
    eligible,
    totals,
    whole_preparations,
)

# Existing local structures, not new nutritional laws. No snack or ready-food
# admission from a guessed label. Optional components may be omitted.
STRUCTURES = {
    MealRole.BREAKFAST: ("breakfast", "drink"),
    MealRole.LUNCH: ("main", "side", "soup"),
    MealRole.DINNER: ("main", "side", "salad"),
}
# Only resolver-approved whole menus can use the additional positions.
AUTOMATIC_STRUCTURES = {
    **STRUCTURES,
    MealRole.BREAKFAST: ("breakfast", "side", "drink"),
    MealRole.LUNCH: ("main", "side", "soup", "salad", "drink"),
}
SOLVER_VERSION = "local-dated-finite-v6"
MAX_EVENT_COMBINATIONS = 512
# V5 needs room for 688 qualified dinners. Manual bounds are unchanged.
MAX_AUTOMATIC_COMBINATIONS = 704
SHORTLIST = 7
PASSES = 2


class SelectionProblem(Problem):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class QuantityOffer:
    """A complete joint quantity alternative admitted by the owning resolver.

    The evidence pin is not a permission from a browser. The server must build
    these offers from its current source/role/amount/scale and recipient evidence.
    In particular a multi-person batch offer already covers the total scale.
    """
    card_id: str
    sizes: tuple[D, ...]
    evidence_pin: str


@dataclass(frozen=True)
class JointMealOffer:
    components: tuple[QuantityOffer, ...]
    evidence_pin: str
    authority: dict

    def signature(self):
        return tuple((o.card_id, o.sizes) for o in self.components)


class OfferEvidenceEncoder:
    """Canonical JSON for a single pass over a fixed set of server decisions.

    Dates reuse the same decision object. Menus for one event share its
    context. Reuse only the JSON fields, never a validity check or a pin.
    Keep values alive alongside their encodings so object IDs cannot be recycled.
    """

    def __init__(self):
        self._fields = {}

    def _encode(self, authority):
        if not isinstance(authority, dict) or not all(isinstance(k, str) for k in authority):
            return dump(authority).encode()
        fields = []
        for name in sorted(authority):
            value = authority[name]
            key = name, id(value)
            if key not in self._fields:
                self._fields[key] = value, (dump(name) + ": " + dump(value)).encode()
            fields.append(self._fields[key][1])
        return b"{" + b", ".join(fields) + b"}"

    def pin(self, authority):
        return hashlib.sha256(self._encode(authority)).hexdigest()


@dataclass(frozen=True)
class OfferRejection:
    code: str
    message: str


MISSING_OFFERS = OfferRejection(
    "MISSING_EVIDENCE",
    "Не хватает подтверждённых вариантов количеств и сочетаний. Выберите ручной режим.",
)


@dataclass(frozen=True)
class JointOfferSet:
    """One server-resolved set of complete event alternatives and its version."""
    policy: str
    events: Mapping
    authority_pin: str
    # Diagnostics for uncovered cooking events only, never authority or receipt data.
    rejections: Mapping = field(default_factory=dict)

    @property
    def first_rejection(self) -> OfferRejection | None:
        # A later unsupported event prevents the week even if a missing card
        # on an earlier day is restored. Preserve schedule order within a reason.
        return next((r for r in self.rejections.values() if r.code == "UNSUPPORTED_CONTEXT"),
                    next(iter(self.rejections.values()), None))

    def pin(self):
        # Stream the existing canonical [policy, authority_pin, events] JSON.
        # A week-wide string and its UTF-8 copy can otherwise coexist with
        # tens of thousands of component dictionaries. Keep only one event.
        result = hashlib.sha256(b"[")
        result.update(dump(self.policy).encode())
        result.update(b", ")
        result.update(dump(self.authority_pin).encode())
        result.update(b", [")
        for index, ((day, role, occurrence), offers) in enumerate(sorted(self.events.items())):
            if index:
                result.update(b", ")
            entries = [
                {
                    "components": [vars(c) for c in offer.components],
                    "evidence_pin": offer.evidence_pin,
                    "authority": offer.authority,
                }
                for offer in sorted(offers, key=lambda x: x.evidence_pin)
            ]
            result.update(dump([str(day), role, occurrence, entries]).encode())
        result.update(b"]]")
        return result.hexdigest()

    def _matching_receipts(self, event, meal):
        """Only exact, current whole-event decisions can authorize assignments."""
        if not event.cooking_members and not meal:
            return [None]
        signature = tuple((c.id, tuple(c.sizes)) for c in meal)
        matched = [o for o in self.events.get(event.key, ())
                   if o.signature() == signature and o.authority and o.evidence_pin == digest(o.authority)
                   and all(c.evidence_pin for c in o.components)]
        if not matched or any(c.supplied for c in meal):
            raise Problem("Количество или сочетание не входит в подтверждённые варианты.")
        return [json.loads(dump(asdict(o))) for o in sorted(matched, key=lambda o: o.evidence_pin)]

    def selected_receipts(self, plan, *, pinned=None):
        """Keep valid server-owned receipts for unchanged assignments."""
        pinned = pinned or {}
        receipts = []
        for event, meal in zip(plan.schedule.events, plan.meals, strict=True):
            matches = self._matching_receipts(event, meal)
            previous = pinned.get(event.key)
            if previous is not None and meal == previous[0]:
                if previous[1] not in matches:
                    raise Problem("Основание сохранённого количества или сочетания недоступно.")
                receipts.append(previous[1])
            else:
                receipts.append(matches[0])
        return receipts

    def verify_selected_receipts(self, plan, receipts):
        """Check the exact saved evidence; an equivalent new offer is not a revocation."""
        if not isinstance(receipts, list) or len(receipts) != len(plan.schedule.events):
            raise Problem("Основания сохранённых количеств недоступны.")
        for event, meal, receipt in zip(plan.schedule.events, plan.meals, receipts, strict=True):
            if receipt not in self._matching_receipts(event, meal):
                raise Problem("Основание сохранённого количества или сочетания недоступно.")

@dataclass(frozen=True)
class DatedSelection:
    plan: DatedPlan
    trace: dict



def local_amount_audit(cards):
    """Audit the first existing native FNS class without promoting source masses.

    FNS native declarations are research-only and their original serving/batch
    basis is not an admitted joint scale or member/role/context offer. The
    accepted contract requires these latter facts before automatic assignment.
    Count the class actually encountered, not a purported whole-catalogue proof.
    """
    rows=[c for c in cards.values() if not c.get("historical") and c["source"]=="FNS430"]
    complete=[c for c in rows if c.get("output") and D(c["output"])>0
              and all(x is not None for x in c["macros"])
              and all(x["buy"] is not None for x in c["lines"])]
    return dict(source="FNS430",cards=len(rows),numeric_complete=len(complete),
                roles=dict(Counter(c["role"] for c in rows)),admitted=0,
                status="MISSING_EVIDENCE",reason="NATIVE_DECLARATION_NOT_JOINT_AMOUNT_AUTHORITY")


def _valid_sizes(sizes, count):
    return len(sizes) == count and all(isinstance(x, D) and x.is_finite() and
        0 <= x <= 100 and x == x.quantize(D(".001")) for x in sizes) and any(sizes)


def _recipients(family, sizes):
    return family.model_copy(update={"people": [p for p, q in zip(family.people, sizes, strict=True) if q]})


def _shape(cards, event, meals, schedule, *, automatic=False):
    cooking = set(schedule.cooking_indices(event))
    if not cooking:
        if meals:
            raise Problem("Для питания вне дома не назначаются блюда и покупки.")
        return
    structure = (AUTOMATIC_STRUCTURES if automatic else STRUCTURES).get(event.role)
    if structure is None:
        raise Problem("Для этого приёма пока нет подтверждённой структуры.")
    if not 1 <= len(meals) <= len(structure):
        raise Problem("Уточните состав приёма пищи.")
    roles = []
    for choice in meals:
        if choice.id not in cards or not _valid_sizes(choice.sizes, len(schedule.member_ids)):
            raise Problem("Уточните блюдо и количества участников.")
        actual = {i for i, size in enumerate(choice.sizes) if size}
        if not actual <= cooking:
            raise Problem("Участник не входит в этот приём пищи.")
        roles.append(cards[choice.id]["role"])
    if (roles[0] != structure[0] or len(set(roles)) != len(roles)
            or any(role not in structure for role in roles)
            or roles != sorted(roles, key=structure.index)):
        raise Problem("Блюда не соответствуют структуре этого приёма.")
    if {i for i, size in enumerate(meals[0].sizes) if size} != cooking:
        raise Problem("Не всем участникам назначено основное блюдо.")
    if "side" in roles and "-garnish" in cards[meals[0].id]["variant"]:
        raise Problem("Гарнир уже входит в основное блюдо.")


def validate_dated_meals(cards, plan, offers=None):
    """Revalidate event shape and actual recipients, not client-supplied totals."""
    schedule = plan.schedule
    if (schedule.start != plan.start or len(schedule.member_ids) != len(plan.people)
            or len(plan.meals) != len(schedule.events)):
        raise Problem("Расписание и план не совпадают.")
    if any(p.allergies for p in plan.people):
        # Preserve the conservative accepted local allergy boundary.
        eligible({}, plan)
    if offers is not None:
        if not isinstance(offers, JointOfferSet):
            raise Problem("Требуются подтверждённые сочетания блюд и количеств.")
        offers.selected_receipts(plan)
    allowed = {}
    for event, meal in zip(schedule.events, plan.meals, strict=True):
        _shape(cards, event, meal, schedule, automatic=plan.automatic)
        for choice in meal:
            indices = tuple(i for i, q in enumerate(choice.sizes) if q)
            if indices not in allowed:
                allowed[indices] = eligible(cards, _recipients(plan, choice.sizes))
            if choice.id not in allowed[indices]:
                raise Problem("Блюдо недоступно с текущими исключениями участников.")


def _manual_sizes(card, family, indices):
    if card["batch"]:
        multiplier = (D(family.batch_grams)/D(card["output"])
                      if family.batch_grams and card["output"] else family.batch_share)
    else:
        multiplier = D(1)
    if multiplier is None:
        return None
    sizes = tuple((p.servings*multiplier).quantize(D(".001")) if i in indices else D(0)
                  for i, p in enumerate(family.people))
    if not whole_preparations(card, sizes):
        return None
    return sizes if _valid_sizes(sizes, len(family.people)) and all(sizes[i] for i in indices) else None


def _component_values(card, sizes):
    return tuple(tuple(None if value is None and amount else D(value or 0)*amount for value in card["macros"])
                 for amount in sizes)


def _sum_values(values, n):
    return [totals(item[i] for item in values) or [D(0)]*4 for i in range(n)]


def _point_loss(values, target):
    # Retain PC1 normalized-per-dish arithmetic for point goals.
    if target is None or target == 0:
        return 0, D(0)
    if None in values:
        return 1, D(0)
    return 0, (sum((value/target for value in values), D(0)) - 1)**2


def _objective_loss(values, target, count=1):
    if target is None:
        return 0, D(0)
    if target.lower == target.upper:
        return _point_loss(values, target.lower*count)
    if None in values:
        return 1, D(0)
    return 0, target.loss(sum(values, D(0))/count)


def _loss(pairs):
    pairs = tuple(pairs)
    return sum(x[0] for x in pairs), sum((x[1] for x in pairs), D(0))


def _event_loss(values, event, member_ids):
    indices = {m: i for i, m in enumerate(member_ids)}
    return _loss(_point_loss([v[indices[a.member_id]][0] for v in values], a.energy_target)
                 for a in event.attendees if a.source == "COOK_RECIPE")


def _day_loss(values, prior, schedule, objectives, day):
    """Full day + cumulative planned scope, never whole-day macro on a subset."""
    pairs = []
    offset = (day - schedule.start).days
    for i, row in enumerate(objectives):
        alloc = schedule.day_allocation(day, i)
        past = [schedule.allocations[j*len(schedule.member_ids)+i] for j in range(offset)]
        target = alloc.planned_energy
        pairs.append(_point_loss([v[i][0] for v in values], target))
        cumulative = [a.planned_energy for a in (*past, alloc)]
        if None not in cumulative:
            pairs.append(_point_loss([v[i][0] for v in (*prior, *values)], sum(cumulative, D(0))))
        if alloc.full_day:
            for k, goal in enumerate(row[1:], 1):
                pairs.append(_objective_loss([v[i][k] for v in values], goal))
                if all(a.full_day for a in past):
                    pairs.append(_objective_loss([v[i][k] for v in (*prior, *values)], goal, offset+1))
    return _loss(pairs)


def _combinations(cards, pools, event, schedule, preference):
    """Exhaustive when small, deterministic shortlist otherwise; disclose limit."""
    options = [list(pool) if i == 0 else [None, *pool] for i, pool in enumerate(pools)]
    domain = prod(len(x) for x in options)
    if not options[0]:
        return [], domain, False
    limited = domain > MAX_EVENT_COMBINATIONS
    if limited:
        for i, pool in enumerate(options):
            ranked = sorted((x for x in pool if x is not None), key=lambda o: (
                _event_loss([_component_values(cards[o.card_id], o.sizes)], event, schedule.member_ids),
                -preference(o), o.card_id, o.sizes, o.evidence_pin))
            options[i] = ranked[:SHORTLIST] if i == 0 else [None, *ranked[:SHORTLIST-1]]
    combos = []
    for combo in product(*options):
        chosen = tuple(x for x in combo if x is not None)
        if "-garnish" in cards[chosen[0].card_id]["variant"] and any(cards[x.card_id]["role"] == "side" for x in chosen[1:]):
            continue
        values = tuple(_component_values(cards[x.card_id], x.sizes) for x in chosen)
        combos.append((chosen, values, _event_loss(values, event, schedule.member_ids)))
    return combos, domain, limited


# Operation budgets for joint days. A miss returns to the general local
# passes, never an infeasibility finding or a change to an amount.
PREFIX_WIDTH = 16
ENERGY_BINS = 256
SOFT_WIDTH = 4
MAX_PREFIXES = 8192
MAX_DAY_ROWS = 4096


def _pareto_pairs(rows):
    """Minimize two losses. Preserve exact ties for the lower-order criteria."""
    best = None
    for losses, row in sorted(rows, key=lambda x: x[0]):
        if best is None or losses[1] < best[1] or losses == best:
            best = losses
            yield losses, row


def _interval_index(values):
    ordered = sorted((value, i) for i, value in enumerate(values))
    cumulative = [0]
    for _, i in ordered:
        cumulative.append(cumulative[-1] | (1 << i))
    amounts = [v for v, _ in ordered]

    def matching(lo, hi):
        return cumulative[bisect_right(amounts, hi)] ^ cumulative[bisect_left(amounts, lo)]
    return matching


def _menu_key(components):
    # Different recipients or equivalent pins do not make a new recipe.
    return ("meal", *(o.card_id for o in components))


def _nearest_day(mask, targets, need, indexes):
    """Shortlist by relative distance to both day targets. Never rescale a serving."""
    left, right, closest = 0, ENERGY_BINS, mask
    while right - left > 1:
        mid = (left + right) // 2
        test = mask
        for target, remaining, match in zip(targets, need, indexes, strict=True):
            radius = target * mid / ENERGY_BINS
            test &= match(remaining - radius, remaining + radius)
        if test:
            closest, right = test, mid
        else:
            left = mid
    return (closest & -closest).bit_length() - 1


def native_meal_grams(cards, components):
    """Per recipient, including drinks. Only native records have this unit contract."""
    if not components or not all(cards[o.card_id].get("native_partition") for o in components):
        return None
    return tuple(sum(D(cards[o.card_id]["output"]) * o.sizes[i] for o in components)
                 for i in range(len(components[0].sizes)))


# Exact references for ready accompaniments. A title or a substring cannot
# establish a group, a quantity or eligibility.
_BREAD = frozenset({"SR28-18001-99", "SR28-28306-68", "SR28-18029-139"})
_JUICE = frozenset({"SR28-09135-253", "SR28-09442-249"})
_ROTATION_GROUPS = (
    frozenset({"SR28-11674-173", "SR28-11674-299"}),
    frozenset({"apple-and-muesli-smoothie", "peach-and-raspberry-smoothie"}),
)


def _workload(cards, components, history):
    """Ranking proxies only. Actual purchases still use exact stock identities."""
    effort = new_lines = bread = juice = 0
    for part in components:
        card = cards[part.card_id]
        bread += card["ref"] in _BREAD
        juice += card["ref"] in _JUICE
        # Count a multi-ingredient batch twice and a single-ingredient batch once.
        batches = sum(part.sizes) / D(card["base"])
        effort += batches * (2 if len(card["lines"]) > 1 else 1)
        if not history[part.card_id]:
            new_lines += len(card["lines"])
    return effort, new_lines, bread, juice


def _menu_repeats(cards, components, history):
    return history[_menu_key(components)] if cards[components[0].card_id]["role"] == "main" else 0


_FREQUENT_SIDES = _BREAD | {"SR28-01102-250", "SR28-20037-202", "SR28-20445-158"}


def _rotate(rows, cards, history, comparable):
    # This narrows only the search beam. Never empty a role or revoke an offer.
    frequent = _FREQUENT_SIDES if comparable else _BREAD
    varied = [r for r in rows if all(history[o.card_id] < (3 if cards[o.card_id]["ref"] in frequent else 5)
                                     for o in r[0])]
    for refs in _ROTATION_GROUPS:
        if sum(n for k, n in history.items() if k in cards and cards[k]["ref"] in refs) >= 2:
            varied = [r for r in varied if all(cards[o.card_id]["ref"] not in refs for o in r[0])] or varied
    return varied or rows


def _joint_day(groups, events, schedule, objectives, prior, history, yesterday, tie, stats, cards, previous,
               *, first_pass=None):
    """Find a non-dominated day for two scored people on known finite offers.

    Index the final event by each comparable interval. An all-in-range day
    also preserves cumulative intervals when prior full days are in range.
    Also score an unconstrained event shortlist (all rows in small domains).
    Intervals remain soft objectives, never an admission requirement.
    """
    day = events[0].day
    if len(schedule.member_ids) != 2 or not 2 <= len(groups) <= 3 or any(
            not e.cooking_members for e in events):
        return None
    people = range(2)
    # A previous partial nutrient panel cannot supply a known cumulative
    # prefix. The general passes retain UNKNOWN and score the known terms.
    if any(x is None for dish in prior for member in dish for x in member):
        return None
    offset = (day - schedule.start).days
    targets, cumulative, intervals = [], [], {}
    prior_fits = True
    for i in people:
        alloc = schedule.day_allocation(day, i)
        past = schedule.allocations[i:2*offset:2]
        if not alloc.planned_energy or any(a.planned_energy is None for a in past):
            return None
        targets.append(alloc.planned_energy)
        cumulative.append(sum((a.planned_energy for a in past), alloc.planned_energy))
        if alloc.full_day:
            for k, goal in enumerate(objectives[i][1:], 1):
                if goal is None or goal.lower == goal.upper:
                    return None
                if offset and all(a.full_day for a in past) and _objective_loss(
                        [v[i][k] for v in prior], goal, offset) != (0, 0):
                    prior_fits = False
                intervals[i, k] = goal
    if any(x is None for group in groups for _, values, _ in group for dish in values for v in dish for x in v):
        return None

    def identity(row):
        return tuple((o.card_id, o.sizes, o.evidence_pin) for o in row[0])

    domain = prod(map(len, groups))
    bounded = domain > MAX_DAY_ROWS and all(
        cards[o.card_id].get("native_partition") and cards[o.card_id].get("output")
        for group in groups for row in group for o in row[0]
    )
    ordered = [sorted(group, key=lambda row: (row[2], identity(row))) for group in groups]
    if bounded:
        # Keep the lighter three quartiles relative to today's choices where
        # possible. A large meal can still be selected when alternatives run out.
        masses = {row[0]: max(native_meal_grams(cards, row[0])) for group in groups for row in group}
        scale = max(masses.values())
        compact = sorted(masses.values())[len(masses) * 3 // 4]
        costs = {} if first_pass is None else first_pass[1]

        def priority(row):
            parts = row[0]
            costs[parts] = _workload(cards, parts, history)
            effort, new_lines, bread, juice = costs[parts]
            repeat = sum(history[o.card_id] + (o.card_id in previous) for o in parts)
            # With comparable macros, balance rotation against the narrower set
            # of in-range days. Energy-only days put more weight on reuse.
            return (row[2][1] + (masses[parts] / scale) ** 4 / 8 + D(repeat) / (64 if intervals else 256)
                    + _menu_repeats(cards, parts, history) + (parts[0].card_id in yesterday)
                    + D(new_lines) / (128 if intervals else 160) + effort / 64 + D(bread) / (16 if intervals else 24)
                    + D(juice) / 16)

        for j, group in enumerate(ordered):
            ranked = [r for r in group if masses[r[0]] <= compact] or group
            if first_pass is not None:
                # The compact set is identical. Leave it in canonical event-loss
                # order without rotation filters, including for the final event.
                ordered[j] = ranked
                continue
            ranked.sort(key=priority)
            if 0 in ranked[0][0][0].sizes:
                # A solo lunch has fewer distinct primary dishes.
                ranked.sort(key=lambda r: history[r[0][0].card_id] > 1)
            ordered[j] = _rotate(ranked, cards, history, bool(intervals))
        ordered[:-1] = [g[:PREFIX_WIDTH] for g in ordered[:-1]]
    elif not intervals and domain > MAX_DAY_ROWS:
        # Keep the largest event whole: a dinner can offset an earlier
        # residual without changing its target. Bound the other dimensions.
        widest = max(range(len(ordered)), key=lambda j: len(ordered[j]))
        widths = list(map(len, ordered))
        while prod(widths) > MAX_DAY_ROWS:
            j = max((i for i in range(len(ordered)) if i != widest), key=widths.__getitem__)
            widths[j] -= 1
        ordered = [group[:width] for group, width in zip(ordered, widths, strict=True)]
    if prod(map(len, ordered[:-1])) > MAX_PREFIXES:
        stats["limited_days"] += 1
        stats["omitted"] += domain
        return None

    # Store only indices into the already validated, whole-event candidates.
    sums = [[_sum_values(row[1], 2) for row in group] for group in ordered]
    indexes = {key: _interval_index(row[key[0]][key[1]] for row in sums[-1])
               for key in intervals}
    energy_index = [_interval_index(row[i][0] for row in sums[-1]) for i in people]
    primaries = defaultdict(int)
    for i, row in enumerate(ordered[-1]):
        primaries[row[0][0].card_id] |= 1 << i
    fresh = sum(1 << i for i, row in enumerate(ordered[-1])
                if not history[_menu_key(row[0])] and row[0][0].card_id not in yesterday)
    # The same history counts cards, tagged menus and daily tuples of primary IDs.
    used_endings = defaultdict(int)
    if bounded:
        for main_ids in history:
            if isinstance(main_ids, tuple) and len(main_ids) == len(groups) and main_ids[0] != "meal":
                used_endings[main_ids[:-1]] |= primaries.get(main_ids[-1], 0)
    feasible = []
    for prefix in product(*(range(len(g)) for g in ordered[:-1])):
        mask = (1 << len(ordered[-1])) - 1
        for (i, k), goal in intervals.items():
            value = sum(sums[j][p][i][k] for j, p in enumerate(prefix))
            mask &= indexes[i, k](goal.lower - value, goal.upper - value)
            if not mask:
                break
        if bounded and mask:
            # A different side or recipient need not make a new primary day.
            first = tuple(ordered[j][p][0][0].card_id for j, p in enumerate(prefix))
            distinct = mask
            for card_id in first:
                distinct &= ~primaries[card_id]
            novel = distinct & ~used_endings.get(first, 0)
            if first_pass is None:
                mask = (novel & fresh) or novel or (distinct & fresh) or distinct or mask
            need = [targets[i] - sum(sums[j][p][i][0] for j, p in enumerate(prefix)) for i in people]
            best = _nearest_day(mask, targets, need, energy_index)
            leader = (mask & -mask).bit_length() - 1
            feasible.append((*prefix, best))
            if best != leader:
                feasible.append((*prefix, leader))
            continue
        while mask and len(feasible) < MAX_DAY_ROWS:
            bit = mask & -mask
            feasible.append((*prefix, bit.bit_length() - 1))
            mask ^= bit
    # Include shortlist leaders even if they miss an interval. Preserve
    # exhaustive small domains and account for every omitted day tuple.
    in_range = set(feasible)
    if intervals:
        widths = [len(g) if domain <= MAX_DAY_ROWS else min(len(g), SOFT_WIDTH) for g in ordered]
        feasible.extend(pos for pos in product(*(range(n) for n in widths)) if pos not in in_range)

    if not feasible:
        stats["omitted"] += domain
        stats["limited_days"] += 1
        return None

    penalties = []
    for group, event in zip(ordered, events, strict=True):
        goals = {a.member_id: a.energy_target for a in event.attendees if a.source == "COOK_RECIPE"}
        penalties.append([tuple(_point_loss([v[i][0] for v in values], goals.get(mid))[1]
                                for i, mid in enumerate(schedule.member_ids)) for _, values, _ in group])

    counts = [sum(mid in e.cooking_members for e in events) for mid in schedule.member_ids]
    past_totals = _sum_values(prior, 2)
    comparable = [all(a.full_day for a in schedule.allocations[i:2*offset:2]) for i in people]

    # Preserve per-dish Decimal addition order. The prior prefix is identical for every candidate.
    prior_normalized = [sum((v[i][0] / cumulative[i] for v in prior), D(0)) for i in people]

    def score(positions):
        rows = [ordered[j][p] for j, p in enumerate(positions)]
        losses = []
        axes = []
        additive = []
        fits = True
        for i in people:
            energy = [v[i][0] for row in rows for v in row[1]]
            event_sum = sum(penalties[j][p][i] for j, p in enumerate(positions))
            scope = ((sum((v / targets[i] for v in energy), D(0)) - 1)**2
                     + (sum((v / cumulative[i] for v in energy), prior_normalized[i]) - 1)**2)
            if not prior_fits or positions not in in_range:
                for (person, k), goal in intervals.items():
                    if person == i:
                        amount = sum(sums[j][p][i][k] for j, p in enumerate(positions))
                        fits = fits and goal.lower <= amount <= goal.upper
                        scope += goal.loss(amount)
                        if comparable[i]:
                            scope += goal.loss((past_totals[i][k] + amount) / (offset + 1))
            axes.extend((scope, event_sum))
            losses.append(scope + event_sum / counts[i])
            additive.append(scope + event_sum)
        return sum(additive), tuple(losses), rows, fits, tuple(axes)

    def rank(item):
        losses, rows, axes = item
        mains = [row[0][0].card_id for row in rows]
        if bounded:
            ids = [o.card_id for row in rows for o in row[0]]
            peak = max(masses[row[0]] for row in rows)
            repeats = (sum(history[m] + (m in previous) for m in ids)
                       + 2 * (len(ids) - len(set(ids))) + 2 * sum(history[m] for m in mains))
            reused = sum(_menu_repeats(cards, row[0], history) for row in rows)
            effort, new_lines, bread, juice = map(sum, zip(*(costs[row[0]] for row in rows), strict=True))
            # On energy-only days use the additional latitude to avoid the
            # same accompaniment twice. Never infer partial-day macro targets.
            duplicates = 0 if intervals else len(ids) - len(set(ids))
            burden = (D(repeats) / 4096 + (peak / scale)**6 / 64 + D(new_lines) / (2048 if intervals else 4096)
                      + effort / 1024 + D(bread + juice) / 512)
            if first_pass is not None:
                # The wider search can bring back the same best-scoring day
                # repeatedly. Retain day and main menu rotation on this frontier.
                return (history[tuple(mains)], reused, axes[0] + axes[2],
                        len(mains) - len(set(mains)), sum(m in yesterday for m in mains),
                        duplicates, burden, sum(losses), tuple(map(tie, rows)))
            return (len(mains) - len(set(mains)), reused, sum(m in yesterday for m in mains),
                    history[tuple(mains)], duplicates, (axes[0] + axes[2]) * 4 + burden,
                    sum(losses), tuple(map(tie, rows)))
        return (len(mains) - len(set(mains)), sum(m in yesterday for m in mains),
                history[tuple(mains)], sum(history[m] for m in mains) if intervals else 0,
                sum(losses), tuple(map(tie, rows)))

    # A tiny gain for one person must not license an arbitrary loss for
    # another. Bound the total (mean event loss + day + cumulative) by the
    # best attainable additive loss on the same domain before any rotation.
    # This always retains at least the additive optimum, even for zero loss.
    scored = list(map(score, feasible))
    if first_pass is not None:
        # Score the union under one budget. Positions differ between passes,
        # so deduplicate by the actual ordered offers, including component pins.
        combined = {tuple(row[0] for row in item[2]): item for item in first_pass[0] + scored}
        scored = list(combined.values())
    budget = min(x[0] for x in scored)
    # Reserve each person’s unavoidable losses independently. An irreducible
    # event or scope mismatch cannot buy novelty at the other person’s expense.
    unavoidable = [min(x[4][2*i] for x in scored) + min(x[4][2*i+1] for x in scored) for i in people]
    protected = [(loss, rows, fits, axes) for _, loss, rows, fits, axes in scored
                 if sum(max(x, floor) for x, floor in zip(loss, unavoidable, strict=True)) <= budget]
    if intervals and not bounded:
        frontier = list(_pareto_pairs((loss, (rows, fits, axes)) for loss, rows, fits, axes in protected))
    else:
        # Preserve event and scope losses separately for each member on
        # partial calendars and in the bounded native beam.
        indexes = [_interval_index(x[3][i] for x in protected) for i in range(4)]
        frontier = []
        for loss, rows, fits, axes in protected:
            better = equal = (1 << len(protected)) - 1
            for value, matches in zip(axes, indexes, strict=True):
                better &= matches(0, value)
                equal &= matches(value, value)
            if better == equal:
                frontier.append(((axes[0], axes[2]), (rows, fits, axes)))
    front = [(loss, rows, axes) for loss, (rows, fits, axes) in frontier if fits]
    fits_available = bool(front)
    if not front:
        front = [(loss, rows, axes) for loss, (rows, _, axes) in frontier]
    winner = min(front, key=rank)
    # A 5% gap only triggers more search. It is neither a nutritional
    # tolerance nor grounds to reject an authorized amount.
    if bounded and first_pass is None and (not fits_available or any(
        abs(sum(v[i][0] for row in winner[1] for v in row[1]) - targets[i]) * 20 > targets[i]
        for i in people
    )):
        return _joint_day(groups, events, schedule, objectives, prior, history, yesterday,
                          tie, stats, cards, previous, first_pass=(scored, costs))

    omitted = domain - len(scored)
    stats["omitted"] += omitted
    stats["limited_days"] += int(bool(omitted))
    if intervals:
        stats["in_range"] += sum(row[3] for row in scored)
    stats["evaluated"] += len(scored)
    stats["frontier_widths"].append(len(front))
    return winner[1]


def select_dated(cards, family, schedule: DatedSchedule, objectives, *,
                 offers: JointOfferSet | None = None):
    """Existing solve() dispatch. `offers=None` is explicit local manual mode.

    Automatic callers supply a finite server-owned admitted set; an empty set
    fails closed. No synthetic default factor or silent manual fallback.
    """
    if schedule.start != family.start or len(schedule.member_ids) != len(family.people):
        raise Problem("Расписание и семья не совпадают.")
    if offers is not None and not isinstance(offers, JointOfferSet):
        raise Problem("Требуются подтверждённые сочетания блюд и количеств.")
    if objectives is None:
        objectives = tuple(tuple(Objective(x, x) if x is not None and x > 0 else None for x in p.goals)
                           for p in family.people)
    if any(p.allergies for p in family.people):
        eligible({}, family)
    if offers is not None and (rejection := offers.first_rejection):
        raise SelectionProblem(rejection.code, rejection.message)
    allowed = {}
    preferences = {}
    alternatives = []
    evaluated_offers = {}
    evidence = OfferEvidenceEncoder()
    domains, limited_events, evaluated = [], 0, 0
    for event in schedule.events:
        indices = schedule.cooking_indices(event)
        if not indices:
            alternatives.append([((), (), (0, D(0)))])
            domains.append(1)
            continue
        structure = STRUCTURES.get(event.role)
        if not structure:
            raise SelectionProblem("MISSING_EVIDENCE", "Для этого приёма пока нет подтверждённой структуры.")
        # Automatic offers are qualified whole menus. Do not mix components
        # from different approved batches or compatibility decisions.
        if offers is not None:
            admitted = []
            # Reuse only shape and arithmetic after checking every dated pin.
            scope = (event.role, indices, tuple((a.member_id, a.energy_target, a.source)
                                                for a in event.attendees))
            for joint in offers.events.get(event.key, ()):
                if not joint.authority or joint.evidence_pin != evidence.pin(joint.authority):
                    continue
                cache_key = (scope, joint.components)
                if cache_key in evaluated_offers:
                    admitted.append(evaluated_offers[cache_key])
                    continue
                choices = [Choice(id=o.card_id, sizes=list(o.sizes)) for o in joint.components]
                try:
                    _shape(cards, event, choices, schedule, automatic=True)
                except Problem:
                    continue
                if not all(o.evidence_pin for o in joint.components):
                    continue
                valid = True
                for o in joint.components:
                    card = cards[o.card_id]
                    if card.get("historical") or any(x["buy"] is None for x in card["lines"]):
                        valid = False
                        break
                    actual = tuple(i for i, q in enumerate(o.sizes) if q)
                    if actual not in allowed:
                        allowed[actual] = eligible(cards, _recipients(family, o.sizes))
                    if o.card_id not in allowed[actual]:
                        valid = False
                        break
                    preferences[o.card_id, o.sizes] = allowed[actual][o.card_id]
                if valid:
                    values = tuple(_component_values(cards[o.card_id], o.sizes) for o in joint.components)
                    entry = joint.components, values, _event_loss(values, event, schedule.member_ids)
                    evaluated_offers[cache_key] = entry
                    admitted.append(entry)
            domain = len(admitted)
            if not admitted:
                raise SelectionProblem(MISSING_OFFERS.code, MISSING_OFFERS.message)
            limited = domain > MAX_AUTOMATIC_COMBINATIONS
            if limited:
                admitted = sorted(admitted, key=lambda c: (*c[2],
                    -sum(preferences[o.card_id, o.sizes] for o in c[0]),
                    tuple((o.card_id, o.sizes, o.evidence_pin) for o in c[0])))[:MAX_AUTOMATIC_COMBINATIONS]
            alternatives.append(admitted)
            domains.append(domain)
            limited_events += int(limited)
            evaluated += len(admitted)
            continue
        pools = defaultdict(list)
        if offers is None:
            if indices not in allowed:
                subset = family.model_copy(update={"people": [family.people[i] for i in indices]})
                allowed[indices] = eligible(cards, subset)
            source = (QuantityOffer(cid, sizes, "LOCAL_MANUAL") for cid in sorted(allowed[indices])
                      if not cards[cid].get("historical") and all(x["buy"] is not None for x in cards[cid]["lines"])
                      if (sizes := _manual_sizes(cards[cid], family, indices)) is not None)
        seen = set()
        for offer in source:
            card = cards.get(offer.card_id)
            if (not offer.evidence_pin or not card or card.get("historical") or card["role"] not in structure
                    or not _valid_sizes(offer.sizes, len(family.people))
                    or not all(x["buy"] is not None for x in card["lines"])):
                continue
            actual = tuple(i for i, q in enumerate(offer.sizes) if q)
            if not set(actual) <= set(indices) or (card["role"] == structure[0] and actual != indices):
                continue
            if actual not in allowed:
                allowed[actual] = eligible(cards, _recipients(family, offer.sizes))
            if offer.card_id not in allowed[actual]:
                continue
            preferences[offer.card_id, offer.sizes] = allowed[actual][offer.card_id]
            identity = offer.card_id, offer.sizes
            if identity not in seen:
                pools[card["role"]].append(offer)
                seen.add(identity)
        combos, domain, limited = _combinations(cards, [pools[r] for r in structure], event, schedule,
                                                lambda o: preferences[o.card_id, o.sizes])
        domains.append(domain)
        limited_events += int(limited)
        evaluated += len(combos)
        if not combos:
            if limited:
                raise SelectionProblem("SEARCH_LIMIT", "Поиск ограничен. Уточните состав приёма или количества.")
            if offers is not None and not pools[structure[0]]:
                raise SelectionProblem("MISSING_EVIDENCE", "Не хватает подтверждённых вариантов количеств. Выберите ручной режим.")
            raise SelectionProblem("INFEASIBLE", "Нет подходящих блюд для этого приёма.")
        alternatives.append(combos)

    selected, prior, used = {}, [], Counter()
    joint_stats = dict(evaluated=0, in_range=0, omitted=0, limited_days=0, frontier_widths=[])
    history, yesterday, previous = Counter(), set(), set()
    by_day = defaultdict(list)
    for i, event in enumerate(schedule.events):
        by_day[event.day].append(i)
    for day, indices in sorted(by_day.items()):
        def tie(candidate):
            chosen = candidate[0]
            return (sum(used[key(cards[o.card_id]["title"])] for o in chosen),
                    -sum(preferences[o.card_id,o.sizes] for o in chosen), len(chosen),
                    tuple((o.card_id, o.sizes) for o in chosen))
        joint = None
        if offers is not None:
            joint = _joint_day([alternatives[i] for i in indices], [schedule.events[i] for i in indices],
                               schedule, objectives, prior, history, yesterday, tie, joint_stats, cards, previous)
        if joint:
            selected.update(zip(indices, joint, strict=True))
        else:
            for i in indices:
                selected[i] = min(alternatives[i], key=lambda c: (*c[2], tie(c)))
            for _ in range(PASSES):
                for i in indices:
                    rest = tuple(v for j in indices if j != i for v in selected[j][1])
                    def score(candidate):
                        unknown, error = _day_loss((*rest, *candidate[1]), prior, schedule, objectives, day)
                        u, loss = candidate[2]
                        return unknown+u, error+loss, tie(candidate)
                    selected[i] = min(alternatives[i], key=score)
                    evaluated += len(alternatives[i])
        mains = [selected[i][0][0].card_id for i in indices if selected[i][0]]
        yesterday = set(mains)
        previous = {o.card_id for i in indices for o in selected[i][0]}
        history.update(_menu_key(selected[i][0]) for i in indices)
        history.update(previous)
        history[tuple(mains)] += 1
        for i in indices:
            prior.extend(selected[i][1])
            used.update(key(cards[o.card_id]["title"]) for o in selected[i][0])
    meals = [[Choice(id=o.card_id, sizes=list(o.sizes)) for o in selected[i][0]] for i in range(len(alternatives))]
    plan = DatedPlan(**family.model_dump(), schedule=schedule, meals=meals, automatic=offers is not None)
    validate_dated_meals(cards, plan, offers)
    return DatedSelection(plan, dict(version=SOLVER_VERSION, mode="manual" if offers is None else "automatic",
                         evaluated=evaluated, event_domains=domains, limited_events=limited_events,
                         joint_days=joint_stats,
                         search=("BOUNDED_LOCAL" if limited_events or joint_stats["limited_days"] else
                                 "FINITE_DAY_PARETO" if joint_stats["frontier_widths"] else "FINITE_EVENT_LOCAL_PASSES"),
                         global_optimum=False))


def dated_deviations(plan, objectives, days, week, dishes):
    schedule = plan.schedule
    if objectives is None:
        objectives = tuple(tuple(Objective(x, x) if x is not None and x > 0 else None for x in p.goals)
                           for p in plan.people)
    n = len(plan.people)
    def deviation(value, goal, count):
        return None if value is None or goal is None else goal.distance(value, count)
    daily = []
    for offset, day in enumerate(days):
        row = []
        for i in range(n):
            alloc = schedule.allocations[offset*n+i]
            target = alloc.planned_energy
            row.append([None if target is None or not target or day[i][0] is None else day[i][0]-target,
                        *(deviation(day[i][k], objectives[i][k], 1) if alloc.full_day else None for k in range(1, 4))])
        daily.append(row)
    weekly = []
    for i in range(n):
        target = schedule.planned_week_energy(i)
        full = all(schedule.allocations[offset*n+i].full_day for offset in range(7))
        weekly.append([None if not target or week[i][0] is None else week[i][0]-target,
                       *(deviation(week[i][k], objectives[i][k], 7) if full else None for k in range(1, 4))])
    event_results = []
    for index, event in enumerate(schedule.events):
        sums = _sum_values([x["nutrients"] for x in dishes if x["index"] == index], n)
        event_results.append(dict(day=event.day, role=event.role, occurrence=event.occurrence,
            members=[dict(member_id=a.member_id, source=a.source, target=a.energy_target,
                nutrients=sums[schedule.member_ids.index(a.member_id)] if a.source == "COOK_RECIPE" else None,
                energy_delta=(sums[schedule.member_ids.index(a.member_id)][0]-a.energy_target
                              if a.source == "COOK_RECIPE" and a.energy_target is not None
                              and sums[schedule.member_ids.index(a.member_id)][0] is not None else None))
                     for a in event.attendees]))
    return dict(day_delta=daily, week_delta=weekly, allocations=schedule.allocations, events=event_results)
