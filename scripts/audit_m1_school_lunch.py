"""Сверка School2022 для M1, только чтение закреплённого архива v0.3."""

import argparse
import io
import json
import re
import subprocess
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from scripts import foodos_source_agreement as agreement

DATA = Path(__file__).resolve().parents[1] / "data/curation"
PINS = {
    "school2022-prepared-nutrition-v1/source-and-parent-pins.json": "12ad0263e508611c35ca77d3381c070798ed5fdfa789aee32a149bf366662cfc",
    "school2022-prepared-nutrition-v1/portion-rows.txt": "7238f94b51ef0781098beecb8a5a412a97a680808ae1c8464e20e7b81f8bcfcc",
    "r3c-post-r3b-catalogue-gate/frozen-batch.json": "ff3819d90f5927da6ef4e20b14aacc4dc2b943fb2f5ecc3a84e1b8c35e668208",
}
CORPUS = "c0d90020798b2998e841328b9081f06f8197efda084b852aa8457fd41a5ce8ea"
PREFIX = "corpus-work/packages/school2022/"
SCHOOL = "ru-school2022:recipe:"
TARGET = "54-21м"
TABLES = ((206, 212), (220, 225), (234, 239), (247, 253))


def _require(condition, label):
    if not condition:
        raise ValueError(f"Не совпадает источник или область сверки: {label}")


def _digest(obj):
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(raw.encode()).hexdigest()


def _verify_card(pages, first, pin):
    end = pin["card_end_page"]
    span = [
        line
        for p in range(first - 1, end)
        for line in pages[p].splitlines()[
            : pin["card_end_line"] if p == end - 1 else None
        ]
    ]
    raw = "\n".join(span[pin["identifier_line"] - 2 :]) + "\n"
    _require(
        sha256(raw.encode()).hexdigest() == pin["source_card_sha256"],
        pin["recipe_code"],
    )


def _inputs(card, source, published, rows):
    key = card["source_recipe_id"]
    _require(_digest(source) == card["source_card_canonical_json_sha256"], key)
    process = source["payload"]["process_text"].encode()
    _require(
        sha256(process).hexdigest() == card["source_process_text_sha256"], "технология"
    )
    entries = [
        x
        for x in published
        if x["payload"]["recipe_id"] == key
        and x["payload"]["table"] == "mass_macronutrients"
    ]
    _require(
        len(entries) == len(card["ingredients"]) + 1
        and _digest(entries[-1]) == card["source_output_row_canonical_json_sha256"],
        "выход",
    )
    for pos, (entry, tied, row) in enumerate(
        zip(entries[:-1], card["ingredients"], rows, strict=True), 1
    ):
        ingredient = entry["payload"]
        _require(
            entry["id"] == f"{key}:row:{pos}"
            and ingredient["source_label"] == tied["source_label"],
            "строка",
        )
        for field in ("gross", "net"):
            amount = ingredient["quantities"][field + "_mass_g"]
            _require(
                amount["resolved_unit"] == "g"
                and Decimal(amount["resolved_quantity"]) == Decimal(tied[field + "_g"]),
                field,
            )
        _require(
            row["projection_v1_index"] == pos
            and row["product"] == tied["food_code"]
            and Decimal(row["net_g"]) == Decimal(tied["net_g"]),
            "вход DC4",
        )
    return len(rows)


def _lunches(pages, cards):
    # On p.224 one lunch lacks the heading. Use the two explicit subtotal rows.
    for start, end in TABLES:
        span = "\n".join(pages[start - 1 : end])
        blocks = re.findall(
            r"Итого за Завтрак[^\n]*\n(.*?)Итого за Обед", span, re.DOTALL
        )
        _require(
            len(blocks)
            == span.count("Итого за Завтрак")
            == span.count("Итого за Обед")
            == 12,
            start,
        )
        for day, block in enumerate(blocks, 1):
            codes = re.findall(r"^\s*(54-[\w.-]+)(?=\s)", block, re.MULTILINE)
            _require(codes and len(codes) == block.count("54-"), (start, day))
            yield [key for key in codes if key in cards]


