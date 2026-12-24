"""Private, read-only adapters for the already collected household source editions."""
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
import re
from tempfile import TemporaryFile
from zipfile import ZipFile

from app.services.family_catalogue import number, record_panel


SCHOOL_FILES = {
    "school2022/normalized/recipes": "44b2627aeb2298fb20966d45587f4e04ae7e5d5591848506af53a56b78b1784c",
    "school2022/normalized/published_rows": "418080cfe4a2d97308c62a67a8b1394ab7aab2b3c7e8297a015c61037b1429ba",
    "recipe-resolution/normalized/source-variants": "53e9f73d10f24f8ed6f6316b9cf2c5f0435f208972179289dccf8fb5990de97c",
    "recipe-closure/normalized/resolved-executions": "8ab17cf36bee41caa1d07457f9b7608ab052e79a89010e0c54422fbd25400792",
}
BOOK = "russian_normative_recipes_v20_complete_master.xlsx"
BOOK_SHA = "6ac7dfb300844fd996aee6d20b4e7e6aa421dd517367ab1f59120812fee104d5"


def school_records(root):
    name = "FamilyFoodOS-corpus-0.3.0-2026-09-20.zip"
    source = root / name
    with TemporaryFile() as temp:
        if not source.exists():
            parts = [root / f"{name}.part{i:02}" for i in (6,8)]
            if not all(p.is_file() for p in parts):
                return
            # The central directory and every required member fit into these two segments.
            for index, part in zip((5,7), parts):
                temp.seek(index*27262976)
                temp.write(part.read_bytes())
            source = temp
        with ZipFile(source) as bundle:
            tables = []
            for name, checksum in SCHOOL_FILES.items():
                raw = bundle.read("corpus-work/packages/" + name + ".jsonl")
                if sha256(raw).hexdigest() != checksum:
                    raise ValueError("Повреждён сегмент School2022")
                rows = (json.loads(row) for row in raw.splitlines() if row.strip())
                tables.append({r["id"]:r["payload"] for r in rows
                               if r["id"].startswith("ru-school2022:recipe:")})
            return tables


def normalized_school(c, root):
    tables = school_records(root)
    if not tables:
        return False
    recipes, rows, variants, executions = tables
    if set(recipes) != set(c.school_variants):
        raise ValueError("Неполный комплект карт")
    stats = c.stats["School2022"]
    stats.update(cards=len(recipes), variants=len(variants), routes=len(executions),
                 edition="0.3.0", checksums=SCHOOL_FILES)
    groups = defaultdict(list)
    for route_id, route in executions.items():
        groups[route["selection_id"], route["output_mass_g"],
               tuple(i.get("selected") for i in route["unquantified_process_inputs"])].append(route_id)
    for ids in groups.values():
        route = executions[ids[0]]
        ref = route["card_id"]
        recipe = recipes[ref]
        variant = variants[route["source_variant_id"]]
        values = rows[variant["output_source_row_id"]]["values"]
        output = number(route["output_mass_g"])
        macros = [values[k]["value"] for k in ("energy_kcal","protein_g","fat_g","carbohydrate_g")]
        if not output or output != number(variant["basis"]["mass_g"]):
            macros = ()
        if ref in c.seed_ids:
            # Keep reviewed quantities and food mappings. The published process includes all choices.
            existing = c.cards[c.seed_ids[ref]]
            existing.setdefault("routes", []).extend(ids)
            existing["source_steps"] = recipe["process_text"]
            if output == number(existing["output"]):
                record_panel(existing, macros, "School2022", ref, route["source_variant_id"],
                             edition=stats["edition"])
            continue
        lines = []
        choices = []
        for x in route["ingredients"]:
            label = x["selected_choice"]
            item = c.line(label, number(x["recipe_input_mass_g"]), net=True,
                          gross=number(x["gross_purchase_mass_g"]), note=x["source_label"])
            item["opaque"] = bool(route["material_blockers"])
            lines.append(item)
            if label != x["source_label"]:
                choices.append(label)
        for process in route["unquantified_process_inputs"]:
            if process.get("selected"):
                choices.append(process["selected"])
                lines.append(dict(c.line(process["selected"], None, note=process["source_expression"]),
                                  opaque=True))
        suffix = re.sub(r".*\d", "", recipe["source_recipe_code"]).split("(")[0]
        role = {"г":"side", "к":"breakfast", "о":"breakfast", "с":"soup", "т":"breakfast",
                "з":"salad", "гн":"drink", "хн":"drink", "соус":"sauce"}.get(suffix, "main")
        desc = ([f"{output.normalize():f} г"] if output else ["Без указанного выхода"]) + choices
        if not lines:
            raise ValueError("Пустая закладка")
        card = c.add("School2022", ref, recipe["title"], role, lines, steps=recipe["process_text"],
                     macros=macros, output=output, variant=" · ".join(desc))
        card.setdefault("routes", []).extend(ids)
        stats["skipped"].pop(ref, None)
    return True


