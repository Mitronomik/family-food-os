"""Private companion datasets are read locally and never copied into the distribution."""
from collections import defaultdict
from copy import deepcopy
from decimal import Decimal as D
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
import re
from zipfile import ZipFile
from tempfile import TemporaryFile

from app.services.family_catalogue import read, number, table, key


from app.services.family_local import assemblies, harvest, master, normalized_school, original_cards, retained_meals, supplemental


def load_local(c, sources):
    for path in sorted((c.cur / "school2022-corpus-prepared-v2").glob("revision-*.json")):
        for r in read(path).get("records", []):
            ref = r["source_recipe_id"]
            if ref in c.seed_ids:
                continue
            lines = [c.line(x["source_label"], number(x["net_g"]), net=True,
                            gross=number(x["gross_g"]), code=x.get("food_code"))
                     for x in r["ingredients"]]
            added = c.add("School2022", ref, r["canonical_name"], r["meal_type_code"], lines,
                  base=r["base_servings"], output=r["source_output_g"], steps="\n".join(r["steps"]),
                  macros=c.panels.get(r["canonical_code"], {}).get("lexemes", ()))
            c.seed_ids[ref] = added["id"]
    evidence = read(c.cur / "r1f-cooked-nutrition-authority-gate/evidence.json")
    r = evidence["targets"][1]["production_recipe"]
    v = evidence["source_receipts"]["boiled_chicken_75g"]["authority_values"]
    c.add("DC4", r["source_recipe_id"], r["canonical_name"], "main",
          [c.line("Курица II категории", number(v["chicken_net_g"]), net=True,
                  gross=number(v["chicken_gross_g"]), code=r["required_food_ingredient_code"])],
          output=v["output_g"], macros=c.panels[r["canonical_code"]]["lexemes"],
          steps="Курицу отваривают целиком. В карте приведена масса основного продукта без гарнира.")
    names = {r["source_recipe_id"]: r["recipe_name"]
             for path in (c.cur / "v22-13-map-a").glob("recipe-candidates-part*.csv")
             for r in table(path)}
    info = c.stats["СССР-1982"]
    info["cards"] = len(names)
    info["skipped"] = dict.fromkeys(names, "Только индекс, нужны строки исходного комплекта")
    historical(c)
    c.stats["School2022"]["expected"] = 265
    records = (c.cur / "retained-source-catalogue-v1/records.jsonl").read_text().splitlines()
    index = list(map(json.loads,records))
    c.archive_digest = next(x["archive_sha256"] for x in index if x["cohort"]=="USSR82_v22_13_index")
    c.school_variants = {}
    for r in index:
        ref = r["source_id"]
        if r["cohort"] == "v03_ru-school2022":
            c.school_variants[ref] = r.get("variant") or []
        if r["cohort"] == "v03_ru-school2022" and ref not in c.seed_ids:
            c.stats["School2022"]["skipped"][ref] = "Нужна локальная карта или исходный PDF"
    for label, fn in (("FNS430", harvest), ("Сборник v20", master), ("СССР-1982", ussr), ("School2022", school), ("FoodOS v8", technologies)):
        if sources:
            try:
                staged = deepcopy(c)
                fn(staged, sources)
                c.__dict__.update(staged.__dict__)
            except Exception as exc:
                # A corrupt optional workbook or PDF must not publish half a delivery.
                c.stats[label]["skipped"]["архив"] = "Ошибка чтения комплекта · " + type(exc).__name__
    bounded(c, names)
    supplemental(c)
    dc1(c)
    retained_meals(c,index,sources)
    assembly(c,index)
    original_cards(c,sources,index)
    audit(c,index)
    from app.services.family_native_cards import install_native_cards
    install_native_cards(c)
    if not c.technology:
        c.stats["FoodOS v8"]["skipped"]["каталог"] = "Нет локального CSV с технологическими профилями"

