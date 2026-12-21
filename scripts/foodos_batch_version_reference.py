"""Справочные данные для текущих проверенных версий на отдельной копии DC4."""

import argparse
import json
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path

from scripts import foodos_source_agreement as agreement
from scripts.foodos_batch_declared_macros import audit
from scripts.foodos_preparation_reference import report as preparation

# Дозировки крупы в граммах на кг каши конкретной консистенции, табл. 4.
# Ссылки, границы применимости и отрицательные решения в dc4-version-reference.md.
CEREALS = {
    "54-1к": ("CORN_GROATS", 200, "COVERED"),
    "54-2к": ("CORN_GROATS", 285, "COVERED"),
    "54-6к": ("MILLET_GROATS", 250, "COVERED"),
    "54-9к": ("OAT_GROATS", 250, "COVERED"),
    "54-13к": ("WHEAT_GROATS", 250, "NO_SEPARATE_STEP"),
    "54-16к": (None, None, "COVERED"),
    "54-20к": ("BUCKWHEAT", None, "COVERED"),
    "54-23к": ("WHEAT_GROATS", 200, "COVERED_WATER_BATH"),
    "54-24к": ("MILLET_GROATS", 200, "COVERED_WATER_BATH"),
    "54-25.1к": ("RICE_GROATS", 154, "COVERED_WATER_BATH"),
}
FIBRE_ZERO = {
    "SUGAR": ("746784", "GRANULATED_PLAIN", ["SR28_19335", "NO_WHITE_SUGAR_50"]),
    "CHICKEN_BREAST": (
        "2646170",
        "RAW_SKINLESS_BONELESS_UNADULTERATED",
        ["FAO_AP810E", "NO_CHICKEN_FILLET_50"],
    ),
}
FIBRE_HOLDS = {
    "POTATO": "GOLD_PEELED_NOT_VERIFIED",
    "CABBAGE_GREEN": "GREEN_CABBAGE_FORM_UNRESOLVED",
    "OATS_ROLLED": "SR28_08120_10.1_VS_NO_05003_12",
    "GREEN_PEAS_CANNED": "DRAINED_AND_RINSED_NOT_VERIFIED",
}


def _fibre(line, inputs):
    """Отдельный результат для сырья. Отсутствие профиля не равно пропуску внутри него."""
    profile = line["current"]
    if not profile:
        return {"status": "NO_CURRENT_PROFILE"}
    if profile["per_basis"]["fiber_g"] is not None:
        return {"status": "ALREADY_PRESENT"}
    food = line["food"]
    if food not in FIBRE_ZERO:
        return {"status": "HELD", "reason": FIBRE_HOLDS.get(food, "NO_EVIDENCE")}
    fdc, form, sources = FIBRE_ZERO[food]
    if (
        profile["source"],
        profile["type"],
        profile["version"],
        profile["source_id"],
        profile["basis_g"],
    ) != ("USDA_FDC", "Foundation", "2026-04-30", fdc, 100):
        return {"status": "HELD", "reason": "PROFILE_MISMATCH"}
    existing = [
        (x["source_id"], amount)
        for x in inputs
        if x["position"] == line["position"]
        and x["food"] == food
        and x["mass_g"] == line["net_g"]
        for code, unit, amount in x["amounts"]
        if code == "FIBER_TOTAL_DIETARY" and unit == "g" and amount is not None
    ]
    if any(v != 0 for _, v in existing):
        return {"status": "HELD", "reason": "INPUT_CONFLICT"}
    return {
        "corroborating_input_ids": [src for src, _ in existing],
        "status": "LOGICAL_ZERO",
        "condition": form,
        "sources": sources,
        "fdc": fdc,
        "release": profile["version"],
        "g_per_100g": "0",
        "raw_contribution_g": "0",
    }