def companion_rows(sheet):
    stream = iter(sheet.values)
    headers = next(stream)
    for row in stream:
        if row and row[0]:
            yield dict(zip(headers,row))


def portions(raw, ref):
    """Expand explicit ingredient choices first, then read the same column on every line."""
    if ref == "USSR82-313":
        for part in raw.split(";")[:5]:
            if "Масса готовой" not in part:
                yield [part.strip().split(" г/500")[0]], 0, "На 500 г супа"
        return
    if ref in ("DOU25-31","DOU25-39"):
        fruits = ("Яблоки","Груши","Абрикосы","Сливы")
        juices = ("Сок томатный","Сок морковный","Сок яблочный","Сок абрикосовый","Сок виноградный")
        for label in fruits if ref=="DOU25-31" else juices:
            yield [label+" 80 г"],0,label
        return
    if ref == "DOU25-01":
        options = [raw.split(" ИЛИ ")]
    else:
        raw = re.sub(r"(клецки|Лапша): ", "",raw).replace("Варианты: ", "")
        raw = raw.replace("8 + 1 для отделки", "8; сахар для отделки 1")
        raw = raw.replace("Кабачки, морковь, лук, томат и растительное масло — нормы см. карту №41",
                          "Кабачки; морковь; лук; томат; растительное масло")
        raw = raw.replace("картофель и лук — по карте","картофель; лук")
        parts = re.split(r";\s*|, (?=[а-яА-ЯёЁ])",raw)
        options = []
        if ref == "DOU25-13":
            options.append(parts[:4])
            parts = parts[4:]
        for part in parts:
            if part.startswith(("готовая лапша ","готовое мясо ","отварное мясо ")) and ref in (
                    "DOU25-09","DOU25-44","DOU25-45"):
                continue
            if part.startswith("крупа 9/12 ("):
                options.append([label+" "+qty for qty, labels in re.findall(
                    r"(\d+/\d+) \(([^)]+)\)",part) for label in labels.split("/")])
            elif re.match(r".+ \d+ или .+ \d+",part):
                options.append(part.split(" или "))
            else:
                options.append([part])
    for selected in product(*options):
        parts = list(selected)
        paired = any(re.search(r"\d/~?\d",p) for p in parts)
        for col in range(2 if paired else 1):
            yield parts,col,("Колонка "+str(col+1) if paired else "")


def source_line(c, text, col):
    cleaned = re.sub(r"\s+\((?:OCR|ОСR)[^)]*\)$","",text.strip()).replace(" — "," ")
    if "1 шт., 40 г нетто" in cleaned:
        return c.line("Яйцо куриное", number(1), "pcs", note=text)
    m = re.fullmatch(r"(.+?)\s+(~?\d+(?:[.,]\d+)?(?:/~?\d+(?:[.,]\d+)?)?)(?: г)?(?: нетто)?", cleaned)
    if not m:
        return dict(c.line(cleaned.split(" —")[0],None,note=text),opaque=True)
    name, quantities = m.groups()
    pair = quantities.split("/")
    qty = number(pair[col if len(pair)>1 else 0].lstrip("~"))
    line = c.line(name,qty,net="нетто" in text,note=text)
    line["opaque"] = "/" in name or " или " in name
    return line


