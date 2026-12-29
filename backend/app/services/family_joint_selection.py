"""Finite component/quantity selection inside the existing local family solver.

The caller resolves canonical schedules and supplies server-qualified automatic
alternatives. No amount is obtained by dividing calories by recipe energy. The
manual mode uses existing user-selected serving factors, not automatic evidence.
"""

import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from decimal import Decimal as D
from itertools import product
from math import prod
from typing import Mapping

from app.domain.meal_patterns import MealRole
from app.services.family_catalogue import digest, dump, key
from app.services.family_events import DatedSchedule
from app.services.family_reference_targets import Objective
from app.services.family_week import Choice, DatedPlan, Problem, eligible, totals, whole_preparations

# Existing local structures, not new nutritional laws. No snack or ready-food
# admission from a guessed label. Optional components may be omitted.
STRUCTURES = {
    MealRole.BREAKFAST: ("breakfast", "drink"),
    MealRole.LUNCH: ("main", "side", "soup"),
    MealRole.DINNER: ("main", "side", "salad"),
}
SOLVER_VERSION = "local-dated-finite-v2"
MAX_EVENT_COMBINATIONS = 512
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


@dataclass(frozen=True)
class JointOfferSet:
    """One server-resolved set of complete event alternatives and its version."""
    policy: str
    events: Mapping
    authority_pin: str

    def pin(self):
        return digest([self.policy, self.authority_pin,
                       [(str(k[0]), k[1], k[2], [asdict(o) for o in sorted(v, key=lambda x: x.evidence_pin)])
                        for k, v in sorted(self.events.items())]])

    def _matching_receipts(self, event, meal):
        """Only exact, current whole-event decisions can authorize assignments."""
        if not event.cooking_members and not meal:
            return [None]
        signature = tuple((c.id, tuple(c.sizes)) for c in meal)
        matched = [o for o in self.events.get(event.key, ())
                   if o.authority and o.evidence_pin == digest(o.authority)
                   and all(c.evidence_pin for c in o.components)
                   and o.signature() == signature]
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


def _shape(cards, event, meals, schedule):
    cooking = set(schedule.cooking_indices(event))
    if not cooking:
        if meals:
            raise Problem("Для питания вне дома не назначаются блюда и покупки.")
        return
    structure = STRUCTURES.get(event.role)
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
        _shape(cards, event, meal, schedule)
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
    allowed = {}
    preferences = {}
    alternatives = []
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
            for joint in offers.events.get(event.key, ()):
                choices = [Choice(id=o.card_id, sizes=list(o.sizes)) for o in joint.components]
                try:
                    _shape(cards, event, choices, schedule)
                except Problem:
                    continue
                if not joint.authority or joint.evidence_pin != digest(joint.authority) or not all(o.evidence_pin for o in joint.components):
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
                    admitted.append((joint.components, values, _event_loss(values, event, schedule.member_ids)))
            domain = len(admitted)
            if not admitted:
                raise SelectionProblem("MISSING_EVIDENCE", "Не хватает подтверждённых вариантов количеств и сочетаний. Выберите ручной режим.")
            limited = domain > MAX_EVENT_COMBINATIONS
            if limited:
                admitted = sorted(admitted, key=lambda c: (*c[2],
                    -sum(preferences[o.card_id, o.sizes] for o in c[0]),
                    tuple((o.card_id, o.sizes, o.evidence_pin) for o in c[0])))[:MAX_EVENT_COMBINATIONS]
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
    by_day = defaultdict(list)
    for i, event in enumerate(schedule.events):
        by_day[event.day].append(i)
    for day, indices in sorted(by_day.items()):
        def tie(candidate):
            chosen = candidate[0]
            return (sum(used[key(cards[o.card_id]["title"])] for o in chosen),
                    -sum(preferences[o.card_id,o.sizes] for o in chosen), len(chosen),
                    tuple((o.card_id, o.sizes) for o in chosen))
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
        for i in indices:
            prior.extend(selected[i][1])
            used.update(key(cards[o.card_id]["title"]) for o in selected[i][0])
    meals = [[Choice(id=o.card_id, sizes=list(o.sizes)) for o in selected[i][0]] for i in range(len(alternatives))]
    plan = DatedPlan(**family.model_dump(), schedule=schedule, meals=meals)
    validate_dated_meals(cards, plan, offers)
    return DatedSelection(plan, dict(version=SOLVER_VERSION, mode="manual" if offers is None else "automatic",
                         evaluated=evaluated, event_domains=domains, limited_events=limited_events,
                         search="BOUNDED_LOCAL" if limited_events else "FINITE_EVENT_LOCAL_PASSES",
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