def _tomato(card, declared, grams):
    if (card["card_sha"], card["version"]) != (
        declared["card_sha"],
        declared["version_number"],
    ):
        raise ValueError("Не совпадает редакция карты МР")
    (row,) = [
        r
        for r in card["rows"]
        if r["item"].startswith("Помидоры") and F(r["net_g"]) == grams
    ]
    options = []
    for a in row["alternatives"]:
        if a["condition"] not in ("грунтовые", "парниковые неочищенные"):
            raise ValueError("Неизвестный вариант подготовки")
        field = a["condition"] == "грунтовые"
        result = agreement._compare(
            "TOMATO_PREPARED_PCT",
            {"SU_T32": 100 - a["reference_pct"], "US_FBG_DICED": 87},
            "SU_T32",
            "FIELD_TRIMMED_DICED" if field else "GREENHOUSE_UNPEELED_DICED",
        )
        result["printed_row"] = row["printed_row"]
        if result["accepted_reference"] is not None:
            result["reference_gross_g"] = str(
                100 * grams / F(result["accepted_reference"])
            )
        options.append(result)
    return options


def _porridge(declared, lines):
    food, rate, step = CEREALS[declared["source"].split(":")[-1]]
    total = sum(F(x["net_g"]) for x in lines)
    output = F(declared["output_g"])
    if output != 200 or total <= output:
        raise ValueError("Не совпадает основа выхода каши")
    if rate is not None:
        (line,) = [x for x in lines if x["product"] == food]
        result = agreement._compare(
            "GROATS_G_PER_PORTION",
            {"SCHOOL": F(line["net_g"]), "RU_T4": output * rate / 1000},
            "SCHOOL",
            declared["source"],
        )
        line["comparisons"].append(result)
    return {
        "input_g": str(total),
        "output_g": str(output),
        "card_difference_g": str(total - output),
        "card_difference_pct": str(100 * (total - output) / total),
        "evaporation_step": step,
        "evaporated_water_g": None,
        "grain_norm_g_per_kg": rate,
        "grain_status": result["status"] if rate is not None else "NO_MATCHING_NORM",
    }


def _matches(code, recipe, expected, package):
    if recipe.get("status") != "CHECKED":
        return False
    p = recipe["declared"]
    if not (
        p["package_sha"] == package
        and p["recipe_version_id"] == recipe["version_id"]
        and p["recipe_code"] == code
        and p["version_number"] == recipe["version"]
        and len(recipe["inputs"]) == len(expected)
    ):
        return False
    for pos, (line, ref) in enumerate(zip(recipe["inputs"], expected, strict=True), 1):
        if not (
            p["source"] == ref["source"]
            and p["edition"] == ref["edition"]
            and recipe["version"] == ref["portion_inventory_version"]
            and pos == line["position"] == ref["projection_v1_index"]
            and line["unit"] == "g"
            and line["food"] == ref["product"]
            and F(line["net_g"]) == F(ref["net_g"])
        ):
            return False
    return True


def _other_cards(code, p, lines, prep):
    # Не переносим состав, класс яйца или выход мякоти из другой карты.
    if code == "HARD_BOILED_EGG":
        (egg,) = lines
        egg["comparisons"].append(
            agreement._compare(
                "NET_EGG_G_PER_ONE_EGG",
                {"MR_4_1": F(egg["net_g"]), "SPB_213": 40},
                "MR_4_1",
                "NET_INPUT_NOT_SHELL_OR_COOKED_MASS",
            )
        )
    elif code == "SAD28_SANDWICH_CHEESE_20_10":
        for line in lines:
            target = {"WHEAT_BREAD_PLAIN": 20, "CHEESE_UNSPECIFIED": 10}[
                line["product"]
            ]
            line["comparisons"].append(
                agreement._compare(
                    "COMPONENT_NET_G_PER_30G",
                    {
                        "SAD28_3": F(line["net_g"]) * 30 / F(p["output_g"]),
                        "MOGILNY_3": target,
                    },
                    "SAD28_3",
                    "COLD_BREAD_CHEESE_ONLY",
                )
            )
    elif code == "BOILED_CHICKEN_MAIN_PRODUCT":
        # Нормы разных изданий могут происходить из одной серии.
        (line,) = lines
        bird = prep["chicken_303_III"]
        gross, net, out = map(F, bird["card_g"])
        if (bird["source"], bird["version"], net, out) != (
            p["source"],
            p["version_number"],
            F(line["net_g"]),
            F(p["output_g"]),
        ):
            raise ValueError("Неверная основа варианта III")
        line["hold"] = "INDEPENDENCE_AND_EDIBLE_MEAT_UNRESOLVED"
        line["carcass"] = {
            "gross_g": str(gross),
            "card_net_pct": str(100 * net / gross),
            "condition": bird["condition"],
            "output_g": str(out),
            "edible_meat_g": None,
        }