def master(c, root):
    path = root / BOOK
    if not path.is_file():
        return
    from openpyxl import load_workbook
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=BOOK_SHA:
        raise ValueError("Неизвестная редакция сборника")
    book = load_workbook(BytesIO(raw), read_only=True, data_only=True)
    try:
        steps = defaultdict(list)
        for x in companion_rows(book["v5_Instructions"]):
            steps[x["SourceRecipeID"]].append((int(x["StepNo"]),x["Instruction"]))
        c.instructions = {ref:"\n".join(s for _,s in sorted(parts) if s)
                          for ref,parts in steps.items()}
        c.outputs = {}
        for page in ("v13","v14","v15","v16","v17","v18","v20"):
            for x in companion_rows(book[page+"_BatchOutputs"]):
                if x.get("Unit")=="г" and str(x.get("Description","")).startswith("Выход готового блюда"):
                    c.outputs[x["SourceRecipeID"],x["Variant"]] = x["OutputValue"]
        c.master_rows = {r["SourceRecipeID"]:r for r in companion_rows(book["v5_Recipes"])}
    finally:
        book.close()


def supplemental(c):
    for ref, row in getattr(c,"master_rows",{}).items():
        if ref.startswith("MR5-"):
            continue  # Appendix 5 is already present in the complete MR-2019 bundle.
        source = {"SRC-USSR82":"СССР-1982","SRC-DOU25":"ДОУ-25","SRC-EKODIET":"ЭКОДИЕТ"}[row["SourceID"]]
        stats = c.stats[source]
        stats["master_sha256"] = BOOK_SHA
        if source=="СССР-1982" and ref not in stats["skipped"]:
            continue
        raw = row["RawIngredients"]
        if not raw or ref=="DOU25-37":
            stats["skipped"][ref] = "Нет перечня конкретных продуктов"
            continue
        if "…" in raw and ref!="USSR82-313":
            stats["skipped"][ref] = "Состав оборван в исходной таблице"
            continue
        for parts,col,variant in portions(raw,ref):
            lines = [source_line(c,t,col) for t in parts if t.strip()]
            output = str(row["Output/Yield"])
            if re.fullmatch(r"\d+/\d+",output):
                output = output.split("/")[col]
            if ref=="DOU25-55":
                output = None
            if len(lines)==1 and len(parts)==1 and lines[0]["qty"] and ref=="DOU25-01":
                variant += " · "+lines[0]["name"]
            name = row["RecipeName"]
            category = row["Category"] or "main"
            if ref in {"DOU25-17","DOU25-19","DOU25-33"}:
                category = "breakfast"
            if ref=="DOU25-14":
                category = "side"
            if ref=="DOU25-31":
                category = "dessert"
            if ref=="USSR82-313":
                name = name+" · "+lines[0]["name"]
                category = "side"
            c.add(source,ref,name,category,lines,steps=c.instructions.get(ref,""),
                  variant=variant,output=output,url=row["SourceURL"] or "",
                  batch=source=="СССР-1982" and ref!="USSR82-313")
            stats["skipped"].pop(ref,None)


def harvest(c, root):
    """Attach the original English directions to the local household copy only."""
    from shutil import which
    from subprocess import run

    pdf = root / "HarvestofRecipes.pdf"
    if not pdf.is_file() or not which("pdftotext"):
        return
    raw = pdf.read_bytes()
    if sha256(raw).hexdigest() != "36582eae02afef1fbb3e9b5ae3e1a2409c73bb84a60e8c40d53e486fad56169e":
        raise ValueError("Другая редакция FNS430")
    result = run(["pdftotext","-layout","-","-"],input=raw,capture_output=True,check=True,timeout=30)
    pages = result.stdout.decode().split("\f")
    for card in c.cards.values():
        for ref in [card["ref"]] + [item[1] for item in card["aliases"]]:
            if ref.startswith("FNS430:p"):
                n = int(ref[8:])
                page = pages[n+2]
                if "Directions" not in page or not page.strip().endswith(str(n+1)):
                    continue
                steps = page.split("Directions",1)[1].strip().rsplit("\n",1)[0].strip()
                card["source_steps" if card["steps"] else "steps"] = steps


