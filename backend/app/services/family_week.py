"""Family planning and allocation. The browser only supplies choices, never totals."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal as D, ROUND_CEILING
from hashlib import sha256
import re

from pydantic import BaseModel, ConfigDict, Field

from app.services.family_catalogue import key, number


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Person(Request):
    name: str = Field(min_length=1, max_length=80)
    servings: D = Field(gt=0, le=100, decimal_places=3)
    goals: list[D | None] = Field(min_length=4, max_length=4)
    avoid: str = Field(default="", max_length=800)
    like: str = Field(default="", max_length=800)
    allergies: str = Field(default="", max_length=800)


class Family(Request):
    people: list[Person] = Field(min_length=1, max_length=30)
    start: date
    batch_grams: int | None = Field(default=None, gt=0, le=10000)
    batch_share: D | None = Field(default=None, gt=0, le=1, decimal_places=3)


class Choice(Request):
    id: str
    sizes: list[D] = Field(min_length=1, max_length=30)
    supplied: dict[int, D] = Field(default_factory=dict)


class Plan(Family):
    meals: list[list[Choice]] = Field(min_length=21, max_length=21)


class Problem(ValueError):
    pass


GROUPS = (
    "рыб треск минтай хек горбуш лосос тунц тунец судак сельд щук камбал форел скумбри палтус кета кету кетой наваг окунь окуня сом сазан путассу мерланг тилапи семг сардин осетр кильк сайр корюш fish salmon tuna cod pollock trout",
    "молок молоч сыр творог сметан йогурт кефир сливоч сливк сыворот молочн milk dairy cheese butter",
    "яйц яиц яич омлет меланж egg",
    "мяс говяд свин ветчин куриц курин курят птиц индей индюш фарш говяж баранин оленин утин кролич шпик бекон beef chicken pork",
    "куриц курин курят chicken",
    "орех арахис миндал кешью фисташ фундук пекан грецк nut peanut almond cashew pistachio",
    "глютен пшенич пшениц манн макарон хлеб лапш вермишел wheat ржан ячмен ячнев перлов овсян геркулес манка манки булгур сухар паниров гренк батон булоч булк кускус полб bread flour barley gluten",
    "лук луков onion", "морков carrot", "свекл beet", "чеснок garlic",
    "сахар sugar", "соя соев soy", "помидор томат tomato",
)


def tokens(s):
    return [key(x) for x in re.split("[,;\n]", s) if key(x)]


def terms(term):
    result = {term}
    if term.startswith(("молоч", "лактоз")):
        result.update(GROUPS[1].split())
    if term.startswith(("пшениц", "пшенич")):
        result.update("пшениц пшенич wheat булгур манн манка сухар паниров bread кускус".split())
    if term.startswith(("курин", "курят")):
        result.update(GROUPS[4].split())
    for group in GROUPS:
        roots = group.split()
        if term.startswith(roots[0]) or term == roots[0].removesuffix("о"):
            result.update(roots)
    if term.isalpha() and len(term) >= 5 and term[-1] in "ыаяои":
        result.add(term[:-1])
    return result


def searchable(c):
    return key(" ".join([c["title"], c["original"], c["steps"], c.get("source_steps","")] +
                        [f'{x["name"]} {x["note"]} {x["code"] or ""}' for x in c["lines"]]))


def eligible(cards, family):
    if any(p.allergies for p in family.people):
        raise Problem("Для аллергии эти карты не подтверждают полный состав. Автоподбор и покупка отключены.")
    banned = {root for p in family.people for term in tokens(p.avoid) for root in terms(term)}
    if banned.intersection({"глютен","пшениц","пшенич"}):
        banned.add("мука")
    banned = [re.compile(r"\bсом(?:а|у|ом|ы|ов|е)?\b") if w=="сом" else re.compile(re.escape(w)) for w in banned]
    likes = {word for p in family.people for word in tokens(p.like)}
    allowed = {}
    for cid, c in cards.items():
        text = searchable(c) if banned or likes else ""
        if banned and (any(w.search(text) for w in banned) or any(
                re.search("смесь|соус|майонез|колбас|бульон|полуфабрикат|фарш готов|спред|приправ|заправк|маргарин|масло салатное|сосиск|ветчин|колбас|сырок|консерв", key(x["name"]))
                or x.get("opaque") or x["qty"] is None for x in c["lines"])):
            continue
        allowed[cid] = sum(w in text for w in likes)
    return allowed


def solve(cards, family):
    if family.start > date(9999, 12, 17):
        raise Problem("Выберите более раннюю дату.")
    scores = eligible(cards, family)
    def multiplier(c):
        if not c["batch"]:
            return D(1)
        if family.batch_grams and number(c["output"]):
            return D(family.batch_grams)/D(c["output"])
        return family.batch_share

    pools = defaultdict(list)
    for cid in scores:
        c = cards[cid]
        if c.get("historical"):
            continue
        if multiplier(c) is None:
            continue
        if c["batch"] and any(not 0 < (p.servings*multiplier(c)).quantize(
                D(".001")) <= 100 for p in family.people):
            continue
        if all(x["buy"] is not None for x in c["lines"]):
            pools[c["role"]].append(cid)
    # Keep each person's goals and use exactly the rounded portions shown in the plan.
    goals = []
    for i, person in enumerate(family.people):
        for k, target in enumerate(person.goals):
            if target is None or target == 0:
                continue
            if target < 0 or target / person.servings > 1000000:
                raise Problem("Уточните ориентиры питания.")
            goals.append((i, k, target))
    portions, ratios = {}, {}
    for pool in pools.values():
        for cid in pool:
            c = cards[cid]
            portions[cid] = [(p.servings * multiplier(c)).quantize(D(".001")) for p in family.people]
            ratios[cid] = tuple(None if c["macros"][k] is None else
                                D(c["macros"][k]) * portions[cid][i] / target
                                for i, k, target in goals)

    used = Counter()
    meals = []
    accumulated = [D(0)] * len(goals)
    for day in range(7):
        selected = Counter()
        slots = []
        day_meals = []
        covered = set(range(len(goals)))
        for slot, classes in enumerate((("breakfast", "drink"), ("main", "side", "soup"),
                                         ("main", "side", "salad"))):
            meal = []
            for pos, cls in enumerate(classes):
                if cls == "side" and meal and "-garnish" in cards[meal[0]]["variant"]:
                    continue
                choices = pools[cls]
                if not choices and pos:
                    continue
                if not choices:
                    raise Problem("Нет подходящих блюд для всех приёмов с этими исключениями.")

                def rotation(cid):
                    c = cards[cid]
                    title = key(c["title"])
                    return (selected[title] > 0, used[title], -scores[cid],
                            not bool(c["steps"]), any(x is None for x in c["macros"]),
                            sha256(f"{family.start}/{day}/{slot}/{cid}".encode()).hexdigest())

                missing = min(ratios[cid].count(None) for cid in choices)
                if pos and missing:
                    # An optional unknown would erase a requested day total and
                    # make every known alternative tie on that objective.
                    continue
                # Start with a well-covered day and keep required alternatives
                # for the whole-day comparison, regardless of gaps in isolation.
                if pos:
                    choices = [cid for cid in choices if None not in ratios[cid]]
                cid = min(choices, key=lambda x: (
                    sum(ratios[x][j] is None for j in covered), rotation(x)))
                covered = {j for j in covered if ratios[cid][j] is not None}
                if cls == "main" and pools["side"]:
                    # Preserve the selected meal structure during substitutions.
                    garnish = "-garnish" in cards[cid]["variant"]
                    choices = [x for x in choices if ("-garnish" in cards[x]["variant"]) == garnish]
                slots.append((slot, len(meal), choices))
                meal.append(cid)
                selected[key(cards[cid]["title"])] += 1
            day_meals.append(meal)

        # Compare whole-day alternatives. Two bounded passes let earlier choices
        # respond to later replacements. Unknown totals cannot stand in for zero.
        for _ in range(2 if goals else 0):
            changed = False
            for slot, pos, choices in slots:
                meal = day_meals[slot]
                old = meal[pos]
                selected[key(cards[old]["title"])] -= 1
                # Removing the sole gap can make a previously unknown total
                # measurable again. Sum the remaining dishes, never subtract
                # from an unknown daily total.
                rest = totals(ratios[x] for m, items in enumerate(day_meals)
                              for n, x in enumerate(items) if (m, n) != (slot, pos))

                def loss(cid):
                    errors = D(0)
                    unknown = 0
                    for j, value in enumerate(ratios[cid]):
                        if rest[j] is None or value is None:
                            unknown += 1
                            continue
                        total = rest[j] + value
                        errors += (total - 1)**2
                        if accumulated[j] is not None:
                            errors += ((accumulated[j] + total)/(day+1) - 1)**2
                    return unknown, errors, rotation(cid)

                cid = min(choices, key=loss)
                meal[pos] = cid
                changed |= old != cid
                selected[key(cards[cid]["title"])] += 1
            if not changed:
                break
        used.update(selected)
        today = totals(ratios[cid] for meal in day_meals for cid in meal)
        accumulated = totals([accumulated, today])
        for meal in day_meals:
            meals.append([Choice(id=cid, sizes=portions[cid]) for cid in meal])
    return Plan(**family.model_dump(), meals=meals)


def totals(items):
    return [None if None in col else sum(col) for col in zip(*items)]


def calculate(cards, plan, inventory, today):
    allowed = eligible(cards, plan)
    demand = defaultdict(lambda: defaultdict(D))
    labels, unknown, dishes = {}, [], []
    for index, meal in enumerate(plan.meals):
        if not 1 <= len(meal) <= 8:
            raise Problem("В приёме должно быть от одного до восьми блюд.")
        for position, choice in enumerate(meal):
            if choice.id not in allowed:
                raise Problem("Блюдо недоступно с текущими исключениями.")
            if len(choice.sizes) != len(plan.people) or any(
                    x < 0 or x > 100 or x != x.quantize(D(".001")) for x in choice.sizes
            ) or not sum(choice.sizes):
                raise Problem("Уточните порции каждого участника.")
            c = cards[choice.id]
            factor = sum(choice.sizes) / D(c["base"])
            quantities = []
            for i, qty in choice.supplied.items():
                if (i<0 or i>=len(c["lines"]) or c["lines"][i]["buy"] is not None
                        or not 0 < qty <= 1000000 or qty != qty.quantize(D(".001"))):
                    raise Problem("Можно уточнить только отсутствующее количество в исходной закладке.")
            for i,line in enumerate(c["lines"]):
                stock = line["stock"]
                labels[stock] = line
                raw = line["buy"] if line["buy"] is not None else choice.supplied.get(i)
                if raw is None:
                    unknown.append([c["title"], line["name"],index,position,i])
                else:
                    demand[stock][index//3] += D(raw) * factor
                qty = line["qty"] if line["qty"] is not None else choice.supplied.get(i)
                quantities.append(None if qty is None else D(qty) * factor)
            nutrients = [[None if v is None and amount else D(v or 0) * amount
                          for v in c["macros"]] for amount in choice.sizes]
            dishes.append(dict(index=index, id=choice.id, quantities=quantities,
                               nutrients=nutrients, sizes=choice.sizes))
    days = [[totals(d["nutrients"][i] for d in dishes if d["index"]//3 == day)
             for i in range(len(plan.people))] for day in range(7)]
    week = [totals(day[i] for day in days) for i in range(len(plan.people))]
    shopping, consumption = [], defaultdict(D)
    left = {lot.id: lot.quantity for stock, lot in inventory}
    for stock, needs in demand.items():
        line = labels[stock]
        lots = sorted((lot for code, lot in inventory if code == stock),
                      key=lambda x: (x.expires_on or date.max, x.created_at, x.id))
        shortage = D(0)
        for day, need in sorted(needs.items()):
            use_date = max(today, plan.start + timedelta(days=day))
            for lot in lots:
                if lot.expires_on and lot.expires_on < use_date:
                    continue
                take = min(need, left[lot.id])
                if take:
                    consumption[lot.id] += take
                    left[lot.id] -= take
                    need -= take
            shortage += need
        quantity = shortage.quantize(D("1") if line["unit"] == "pcs" else D(".001"),
                                     rounding=ROUND_CEILING)
        shopping.append(dict(stock=stock, name=line["name"], unit=line["unit"],
                             basis=line["basis"], detail=line.get("detail", ""), need=sum(needs.values()),
                             covered=sum(needs.values()) - shortage, buy=quantity))
    def deviations(values, count):
        return [[value - target*count if target and value is not None else None
                 for value, target in zip(row, p.goals)] for row, p in zip(values, plan.people)]

    return dict(days=days, week=week, dishes=dishes,
                day_delta=[deviations(day, 1) for day in days], week_delta=deviations(week, 7),
                shopping=sorted(
        shopping, key=lambda x: x["name"].casefold()), unknown=unknown), consumption
