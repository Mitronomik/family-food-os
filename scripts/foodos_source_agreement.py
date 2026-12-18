"""Reproduce the owner's field-level reference decisions. No database or network."""

import hashlib
import json
import re
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "docs/family-food/evidence/pr10-ff-forward-input-v1/publication-A-PROPOSED.json": "d160b995b680d11cf9e04f3f97c0d01cd1c65ecd2518e685b8e3cfa783e0a885",
    "data/curation/declared-macros-v1/portions.json": "b36655788c9447e172cb9c8f4a0a6cc63f3efead80e5b692afa5d410dc001a2b",
    "data/curation/pr6-data-a/source-manifest.json": "3e315270c391c593e7d27c6027bc53204decae382d6779364846ac3932fe1d52",
}
# Closed, reviewed comparisons, with explicit anchors. Source keys and scope:
# docs/family-food/source-agreement.md. Percentages are yields, not losses.
SALT = "SALT_IODIZED"
CHICKEN = "SCHOOL2022_54_21M_BOILED_CHICKEN"
SERIES = {
    "NA_MG_PER_100G_SALT": {"NZ_P81": 38400, "AU_AUSNUT": 38168, "NO_12025": 39300},
    "I_UG_PER_100G_SALT": {"NZ_P81": 4900, "AU_AUSNUT": 4400, "NO_12025": 2000},
    "BANANA_EDIBLE_PCT": {"US_FBG": 64, "NO_AA": 66, "IT_007510": 65},
}
# Preparation scope. The first value in each comparison is the original
# card ratio or the applicable Russian norm if that card only gives net.
VEGETABLES = {
    "CARROT": (
        83,
        (("TRIMMED_PEELED_BEFORE_JAN_1", 80), ("TRIMMED_PEELED_FROM_JAN_1", 75)),
    ),
    "ONION_BULB_FRESH": (88, (("MATURE_FRESH_PEELED", 84),)),
    "CABBAGE_GREEN": (87, (("FRESH_TRIMMED_CORE_REMOVED", 80),)),
}