def assemblies(ref, groups):
    """The Variant column also names components. Bind those to their own base column."""
    if ref == "USSR82-178":
        base = groups["single-fresh-cabbage"]
        yield "single-fresh-cabbage", base
        yield "alternative-sauerkraut", [r for r in base if not r["OriginalIngredient"].startswith(
            "Капуста свежая")] + groups["alternative-sauerkraut"]
        return
    if ref in {"USSR82-190","USSR82-191","USSR82-439"}:
        yield "+".join(groups), sum(groups.values(), [])
        return
    if ref in {"USSR82-506", "USSR82-517", "USSR82-548", "USSR82-668", "USSR82-671"}:
        for name, rows in groups.items():
            col, _, part = name.partition("-")
            if part not in ("raw","semi","industrial",""):
                continue
            components = [col+"-"+s for s in ("common","section-rule","garnish","sauce")
                          if col+"-"+s in groups]
            keys = [name]+components
            base = sum((groups[k] for k in keys),[])
            yield "+".join(keys),base
            for extra in groups.get(col+"-optional-mushroom",[]):
                yield "+".join(keys)+"+"+extra["OriginalIngredient"],base+[dict(extra,Optional="NO")]
        return
    if ref == "USSR82-1085":
        for name,rows in groups.items():
            if name != "base":
                yield "base+"+name,groups["base"]+rows
        return
    # In 410 and 415 each row set repeats the concentrate and water in full.
    if ref in {"USSR82-410","USSR82-415"}:
        yield from groups.items()
        return
    options = [k for k in groups if k.startswith("optional")]
    for name,rows in groups.items():
        if name in options or name.startswith("service"):
            continue
        if any(name.startswith(k+"-") for k in groups):
            continue
        extras = [k for k in groups if k.startswith(name+"-") or k.startswith("service")]
        service = [name+"-service"] if name+"-service" in extras else []
        extra_options = [k for k in extras if k not in service]
        for extra in extra_options or [None]:
            keys = [name]+([extra] if extra else [])+service
            yield "+".join(keys),sum((groups[k] for k in keys+options),[])


def process(reference, route_id, grams, csv_routes):
    from app.services.family_week import Problem

    from decimal import localcontext

    route = (reference.routes if reference else csv_routes).get(route_id)
    factor = number(route["yield_factor"]) if route else None
    if not factor or factor <= 0:
        raise Problem("Технология недоступна.")
    with localcontext() as ctx:
        ctx.prec = max(ctx.prec, len(grams.as_tuple().digits) + len(factor.as_tuple().digits))
        output = grams * factor
    if not reference:
        return dict(output=output, retained=[])
    modes = route["available_nutrient_modes"]
    result = dict(output=output, notes=route.get("notes"), retained=[])
    if "output_reference" in modes and route.get("output_fdc_id"):
        profile = reference.profile(route["output_fdc_id"])
        result["macros"] = [number(profile[k]["value"])*output/100 if k in profile else None
                            for k in ("208","203","204","205")]
    if "retention" in modes and route.get("raw_fdc_id") and route.get("retention_code"):
        raw = reference.profile(route["raw_fdc_id"])
        edible = grams
        if route["input_basis"] == "AP":
            if not number(route["cold"]):
                return result
            edible *= number(route["cold"])
        elif route["input_basis"] not in ("EP","PREPARED","USDA_RAW_CUT"):
            return result
        for code,(name,factor) in reference.factors(route["retention_code"]).items():
            if code in raw:
                amount = number(raw[code]["value"])*edible*number(factor)/100
                result["retained"].append([name,amount,raw[code]["unit"]])
    return result


