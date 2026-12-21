"""Compare bounded observations on a disposable M1 catalogue, never issue a release."""

import argparse
import json
from dataclasses import asdict
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from scripts import m1_product_review as review

# UTF-8 fragments, NOT hashes of supplier pages or complete specifications.
# Selection and attribution: docs/family-food/m1-supplier-fragments.md
PINS = {
    "SAYAN_212": (
        274,
        "1f7ffcd4876f119af7debd7931bf92397de6476c83f09d79e3590703850639c4",
    ),
    "ROSHAL_ONION": (
        205,
        "80c93467b1a9a62036e6d56afb39779575d8123bafeb9aff0be950693d675745",
    ),
    "ROSHAL_GREENS": (
        92,
        "44504080a4dd44b7753654fe604eee63ec039adb1f0f38bccc951937ce4c4697",
    ),
    "MEIRA_6414201631033": (
        84,
        "1dbc66bf16bfdd0b369242c4de9419a6546eaf2852fbecdc48f5b7c138a80082",
    ),
    "VIVIDI_SNOW": (
        256,
        "f42bc52945b89be66b169d3db380ee67f4a0ce788509371b10a50ddce8488eb7",
    ),
    "MEIRA_FAQ": (
        74,
        "b93fc10d1e51b7a1837b632c478fcd99d544d7c5ae232ac5ca6ff920a1292454",
    ),
}


def compare(first, repeat):
    """Report partial evidence without ever promoting an equal, unpinned pair."""
    if (set(first) | set(repeat)) - PINS.keys():
        raise ValueError("UNEXPECTED_FRAGMENT")
    result = {}
    for key, pin in PINS.items():
        a, b = first.get(key), repeat.get(key)
        supplied = [x for x in (a, b) if x is not None]
        if any(
            type(x) is not bytes or (len(x), sha256(x).hexdigest()) != pin
            for x in supplied
        ):
            result[key] = "MISMATCH"
        elif len(supplied) < 2:
            result[key] = "MISSING"
        else:
            result[key] = "REPRODUCED"
    return result


# Active nutrient identities and FIC input-only facts have distinct purposes.
# A matching food code is not enough to transfer a supplier statement.
FDC = {
    "CHICKEN_BREAST": ("2646170", "2026-04-30", "Foundation"),
    "PARSLEY": ("170416", "2018-04", "SR Legacy"),
    "WATER": ("173647", "2018-04", "SR Legacy"),
}
OBSERVATIONS = {
    "SAYAN_212": "FROZEN_SKINLESS_BREAST_DECLARED",
    "ROSHAL_ONION": "NAME_AND_NUTRIENTS_ONLY",
    "ROSHAL_GREENS": "PARSLEY_GREENS_DECLARED",
    "MEIRA_6414201631033": "SALT_POTASSIUM_IODIDE_E535",
    "VIVIDI_SNOW": "CONDITIONED_ARTESIAN_NOT_TAP",
}


def _check_input(product, row):
    code = product["code"]
    review._require(
        row["food"] == code
        and row["position"] == product["position"]
        and row["unit"] == "g"
        and row["net_g"] == Decimal(product["net_g"]),
        "INPUT_MISMATCH",
    )
    p = row["current"]
    if code not in FDC:
        review._require(p is None, "UNEXPECTED_PROFILE")
        return None
    review._require(
        p is not None
        and p["source"] == "USDA_FDC"
        and p["basis_g"] == 100
        and (p["source_id"], p["version"], p["type"]) == FDC[code],
        "PROFILE_MISMATCH",
    )
    return p["source_id"]


def diagnose(assessment, detail, catalogue, first, repeat):
    """Join #415's queue to a declared-macros audit of the same stationary copy."""
    packet = review.report(assessment, detail)
    (target,) = (
        c for c in assessment.candidates if c.recipe_version_id == detail.version.id
    )
    c = catalogue["recipes"][target.canonical_code]
    p = target.declared_portion
    review._require(
        c["status"] == "CHECKED"
        and c["version_id"] == detail.version.id
        and c["version"] == packet["version"]
        and catalogue["package"] == p.package_sha
        and c["declared"] == asdict(p)
        and c["ingredient_inputs"] == [asdict(x) for x in target.ingredient_inputs],
        "CATALOGUE_MISMATCH",
    )
    (onion,) = target.ingredient_inputs
    bulb = detail.ingredients[1]
    review._require(
        onion.version_id == detail.version.id
        and onion.ingredient_id == bulb.id
        and onion.position == bulb.position == 2
        and onion.mass_g == bulb.quantity
        and onion.food == "ONION_BULB_FRESH"
        and onion.purpose == "INPUT_ONLY"
        and onion.source_id == "1186"
        and onion.source_version == "snapshot-2026-09-20-155107ddb381c147",
        "FIC_MISMATCH",
    )

    statuses = compare(first, repeat)
    rows = []
    raw_iodine = None
    for product, line in zip(packet["products"], c["inputs"], strict=True):
        lead = product["lead"]
        matched = statuses[lead] == "REPRODUCED"
        rows.append(
            {
                "code": product["code"],
                "position": product["position"],
                "net_g": product["net_g"],
                "fdc": _check_input(product, line),
                "fic_input_only": onion.source_id
                if onion.position == product["position"]
                else None,
                "fragment": lead,
                "observation": OBSERVATIONS[lead] if matched else None,
                "queue_rows_for_code": product["queue_rows"],
            }
        )
        if (
            product["code"] == "SALT_IODIZED"
            and matched
            and statuses["MEIRA_FAQ"] == "REPRODUCED"
        ):
            # 25 mg/kg = 25 µg/g. An alternative before processing only.
            raw_iodine = str(Fraction(product["net_g"]) * 25)
    return {
        "source": packet["source"],
        "edition": packet["edition"],
        "version": packet["version"],
        "fragment_status": statuses,
        "rows": rows,
        "meira_raw_iodine_ug": raw_iodine,
        "review_status": packet["review_status"],
        "may_assign": False,
        "may_publish": False,
    }


def read_folder(folder):
    if not folder.is_dir():
        raise ValueError("MISSING_FOLDER")
    records = {}
    for file in folder.iterdir():
        if (
            file.suffix != ".txt"
            or file.stem not in PINS
            or file.is_symlink()
            or not file.is_file()
        ):
            raise ValueError("UNEXPECTED_FRAGMENT")
        size = PINS[file.stem][0]
        with file.open("rb") as stream:
            records[file.stem] = stream.read(size + 1)
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("repeat", type=Path)
    args = parser.parse_args()
    if args.first.samefile(args.repeat):
        parser.error("Нужны два разных каталога наблюдений")
    checks = compare(read_folder(args.first), read_folder(args.repeat))
    print(json.dumps(checks, indent=2))
    raise SystemExit(0 if set(checks.values()) == {"REPRODUCED"} else 1)
