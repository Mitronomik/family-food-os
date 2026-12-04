"""Read the pinned primary metadata accompanying FoodOS v7, in source order."""

import csv
import hashlib
import io
import re
from collections import defaultdict
from decimal import Decimal
from itertools import groupby
from operator import itemgetter
from zipfile import ZipFile

from scripts.usda_release_observations import (
    _ID,
    _NUM,
    _check_zip,
    _index,
    _qualifier_error,
    _required_members,
    _rows,
    _sr_methods,
)

_PORTION = "id fdc_id seq_num amount measure_unit_id portion_description modifier gram_weight data_points footnote min_year_acquired"
_INPUT = "id fdc_id fdc_of_input_food seq_num amount ingredient_code ingredient_description unit portion_code portion_description gram_weight retention_code"


def _auxiliary(archive, prefix, name, columns):
    with (
        archive.open(prefix + name) as member,
        io.TextIOWrapper(member, encoding="utf-8-sig", newline="") as stream,
    ):
        reader = csv.reader(stream, strict=True)
        headers = columns.split()
        if next(reader, ()) != headers:
            raise ValueError(f"Неизвестный заголовок USDA {name}.")
        for values in reader:
            yield dict(zip(headers, values, strict=True))


# Join each published target to exactly the component, assay name and procedure
# USDA supplies for the food's own samples. A method dictionary link alone
# is insufficient: this release even links microbiological B6 work to 1079.
_ASSAYS = {
    "1079": (
        {"tdf", "total dietary fiber", "fiber, total dietary", "dietary fiber"},
        {
            ("AOAC 991.43", "Enzymatic-gravimetric"),
            ("AOAC 985.29", "Enzymatic/gravimetric"),
        },
    ),
    "1009": (
        {"starch", "total starch"},
        {
            ("AOAC 979.10", "Enzymatic-spectrometric"),
            ("AOAC 996.11", "Enzymatic-colorimetric"),
        },
    ),
    "2000": ({"total sugars"}, {("AOAC 982.14 mod", "HPLC")}),
    # Explicit total/source Vitamin B-6 only; individual pyridoxine or
    # hydrochloride results cannot establish all vitamers.
    "1175": ({"vitamin b-6", "vitamin b6"}, {("AOAC 961.15", "Microbiological")}),
}


def _sample_protocols(archive, prefix, samples):
    """Trace a parent food to the actual procedure on its own component samples."""
    sample_ids = {
        sample["fdc_id"] for related in samples.values() for sample in related
    }
    subsamples = _index(
        _auxiliary(
            archive, prefix, "sub_sample_food.csv", "fdc_id fdc_id_of_sample_food"
        ),
        "fdc_id",
    )
    assays = _index(
        _auxiliary(
            archive,
            prefix,
            "sub_sample_result.csv",
            "food_nutrient_id adjusted_amount lab_method_id nutrient_name",
        ),
        "food_nutrient_id",
    )
    methods = _index(
        _auxiliary(archive, prefix, "lab_method.csv", "id description technique"), "id"
    )
    permitted = {
        (row["nutrient_id"], row["lab_method_id"])
        for row in _auxiliary(
            archive, prefix, "lab_method_nutrient.csv", "lab_method_id nutrient_id"
        )
        if row["nutrient_id"] in _ASSAYS
    }
    by_sample = defaultdict(list)
    for row in _rows(archive, prefix, "food_nutrient.csv"):
        component = row["nutrient_id"]
        if component not in _ASSAYS or not (sub := subsamples.get(row["fdc_id"])):
            continue
        sample = sub["fdc_id_of_sample_food"]
        if sample not in sample_ids:
            continue
        assay = assays.get(row["id"])
        method = methods.get(assay["lab_method_id"]) if assay else None
        names, protocols = _ASSAYS[component]
        if (
            not method
            or row["derivation_id"] != "1"
            or not _NUM.fullmatch(row["amount"])
            or _qualifier_error(row)
            or (
                assay["adjusted_amount"]
                and not _NUM.fullmatch(assay["adjusted_amount"])
            )
            or (component, method["id"]) not in permitted
            or (method["description"], method["technique"]) not in protocols
            or assay["nutrient_name"].casefold() not in names
        ):
            by_sample[sample, component].append(None)
        else:
            by_sample[sample, component].append(
                (sample, sub["fdc_id"], row["id"], method["id"], method["description"])
            )
    evidence = {}
    for fdc, related in samples.items():
        for component in _ASSAYS:
            traces = [
                t
                for sample in related
                for t in (by_sample.get((sample["fdc_id"], component)) or [None])
            ]
            if traces and all(traces) and len({t[-1] for t in traces}) == 1:
                evidence[fdc, component] = {
                    "protocol": traces[0][-1],
                    "sample_subsample_result_method": sorted(set(traces)),
                }
    return evidence