def retained_meals(c, index, sources):
    """Quantities in the retained excerpts, including alternatives and issue weights."""
    from decimal import Decimal as D
    from fractions import Fraction

    urls = {r["source_id"]:r["source_url"] for r in index if r["cohort"]=="RECIPE_ASSEMBLY_R3_review"}
    def add(ref,title,role,lines,**kwargs):
        c.add("R3",ref,title,role,lines,url=urls[ref],**kwargs)

    labels = {
        1: ("Брокколи свежая","Заправка майонезная","Сахар-песок","Уксус столовый дистиллированный",
            "Молоко сухое обезжиренное","Вода питьевая","Изюм","Орехи грецкие очищенные","Лук репчатый"),
        4: ("Молоко сухое обезжиренное","Вода питьевая","Батат консервированный в сиропе","Соль",
            "Масло сливочное","Сахар коричневый","Корица молотая","Орех мускатный молотый","Кулинарный спрей"),
        5: ("Томаты консервированные без жидкости","Лук репчатый","Халапеньо консервированный",
            "Соль","Сахар-песок"),
    }
    def grams(m):
        q = sum(Fraction(x) for x in m[0].split("-"))
        return D(q.numerator)/D(q.denominator)*D("453.59237" if m[1]=="lbs" else "28.349523125")
    # AFRS M 504 00, Sweet Potatoes Southern Style and O 007 01. Issue is AP.
    weights = {
        1: ("13-1/2 lbs","4 lbs","1-3/4 lbs","4-1/8 oz","1/4 oz","4-1/8 oz","4-3/4 lbs","2-1/8 lbs","11-1/4 oz"),
        4: ("3-5/8 oz","4-1/2 lbs","31-1/8 lbs","1-1/4 oz","6 oz","8-1/2 oz","1/2 oz","1/4 oz","2 oz"),
        5: ("7-1/8 lbs","8-1/2 oz","4-3/4 oz","1-1/2 oz","7/8 oz"),
    }
    issue = {(1,0):"22-1/8 lbs",(1,8):"12-1/2 oz",(5,1):"9-3/8 oz"}
    methods = {
        1: "Разобрать брокколи на соцветия, нарезать стебли. Восстановить молоко, смешать с заправкой, "
           "уксусом и сахаром. Перемешать с остальными ингредиентами. Охладить до 5 °C или ниже.",
        4: "Восстановить молоко, взбить с бататом. Вмешать масло, соль, сахар и выбранные пряности. "
           "Выложить в смазанные формы, накрыть. Запекать с конвекцией при 325 °F около 30 минут. "
           "Внутри требуется не менее 145 °F в течение 15 секунд.",
        5: "Смешать нарезанные овощи, посолить и добавить сахар. Накрыть. Охладить минимум час при 5 °C или ниже.",
    }
    for n,names in labels.items():
        lines = []
        for i,(label,weight) in enumerate(zip(names,weights[n],strict=True)):
            gross = issue.get((n,i))
            line = c.line(label,grams(weight.split()),net=True,note=weight,form="",
                          gross=grams(gross.split()) if gross else None)
            line["opaque"] = True
            lines.append(line)
        title,role,macros = {1:("Салат из брокколи","salad",(266,4,15,33)),
                             4:("Батат с молоком и пряностями","side",(156,2,2,33)),
                             5:("Томатная сальса с халапеньо","sauce",(13,1,0,3))}[n]
        ref = f"R3-{n:02}"
        add(ref,title,role,lines,base=100,macros=macros,steps=methods[n])
        if n in (1,4):
            keep = [line for j,line in enumerate(lines) if j not in ({7} if n==1 else {6,7})]
            add(ref,title,role,keep,base=100,steps=methods[n],
                variant="Без орехов" if n==1 else "Без пряностей")

    for food,oz,water in (("Фасоль стручковая сушёная прессованная",47,"4.5"),
                          ("Горох зелёный сушёный прессованный",114,"6"),
                          ("Овощи сушёные прессованные",72,"6.75")):
        lines = [dict(c.line(food,D(oz)*D("28.349523125")),opaque=True),
                 c.line("Вода питьевая",D(water)*D("3785.411784"),"ml",note="Примерно, галлоны США"),
                 c.line("Соль",15,"ml",note="1 ст. л.")]
        for fat in ("","Масло сливочное","Маргарин"):
            extra = [c.line(fat,D("453.59237"))] if fat else []
            add("R3-03",food,"side",lines+extra,batch=True,variant=fat or "Без жира",
                steps="Воду довести до кипения, посолить. Восстановить овощи по инструкции на упаковке. "
                      "Слить воду. Для заправки оставить три чашки отвара и смешать с выбранным жиром."
                      if fat else "Воду довести до кипения, посолить. Восстановить овощи по инструкции на упаковке и слить воду.")
    for oil in ("Масло рапсовое","Масло оливковое","Масло растительное"):
        add("R3-10","Запечённые сезонные овощи","side",[
            dict(c.line("Смесь сезонных овощей",1920,"ml",note="8 чашек"),opaque=True),
            c.line(oil,30,"ml"), c.line("Чеснок · зубчик",4,"pcs")],batch=True,variant=oil)
    pdf = sources/"S-0001-38-Sweet_Potato-Schools_Adults.pdf" if sources else None
    try:
        local = pdf and pdf.is_file() and sha256(pdf.read_bytes()).hexdigest()==(
            "9ca2c7ab2af2afcadfccb097abf4dc2138823569b3927998f2a0d2989ba19d46")
    except OSError:
        local = False
        c.stats["SDSU"]["skipped"]["PDF"] = "Нет доступа к локальному файлу"
    for oil in ("Масло рапсовое","Масло оливковое"):
        add("R3-11","Батат, запечённый дольками","side",[
            c.line("Батат средний",4,"pcs"), c.line(oil,30,"ml"),
            dict(c.line("Растительное масло в спрее",None,"ml"),opaque=True)],
            base=6 if local else 1,batch=not local,variant=oil,
            macros=(110,1,"4.5","0.015") if local else (),
            steps="Вымыть, нарезать полосками, перемешать с маслом. Смазать противень спреем. "
                  "Выложить в один слой. Выпекать при 475 °F 40 минут, перевернув в середине. "
                  "В исходнике углеводы указаны как 15 мг на порцию. Возможна ошибка единицы." if local else "")
    if local:
        c.add("SDSU","S-0001-38:mashed","Пюре из батата с тимьяном","side",[
            c.line("Батат средний",4,"pcs"), c.line("Тимьян",D("3.75"),"ml"),
            c.line("Соль",D("1.25"),"ml"), c.line("Перец",D("1.25"),"ml")],
            base=4,macros=(113,2,0,26),url=urls["R3-11"],
            steps="Вымыть, очистить и нарезать ломтиками. Залить водой, довести до кипения. "
                  "Варить 20–25 минут до мягкости, слить воду. Размять, добавить тимьян, соль и перец.")
    for vinegar in ("Уксус белый","Уксус бальзамический","Уксус красный винный"):
        add("R3-12","Салат из огурцов и помидоров","salad",[
            c.line("Огурец",10,"pcs"), c.line("Помидор",10,"pcs"), c.line("Лук репчатый",4,"pcs"),
            dict(c.line(vinegar,None,"ml"),opaque=True)],batch=True,variant=vinegar)


