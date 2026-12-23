"""Offline adapters. No network calls, edits to the source files or strict publications."""
import csv
import hashlib
import json
import re
from collections import defaultdict
from decimal import Decimal as D
from fractions import Fraction
from pathlib import Path


def dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def digest(value):
    return hashlib.sha256(dump(value).encode()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def table(path):
    with path.open(encoding="utf-8-sig") as src:
        return list(csv.DictReader(src))


def number(value):
    s = str(value).strip().replace(",", ".")
    return D(s) if re.fullmatch(r"\d+(?:\.\d+)?", s) else None


def key(name):
    return " ".join(name.casefold().replace("ё", "е").strip(" .*").split())


def role(title, category):
    t = key(title)
    for pattern, kind in (
        ("^суп|борщ|^щи |рассольник|^уха ", "soup"),
        ("салат|винегрет", "salad"),
        ("^каша|^омлет|^яйц|^сырник|^блин|^олад|^яичниц", "breakfast"),
        ("^компот|^чай|^какао|^кисель|^сок", "drink"),
    ):
        if re.search(pattern, t):
            return kind
    return {"Холодные блюда": "salad", "Блюда из яиц": "breakfast",
            "Блюда из творога, молока и молочных продуктов": "breakfast",
            "Блюда из круп и макаронных изделий": "side", "Гарниры": "side",
            "Супы": "soup", "Напитки": "drink", "Макаронные изделия":"side",
            "Картофель, овощи и грибы":"side","Крупы и каши":"breakfast", "Блюда из творога":"breakfast", "bread": "side",
            "snack": "dessert", "beverage": "drink"}.get(
        category, category if category in {
            "side", "soup", "salad", "breakfast", "dessert", "drink", "sauce"} else "main")


def product_name(name):
    name = re.sub(r"(?<=\d)\.(?=\d)", ",",name).removesuffix(" (для смазывания)")
    name = {"вода":"Вода питьевая", "сахар":"Сахар-песок", "соль йодированная":"Соль поваренная йодированная",
        "соль пищевая йодированная":"Соль поваренная йодированная", "яблоки свежие":"Яблоко свежее",
        "картофель свежий":"Картофель","морковь свежая":"Морковь","свекла свежая":"Свёкла",
        "капуста белокочанная свежая":"Капуста белокочанная"}.get(key(name),name)
    return name


def stock_id(name, unit, basis, *, code=None, form=""):
    # AP from an actual EP conversion is a purchase amount, not EP.
    purchase = "брутто" if basis in ("брутто", "из нетто") else basis
    return digest(["purchase-v2", key(name), code, unit, purchase, key(form)])[:32]


def compatible_stock(line):
    # Old "как указано" keys could contain AP, EP and unspecified amounts at once.
    # Neither the first stock label nor a product name proves the basis of such a lot.
    legacy_net = digest([key(line["name"]), line["unit"], "нетто"])[:32]
    if line["stock"] == legacy_net and line["basis"] == "нетто" and not line.get("note"):
        return stock_id(product_name(line["name"]), line["unit"], "нетто", code=line.get("code"))
    return line["stock"]


def record_panel(card, values, source, ref, variant="", url="", *, kind="published", edition=""):
    if not values:
        return
    row = dict(source=source, ref=ref, variant=variant, url=url, edition=edition,
               kind=kind, values=[number(v) for v in values])
    panels = card["panels"]
    if row not in panels:
        panels.append(row)
        panels.sort(key=dump)
    # Never fill a gap or resolve a conflict with raw inputs.
    for i in range(4):
        for stage in ("published", "estimated"):
            known = {p["values"][i] for p in panels
                     if p["kind"] == stage and p["values"][i] is not None}
            if known:
                card["macros"][i] = next(iter(known)) if len(known) == 1 else None
                card["macro_basis"][i] = stage if len(known) == 1 else "conflict"
                break


def legacy_targets(stocks, snapshots):
    # A stock row was created from the first ingredient with this key. Check
    # every old recipe using it before assigning the lot to a modern form.
    targets = {s: target for s, line in stocks.items()
               if (target := compatible_stock(line)) != s}
    if targets:
        for card in snapshots:
            for line in card["lines"]:
                stock = line["stock"]
                if stock in targets and compatible_stock(line) != targets[stock]:
                    del targets[stock]
    return targets


def recipe_snapshot(card):
    """Freeze the complete edition only after every declaration and route is attached."""
    if "panels" not in card:
        return card  # Pre-split snapshots already have their original plan references.
    snapshot = dict(card, aliases=sorted(card["aliases"]))
    # The input id identifies the recipe for deduplication. Retain the existing
    # full-import digest convention without feeding a previous hash back into
    # the caller's catalogue on the next install.
    snapshot["id"] = digest(snapshot)
    return snapshot


def historical_card(card, aliases):
    """Project a pre-split snapshot without modifying its persisted facts."""
    if "panels" not in card:
        old = card["macros"]
        flags = card.get("from_ingredients", [False]*4)
        card.update(macros=[None]*4, macro_basis=[None]*4, panels=[])
        raw = [flag or card["source"] == "СССР-1982" for flag in flags]
        for kind, take in (("input", True), ("published", False)):
            values = [v if flag == take else None for v, flag in zip(old, raw)]
            if any(v is not None for v in values):
                record_panel(card, values, card["source"], card["ref"], card["variant"],
                             card["url"], kind=kind)
        for i, line in enumerate(card["lines"]):
            target = aliases.get(line["stock"], line["stock"])
            if target != line["stock"]:
                line["stock"] = target
                line["detail"] = ""
                continue
            # Preserve the old lots separately when their basis cannot be proven.
            line["stock"] = digest(["snapshot", card["id"], i, line["stock"]])[:32]
            line["detail"] = card["title"] + " · сохранённая строка " + str(i+1)
    return dict(card, historical=True)


class Catalogue:
    def __init__(self, data: Path):
        self.data = data
        self.cur = data / "curation"
        self.cards = {}
        self.seen = {}
        self.stats = defaultdict(lambda: dict(found=0, imported=0, duplicates=0, skipped={}))
        foods = data / "seed/food_ingredients"
        self.technology = []
        self.foods = {x["canonical_code"]: x for x in table(foods / "ingredients.csv")}
        self.by_name = {key(f["canonical_name"]): code for code, f in self.foods.items()}
        self.fdc = {x["canonical_code"]: x for x in table(foods / "nutrition.csv")}
        self.panels = read(self.cur / "declared-macros-v1/portions.json")

    def line(self, name, qty, unit="g", *, gross=None, net=False, code=None, note="", form=None):
        if form is None:
            form = note if note and key(note) != key(name) else ""
        name = product_name(name)
        code = code or self.by_name.get(key(name))
        food = self.foods.get(code, {})
        edible = number(food.get("edible_fraction"))
        buy = gross if gross is not None else qty
        basis = "брутто" if gross is not None else "по карте"
        if gross is None and net:
            if qty is not None and unit == "g" and edible and edible <= 1:
                buy, basis = qty / edible, "из нетто"
            else:
                basis = "нетто"
        canonical = food.get("canonical_name", name)
        if key(name) != key(canonical) and key(name) != key(form):
            form = " · ".join(filter(None, (name, form)))
        name = canonical
        return dict(name=name, qty=qty, unit=unit, buy=buy, basis=basis, note=note,
                    code=code, detail=form, stock=stock_id(name, unit, basis, code=code, form=form))

    def estimates(self, lines, base):
        values = []
        for field in ("kcal", "protein_g", "fat_g", "carbohydrates_g"):
            total = D(0)
            for x in lines:
                profile = self.fdc.get(x["code"], {})
                value = number(profile.get(field))
                grams = x["qty"] if x["unit"] == "g" else None
                if x["unit"] == "ml" and x["qty"] is not None:
                    density = number(self.foods.get(x["code"], {}).get("density_g_per_ml"))
                    if density:
                        grams = x["qty"] * density
                if value is None or grams is None or not number(profile.get("basis_grams")):
                    total = None
                    break
                total += value * grams / D(profile["basis_grams"])
            values.append(total / base if total is not None else None)
        return values

    def add(self, source, ref, title, category, lines, *, base=1, output=None,
            macros=(), inputs=(), steps="", url="", variant="", original="", batch=False):
        stat = self.stats[source]
        stat["found"] += 1
        if not title or not lines or not number(base):
            stat["skipped"][ref] = "Нет состава или базы расчёта"
            return
        base = number(base)
        parts = sorted((x["stock"], str(x["qty"]), str(x["buy"]), x["note"]) for x in lines)
        identity = digest([key(title), parts, base, key(steps), number(output), batch])
        duplicate = identity in self.seen
        if duplicate:
            stat["duplicates"] += 1
            cid = self.seen[identity]
            card = self.cards[cid]
            card["aliases"].append([source, ref, variant])
        else:
            lines = [dict(x) for x in lines]
            for i, line in enumerate(lines):
                if line["basis"] == "по карте":
                    # Compare an unresolved amount only with this same recipe line.
                    line["stock"] = digest([line["stock"], identity, i])[:32]
                    line["detail"] = " · ".join(filter(None, (
                        title, ref, variant, str(i+1), line["note"])))
            cid = identity
            self.seen[identity] = cid
            card = self.cards[cid] = dict(
                id=cid, source=source, ref=ref, title=title.strip(), role=role(title, category),
                lines=lines, base=base, output=number(output), variant=variant,
                macros=[None]*4, macro_basis=[None]*4, panels=[],
                steps=steps, url=url, aliases=[], original=original, batch=batch)
        record_panel(card, macros, source, ref, variant, url)
        raw = inputs or self.estimates(lines, base)
        if any(v is not None for v in raw):
            record_panel(card, raw, source, ref, variant, url, kind="input",
                         edition="v22.13" if inputs else "Профили ингредиентов")
        if duplicate:
            return card
        stat["imported"] += 1
        return self.cards[cid]

    def mr(self):
        src = read(self.data / "seed/ru_normative_recipe_corpus/mr_2_4_0162_19.bundle.json")
        batch = read(self.cur / "r3d-final-dc3-batch-gate/frozen-batch.json")
        exact = {(r["source_section_code"], r["source_card_code"]): r for r in batch["selected"]}
        for card in src["cards"]:
            raw = card["raw_card_text"]
            ref = card["source_section_code"] + "/" + str(card["source_card_code"])
            block, rest = raw.split("лет и старше\n", 1)[1].split("Выход готовой", 1)
            rows = []
            for token in block.strip().splitlines():
                if number(token) is not None:
                    rows[-1][1].append(number(token))
                elif token.strip():
                    rows.append((token.strip(), []))
            out = rest.strip().splitlines()[1:4]
            nutrients = raw.split("\nFe\n")[-1].strip().splitlines()
            for i, size in enumerate(("3–6", "7–11", "12+")):
                lines = []
                for name, masses in rows:
                    if key(name).startswith(("масса ", "привар", "выход", "или", "соус:",
                                              "варка крупным куском", "филе без кожи",
                                              "мясо бескостное")):
                        continue
                    qty = masses[i] if len(masses) >= 3 else None
                    if qty != 0:
                        lines.append(self.line(name, qty, net=True))
                output = number(out[i]) if i < len(out) else None
                panels = [nutrients[k:k+13] for k in range(0, len(nutrients)-12, 13)
                          if output and number(nutrients[k]) == output]
                values = ()
                if len(panels) == 1:
                    values = [panels[0][j] for j in (4, 1, 2, 3)]
                reviewed = exact.get((card["source_section_code"], card["source_card_code"]))
                steps = card["technology_text_ru"] or ""
                if i == 2 and reviewed and reviewed["source_variant"] == "12_PLUS":
                    lines = [self.line(x["source_label"], number(x["quantity_g"]),
                                       code=x.get("food_code"), net=True)
                             for x in reviewed["ingredients"]]
                    values = self.panels[reviewed["canonical_code"]]["lexemes"]
                    output = reviewed["source_output_g"]
                    steps = "\n".join(reviewed["consumer_steps_ru"])
                self.add("МР-2019", ref, card["name_ru"], card["category_ru"], lines,
                         variant="Колонка " + size, steps=steps,
                         output=output, macros=values, url=card["source_page_url"])
        self.stats["МР-2019"]["cards"] = len(src["cards"])

    def seeds(self):
        self.seed_ids = {}
        recipes = read(self.data / "seed/recipes/recipes.json")["recipes"]
        legacy = self.cur / "r1g-catalogue-capacity-expansion/prepared-publication-specs.json"
        recipes.extend(r["trusted_recipe_seed"] for r in read(legacy)["recipes"].values())
        for directory in ("r3a-school2022-main-batch", "r3b-school2022-breakfast-batch",
                          "r2f-sandwich-resilience", "r2-breakfast-capacity",
                          "r2b-fish-main-diversity", "r2c-breakfast-grain-diversity"):
            specs = read(self.cur / directory / "publication-specs.json")
            recipes.extend(r["trusted_recipe_seed"] for r in specs["recipes"].values())
        recipes.append(read(self.cur / "ru-school2022-step9-recipe-runtime/publication.json")["recipe"])
        recipes.append(read(self.cur / "r2e-cottage-casserole/publication-specs.json")["recipe"])
        for r in recipes:
            v = r["version"]
            ref = v["source_recipe_id"]
            if ref in self.seed_ids:
                continue
            school = ref.startswith("ru-school2022:")
            panel = self.panels.get(r["canonical_code"], {})
            lines = []
            for x in v["ingredients"]:
                code = x["food_ingredient_code"]
                note = x["source_amount_text"] or ""
                gross = re.search(r"брутто ([\d.,]+)", note)
                lines.append(self.line(note.split(":")[0] or code, number(x["quantity"]),
                                       x["unit"], code=code, net=school, note=note,
                                       form=note.split(":")[0] if school else note,
                                       gross=number(gross[1]) if gross else None))
            title = r["canonical_name"]
            added = self.add("School2022" if school else "Seed", ref, TITLES.get(title, title),
                     v["meal_type_code"], lines, base=v["base_servings"], url=v["source_url"],
                     macros=panel.get("lexemes", ()), output=panel.get("output_g"),
                     steps="\n".join(v["steps"]), original=title)
            self.seed_ids[ref] = added["id"]
        batch = read(self.cur / "r3c-post-r3b-catalogue-gate/frozen-batch.json")
        for r in batch["selected"]:
            ref = r["source_recipe_id"]
            if ref in self.seed_ids:
                continue
            lines = [self.line(x["source_label"], number(x["net_g"]), net=True,
                               gross=number(x["gross_g"]), code=x["food_code"])
                     for x in r["ingredients"]]
            panel = self.panels.get(r["canonical_code"], {})
            added = self.add("School2022", ref, r["canonical_name"], r["meal_type_code"], lines,
                     output=r["source_output_g"], steps="\n".join(r["consumer_steps_ru"]),
                     macros=panel.get("lexemes", [r["energy_kcal"], None, None, None]))
            self.seed_ids[ref] = added["id"]

    def fns(self):
        path = self.cur / "full-retained-recipe-catalogue-v1"
        src = read(path / "fns430-source-native.json")
        lines = defaultdict(list)
        for row in (path / "fns430-ingredient-facts.txt").read_text().splitlines():
            if not row or row.startswith("#"):
                continue
            page, amount, item, note, flags = row.split("|")
            n, unit = amount.split()
            qty = None if "-" in n or n == "?" else D(Fraction(n).numerator) / D(Fraction(n).denominator)
            if unit in ("cup", "tbsp", "tsp", "lb"):
                if qty is not None:
                    qty *= D({"cup": "240", "tbsp": "15", "tsp": "5", "lb": "453.59237"}[unit])
                unit = "g" if unit == "lb" else "ml"
            suffix = " (по желанию)" if "O" in flags else ""
            label = FOODS[item]
            if unit not in ("ml", "g"):
                if unit != "piece":
                    label += " · " + UNITS[unit]
                unit = "pcs"
            line = self.line(label, qty, unit, form=note, note=" ".join([amount, item, note]) + suffix)
            if "D" in flags or "B" in flags or "X" in flags:
                line["stock"] = digest([line["stock"], note])[:32]
            line["opaque"] = "X" in flags or "N" in flags
            lines["FNS430:p" + page].append(line)
        for r in src["rows"]:
            ref = r["source_id"]
            panel = r["source_native_panel_lexemes"]
            macros = [panel[k] for k in ("energy_kcal", "protein_g", "fat_g", "carbohydrate_g")]
            other = self.seed_ids.get(r["existing_pr4_data2_source_id"])
            if other:
                self.cards[other]["aliases"].append(["FNS430", ref, ""])
                record_panel(self.cards[other], macros, "FNS430", ref,
                             url=src["source_url"] + "#page=" + str(r["printed_card_pages"][0]))
                self.stats["FNS430"]["found"] += 1
                self.stats["FNS430"]["duplicates"] += 1
                continue
            title = r["title_source"]
            self.add("FNS430", ref, TITLES[title], r["source_section"], lines[ref],
                     base=r["declared_servings"], output=r["declared_portion_g"],
                     url=src["source_url"] + "#page=" + str(r["printed_card_pages"][0]),
                     macros=macros, original=title)


UNITS = {"unspecified": "уточнить", "can": "банка", "handful": "горсть",
         "package": "упаковка", "stalk": "стебель", "ear": "початок", "slice": "ломтик",
         "leaf": "лист", "head": "головка", "clove": "зубчик"}
TITLES = {
    "Corn and Edamame Blend": "Кукуруза с эдамаме",
    "Heavenly Deviled Eggs": "Фаршированные яйца",
    "Tabbouleh": "Табуле",
    "Beyond Basic Grilled Cheese": "Горячий бутерброд с сыром",
    "Creamy Coleslaw": "Капустный салат со сливочной заправкой",
    "Scrambled Eggs with Spinach": "Яичница со шпинатом",
    "Applesauce": "Яблочное пюре",
    "Spanish Frittata": "Испанская фриттата",
    "Baked Lentils Casserole": "Чечевичная запеканка",
    "Fresh Tomato Salsa": "Сальса из свежих томатов",
    "Garden Pasta Salad": "Салат из пасты и овощей",
    "Spinach Salad with Apples and Raisins": "Шпинат с яблоками и изюмом",
    "Peach Crisp": "Персики с хрустящей корочкой",
    "Seared Greens": "Обжаренная зелень",
    "Somali Summer Salad": "Сомалийский летний салат",
    "Orange Pork Chops": "Свиные отбивные с апельсином",
    "Butternut Squash Soup": "Суп из мускатной тыквы",
    "Overnight Oats - Cinnamon Apple": "Ночная овсянка с яблоком и корицей",
    "Simple Green Smoothie": "Зелёный смузи",
    "Grilled Fruit": "Фрукты на гриле",
    "Spinach and Cauliflower Smoothie": "Смузи со шпинатом и цветной капустой",
    "Pear in Orange Sauce": "Груша в апельсиновом соусе",
    "Spring Vegetable Saute": "Соте из весенних овощей",
    "Oven Fried Fish": "Рыба в духовке",
    "Apple Carrot Soup": "Яблочно-морковный суп",
    "Waldorf Salad": "Вальдорфский салат",
    "Brown Rice Pilaf": "Плов из бурого риса",
    "Kale with Nuts and Raisins": "Кейл с орехами и изюмом",
    "Braised Chicken Thighs with Spinach": "Куриные бёдра со шпинатом",
    "Dilled Fish Fillets": "Рыбное филе с укропом",
    "Corn Casserole": "Кукурузная запеканка",
    "Huevos Motuleños": "Яйца по-мотульски",
    "Green Onion Omelet": "Омлет с зелёным луком",
    "Pumpkin Parfait": "Парфе с тыквой",
    "Rice Pudding": "Рисовый пудинг",
    "Banaha Bread": "Хлеб банаха",
    "Banana Berry Muffins": "Банановые маффины с ягодами",
    "Fabulous Homemade Bread": "Домашний хлеб",
    "Garden Pan Bread": "Хлеб с овощами",
    "Raisin Muffins": "Маффины с изюмом",
    "Beef and Vegetable Soup": "Суп с говядиной и овощами",
    "Chicken Noodle Soup": "Куриная лапша",
    "Corn Soup": "Кукурузный суп",
    "Great Northern Bean Soup": "Суп из белой фасоли",
    "Hearty Beef Soup": "Густой суп с говядиной",
    "Potato Soup": "Картофельный суп",
    "Pumpkin Soup": "Тыквенный суп",
    "Vegetable Soup (with Chicken)": "Овощной суп с курицей",
    "Chicken Posole": "Посоле с курицей",
    "Dirty Rice": "Рис по-луизиански",
    "Green Bean and Rice Casserole": "Запеканка из риса и фасоли",
    "Mash’d Taters": "Картофельное пюре",
    "Roasted Potatoes": "Запечённый картофель",
    "Sweet Potato Casserole": "Запеканка из батата",
    "Baked Fish": "Запечённая рыба",
    "Beef and Vegetables": "Говядина с овощами",
    "Chicken Casserole": "Куриная запеканка",
    "Chicken Salad": "Куриный салат",
    "Chicken Stir-Fry": "Курица стир-фрай",
    "Citrus Tuna Melt": "Горячий бутерброд с тунцом и цитрусами",
    "Easy Beef Supper": "Быстрый ужин с говядиной",
    "Meatloaf": "Мясной рулет",
    "Pot Roasted Beef": "Тушёная говядина",
    "Soft Chicken Taco": "Мягкие тако с курицей",
    "Spicy Quesadillas": "Острые кесадильи",
    "Three Sisters Stew": "Рагу «Три сестры»",
    "Two Bean Chili": "Чили с двумя видами фасоли",
    "Veggie Burgers": "Овощные бургеры",
    "Winter Stew": "Зимнее рагу"
}
FOODS = {
    "onion": "Лук репчатый",
    "vegetable oil": "Масло растительное",
    "cream style corn": "Кукуруза в сливочном соусе",
    "cornmeal": "Кукурузная крупа",
    "milk": "Молоко",
    "egg mix": "Яичная смесь",
    "all purpose flour": "Мука универсальная",
    "baking powder": "Разрыхлитель",
    "cooking spray": "Кулинарный спрей",
    "pinto beans": "Фасоль пинто",
    "water": "Вода",
    "corn tortilla": "Кукурузная тортилья",
    "green peas": "Зелёный горошек",
    "ham": "Ветчина",
    "egg white": "Белок яйца",
    "fresh tomato salsa": "Сальса из свежих томатов",
    "potatoes": "Картофель",
    "egg": "Яйцо",
    "salt": "Соль",
    "tomatoes": "Помидоры",
    "green onion": "Лук зелёный",
    "pumpkin": "Тыква",
    "vanilla yogurt": "Ванильный йогурт",
    "cinnamon": "Корица",
    "nutmeg": "Мускатный орех",
    "raisins": "Изюм",
    "oats": "Овсяные хлопья",
    "rice crisps": "Воздушный рис",
    "sugar": "Сахар",
    "rice": "Рис",
    "vanilla extract": "Ванильный экстракт",
    "corn shucks": "Листья кукурузного початка",
    "baking soda": "Сода",
    "applesauce": "Яблочное пюре",
    "banana": "Банан",
    "whole wheat flour": "Мука цельнозерновая",
    "blueberries": "Черника",
    "yeast": "Дрожжи",
    "walnuts": "Грецкие орехи",
    "maple syrup": "Кленовый сироп",
    "ground beef": "Говяжий фарш",
    "corn": "Кукуруза",
    "carrots": "Морковь",
    "macaroni": "Макароны",
    "garlic powder": "Сухой чеснок",
    "onion powder": "Луковый порошок",
    "chicken breast": "Куриная грудка",
    "black pepper": "Чёрный перец",
    "garlic": "Чеснок",
    "chili powder": "Порошок чили",
    "great northern beans": "Белая фасоль",
    "chicken": "Курица",
    "white vinegar": "Белый уксус",
    "beef round roast": "Говядина для жаркого",
    "winter squash": "Зимняя тыква",
    "celery": "Сельдерей",
    "oregano": "Орегано",
    "parsley": "Петрушка",
    "green pepper": "Зелёный перец",
    "chili pepper": "Перец чили",
    "hominy": "Кукуруза хомини",
    "kidney beans": "Красная фасоль",
    "apple": "Яблоко",
    "lime juice": "Сок лайма",
    "cucumber": "Огурец",
    "vinegar": "Уксус",
    "green beans": "Стручковая фасоль",
    "buttery spread": "Сливочный спред",
    "dehydrated potatoes": "Картофель сушёный",
    "paprika": "Паприка",
    "brown sugar": "Коричневый сахар",
    "sweet potatoes": "Батат",
    "fish fillet": "Рыбное филе",
    "lemon pepper seasoning": "Лимонный перец",
    "tomato sauce": "Томатный соус",
    "american cheese": "Американский сыр",
    "mustard": "Горчица",
    "honey": "Мёд",
    "ginger": "Имбирь",
    "soy sauce": "Соевый соус",
    "tuna": "Тунец",
    "whole grain bread": "Цельнозерновой хлеб",
    "lettuce": "Листовой салат",
    "tomato juice": "Томатный сок",
    "turnips": "Репа",
    "taco seasoning": "Смесь специй для тако",
    "tortilla unspecified": "Тортилья",
    "flour tortilla": "Пшеничная тортилья",
    "yellow squash": "Жёлтый кабачок",
    "zucchini": "Цукини",
    "vegetarian beans": "Фасоль без мяса",
    "beef": "Говядина",
    "apricots": "Абрикосы"
}