HISTORY = {
    "Southwest Tofu Scramble": "Тофу с киноа и пряностями",
    "Spiced Oatmeal": "Пряная овсяная каша",
    "Strawberry Smoothie Bowl": "Клубничный смузи в тарелке",
    "Baked Sweet Potatoes and Apples": "Запечённый батат с яблоками",
    "Corn and Edamame Blend": "Кукуруза с эдамаме",
    "Local Harvest Bake": "Овощная запеканка",
    "Orange Glazed Carrots": "Морковь в апельсиновой глазури",
    "Pizza Green Beans": "Стручковая фасоль в стиле пиццы",
    "Sautéed Spinach and Tomatoes": "Шпинат с помидорами",
    "Spanish Rice": "Рис по-испански",
    "Tabbouleh": "Табуле",
    "Chicken Fajita": "Фахита с курицей",
    "Honey Lime Chicken": "Курица с мёдом и лаймом",
    "Rice Vegetable Casserole": "Рисовая запеканка с овощами",
    "Vegetable Chili": "Овощной чили",
    "Vegetable Frittata": "Фриттата с овощами",
    "Carrot Raisin Salad": "Салат из моркови и изюма",
    "Macaroni Salad": "Салат из макарон",
    "Marinated Black Bean Salad": "Салат с маринованной чёрной фасолью",
    "Quiche with Self-Forming Crust": "Киш",
    "Ropa Vieja": "Ропа вьеха",
    "Corn Pudding": "Кукурузный пудинг",
    "Creamy Coleslaw": "Капустный салат со сливочной заправкой",
    "Green Beans with Potatoes and Smoked Turkey": "Стручковая фасоль с картофелем и копчёной индейкой",
    "Tuna Salad Sandwich": "Сэндвич с тунцом",
    "Tuscan Grill Cheese Sandwich": "Тосканский сэндвич с сыром",
    "Asian Tuna Burger": "Бургер с тунцом",
    "Bean Burrito Bowl": "Боул с фасолью",
    "Vegetable Frittata Bites": "Мини-фриттаты с овощами",
    "Cauliflower Rice": "Рис из цветной капусты"
}


def historical(c):
    root = c.cur / "pr4"
    items = defaultdict(list)
    measure = {"cup": ("ml", "240"), "tbsp": ("ml", "15"), "tsp": ("ml", "5"),
               "lb": ("g", "453.59237"), "oz": ("g", "28.349523125")}
    measure["qt"] = ("ml","960")

    def amount(token):
        # Prefer an explicit weight equivalent to a volume. A piece count stays a count.
        if token.endswith("(juice selected)"):
            token = token.rsplit(" or ",1)[1].strip()
        if token.startswith("1/4 cup or 2 oz water; plus"):
            token = token.replace(" or 2 oz","")
        if re.match(r"\d+ (?:large |small |medium |fresh )?(?:eggs?|whole-grain|bay leaf|slices|lime|fresh romaine|or \d+ oz fresh tomato(?:es)?)\b",token):
            return D(token.split()[0]),"pcs"
        weight = re.search(r"\bor (\d+(?: \d+/\d+)?|\d+/\d+) (lbs?|oz)\b",token)
        if weight and re.match(r"[\d /]+(?:cups?|qt|tbsp|tsp)\b",token):
            token = token[weight.start()+3:]
        if token.startswith("8 oz water; plus 2 cups"):
            # Separate lines are necessary for unlike units. Handled below.
            token = "8 oz water"
        parts = re.split(r"(?:; )?plus |(?<=lb) (?=\d+ oz)",token)
        total,unit = D(0),None
        for part in parts:
            match = re.match(r"\s*((?:\d+\s+)?\d+/\d+|\d+(?:\.\d+)?)\s+(cups?|tbsps?|tsps?|lbs?|oz|qt)\b",part)
            if not match:
                return None,"pcs"
            a = sum(Fraction(x) for x in match[1].split())
            basis, conversion = measure[match[2].rstrip("s")]
            if unit and basis!=unit:
                return None,unit
            total += D(a.numerator)*D(conversion)/D(a.denominator)
            unit = basis
        return total,unit

    for row in table(root / "ingredient-coverage.csv"):
        original = row["source_ingredient_text"]
        token = original.lower().strip()
        for frac, plain in zip("¼½¾⅓⅔⅛", ("1/4", "1/2", "3/4", "1/3", "2/3", "1/8")):
            token = token.replace(frac, " " + plain)
        if token.startswith("pico de gallo (authoritative source subrecipe"):
            continue  # The measured components follow this heading.
        token = token.removeprefix("pico de gallo: ").strip()
        token = " ".join(token.split())
        qty, unit = amount(token)
        code = row["existing_food_ingredient_code"] or None
        name = row["normalized_concept"].replace("_", " ") or original
        if "whole-grain buns, 2 oz each" in token:
            name,code = "Булочка цельнозерновая · 2 унции",None
        if "whole-grain rolls, 1 oz each" in token:
            name,code = "Булочка цельнозерновая · 1 унция",None
        if token.startswith("12 slices"):
            name,code = "Хлеб цельнозерновой · ломтик",None
        line = c.line(name, qty, unit, code=code, note=original)
        line["opaque"] = not code
        items[row["source_recipe_id"]].append(line)
        if token.startswith("8 oz water; plus 2 cups"):
            items[row["source_recipe_id"]].append(c.line("Вода питьевая",D(480),"ml",note="2 cups water for rice"))
    for recipe in read(root / "recipe-corpus.json")["recipes"]:
        ref = recipe["recipe_source_id"]
        if ref in c.seed_ids:
            c.stats["PR4"]["found"] += 1
            c.stats["PR4"]["duplicates"] += 1
            c.cards[c.seed_ids[ref]]["aliases"].append(["PR4", ref, ""])
            continue
        category = recipe["source_collection"].split(" — ")[-1]
        role = {"Breakfasts": "breakfast", "Side Dishes": "side", "Salads": "salad"}.get(category,"main")
        title = recipe["recipe_name"]
        c.add("PR4", ref, HISTORY.get(title,title), role, items[ref], base=recipe["source_servings"],
              url=recipe["source_url"], original=title)


