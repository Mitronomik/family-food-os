"""Private, read-only arithmetic for one measured 54-21м v2 batch."""

import argparse
import json
import re
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from scripts import m1_product_review as review

MAX_BYTES = 16384
PROCESS = "ebb18982aa55d887c55fbbf460f54b3b9f2ba13b60b6f6ff7201383177b776ea"
EDITION = "c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d"
STAGE_KEYS = {key for sides in review.STAGES.values() for side in sides for key in side}


def _unique(pairs):
    review._require(len(pairs) == len(dict(pairs)), "DUPLICATE_FIELD")
    return dict(pairs)


def _exact(value, keys):
    review._require(
        isinstance(value, dict) and value.keys() == set(keys), "BATCH_FIELDS"
    )


def _grams(value):
    if value is None:
        return None
    review._require(
        isinstance(value, str) and re.fullmatch(r"[0-9]{1,9}([.][0-9]{1,6})?", value),
        "GRAMS",
    )
    return Decimal(value)


def _diff(positive, negative):
    if any(v is None for v in positive + negative):
        return None
    return sum(map(Fraction, positive)) - sum(map(Fraction, negative))


def _text(x):
    if x is None:
        return None
    # Inputs have at most six fractional digits. No float or context rounding.
    n = x * 1_000_000
    whole, part = divmod(abs(n.numerator), 1_000_000)
    return ("-" if n < 0 else "") + f"{whole}.{part:06d}".rstrip("0").rstrip(".")


def inspect_batch(raw):
    """Use only the measurement export. Never load notes, IDs or supplier documents."""
    review._require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "BATCH_SIZE")
    try:
        b = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    except (UnicodeError, RecursionError, json.JSONDecodeError) as exc:
        raise ValueError("BATCH_JSON") from exc
    _exact(
        b,
        {
            "schema",
            "source",
            "version",
            "edition",
            "process",
            "unit",
            "inputs",
            "stages",
            "targets",
            "extra_inputs",
            "may_assign",
        },
    )
    card = review._card()
    review._require(
        b["schema"] == "M1_BATCH_1"
        and b["source"] == card["source_recipe_id"] == "ru-school2022:recipe:54-21м"
        and type(b["version"]) is int
        and b["version"] == 2
        and b["edition"] == EDITION
        and b["process"] == card["source_process_text_sha256"] == PROCESS
        and b["unit"] == "g"
        and b["may_assign"] is False,
        "BATCH_SCOPE",
    )
    codes = [x["food_code"] for x in card["ingredients"]]
    _exact(b["inputs"], codes)
    _exact(b["stages"], STAGE_KEYS)
    _exact(b["targets"], ("meat_1", "meat_2"))
    review._require(b["extra_inputs"] in ("UNKNOWN", "YES", "NO"), "EXTRA_INPUTS")
    prep = {}
    net = []
    for code in codes:
        row = b["inputs"][code]
        _exact(row, ("gross", "net", "removed"))
        gross, edible, removed = (_grams(row[k]) for k in ("gross", "net", "removed"))
        net.append(edible)
        prep[code] = _text(_diff([gross], [edible, removed]))
    stages = {k: _grams(v) for k, v in b["stages"].items()}
    targets = {k: _grams(v) for k, v in b["targets"].items()}
    split = review.balance_g(stages)
    return {
        "source": b["source"],
        "version": b["version"],
        "unit": "g",
        "preparation_delta": prep,
        "total_net": _text(_diff(net, [])),
        "charge_delta": _text(_diff(net, [stages["net_inputs"]])),
        "stage_delta": {k: _text(v) for k, v in split.items()},
        "meat_given_minus_target": {
            k: _text(_diff([stages[k]], [v])) for k, v in targets.items()
        },
        "meat_after_removals_minus_targets": _text(
            _diff([stages["cooked_meat"]], [stages["meat_removed"], *targets.values()])
        ),
        "zero_required": [
            k
            for k, v in [
                *zip(codes, net, strict=True),
                ("cooked_meat", stages["cooked_meat"]),
                *[("given_" + k, stages[k]) for k in targets],
                *[("target_" + k, v) for k, v in targets.items()],
            ]
            if v == 0
        ],
        "extra_inputs": b["extra_inputs"],
        "composition_review_required": True,
        "may_assign": False,
        "may_publish": False,
    }


def on_snapshot(assessment, detail, raw):
    """Also check the exact active version, process, queue and source bindings."""
    packet = review.report(assessment, detail)
    result = inspect_batch(raw)
    review._require(
        (
            packet["source"],
            packet["version"],
            packet["edition"],
            packet["process_sha256"],
        )
        == (result["source"], result["version"], EDITION, PROCESS),
        "BATCH_SCOPE",
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("measurements", type=Path)
    args = parser.parse_args()
    try:
        with args.measurements.open("rb") as f:
            report = inspect_batch(f.read(MAX_BYTES + 1))
    except (ValueError, OSError):
        parser.error("Проверьте файл замеров 54-21м v2, поля, единицы и значения.")
    print(json.dumps(report, ensure_ascii=False, indent=2))