class PrimaryRelease:
    def __init__(self, stack, path, spec, cards):
        self.data_type, self.kind, self.edition, filename, self.digest = spec
        self.url = "https://fdc.nal.usda.gov/fdc-datasets/" + filename
        self.prefix = filename.removesuffix(".zip") + "/"
        # Parse only the exact byte string whose digest was verified. Holding a
        # file descriptor open would still allow a concurrent in-place rewrite.
        size = {"foundation_food": 4209875, "sr_legacy_food": 6074592}[self.data_type]
        with path.open("rb") as source:
            data = source.read(size + 1)
        if len(data) != size or hashlib.sha256(data).hexdigest() != self.digest:
            raise ValueError(
                "Исходный архив USDA не соответствует закреплённому размеру и SHA-256."
            )
        archive = stack.enter_context(ZipFile(io.BytesIO(data)))
        dataset = "foundation" if self.kind == "Foundation" else "sr_legacy"
        required = _required_members(dataset) | {"food_portion.csv"}
        if dataset == "foundation":
            required.add("input_food.csv")
        _check_zip(archive, self.prefix, required)
        self.methods = (
            _sr_methods(archive, self.prefix) if dataset == "sr_legacy" else {"1", "49"}
        )
        foods = _index(_rows(archive, self.prefix, "food.csv"), "fdc_id")
        self.foods = {key: foods.get(key) for key in cards}
        self.subtypes = _index(
            _rows(archive, self.prefix, self.data_type + ".csv"), "fdc_id"
        )
        self.definitions = _index(_rows(archive, self.prefix, "nutrient.csv"), "id")
        self.portions = defaultdict(list)
        for row in _auxiliary(archive, self.prefix, "food_portion.csv", _PORTION):
            if row["fdc_id"] in cards:
                self.portions[row["fdc_id"]].append(row)
        self.samples = defaultdict(list)
        self.protocols = {}
        if dataset == "foundation":
            unresolved = set()
            for row in _auxiliary(archive, self.prefix, "input_food.csv", _INPUT):
                fdc = row["fdc_id"]
                if fdc not in cards:
                    continue
                sample = foods.get(row["fdc_of_input_food"])
                if sample and sample["data_type"] == "sample_food":
                    qualified = any(
                        row[key]
                        for key in (
                            "amount",
                            "ingredient_code",
                            "ingredient_description",
                            "unit",
                            "portion_code",
                            "portion_description",
                            "gram_weight",
                            "retention_code",
                        )
                    )
                    self.samples[fdc].append({**sample, "qualified_input": qualified})
                else:
                    unresolved.add(fdc)
            self.protocols = _sample_protocols(
                archive,
                self.prefix,
                {
                    f: samples
                    for f, samples in self.samples.items()
                    if f not in unresolved
                },
            )
        # Both digest-pinned USDA exports group the observations in ascending food id.
        rows = (
            r
            for r in _rows(archive, self.prefix, "food_nutrient.csv")
            if r["fdc_id"] in cards
        )
        self.groups = GroupCursor(rows, lambda row: int(row["fdc_id"]))


class GroupCursor:
    """Hold only one food's scientific rows while joining two releases and FoodOS."""

    def __init__(self, rows, key=itemgetter("fdc_id")):
        self.groups = groupby(rows, key)
        self.current = next(self.groups, None)
        self.previous = -1

    def take(self, fdc):
        while self.current and self.current[0] <= fdc:
            identity, rows = self.current
            if identity <= self.previous:
                raise ValueError("Нарушен порядок идентификаторов научного источника.")
            self.previous = identity
            result = list(rows)
            self.current = next(self.groups, None)
            if identity == fdc:
                return result
        return []


# Accept the complete wording of a gram witness. A volume or mass measure may
# include a shape modifier that changes neither food state nor edible fraction.
_MEASURE = r"(?:(?:[0-9]+(?:[./][0-9]+)?) )?(?:cups?|fl oz|oz|lb|tbsp|tablespoons?|tsp|teaspoons?|servings?|slices?|pieces?)"
_SHAPE = r"(?:chopped(?: or diced)?|diced|sliced|slices|shredded|grated|cubed)"
_NEUTRAL_PORTION = re.compile(rf"(?:{_MEASURE}(?:(?:,? ){_SHAPE})?|{_SHAPE}|edible)")
_STATE_PORTIONS = {
    "RAW": {"raw"},
    "DRAINED": {"drained", "drained solids"},
    "COOKED": {"cooked"},
    "INPUT": {"as sold", "ready-to-eat", "ready-to-serve"},
}
# A source card can describe gross stock or a yield. A matching sample label
# still measures that gross stock; an edible-only denominator cannot follow.
_GROSS = re.compile(
    r"\b(?:with (?:the )?(?:pits?|stones?|bones?|shells?|refuse)|(?:pits?|bones?|shells?) included|in (?:the )?shell|bone-in|as purchased|incl(?:uding)? packing liquid|includ(?:es|ing) (?:pits?|bones?|shells?)|unknown basis|unresolved basis|before cooking|dry, uncooked|yield from|with liquid|undrained)\b"
)


