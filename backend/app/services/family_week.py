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


class Choice(Request):
    id: str
    sizes: list[D] = Field(min_length=1, max_length=30)


class Plan(Family):
    meals: list[list[Choice]] = Field(min_length=21, max_length=21)


class Problem(ValueError):
    pass


GROUPS = (
    "рыб треск минтай хек горбуш лосос тунц тунец судак сельд fish salmon tuna",
    "молок молоч сыр творог сметан йогурт кефир сливоч сливк сыворот молочн milk dairy cheese butter",
    "яйц яиц яич омлет меланж egg",
    "мяс говяд свин ветчин куриц курин курят птиц индей фарш beef chicken pork",
    "куриц курин курят chicken",
    "орех арахис миндал кешью фисташ фундук nut peanut",
    "глютен пшенич пшениц манн макарон хлеб лапш вермишел wheat ржан ячмен перлов овсян gluten",
    "лук луков onion", "морков carrot", "свекл beet", "чеснок garlic",
    "сахар sugar", "соя соев soy", "помидор томат tomato",
)


def tokens(s):
    return [key(x) for x in re.split("[,;\n]", s) if key(x)]


def terms(term):
    result = {term}
    if term.startswith(("молоч", "лактоз")):
        result.update(GROUPS[1].split())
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
    return key(" ".join([c["title"], c["original"], c["steps"]] +
                        [f'{x["name"]} {x["note"]} {x["code"] or ""}' for x in c["lines"]]))


def eligible(cards, family):
    if any(p.allergies for p in family.people):
        raise Problem("Для аллергии эти карты не подтверждают полный состав. Автоподбор и покупка отключены.")
    banned = {root for p in family.people for term in tokens(p.avoid) for root in terms(term)}
    likes = {word for p in family.people for word in tokens(p.like)}
    allowed = {}
    for cid, c in cards.items():
        text = searchable(c)
        if banned and (any(w in text for w in banned) or any(
                re.search("смесь|соус|майонез|колбас|бульон|полуфабрикат|фарш готов|спред|приправ|заправк", key(x["name"]))
                or x.get("opaque") or x["qty"] is None for x in c["lines"])):
            continue
        allowed[cid] = sum(w in text for w in likes)
    return allowed


def solve(cards, family):
    if family.start > date(9999, 12, 17):
        raise Problem("Выберите более раннюю дату.")
    scores = eligible(cards, family)
    pools = defaultdict(list)
    for cid in scores:
        c = cards[cid]
        if c.get("historical"):
            continue
        if c["batch"] and not (family.batch_grams and number(c["output"])):
            continue
        if c["batch"] and any(not 0 < (p.servings*family.batch_grams/D(c["output"])).quantize(
                D(".001")) <= 100 for p in family.people):
            continue
        if all(x["buy"] is not None for x in c["lines"]):
            pools[c["role"]].append(cid)
    used = Counter()
    meals = []
    sizes = [p.servings for p in family.people]
    daily = []
    for k in range(4):
        targets = [p.goals[k] / p.servings for p in family.people if p.goals[k] and p.goals[k] > 0]
        if any(v > 1000000 for v in targets):
            raise Problem("Уточните ориентиры питания.")
        daily.append(sum(targets) / len(targets) if targets else None)
    accumulated = [D(0)] * 4
    for day in range(7):
        today = [D(0)] * 4
        selected = set()
        for slot, classes in enumerate((("breakfast", "drink"), ("main", "side", "soup"),
                                         ("main", "side", "salad"))):
            meal = []
            for pos, cls in enumerate(classes):
                choices = pools[cls]
                if not choices and pos:
                    continue
                if not choices:
                    raise Problem("Нет подходящих блюд для всех приёмов с этими исключениями.")

                def rank(cid):
                    c = cards[cid]
                    title = key(c["title"])
                    gaps = D(0)
                    for k, target in enumerate(daily):
                        if not target:
                            continue
                        value = c["macros"][k]
                        if value is None:
                            gaps += 1
                            continue
                        amount = D(value) * (D(family.batch_grams)/D(c["output"]) if c["batch"] else 1)
                        gaps += (abs(target - today[k] - amount) +
                                 abs(target * (day+1) - accumulated[k] - amount) / (day+1)) / target
                    rotation = sha256(f"{family.start}/{day}/{slot}/{cid}".encode()).hexdigest()
                    return (title in selected, used[title], -scores[cid],
                            not bool(c["steps"]), any(x is None for x in c["macros"]), gaps, rotation)

                cid = min(choices, key=rank)
                c = cards[cid]
                selected.add(key(c["title"]))
                used[key(c["title"])] += 1
                multiplier = D(family.batch_grams)/D(c["output"]) if c["batch"] else D(1)
                for k, value in enumerate(c["macros"]):
                    if value is not None:
                        today[k] += D(value)*multiplier
                        accumulated[k] += D(value)*multiplier
                servings = [(v*multiplier).quantize(D(".001")) for v in sizes]
                meal.append(Choice(id=cid, sizes=servings))
            meals.append(meal)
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
        for choice in meal:
            if choice.id not in allowed:
                raise Problem("Блюдо недоступно с текущими исключениями.")
            if len(choice.sizes) != len(plan.people) or any(
                    x < 0 or x > 100 or x != x.quantize(D(".001")) for x in choice.sizes
            ) or not sum(choice.sizes):
                raise Problem("Уточните порции каждого участника.")
            c = cards[choice.id]
            factor = sum(choice.sizes) / D(c["base"])
            quantities = []
            for line in c["lines"]:
                stock = line["stock"]
                labels[stock] = line
                if line["buy"] is None:
                    unknown.append([c["title"], line["name"]])
                else:
                    demand[stock][index//3] += D(line["buy"]) * factor
                quantities.append(None if line["qty"] is None else D(line["qty"]) * factor)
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
                             basis=line["basis"], need=sum(needs.values()),
                             covered=sum(needs.values()) - shortage, buy=quantity))
    return dict(days=days, week=week, dishes=dishes, shopping=sorted(
        shopping, key=lambda x: x["name"].casefold()), unknown=unknown), consumption
