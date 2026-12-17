"""Сверка порций DC4 и масс по картам. Только для оператора на отдельной копии."""

import argparse
import hashlib
import json
from collections import defaultdict
from decimal import Decimal as D
from decimal import localcontext
from math import prod
from pathlib import Path

from scripts.foodos_batch_declared_macros import audit

from app.domain.food_composition import calculation_context
from app.services.declared_macros import PACKAGE

SCHOOL = "c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d"
FILES = {
    "published_rows": "418080cfe4a2d97308c62a67a8b1394ab7aab2b3c7e8297a015c61037b1429ba",
    "intermediate_masses": "ca39708c3bf1b2cea444946d0cedf190de2cb52f19d056493d1de20f676e41ba",
    "source_retention_assumptions": "b01c99b734e7539c2637f64e2c48e39c16a8772b6739fecf2904561c72747c2e",
}
MR = "ee0aad55080ba09294625af57800172862a53293518f7869e1b974ed7e9ab0b7"
MR_PATH = (
    PACKAGE.parents[1] / "seed/ru_normative_recipe_corpus/mr_2_4_0162_19.bundle.json"
)


def _read(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Другая редакция {path.name}.")
    return data


def _school(package):
    _read(package / "raw/source.pdf", SCHOOL)
    by_source = defaultdict(list)
    losses = {}
    for name, sha in FILES.items():
        data = _read(package / "normalized" / f"{name}.jsonl", sha)
        for line in data.splitlines():
            row = json.loads(line)
            p = row["payload"]
            if name == "source_retention_assumptions":
                losses[p["nutrient"]] = p["published_loss_percent"]
            else:
                by_source[p["recipe_id"]].append(row)
    return by_source, losses


def _change(kind, start, end):
    return {
        "kind": kind,
        "start_g": start,
        "end_g": end,
        "difference_g": start - end,
        "difference_pct_of_start": ((start - end) * 100 / start).quantize(D("0.01")),
    }


def _school_card(portion, rows, quantities):
    prep, stages, parts, micro = [], [], [], []
    unsigned = portion["source"] == "ru-school2022:recipe:54-1т"
    for row in rows:
        p = row["payload"]
        ref = {"row_id": row["id"], "pdf_page": row["locator"]["pdf_page"]}
        if "table" not in p:
            if not p["values"]:  # duplicate heading without a mass in 54-2р
                continue
            mass = prod(map(D, p["values"]))
            if p["raw"].startswith("Масса полуфабриката:"):
                change = _change("SEMI_TO_OUTPUT", mass, portion["output_g"])
                stages.append(dict(**ref, expression=p["raw"], **change))
            else:
                parts.append(dict(**ref, label=p["raw"], mass_g=mass))
        elif p["role"] == "output" or (unsigned and not p["source_label"]):
            if p["table"] == "micronutrients":
                micro.append(
                    dict(
                        **ref,
                        cells={
                            key: {
                                "lexeme": v["raw"],
                                "unit": p["units"][key],
                                "status": "UNLABELLED_TOTAL"
                                if unsigned
                                else v["state"],
                            }
                            for key, v in p["values"].items()
                        },
                    )
                )
        elif p["table"] == "mass_macronutrients":
            gross, net = (
                D(p["quantities"][key]["resolved_quantity"])
                for key in ("gross_mass_g", "net_mass_g")
            )
            prep.append(
                dict(
                    **ref,
                    label=p["source_label"],
                    **_change("GROSS_TO_NET", gross, net),
                )
            )
    # Source order is not ingredient identity. Do not assign by index or equal mass.
    if sorted(x["end_g"] for x in prep) != sorted(quantities):
        raise ValueError("Разные наборы масс нетто.")
    if parts and sum(x["mass_g"] for x in parts) != portion["output_g"]:
        raise ValueError("Сумма частей отличается от выхода.")
    for part in parts:
        if part["label"].startswith("Масса мясной части"):
            [beef] = [x for x in prep if x["label"] == "говядина 1 категории"]
            part["comparison"] = _change(
                "BEEF_TO_FINISHED_PART", beef["end_g"], part["mass_g"]
            )
    [table] = micro
    return {
        "preparation": prep,
        "stages": stages,
        "finished_parts": parts,
        "source_micro": table,
        "assumptions": "SCHOOL_1_5_ALREADY_INCLUDED",
    }


def _number(text):
    return D(text.replace(",", "."))


def _mr_card(portion, card, quantities):
    raw = card["raw_card_text"]
    if hashlib.sha256(raw.encode()).hexdigest() != portion["card_sha"]:
        raise ValueError("Изменилась карта приложения 5.")
    code = card["source_card_code"]
    # Last printed portion for 12+, or the only portion in 4.1.
    output, *values = raw.splitlines()[-13:]
    if _number(output) != portion["output_g"]:
        raise ValueError("Другая порция МР.")
    branch = any(f["hold"] == "BRANCH_UNRESOLVED" for f in portion["fields"])
    cells = {}
    for name, value in zip(
        ("B1", "C", "A", "E", "Ca", "Mg", "P", "Fe"), values[4:], strict=True
    ):
        status = "printed"
        if branch:
            status = "BRANCH_UNRESOLVED"
        elif (code, name) in {("6.9", "Ca"), ("6.19", "P")}:
            status = "SOURCE_SERIES_CONFLICT"
        elif value == "о, 3":
            status = "MALFORMED"
        elif _number(value) == 0:
            status = "ZERO_REVIEW"
        elif name == "A" and code == "4.1":
            status = "UNIT_REVIEW"
        cells[name] = {"lexeme": value, "unit": "mg", "status": status}

    text = raw.split("12 лет и старше\n")[1].split("\nТехнология приготовления:")[0]
    lines = text.strip().splitlines()
    # Remove the output row. The egg card expresses output as a count.
    rows = [(lines[i], _number(lines[i + 3])) for i in range(0, len(lines) - 4, 4)]
    stages = []
    if rows[-1][0] == "Масса полуфабриката":
        stages.append(_change("SEMI_TO_OUTPUT", rows.pop()[1], portion["output_g"]))
    # The ragout lists two alternatives at the same mass, followed by boiled meat.
    if code in {"2.11", "2.14", "2.15"}:
        if code == "2.11":
            rows.pop(1)
        stages.insert(0, _change("MEAT_TO_BOILED", rows[0][1], rows.pop(1)[1]))
    if [mass for _, mass in rows] != quantities:
        raise ValueError("Не совпадают строки приложения 5.")
    return {"preparation": None, "stages": stages, "source_micro": {"cells": cells}}


def _other(portion):
    if portion["source"] == "303_VARIANT_III":
        return {
            "preparation": [_change("GROSS_TO_NET", D(155), D(107))],
            "stages": [_change("NET_TO_SERVED", D(107), portion["output_g"])],
        }
    if portion["recipe_code"] == "SAD28_SANDWICH_CHEESE_20_10":
        return {
            "preparation": [
                dict(label="хлеб", **_change("GROSS_TO_NET", D(20), D(20))),
                dict(label="сыр", **_change("GROSS_TO_NET", D(11), D(10))),
            ],
            "stages": [],
        }
    raise ValueError("Нет сверки для этой карты.")


def report(database, school):
    school_rows, losses = _school(school)
    bundle = json.loads(_read(MR_PATH, MR))
    cards = {
        c["raw_card_sha256"]: c
        for c in bundle["cards"]
        if c["source_section_code"] == "APPENDIX_5"
    }
    base = audit(database)
    recipes = {}
    with localcontext(calculation_context()):
        for code, recipe in base["recipes"].items():
            if recipe["status"] != "CHECKED":
                recipes[code] = {"status": recipe["status"]}
                continue
            p = recipe["declared"]
            if any(x["unit"] != "g" for x in recipe["inputs"]):
                raise ValueError("Ожидались массы в граммах.")
            quantities = [x["net_g"] for x in recipe["inputs"]]
            if p["edition"] == SCHOOL:
                evidence = _school_card(p, school_rows[p["source"]], quantities)
            elif p["card_sha"] in cards:
                evidence = _mr_card(p, cards[p["card_sha"]], quantities)
            else:
                evidence = _other(p)
            recipes[code] = dict(
                status="SOURCE_REVIEW_ONLY",
                declared=p,
                **evidence,
                recorded_inputs_minus_output_g=sum(quantities) - p["output_g"],
                evaporation_g=None,
                nutrient_retention=None,
            )
    return {
        "package": base["package"],
        "school_files": FILES,
        "mr_bundle": MR,
        "school_1_5": {"pdf_page": 4, "loss_pct": losses, "do_not_reapply": True},
        "recipes": recipes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--school", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = report(args.database, args.school)
    except (OSError, ValueError, ArithmeticError):
        parser.error("Проверьте копию DC4, редакцию School2022 и карты МР.")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, default=str))


if __name__ == "__main__":
    main()