# A source sample matching a food name containing an unresolved qualifier still
# has an unresolved mass basis. Preserve identity/variety before the explicit
# operation; compare every subsequent qualifier that describes the measured form.
_SOURCE_STATES = {
    "RAW": {"raw"},
    "DRAINED": {"cooked", "boiled", "drained", "drained solids", "drained and rinsed"},
    "COOKED": {"cooked", "boiled", "baked", "roasted", "grilled", "steamed"},
    "INPUT": {"as sold", "ready-to-eat", "ready-to-serve"},
}
_EDIBLE_QUALIFIERS = {
    "edible portion",
    "flesh only",
    "flesh and skin",
    "peeled",
    "unpeeled",
    "with peel",
    "without peel",
    "with skin",
    "without skin",
    "with salt",
    "without salt",
}


def _sample_form(name, state):
    terms = [term.strip() for term in name.split(",")]
    forms = _SOURCE_STATES[state]
    start = next((i for i, t in enumerate(terms) if t in forms), None)
    if start is None or start == 0:
        return False
    return all(t in forms or t in _EDIBLE_QUALIFIERS for t in terms[start:])


_FRUIT_EDIBLE_PORTIONS = {
    "fruit without peel",
    "fruit without skin",
    "fruit without skin and seeds",
    "fruit without peel and seeds",
}


def _weighed_fruit_flesh(row, state, food):
    # The USDA category covers fruits *and juices*. Require an unprocessed whole
    # fruit descriptor and actual points for this explicitly trimmed fruit portion.
    if (
        state != "RAW"
        or food.get("food_category_id") != "9"
        or not _ID.fullmatch(row.get("data_points") or "")
    ):
        return False
    parts = [part.strip().casefold() for part in food["description"].split(",")]
    return (
        len(parts) == 2
        and parts[1] == "raw"
        and not re.search(
            r"\b(?:juice|extract|concentrate|pulp|puree|purée|peels?|skins?|seeds?|pits?|syrup|mix(?:ed|ture)?|cocktail|with|without)\b",
            parts[0],
        )
    )


def _edible_portion(row, state, food):
    labels = [
        str(row[k]).strip().casefold()
        for k in ("modifier", "portion_description")
        if row[k]
    ]
    return bool(labels) and all(
        _NEUTRAL_PORTION.fullmatch(label)
        or label in _STATE_PORTIONS[state]
        or (label in _FRUIT_EDIBLE_PORTIONS and _weighed_fruit_flesh(row, state, food))
        for label in labels
    )


def measured_state(card, food, portions, samples):
    """The source descriptor identifies the sample. Independent weights or sample links establish its basis."""
    name = food["description"].casefold()
    parts = {piece.strip() for piece in name.split(",")}
    vendor = card["state_code"]
    if _GROSS.search(name) or re.search(
        r"\b(raw or cooked|cooked or raw|undrained|with liquid|unprepared or prepared)\b",
        name,
    ):
        return None, None
    raw = "raw" in parts
    cooked = bool(re.search(r"\b(cooked|boiled|baked|roasted|grilled|steamed)\b", name))
    drained = bool(re.search(r"\bdrained(?: solids)?\b", name))
    if raw and not (cooked or drained) and vendor in {"raw", "unspecified"}:
        state = "RAW"
    elif (
        drained
        and not raw
        and (not cooked or re.search(r"\b(?:boiled|cooked)\b.*\bdrained\b", name))
        and vendor in {"canned", "cooked", "prepared", "unspecified"}
    ):
        state = "DRAINED"
    elif (
        cooked
        and not (raw or drained)
        and vendor in {"cooked", "prepared", "unspecified"}
    ):
        state = "COOKED"
    elif (
        not (raw or cooked or drained)
        and vendor in {"ready", "prepared", "unspecified"}
        and parts & {"ready-to-eat", "ready-to-serve", "as sold"}
    ):
        # The source explicitly identifies the untransformed consumer input.
        state = "INPUT"
    else:
        return None, None
    fdc = food["fdc_id"]
    for row in samples:
        if (
            row.get("data_type") == "sample_food"
            and not row.get("qualified_input", False)
            and _ID.fullmatch(row["fdc_id"])
            and row["fdc_id"] != fdc
            and row["description"].strip().casefold() == name
            and _sample_form(name, state)
        ):
            return (
                state,
                f"USDA-EDIBLE-MASS-v1: food.csv/{fdc}; input_food.csv/{fdc}->sample_food/{row['fdc_id']} (same measured form)",
            )
    for row in portions:
        if (
            row["fdc_id"] == fdc
            and _ID.fullmatch(row["id"])
            and not row["footnote"]
            and all(
                _NUM.fullmatch(row[k]) and Decimal(row[k]) > 0
                for k in ("amount", "gram_weight")
            )
            and _edible_portion(row, state, food)
        ):
            return (
                state,
                f"USDA-EDIBLE-MASS-v1: food.csv/{fdc}; food_portion.csv/{row['id']} (gram_weight of the reported form)",
            )
    return None, None