def workbook_rows(archive, suffix, sheet):
    from openpyxl import load_workbook
    name = next((p for p in archive.namelist() if p.endswith(suffix) and "/._" not in p), None)
    if not name:
        raise ValueError("Отсутствует " + suffix)
    book = load_workbook(BytesIO(archive.read(name)), read_only=True, data_only=True)
    try:
        rows = book[sheet].values
        headers = next(rows)
        for row in rows:
            yield dict(zip(headers, row))
    finally:
        book.close()


def ussr(c, sources):
    path = sources / "russian_normative_recipes_v22_13_checkpoint.zip"
    if not path.exists():
        return
    stats = c.stats["СССР-1982"]
    payload = path.read_bytes()
    stats["sha256"] = sha256(payload).hexdigest()
    if stats["sha256"] != c.archive_digest:
        raise ValueError("Не совпадает редакция контрольного комплекта")
    mapped = c.ussr_codes = {r["external_ingredient_id"]: r["familyfoodos_food_code"]
              for p in (c.cur / "v22-13-map-a").glob("ingredient-mapping-part*.csv")
              for r in table(p) if r["map_state"] == "EXACT_EXISTING"}
    variants = defaultdict(list)
    outputs = dict(getattr(c,"outputs",{}))
    with ZipFile(BytesIO(payload)) as archive:
        for i in range(1,5):
            for r in workbook_rows(archive, f"_row_nutrients_part{i}.xlsx", "v22_RowNutrients"):
                if r.get("SourceRecipeID"):
                    variants[r["SourceRecipeID"], r["Variant"]].append(r)
        for r in workbook_rows(archive, "_mass_nutrients.xlsx", "v22_ScenarioNutrients"):
            if number(r["Output_g"]):
                outputs[r["SourceRecipeID"], r["Assembly"]] = r["Output_g"]
    stats["lines"] = sum(map(len,variants.values()))
    stats["with_rows"] = len({ref for ref, variant in variants})
    if stats["with_rows"] != 345:
        raise ValueError("Неполный комплект строк")
    grouped = defaultdict(dict)
    for (ref, variant), rows in variants.items():
        grouped[ref][variant] = rows
    c.source_groups = grouped
    for ref, variant, rows in ((ref, key, rows) for ref, parts in grouped.items()
                              for key, rows in assemblies(ref, parts)):
        # Two OCR rows on card 449 are intermediate weights of the same cooked pasta.
        rows = [r for r in rows if not (ref == "USSR82-449" and
                r["OriginalIngredient"] == "Масса запеченных макарон" and not r["NutrientInputEligible"])]
        fixed, choices = [], defaultdict(list)
        for r in rows:
            if r["ChoiceGroup"] and str(r["ChoiceGroup"]).upper() not in ("NO", "NONE", "-"):
                choices[r["ChoiceGroup"]].append(r)
            elif r["Optional"] == "YES":
                choices[len(choices)].extend([None, r])
            else:
                fixed.append(r)
        for selected in product(*choices.values()):
            branch = fixed + [r for r in selected if r]
            lines = []
            for r in branch:
                name = r["CanonicalIngredient"] or r["OriginalIngredient"]
                if not name:
                    break
                net = "net" in str(r["AmountStatus"]).lower() or r["AmountStatus"]=="verified_primary_alternative"
                note = r["OriginalIngredient"] or ""
                if str(r["Optional"]).upper() == "YES":
                    note += " (по желанию)"
                code = mapped.get(r["ResolvedIngredientID"])
                x = c.line(name, number(r["Amount_g"]), net=net, code=code, note=note)
                x["opaque"] = not code
                lines.append(x)
            if len(lines) != len(branch):
                stats["skipped"][ref] = "Есть строка без названия продукта"
                continue
            macros = []
            for field in ("Kcal","Protein_g","Fat_g","Carbs_g"):
                values = [number(r[field]) for r in branch]
                macros.append(None if None in values else sum(values))
            title = rows[0]["RecipeName"]
            variant_text = " · ".join(str(s) for s in [variant] +
                                      [r["OriginalIngredient"] if r else "без добавки" for r in selected] if s)
            output = outputs.get((ref,variant))
            if not output and len(grouped[ref]) == 1:
                output = getattr(c,"master_rows",{}).get(ref,{}).get("Output/Yield")
            if any(r["Variant"].startswith("optional") for r in branch) or any(
                    r["Optional"]=="YES" and not r["Variant"].startswith("optional")
                    and r not in branch for r in rows):
                output = None
            c.add("СССР-1982", ref, title, rows[0]["Category"], lines,
                  inputs=macros, variant=variant_text, output=output,
                  steps=getattr(c,"instructions",{}).get(ref,""),
                  url=rows[0].get("RelationshipSourceURL") or "", batch=True)
            stats["skipped"].pop(ref, None)