def original_cards(c, root, index):
    """Attach the private cards to existing versions. Only the pinned bytes are read."""
    from shutil import which
    from subprocess import run, SubprocessError
    from urllib.parse import unquote, urlsplit

    if not root or not which("pdftotext"):
        return
    hashes = {x["source_id"]:x["audited_pdf_sha256"] for x in index if x["cohort"]=="PR4_historical"}
    hashes["R1-13"] = "1addee28e832c877edcf92b87918694aa5c2beec0d2f04df490f9340c63294d6"
    for card in list(c.cards.values()):
        ref = card["ref"]
        if ref not in hashes or card["steps"]:
            continue
        name = unquote(urlsplit(card["url"]).path).split("/")[-1]
        if not name.lower().endswith(".pdf"):
            continue
        try:
            path = root/name
            if not path.is_file():
                continue
            raw = path.read_bytes()
            if sha256(raw).hexdigest()!=hashes[ref]:
                raise ValueError("Другая редакция")
            body = run(["pdftotext","-raw","-","-"],input=raw,capture_output=True,check=True,
                       timeout=15).stdout.decode().strip()
        except (OSError,ValueError,SubprocessError) as exc:
            c.stats[card["source"]]["skipped"][ref+" · PDF"] = type(exc).__name__
            continue
        if not body:
            continue
        panel = " ".join(body.split())
        measures = []
        for field in ("Calories","Protein","Total Fat","(?:Total )?Carbohydrates?"):
            found = re.search(r"\b"+field+r"\s*:?\s*(\d+(?:\.\d+)?)\s*(mg|g)?",panel,re.I)
            value = number(found[1]) if found else None
            if found and (found[2] or "").lower()=="mg":
                value /= 1000
            measures.append(value)
        card["pdf_sha256"] = hashes[ref]
        card["steps"] = body.replace("\f","\n")
        record_panel(card, measures, card["source"], ref, card["variant"],
                     card["url"], edition=hashes[ref])