def _observations(items, pages, output):
    """Report differences, never fill or overwrite a declared field."""

    hits = [
        x
        for x in items
        if x["payload"].get("source_recipe_id") == SCHOOL + TARGET
        and x["payload"]["meal"] == "Обед"
    ]
    _require(
        [(x["locator"]["pdf_page"], x["payload"]["menu_table"]) for x in hits]
        == [(222, "6"), (236, "11")],
        "меню",
    )
    menus = []
    for hit in hits:
        context = hit["payload"]
        _require(context["day"] == "Суббота, 1 неделя", "день")
        foods = [
            x["payload"]["raw_cells"]
            for x in items
            if x["payload"]["role"] == "food"
            and all(
                x["payload"][k] == context[k] for k in ("meal", "day", "menu_table")
            )
        ]
        _require(len(foods) == 8 and context["raw_cells"] in foods, "контекст")
        page = pages[hit["locator"]["pdf_page"] - 1]
        block = (
            page.partition(context["day"])[2]
            .partition("Итого за Завтрак")[2]
            .partition("Итого за Обед")[0]
        )
        _require(
            re.findall(r"^\s*(54-[\w.-]+)(?=\s)", block, re.MULTILINE)
            == [r[0] for r in foods if r[0].startswith("54-")],
            "порядок блюд",
        )
        for cells in foods:
            # The soup name spans two lines. Compare each numbered row by code
            # and ordered numeric fields, ignoring line wraps in the label.
            if cells[0].startswith("54-"):
                segment = re.split(
                    r"(?m)^\s*(?:54-|Пром\.)", block.split(cells[0] + " ", 1)[-1]
                )[0]
                _require(
                    re.findall(r"(?<!\S)\d+(?:,\d+)?(?!\S)", segment) == cells[2:]
                    and block.count(cells[0] + " ") == 1,
                    "порция в PDF",
                )
        menus.append(foods)
    _require(menus[0] == menus[1], "повтор обеда")
    fields = ("net_mass_g", "protein_g", "fat_g", "carbohydrate_g", "energy_kcal")
    original = [output["values"][field]["raw"] for field in fields]
    menu = hits[0]["payload"]["raw_cells"][2:]
    base, served = (
        [Fraction(x.replace(",", ".")) for x in line] for line in (original, menu)
    )
    factor = served[0] / base[0]
    return {
        "card_fields_g_p_f_c_kcal": original,
        "menu_to_card_mass_ratio": str(factor),
        "scaled_fat_g_exact": str(base[2] * factor),
        "pdf_pages": [222, 236],
        "distinct_menus": 1,
        "menu_fields_g_p_f_c_kcal": hits[0]["payload"]["raw_cells"][2:],
        "numbered_components": [r[0] for r in menus[0] if r[0].startswith("54-")],
    }


def report(archive):
    _require(archive.is_file() and archive.stat().st_size == 206692075, "v0.3")
    raw = archive.read_bytes()
    _require(sha256(raw).hexdigest() == CORPUS, "v0.3")
    with ZipFile(io.BytesIO(raw)) as z:
        pdf = z.read(PREFIX + "raw/source.pdf")

        def records(name):
            return list(
                map(
                    json.loads,
                    z.read(PREFIX + "normalized/" + name + ".jsonl").splitlines(),
                )
            )

        recipes = {r["id"]: r for r in records("recipes")}
        published = records("published_rows")
        menus = records("menu_items")
    inputs = {}
    for name, pin in PINS.items():
        content = (DATA / name).read_bytes()
        _require(sha256(content).hexdigest() == pin, name)
        inputs[Path(name).name] = content
    pins = json.loads(inputs["source-and-parent-pins.json"])
    edition = sha256(pdf).hexdigest()
    _require(edition == pins["document_sha256"], "PDF")
    pages = (
        subprocess.run(
            ["pdftotext", "-layout", "-", "-"],
            input=pdf,
            check=True,
            stdout=subprocess.PIPE,
            timeout=60,
        )
        .stdout.decode()
        .split("\f")
    )
    cards = pins["cards"]
    starts = dict(
        line.split("|")[:2] for line in inputs["portion-rows.txt"].decode().splitlines()
    )
    rows = defaultdict(list)
    for row in agreement.report()["rows"]:
        if row["source"].startswith(SCHOOL):
            key = row["source"].removeprefix(SCHOOL)
            _require(
                row["edition"] == edition
                and row["recipe"] == cards[key]["recipe_code"],
                key,
            )
            rows[key].append(row)
    _require(starts.keys() == cards.keys() == rows.keys(), "DC4")
    for key, pin in cards.items():
        _verify_card(pages, int(starts[key]), pin)
    counts = {}
    for card in json.loads(inputs["frozen-batch.json"])["selected"]:
        source = card["source_recipe_id"]
        key = source.removeprefix(SCHOOL)
        counts[key] = _inputs(card, recipes[source], published, rows[key])
    meals = list(_lunches(pages, cards))
    hits = Counter(key for meal in meals for key in meal)
    _require(hits[TARGET] == 2, "54-21м")
    (output,) = (
        x["payload"]
        for x in published
        if x["payload"]["recipe_id"] == SCHOOL + TARGET
        and x["payload"]["role"] == "output"
        and x["payload"]["table"] == "mass_macronutrients"
    )
    return {
        "document_sha256": edition,
        "cards": len(cards),
        "r3c_inputs": counts,
        "lunches": len(meals),
        "matches": [
            {
                "key": k,
                "version": rows[k][0]["portion_inventory_version"],
                "occurrences": hits[k],
                "direct_beef": any(
                    x["product"] == "BEEF_CATEGORY_1_RAW" for x in rows[k]
                ),
            }
            for k in sorted(hits)
        ],
        "target": _observations(menus, pages, output),
        "may_assign": False,
        "may_publish": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    print(json.dumps(report(parser.parse_args().corpus), ensure_ascii=False, indent=2))