EDITION = "c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d"


def school_pdf(root):
    name = "FamilyFoodOS-corpus-0.3.0-2026-09-20.zip"
    for pdf in ("school2022.pdf","Sbornik_receptur_blud_i_tipovyh_menyu_dlya_organizacii_pitaniya_obuchayushchihsya.pdf"):
        if (root / pdf).is_file():
            data = (root / pdf).read_bytes()
            if sha256(data).hexdigest() == EDITION:
                return data
    member = "corpus-work/packages/school2022/raw/source.pdf"
    if (root / name).exists():
        with ZipFile(root / name) as archive:
            return archive.read(member)
    parts = [(root / f"{name}.part{i:02}") for i in (6,8)]
    if all(p.is_file() for p in parts):
        with TemporaryFile() as temp:
            for index, part in zip((5,7), parts):
                temp.seek(index*27262976)
                temp.write(part.read_bytes())
            with ZipFile(temp) as archive:
                return archive.read(member)


def school(c, root):
    if normalized_school(c,root):
        return
    data = school_pdf(root)
    if not data:
        return
    if sha256(data).hexdigest() != EDITION:
        raise ValueError("Другая редакция School2022")
    from pypdf import PdfReader
    stats = c.stats["School2022"]
    stats["sha256"] = EDITION
    row_pattern = re.compile(r"^(.+?)\s+" + r"\s+".join([r"([\d.,]+|[-–—])"]*6) + r"\s*$")
    for page in PdfReader(BytesIO(data)).pages:
        text = page.extract_text(extraction_mode="layout") or ""
        marker = re.search(r"Номер\s+рецептуры\s*:\s*(\d+-\d+(?:\.\d+)?[а-яА-ЯёЁ]+)", text)
        if not marker:
            continue
        ref = "ru-school2022:recipe:" + marker[1].lower()
        if ref not in c.school_variants:
            continue
        expected = c.school_variants[ref]
        if ref in c.seed_ids and len(expected) <= 1:
            continue
        names = [x.strip() for x in text[:marker.start()].splitlines() if x.strip()]
        title = names[-1] if names else ""
        body = re.split(r"Выход\s*:", text[marker.end():], maxsplit=1)
        if len(body) != 2 or not title:
            continue
        lines = []
        unresolved = []
        for line in body[0].splitlines():
            match = row_pattern.fullmatch(line.strip())
            if not match:
                if lines and line.strip() or re.search(r"\d[.,]?\d*\s+\d",line):
                    unresolved.append(line.strip())
                continue
            name, gross, net = match.groups()[:3]
            if key(name).startswith("или "):
                unresolved.append(name)
                continue
            if key(name).startswith(("масса ", "выход", "итого")):
                continue
            x = c.line(" ".join(name.split()), number(net), gross=number(gross), net=True)
            x["opaque"] = True
            lines.append(x)
        if not lines or not body[1].strip() or unresolved or len(expected)>1:
            stats["skipped"][ref] = ("Несколько вариантов в источнике · " + str(len(expected))
                                     if len(expected)>1 else "Строки PDF прочитаны не полностью")
            continue
        raw = body[1].strip().splitlines()[0].split()
        macros = [raw[i] for i in (4,1,2,3)] if len(raw)==5 else ()
        method = re.split(r"Технология\s+приготовления\s*:", body[1], maxsplit=1)
        steps = " ".join(method[1].split("Характеристика блюда")[0].split()) if len(method)>1 else ""
        group = re.sub(r".*\d", "", marker[1])
        category = {"г":"side", "к":"breakfast", "о":"breakfast", "с":"soup",
                    "з":"salad", "гн":"drink", "хн":"drink"}.get(group, "main")
        c.add("School2022", ref, title, category, lines, steps=steps, output=raw[0] if raw else None,
              macros=macros, variant=marker[1])
        stats["skipped"].pop(ref,None)