def _apply(code, recipe, expected, package, prep):
    if not _matches(code, recipe, expected, package):
        return {"status": "VERSION_OR_INPUT_MISMATCH", "lines": []}
    p = recipe["declared"]
    lines = []
    for line, ref in zip(recipe["inputs"], expected, strict=True):
        comparisons = list(ref["comparisons"])
        if line["food"] == "TOMATO":
            comparisons.extend(_tomato(prep["mr_12_plus"][code], p, F(line["net_g"])))
        lines.append(
            dict(
                position=line["position"],
                product=line["food"],
                net_g=ref["net_g"],
                comparisons=comparisons,
                fibre=_fibre(line, recipe["ingredient_inputs"]),
                hold=None if comparisons else ref["no_comparison_reason"],
            )
        )
    _other_cards(code, p, lines, prep)
    result = dict(
        status="MATCHED",
        version_id=recipe["version_id"],
        version=recipe["version"],
        edition=p["edition"],
        source=p["source"],
        locator=p["locator"],
        output_g=p["output_g"],
        lines=lines,
    )
    if (
        p["source"].startswith("ru-school2022:recipe:")
        and p["source"].split(":")[-1] in CEREALS
    ):
        result["porridge"] = _porridge(p, lines)
    for row in lines:
        if row["comparisons"]:
            row["hold"] = None
        row["has_reference"] = row["fibre"]["status"] == "LOGICAL_ZERO" or any(
            x["accepted_reference"] is not None for x in row["comparisons"]
        )
    return result


def report(database):
    base = agreement.report()
    prep = preparation()
    package = base["inputs_sha256"]["data/curation/declared-macros-v1/portions.json"]
    live = audit(database)
    if live["package"] != package:
        raise ValueError("Другая редакция реестра порций")
    grouped = defaultdict(list)
    for row in base["rows"]:
        grouped[row["recipe"]].append(row)
    recipes = {
        code: _apply(code, live["recipes"].get(code, {}), refs, package, prep)
        for code, refs in grouped.items()
    }
    lines = [x for r in recipes.values() for x in r["lines"]]
    return {
        "policy": "DC4_VERSION_REFERENCE_V1",
        "may_assign": False,
        "may_publish": False,
        "inputs_sha256": base["inputs_sha256"] | prep["inputs_sha256"],
        "versions": dict(Counter(r["status"] for r in recipes.values())),
        "rows_matched": len(lines),
        "rows_with_reference": sum(x["has_reference"] for x in lines),
        "recipes_with_reference": sum(
            any(x["has_reference"] for x in r["lines"]) for r in recipes.values()
        ),
        "comparison_counts": dict(
            Counter(c["status"] for row in lines for c in row["comparisons"])
        ),
        "corroborated_zero_rows": sum(
            bool(x["fibre"].get("corroborating_input_ids")) for x in lines
        ),
        "fibre_counts": dict(Counter(x["fibre"]["status"] for x in lines)),
        "recipes": recipes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            report(args.database), default=str, sort_keys=True, ensure_ascii=False
        )
    )


if __name__ == "__main__":
    main()
