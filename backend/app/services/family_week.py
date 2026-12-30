"""Family planning and allocation. The browser only supplies choices, never totals."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal as D
from fractions import Fraction
from math import ceil
from functools import cache
from hashlib import sha256
from pathlib import Path
import re

from pydantic import BaseModel, ConfigDict, Field

from app.services.family_catalogue import key, number, table
from app.services.family_reference_targets import Objectives
from app.services.family_events import DatedSchedule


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


class DatedPlan(Family):
    """Internal projection for PC2; the old 21-slot Plan stays unchanged."""

    schedule: DatedSchedule
    automatic: bool = Field(default=False, exclude=True)
    meals: list[list[Choice]]


GROUPS = (
    "рыб треск минтай хек горбуш лосос тунц тунец судак сельд щук камбал форел скумбри палтус кета кету кетой наваг окунь окуня сом сазан путассу мерланг тилапи семг сардин осетр кильк сайр корюш fish salmon tuna cod pollock trout",
    "молок молоч сыр творог сметан йогурт кефир сливоч сливк сыворот молочн milk dairy cheese butter",
    "яйц яиц яич омлет меланж egg",
    "мяс говяд свин ветчин куриц курин курят птиц индей индюш фарш говяж баранин оленин утин кролич шпик бекон beef chicken pork",
    "куриц курин курят chicken",
    "орех арахис миндал кешью фисташ фундук пекан грецк nut peanut almond cashew pistachio",
    "глютен пшенич пшениц манн макарон хлеб лапш вермишел wheat ржан ячмен ячнев перлов овсян геркулес манка манки булгур сухар паниров гренк батон булоч булк кускус полб bread flour barley gluten",
    "лук луков onion", "морков carrot", "свекл beet", "чеснок garlic",
    "сахар sugar", "соя соев soy",
)


# Symmetric names of the same family. Unlike "meat", a specific ban
# must not expand to unrelated species in its parent category.
SYNONYMS = (
    ("свин", "pork", "бекон", "bacon", "шпик", "корейка свиная", "вырезка свиная"),
    ("помидор", "томат", "tomato"),
    ("говяд", "говяж", "beef"),
    ("индей", "индюш", "turkey"),
    ("картоф", "картош"),
    ("творог", "творож", "tvorog"),
    ("греч", "buckwheat"),
    ("овсян", "геркулес", "овес", "oat_groats", "oats"),
    ("манка", "манки", "манн", "semolina"),
    ("пшено", "пшенн", "просо", "millet"),
    ("перлов", "barley_pearled"),
    ("ячнев", "ячмен"),
    ("макарон", "вермишел", "pasta"),
    ("сливочное масло", "масло сливочное", "butter_", "butter"),
    ("растительное масло", "масло растительное", "vegetable_oil"),
    ("яблок", "яблоч", "apple"),
    ("огур", "cucumber"),
    ("кабач", "цукини", "zucchini"),
    ("горох", "горош", "peas"),
    ("свек", "буряк", "beet"),
    ("куриц", "курин", "курят", "куры", "кура ", "цыпл", "chicken"),
    ("яйц", "яиц", "яич", "омлет", "меланж", "egg"),
)
CATEGORY_TERMS = {
    "мясо": {"meat", "poultry"}, "птица": {"poultry"}, "рыба": {"fish_seafood"},
    "молочные продукты": {"dairy"}, "яйца": {"eggs"}, "орехи": {"nuts_seeds"},
    "овощи": {"vegetables"}, "фрукты": {"fruit"}, "бобовые": {"legumes"},
    "крупы": {"grains"}, "зерновые": {"grains"}, "молочное": {"dairy"}, "рыбы": {"fish_seafood"},
}


# Other retained editions also use uncoded labels and more specific cuts
# than the seed dictionary. Match these against the ingredient fields.
CATEGORY_ROOTS = {
    "poultry": "птиц куриц курин курят куры цыпл индей индюш утин гусин chicken turkey duck",
    "meat": "свин говяж говяд баранин телят ягнят кролик утка гусь pork beef lamb",
    "vegetables": ("овощ картоф картош помидор томат морков огур свекл капуст кабач баклаж "
                   "тыкв редис редьк брокколи патиссон перец лук чеснок горошек шпинат батат цукини "
                   "сельдер репа спарж кабач кукуруз шампиньон пастернак руккол "
                   "potato tomato carrot cucumber beet cabbage onion garlic"),
    "fruit": ("фрукт яблок яблоч груш банан апельсин мандарин лимон персик абрикос сливу сливы "
              "слива чернослив виноград ананас кураг изюм вишн черешн клюкв шиповник лайм "
              "ягод черник клубник малин голубик брусник облепих смородин земляник"),
    "nuts_seeds": "орех арахис миндал кешью фисташ фундук семен семеч кунжут кокос",
    "legumes": "горох горош фасол чечевиц нут боб соев соя тофу эдамаме lentil bean peas",
    "grains": "круп греч пшен овсян геркулес рис манн манка перлов ячнев кукуруз булгур киноа саго groats",
    "dairy": "молок молоч сыр творог творож сметан йогурт кефир сливоч сливк milk cheese butter tvorog",
    "fish_seafood": "рыб кревет кальмар миди shrimp seafood",
    "eggs": "яйц яиц яич меланж egg",
}


@cache
def ingredient_index():
    # Resolve at read time, including old editions. Never rewrite a recipe,
    # its stock key or a purchase record when a search alias changes.
    root = Path(__file__).resolve().parents[3] / "data/seed/food_ingredients"
    names, codes, categories = defaultdict(set), defaultdict(set), defaultdict(set)
    for food in table(root / "ingredients.csv"):
        code = key(food["canonical_code"])
        names[code].update((code, key(food["canonical_name"])))
        categories[food["category_code"]].add(code)
    for alias in table(root / "aliases.csv"):
        names[key(alias["canonical_code"])].add(key(alias["alias"]))
    for code, labels in names.items():
        for label in labels:
            codes[label].add(code)
    return dict(names), dict(codes), dict(categories)


def exclusions(requested):
    names, codes, categories = ingredient_index()
    roots, blocked, ingredient_roots = set(), set(), set()
    for term in requested:
        roots.update(terms(term))
        if term in {"сыр", "сыры"}:
            roots.update(("моцарелл", "чеддер", "пармезан", "cheese"))
        for code in codes.get(term, ()):
            blocked.add(code)
            roots.update(names[code])
        for category in CATEGORY_TERMS.get(term, ()):
            blocked.update(categories[category])
            ingredient_roots.update(CATEGORY_ROOTS.get(category, "").split())
    # A source can invert the same label ("масло сливочное") or insert
    # a grade between the words. Match within one ingredient, never across dishes.
    phrases = [frozenset(label.split()) for label in roots if " " in label.strip()]
    if roots.intersection({"глютен", "пшениц", "пшенич"}):
        roots.add("мука")
    patterns = [re.compile(r"\bсом(?:а|у|ом|ы|ов|е)?\b") if w == "сом"
                else re.compile(re.escape(w)) for w in roots]
    for code, labels in names.items():
        if any(pattern.search(label) for label in labels for pattern in patterns):
            blocked.add(code)

    def matches(line):
        code, name = key(line.get("code") or ""), key(line["name"])
        if code in blocked or not blocked.isdisjoint(codes.get(name, ())):
            return True
        fields = f'{code} {name} {key(line["note"])} {key(line.get("detail", ""))}'
        if ingredient_roots and any(root in fields for root in ingredient_roots):
            return True
        if phrases:
            words = set(re.findall(r"\w+", fields))
            if any(phrase <= words for phrase in phrases):
                return True
        return name in {"масло", "масло по карте"} and any("масло" in phrase for phrase in phrases)

    return patterns, matches


def tokens(s):
    return [key(x) for x in re.split("[,;\n]", s) if key(x)]


def terms(term):
    result = {term}
    for group in SYNONYMS:
        if term.startswith(group):
            result.update(group)
    if term in {"растительное масло", "масло растительное"}:
        result.update(("подсолнечное масло", "оливковое масло", "кукурузное масло",
                       "кунжутное масло", "рапсовое масло", "canola_oil", "sesame_oil",
                       "sunflower_oil", "olive_oil"))
    if term.startswith(("молоч", "лактоз")):
        result.update(GROUPS[1].split())
    if term.startswith(("пшениц", "пшенич")):
        result.update("пшениц пшенич wheat булгур манн манка сухар паниров bread кускус".split())
    if term.startswith(("курин", "курят", "кура ")) or term == "кура":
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
                        [f'{x["name"]} {x["note"]} {x.get("detail", "")} {x["code"] or ""}' for x in c["lines"]]))


def eligible(cards, family):
    if any(p.allergies for p in family.people):
        raise Problem("Для аллергии эти карты не подтверждают полный состав. Автоподбор и покупка отключены.")
    requested = {term for p in family.people for term in tokens(p.avoid)}
    banned, excluded = exclusions(requested) if requested else ([], None)
    likes = {word for p in family.people for word in tokens(p.like)}
    allowed = {}
    for cid, c in cards.items():
        # No verified nested composition / canonical exclusion coverage in
        # this local edition. A missing keyword cannot establish safety.
        if requested and c.get("native_partition"):
            continue
        text = searchable(c) if banned or likes else ""
        if banned and (any(w.search(text) for w in banned) or any(
                excluded(x) or re.search("смесь|соус|майонез|колбас|бульон|полуфабрикат|фарш готов|спред|приправ|заправк|маргарин|масло салатное|сосиск|ветчин|колбас|сырок|консерв", key(x["name"]))
                or x.get("opaque") or x["qty"] is None for x in c["lines"])):
            continue
        allowed[cid] = sum(w in text for w in likes)
    return allowed


def whole_preparations(card, sizes):
    """Native recipes permit complete batches, including in manual edits."""
    if not card.get("native_partition"):
        return True
    sizes = tuple(sizes)
    return (any(sizes) and all(q in (0, 1) for q in sizes)
            and sum(sizes) % D(card["base"]) == 0)


def _check_objectives(family, objectives):
    if objectives is not None and (len(objectives) != len(family.people)
                                   or any(len(row) != 4 for row in objectives)):
        raise Problem("Уточните ориентиры питания.")


def solve(cards, family, *, objectives: tuple[Objectives, ...] | None = None,
          schedule: DatedSchedule | None = None, offers=None):
    _check_objectives(family, objectives)
    if schedule is not None:
        from app.services.family_joint_selection import select_dated
        return select_dated(cards, family, schedule, objectives, offers=offers)
    if offers is not None:
        raise Problem("Количество предложений относится только к датированному плану.")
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
        if not whole_preparations(c, (p.servings for p in family.people)):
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
        targets = person.goals if objectives is None else objectives[i]
        for k, target in enumerate(targets):
            if target is None or target == 0:
                continue
            # A point objective must keep the original normalized-per-dish
            # arithmetic, not just its algebraically equivalent absolute loss.
            # Decimal rounding and ties are observable in the selected menu.
            if objectives is not None and target.lower == target.upper:
                target = target.lower
            bound = target if isinstance(target, D) else target.upper
            if bound < 0 or bound / person.servings > 1000000:
                raise Problem("Уточните ориентиры питания.")
            goals.append((i, k, target))
    portions, ratios = {}, {}
    for pool in pools.values():
        for cid in pool:
            c = cards[cid]
            portions[cid] = [(p.servings * multiplier(c)).quantize(D(".001")) for p in family.people]
            ratios[cid] = tuple(None if c["macros"][k] is None else
                                D(c["macros"][k]) * portions[cid][i] / (target if isinstance(target, D) else D(1))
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
                        target = goals[j][2]
                        errors += (total - 1)**2 if isinstance(target, D) else target.loss(total)
                        if accumulated[j] is not None:
                            average = (accumulated[j] + total)/(day+1)
                            errors += (average - 1)**2 if isinstance(target, D) else target.loss(average)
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


def decimal_amount(value):
    return D(value.numerator) / D(value.denominator)


def pantry_amount(value, *, whole=False):
    # Round up once, after all dated allocations. Never round each serving.
    scale = 1 if whole else 1000
    return D(ceil(value * scale)) / scale


def calculate(cards, plan, inventory, today, *, objectives: tuple[Objectives, ...] | None = None):
    _check_objectives(plan, objectives)
    if plan.start > date(9999, 12, 17):
        raise Problem("Выберите более раннюю дату.")
    dated = isinstance(plan, DatedPlan)
    if dated:
        from app.services.family_joint_selection import validate_dated_meals
        validate_dated_meals(cards, plan)
        offsets = [(event.day - plan.start).days for event in plan.schedule.events]
        allowed = None  # validate_dated_meals checks actual recipients per component.
    else:
        allowed = eligible(cards, plan)
        offsets = [i//3 for i in range(len(plan.meals))]
    demand = defaultdict(lambda: defaultdict(Fraction))
    labels, unknown, dishes = {}, [], []
    for index, meal in enumerate(plan.meals):
        if not dated and not 1 <= len(meal) <= 8:
            raise Problem("В приёме должно быть от одного до восьми блюд.")
        if not dated and any(cards.get(x.id, {}).get("native_partition") and
                             "-garnish" in cards[x.id]["variant"] for x in meal):
            if any(cards.get(x.id, {}).get("role") == "side" for x in meal):
                raise Problem("Гарнир уже входит в основное блюдо.")
        for position, choice in enumerate(meal):
            if allowed is not None and choice.id not in allowed:
                raise Problem("Блюдо недоступно с текущими исключениями.")
            if len(choice.sizes) != len(plan.people) or any(
                    x < 0 or x > 100 or x != x.quantize(D(".001")) for x in choice.sizes
            ) or not sum(choice.sizes):
                raise Problem("Уточните порции каждого участника.")
            c = cards[choice.id]
            if not whole_preparations(c, choice.sizes):
                raise Problem("Для этой карты нужна целая закладка и по одной порции на участника.")
            # Keep the exact ratio for inventory. Rounded thirds can otherwise
            # leave a tiny nonzero deficit after the full purchase was applied.
            share = Fraction(sum(choice.sizes)) / Fraction(D(c["base"]))
            factor = decimal_amount(share)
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
                    demand[stock][offsets[index]] += Fraction(D(raw)) * share
                qty = line["qty"] if line["qty"] is not None else choice.supplied.get(i)
                quantities.append(None if qty is None else D(qty) * factor)
            nutrients = [[None if v is None and amount else D(v or 0) * amount
                          for v in c["macros"]] for amount in choice.sizes]
            dishes.append(dict(index=index, id=choice.id, quantities=quantities,
                               nutrients=nutrients, sizes=choice.sizes))
    days = [[(totals(d["nutrients"][i] for d in dishes if offsets[d["index"]] == day)
              or [D(0)]*4) for i in range(len(plan.people))] for day in range(7)]
    week = [totals(day[i] for day in days) for i in range(len(plan.people))]
    shopping, consumption = [], defaultdict(Fraction)
    left = {lot.id: Fraction(lot.quantity) for stock, lot in inventory}
    for stock, needs in demand.items():
        line = labels[stock]
        lots = sorted((lot for code, lot in inventory if code == stock),
                      key=lambda x: (x.expires_on or date.max, x.created_at, x.id))
        # Reserve once, in meal order. Today's date classifies an uncovered
        # quantity, never changes which lots existed on the day of preparation.
        covered, shortage, past_missing = Fraction(), Fraction(), Fraction()
        last_missing = None
        for day, need in sorted(needs.items()):
            use_date = plan.start + timedelta(days=day)
            for lot in lots:
                if not need:
                    break
                available = lot.purchased_on or lot.created_at.astimezone().date()
                if available > use_date or (lot.expires_on and lot.expires_on < use_date):
                    continue
                take = min(need, left[lot.id])
                if take:
                    consumption[lot.id] += take
                    left[lot.id] -= take
                    covered += take
                    need -= take
            if use_date < today:
                past_missing += need
            elif need:
                shortage += need
                last_missing = use_date
        quantity = pantry_amount(shortage, whole=line["unit"] == "pcs")
        shopping.append(dict(stock=stock, name=line["name"], unit=line["unit"],
                             basis=line["basis"], detail=line.get("detail", ""), need=decimal_amount(sum(needs.values())),
                             covered=decimal_amount(covered), past_missing=pantry_amount(past_missing),
                             last_missing=last_missing,
                             buy=quantity))
    end = plan.start + timedelta(days=6)
    close_issue = None
    if today < end:
        close_issue = "Подтвердить расход можно с последнего дня недели, " + end.strftime("%d.%m.%Y") + "."
    elif any(x["past_missing"] for x in shopping):
        close_issue = "За прошлые дни не хватает записей. Уточните дату и количество в разделе «Дома»."
    elif unknown or any(x["buy"] for x in shopping):
        close_issue = "Остались покупки или неуказанные количества. Уточните блюда."

    def deviations(values, count):
        if objectives is not None:
            return [[(value - target.lower * count if target.lower == target.upper
                      else target.distance(value, count))
                     if target is not None and value is not None else None
                     for value, target in zip(row, bounds)]
                    for row, bounds in zip(values, objectives)]
        return [[value - target*count if target and value is not None else None
                 for value, target in zip(row, p.goals)] for row, p in zip(values, plan.people)]

    if dated:
        from app.services.family_joint_selection import dated_deviations
        metrics = dated_deviations(plan, objectives, days, week, dishes)
    else:
        metrics = dict(day_delta=[deviations(day, 1) for day in days], week_delta=deviations(week, 7))
    return dict(days=days, week=week, dishes=dishes, close_issue=close_issue,
                **metrics, shopping=sorted(
        shopping, key=lambda x: x["name"].casefold()), unknown=unknown), {k: pantry_amount(v) for k, v in consumption.items()}