def bounded(c, names):
    """Actual quantified branches present even without the large workbook."""
    stats = c.stats["СССР-1982"]
    recipes = read(c.cur / "v22-13-candidate-a/quantity-process-review.json")["recipes"]
    for ref, r in recipes.items():
        if ref not in names or ref not in stats["skipped"]:
            continue
        def add(category, variant, fields, out, steps):
            lines = [c.line(name, number(q), net=True) for name, q in fields]
            c.add("СССР-1982",ref,names[ref],category,lines,variant=variant,output=out,
                  steps=steps,batch=True)
            stats["skipped"].pop(ref,None)
        if ref == "USSR82-323":
            a = r["variant_III_butter"]
            add("side","III", [("Картофель",a["potato_net_input_g"]),("Масло сливочное",a["butter_g"])],
                a["dish_output_g"], "Картофель отварить и подать со сливочным маслом.")
        if ref == "USSR82-459":
            for variant in ("variant_I_II","variant_III"):
                a = r[variant]
                for fat in ("Масло сливочное","Маргарин столовый"):
                    add("breakfast",variant+" · "+fat,[("Яйцо куриное",a["egg_net_g"]),(fat,a["fat_net_g"])],
                        a["output_g"],"В исходнике жарка 3–5 минут. Для полной готовности прогрейте и желток.")
        if ref == "USSR82-267":
            a = r["variant_II"]
            for vegetable, field in (("Морковь","carrot"),("Репа","turnip")):
                for rice in (False,True):
                    ingredients = [(vegetable,a[field+"_net_g"]),("Петрушка корневая",a["parsley_root_net_g"]),
                                   ("Лук репчатый",a["onion_net_g"]),("Мука пшеничная",a["wheat_flour_net_g"]),
                                   ("Масло сливочное",a["butter_net_g"]),("Молоко",a["milk_net_g"]),
                                   ("Яйцо куриное",a["egg_net_g"]),("Вода",a["broth_or_water_net_g"])]
                    if rice:
                        ingredients.append(("Крупа рисовая",a["rice_groats_net_g"]))
                    add("soup","II · "+vegetable+(" с рисом" if rice else " без риса"), ingredients,
                        a["dish_output_g"] if rice else None,
                        "В доступном фрагменте описана подача с рассыпчатым рисом или без него. Репу предварительно бланшируют.")