def _read(path):
    raw = (ROOT / path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[path]:
        raise ValueError(f"Изменён вход {path}")
    return json.loads(raw)


def _ratio(value):
    """Serialize exact ratios, including non-terminating decimals."""
    return str(F(value))


def _compare(metric, observations, anchor, condition):
    # Source identity is the lineage, not a document URL. Never take a
    # favourable subset. Eligibility and field definitions are fixed in code.
    if not 2 <= len(observations) <= 3 or anchor not in observations:
        raise ValueError("Нужны два или три источника и исходная запись")
    if any(type(x) not in (int, F) or x < 0 for x in observations.values()):
        raise ValueError("Некорректное наблюдение")
    if metric.endswith("_PCT") and max(observations.values()) > 100:
        raise ValueError("Недопустимый выход")
    low, high = min(observations.values()), max(observations.values())
    spread = 100 * F(high - low, low) if low else None
    if spread is None:
        status = "ZERO_REVIEW" if high == 0 else "CONFLICT"
    elif spread <= 3:
        status = "ACCEPTED_3"
    elif spread <= 5:
        status = "ACCEPTED_5"
    else:
        status = "CONFLICT"
    return {
        "field": metric,
        "condition": condition,
        "observations": {k: _ratio(v) for k, v in observations.items()},
        "anchor": anchor,
        "relative_spread_pct": _ratio(spread) if spread is not None else None,
        "status": status,
        "accepted_reference": _ratio(observations[anchor])
        if status.startswith("ACCEPTED")
        else None,
    }


def _rows(key, product, g, text, portion):
    if product == SALT:
        for field in ("NA_MG_PER_100G_SALT", "I_UG_PER_100G_SALT"):
            result = _compare(
                field, SERIES[field], "NZ_P81", "PLAIN_IODISED_TABLE_SALT_RAW"
            )
            if result["accepted_reference"] is not None:
                result["raw_contribution"] = _ratio(
                    g * F(result["accepted_reference"]) / 100
                )
            yield result
    elif key == CHICKEN and product == "CHICKEN_BREAST":
        yield _compare(
            "BOILED_FILLET_OUTPUT_PER_NET_FILLET_PCT",
            {
                "SCHOOL": 100 * F(portion["output_g"]) / g,
                "TTK1799": F(100000, 1450),
                "KOREA_T2": F("71.30"),
            },
            "SCHOOL",
            "BOILED_FILLET_REFERENCE_ONLY",
        )
    elif key.startswith("SCHOOL2022_") and product in (*VEGETABLES, "EGG"):
        pair = re.fullmatch(r".+: брутто ([\d.,]+) г; нетто ([\d.,]+) г", text)
        if not pair or F(pair[2].replace(",", ".")) != g:
            raise ValueError("Не подтверждена пара масс")
        values = {"SCHOOL": 100 * g / F(pair[1].replace(",", "."))}
        if product == "EGG":
            values.update(NO_AK=88, IT_181100=91)
            condition = "WHOLE_RAW_EGG_WITHOUT_SHELL"
        else:
            values.update(US_FBG=VEGETABLES[product][0])
            condition = {
                "CARROT": "TRIMMED_PEELED_NO_TOPS",
                "ONION_BULB_FRESH": "MATURE_FRESH_PEELED",
                "CABBAGE_GREEN": "FRESH_TRIMMED_CORE_REMOVED",
            }[product]
        yield _compare(product + "_PREPARED_PCT", values, "SCHOOL", condition)
    elif key.startswith("MR2019_") and product in VEGETABLES:
        us, rules = VEGETABLES[product]
        for condition, pct in rules:
            yield _compare(
                product + "_PREPARED_PCT",
                {"SU_T32": pct, "US_FBG": us},
                "SU_T32",
                condition,
            )


def report():
    fixture, portions, manifest = map(_read, PINS)
    (banana,) = (
        v for v in manifest["sources"] if v["manifest_id"] == "FDC-FOOD-1105314"
    )
    if banana["food_description"] != "Bananas, ripe and slightly ripe, raw":
        raise ValueError("Другая форма банана")
    rows = []
    seen = set()
    for entry in fixture["publications"]:
        if entry["version_number"] != 1:
            continue
        key = entry["canonical_code"]
        source = entry["version_key"]["source_record_key"]
        p = portions[key]
        if (
            key in seen
            or source["source_recipe_id"] != p["source"]
            or source["source_document_sha256"] != p["edition"]
        ):
            raise ValueError("Нарушена связь с изданием")
        seen.add(key)
        for i, item in enumerate(entry["seed_projection"]["ingredients"], 1):
            product = item["food_ingredient_code"]
            grams = F(item["quantity"])
            if item["unit"] != "g" or grams <= 0:
                raise ValueError("Неверное количество")
            decisions = list(_rows(key, product, grams, item["source_amount_text"], p))
            for result in decisions:
                if (
                    result["field"].endswith("_PREPARED_PCT")
                    and result["accepted_reference"]
                ):
                    result["reference_gross_g"] = _ratio(
                        100 * grams / F(result["accepted_reference"])
                    )
            rows.append(
                {
                    "recipe": key,
                    "source": p["source"],
                    "edition": p["edition"],
                    "projection_v1_index": i,
                    "portion_inventory_version": p["version"],
                    "product": product,
                    "net_g": item["quantity"],
                    "comparisons": decisions,
                    "no_comparison_reason": None
                    if decisions
                    else {
                        "EGG": "NO_PRINTED_GROSS_OR_GRADE_SPECIFIC_SOURCE",
                        "CARROT_RED_RAW": "VARIETY_UNVERIFIED",
                    }.get(product, "NO_MATCHED_SERIES"),
                    "has_accepted_reference": any(
                        x["accepted_reference"] is not None for x in decisions
                    ),
                }
            )
    if seen != set(portions) or len(seen) != 51 or len(rows) != 312:
        raise ValueError("Неполная проекция")
    accepted = [x for x in rows if x["has_accepted_reference"]]
    return {
        "policy": "SOURCE_AGREEMENT_V1",
        "may_publish": False,
        "may_assign": False,
        "inputs_sha256": PINS,
        "projection_version": 1,
        "rows_checked": len(rows),
        "rows_with_comparisons": sum(bool(x["comparisons"]) for x in rows),
        "rows_with_accepted_reference": len(accepted),
        "recipes_with_accepted_reference": len({x["recipe"] for x in accepted}),
        "accepted_rows_by_product": dict(Counter(x["product"] for x in accepted)),
        "rows": rows,
        "separate_purchase_reference": {
            "source_id": banana["source_id"],
            "comparison": _compare(
                "BANANA_EDIBLE_PCT",
                SERIES["BANANA_EDIBLE_PCT"],
                "US_FBG",
                "FRESH_WHOLE_TO_PEELED",
            ),
        },
    }


if __name__ == "__main__":
    print(json.dumps(report(), ensure_ascii=False, sort_keys=True, indent=2))