# Exact CSV member of the accepted FoodOS v8 integration bundle, including BOM and CRLF.
TECHNOLOGY_SHA256 = "f5481e7d03cd63f64aa2277275458222497eaef836bafa5474b82e23f82e74ce"


def technologies(c, root):
    import csv
    from io import StringIO

    path = root / "FoodOS_v8_technology_catalog.csv"
    bundle = root / "FoodOS_v8_integration.zip"
    stats = c.stats["FoodOS v8"]
    raw = path.read_bytes() if path.is_file() else None
    if raw is None or sha256(raw).hexdigest() != TECHNOLOGY_SHA256:
        if raw is not None:
            stats["skipped"]["CSV"] = "Контрольная сумма файла не совпадает с FoodOS v8."
        if not bundle.is_file():
            return
        with ZipFile(bundle) as archive:
            raw = archive.read("FoodOS_v8_integration/exports_v8/technology_catalog.csv")
    checksum = sha256(raw).hexdigest()
    if checksum != TECHNOLOGY_SHA256:
        stats["skipped"]["архив"] = "Контрольная сумма таблицы в архиве не совпадает с FoodOS v8."
        return
    rows = csv.DictReader(StringIO(raw.decode("utf-8-sig")), delimiter=";", strict=True)
    required = ("technology_id", "method", "product_ru", "input_basis", "output_basis", "source_id")
    routes = {}
    seen = set()
    for r in rows:
        stats["found"] += 1
        ref = r["technology_id"]
        if not ref or ref in seen:
            raise ValueError("Нет однозначного кода технологии.")
        seen.add(ref)
        if r["status"] != "active":
            stats["skipped"][ref] = "Нет активного выхода по данным FoodOS"
            continue
        factor = number(r["yield_factor"])
        if not factor or factor <= 0 or any(not (r[k] or "").strip() for k in required):
            raise ValueError("Неполная строка или неверный коэффициент выхода.")
        routes[ref] = dict({k: r[k] for k in required}, yield_factor=str(factor))
    stats.update(sha256=checksum, imported=len(routes))
    c.technology.extend(routes.values())


def assembly(c,index):
    """Join the retained observations to whole recipes. A lone weighed item is not a dish."""
    directory = c.cur / "recipe-assembly-a-r1"
    batches = read(directory / "quantity-authority.json")["candidate_batches"]
    titles = {r["source_id"]:r["name_ru"] for r in read(directory / "candidate-funnel.json")["candidates"]}
    records = {r["source_id"]:r for r in index if r["cohort"]=="RECIPE_ASSEMBLY_R1_review"}
    for ref, r in records.items():
        match = next((card for card in c.cards.values() if
                      card["url"] and card["url"] == r["source_url"] or
                      any(x["source_id"] == card["ref"] for x in r["cross_links"])),None)
        if match:
            match["aliases"].append(["R1",ref,""])
            c.stats["R1"]["found"] += 1
            c.stats["R1"]["duplicates"] += 1
            continue
        if ref not in batches:
            c.stats["R1"]["skipped"][ref] = "Нет таблицы ингредиентов · " + titles[ref]
            continue
        batch = batches[ref]
        lines = []
        for x in batch["rows"]:
            qty = number(x["recipe_input_mass_g"])
            unit = "g"
            if ref == "R1-23" and x["food_code"] == "WATER":
                continue
            if ref == "R1-23" and x["food_code"] == "EGG":
                qty,unit = D(200),"pcs"
            if qty is None:
                qty = number(x["source_quantity"])
                u = x["source_unit"]
                if u in ("oz","lb","cup","tbsp","tsp","fl_oz") and qty is not None:
                    qty *= D({"oz":"28.349523125","lb":"453.59237","cup":"240","tbsp":"15",
                              "tsp":"5","fl_oz":"30"}[u])
                    unit = "g" if u in ("oz","lb") else "ml"
                else:
                    qty,unit = None,"pcs"
            line = c.line(x["name_ru"],qty,unit,code=x["food_code"],
                          note=x["name_ru"]+(" (необязательно)" if not x["required"] else ""))
            line["opaque"] = (not x["food_code"] or bool(x["issue_ru"])
                              or bool(re.search("маргарин|масло салатное|майонез",key(x["name_ru"]))))
            lines.append(line)
        role = "side" if ref in ("R1-13","R1-15","R1-22") else "main"
        eggs = ref=="R1-23"
        c.add("R1",ref,titles[ref],"breakfast" if eggs else role,
              lines,base=batch["source_servings"],url=r["source_url"],
              macros=(149,12,10,1) if eggs else (),
              steps="Залить яйца горячей водой. Довести до кипения и варить на малом огне 10–15 минут до полной готовности." if eggs else "")
    r4 = read(c.cur / "recipe-assembly-a-r4-n50200/quantity-authority.json")
    foods = ["Фарш индейки 90% постного мяса","Лук репчатый","Петрушка свежая",
             "Сухари панировочные","Соль","Чеснок сушёный","Перец белый молотый",
             "Вустерский соус","Горчица сухая","Моцарелла частично обезжиренная",
             "Булочки для сэндвичей","Помидоры свежие","Перец зелёный сладкий"]
    issue = {1:"1417.47615625",2:"106.31071171875",11:"907.18474",12:"1133.980925"}
    rows = [c.line(n,number(x["grams"]),net=True,gross=number(issue.get(i)),note=x["source_form"],
                   form="" if i in issue else x["source_form"])
            for i,(n,x) in enumerate(zip(foods, r4["rows"], strict=True))]
    source = next(x for x in index if x["cohort"]=="RECIPE_ASSEMBLY_R4_review")
    method = ("Смешать индейку с сухарями, луком и приправами. Сформовать котлеты толщиной около 1,3 см. "
              "Запекать с конвекцией при 325 °F 20–25 минут. Внутри требуется не менее 165 °F в течение "
              "15 секунд. Расплавить сыр на котлетах и подать в булочках с выбранными овощами.")
    for subset,description in [(rows[:-2],"Без овощей"),(rows[:-1],"С помидором"),(rows[:-2]+rows[-1:],"С перцем")]:
        c.add("AFRS","R3-02","Запечённый сэндвич с индейкой","main",subset,
              base=r4["batch_portions"],url=source["source_url"],variant=description,steps=method)
    c.add("R4",source["source_id"],"Запечённый сэндвич с индейкой","main",rows,
          base=r4["batch_portions"],url=source["source_url"],variant="С овощами",steps=method,macros=(363,30,13,32))
    for item in index:
        cohort,ref = item["cohort"],item["source_id"]
        if cohort=="RECIPE_ASSEMBLY_R3_review":
            if ref=="R3-02":
                c.stats["R3"]["found"]+=1
                c.stats["R3"]["duplicates"]+=1
            elif not any(x["ref"]==ref for x in c.cards.values()):
                c.stats["R3"]["skipped"][ref]="Есть только отдельные ингредиенты, нет полного состава · " + item["availability"]
        if cohort=="RECIPE_ASSEMBLY_RECOVERY_review":
            tag = "Recovery"
            c.stats[tag]["found"]+=1
            if ref=="R1-05" or any(card["ref"]==ref for card in c.cards.values()):
                c.stats[tag]["duplicates"]+=1
            else:
                c.stats[tag]["skipped"][ref]="Ссылка без полной карты"



def audit(c, index):
    refs = {card["ref"] for card in c.cards.values()}
    direct_refs = refs.copy()
    refs.update(x[1] for card in c.cards.values() for x in card["aliases"])
    retained = defaultdict(lambda:dict(found=0, matched=0, duplicates=0, missing=[]))
    for r in index:
        cohort,ref = r["cohort"],r["source_id"]
        row = retained[cohort]
        row["found"]+=1
        if cohort=="v03_RU-MR-2019":
            ref=ref.removeprefix("mr2019:").replace(":","/")
        if cohort=="DC4_other":
            ref = ("303_VARIANT_III" if ref=="BOILED_CHICKEN_MAIN_PRODUCT"
                   else next((card["ref"] for card in c.cards.values() if card["title"]=="Бутерброд с сыром"),ref))
        if cohort=="USSR82_v22_13_index" and ref in c.stats["СССР-1982"]["skipped"]:
            row["missing"].append(ref)
            continue
        if (cohort=="v03_RU-MR-2019" and ref in refs and ref not in direct_refs or
                cohort=="USSR82_PR70_historical" and ref in c.pr70_same or
                cohort=="RECIPE_ASSEMBLY_RECOVERY_review" and (ref=="R1-05" or ref in refs) or
                cohort=="RECIPE_ASSEMBLY_R3_review" and ref=="R3-02" or
                cohort=="RECIPE_ASSEMBLY_R1_review" and any(
                    alias[1]==ref for card in c.cards.values() for alias in card["aliases"]) or
                cohort in ("PR4_historical","FNS430") and any(
                    alias[1]==ref and alias[0] in ("PR4","FNS430")
                    for card in c.cards.values() for alias in card["aliases"])):
            row["duplicates"]+=1
        elif ref in refs and cohort!="RECIPE_ASSEMBLY_RECOVERY_review":
            row["matched"]+=1
        else:
            row["missing"].append(ref)
    c.retained = dict(retained)



def dc1(c):
    """Expand only declared alternatives. The v22.5 and v22.13 IDs alone do not prove equality."""
    from app.services.family_catalogue import digest

    def signature(ref, lines):
        return ref, tuple(sorted((key(x["name"]), x["unit"], number(x["qty"]), x["basis"])
                                 for x in lines))

    known = {signature(x["ref"], x["lines"]):x for x in c.cards.values()
             if x["source"]=="СССР-1982" and all(number(t["qty"]) is not None for t in x["lines"])}
    grouped = defaultdict(list)
    for path in sorted((c.cur / "data-corpus-v1-dc1").glob("source-relationships-part*.csv")):
        for x in table(path):
            grouped[x["source_recipe_id"],x["variant"]].append(x)
    stats = c.stats["PR70"]
    stats["cards"] = len({ref for ref,variant in grouped})
    stats["lines"] = sum(len(rows) for rows in grouped.values())
    c.pr70_same = {ref for ref,variant in grouped}
    for (ref,variant),rows in grouped.items():
        fixed,choices = [],defaultdict(list)
        for x in rows:
            if x["choice_group"]:
                choices[x["choice_group"]].append(x)
            elif x["optional"]=="YES":
                choices[x["resolved_ingredient_id"]].extend([None,x])
            else:
                fixed.append(x)
        for selection in product(*choices.values()):
            branch = fixed+[x for x in selection if x]
            lines = []
            for x in branch:
                name = x["v22_5_canonical_ingredient"]
                status = x["amount_status"]
                code = getattr(c,"ussr_codes",{}).get(x["resolved_ingredient_id"])
                net = "net" in status or status=="verified_primary_alternative"
                line = c.line(name,number(x["amount_g"]),net=net,code=code,note=x["original_ingredient"])
                line["opaque"] = not line["code"] or "или" in key(x["original_ingredient"]).split()
                if x["resolved_ingredient_id"] in {"ING-0014","ING-0069"}:
                    line["stock"] = digest([line["stock"],x["resolved_ingredient_id"]])
                lines.append(line)
            options = [x["v22_5_canonical_ingredient"] if x else "без добавки" for x in selection]
            description = " · ".join([variant]+options)
            first = rows[0]
            match = known.get(signature(ref,lines))
            if not match:
                # A PR70 row set can be just the topping of an assembled recipe.
                group = getattr(c,"source_groups",{}).get(ref,{}).get(variant,[])
                if group and all(any(r["ResolvedIngredientID"]==x["resolved_ingredient_id"]
                                     and number(r["Amount_g"])==number(x["amount_g"])
                                     and r["AmountStatus"]==x["amount_status"] for r in group)
                                 for x in branch):
                    match = next((v for v in known.values() if v["ref"]==ref and all(
                        any(z["name"]==x["name"] and z["qty"]==x["qty"] for z in v["lines"])
                        for x in lines)),None)
            if match:
                stats["found"] += 1
                stats["duplicates"] += 1
                match["aliases"].append(["PR70",ref,description])
                continue
            c.pr70_same.discard(ref)
            c.add("PR70",ref,first["recipe_name"],first["category"],lines,
                  steps=getattr(c,"instructions",{}).get(ref,""), variant=description, url=first["relationship_source_url"],batch=True)
