"""Measured edible inputs of named, commercially manufactured cow's dairy products."""

import hashlib
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from scripts.foodos_batch_egg_portions import _MARKET
from scripts.usda_release_observations import _ID, _NUM, _index

_TAXON = "http://purl.obolibrary.org/obo/NCBITaxon_"
_COMPONENTS = (
    "id fdc_id name pct_weight is_refuse gram_weight data_points min_year_acqured"
)
# Shared descriptor vocabulary, not food/portion identifiers. A partial brand
# statement is informative only when the linked acquisition food itself is exact.
_TERMS = {
    "milk": ("milk", "молоко"),
    "cheese": ("cheese", "сыр"),
    "yogurt": ("yogurt", "йогурт"),
    "cheddar": ("cheddar", "чеддер"),
    "mozzarella": ("mozzarella", "моцарелла"),
    "greek": ("greek", "греческий"),
    "swiss": ("swiss", "швейцарский"),
    "ricotta": ("ricotta", "рикотта"),
    "parmesan": ("parmesan", "пармезан"),
    "plain": ("plain", "натуральный", "без вкусовых добавок"),
    "nonfat": (
        "nonfat",
        "non fat",
        "skim",
        "fat free or skim",
        "обезжиренный",
        "обезжиренное",
    ),
    "part_skim": ("part skim", "из частично обезжиренного молока"),
    "low_moisture": ("low moisture", "пониженной влажности"),
    "fluid": ("fluid", "питьевое", "жидкое"),
    "lower_fat": ("lowfat", "reduced fat", "пониженной жирности", "низкой жирности"),
    "whole": ("whole", "цельное"),
    "fort_ad": (
        "with added vitamin a and vitamin d",
        "vitamin a and d added",
        "vitamin a and d fortified",
        "с добавлением витаминов a и d",
        "с добавленными витаминами a и d",
    ),
    "fort_d": (
        "with added vitamin d",
        "vitamin d fortified",
        "с добавлением витамина d",
        "с добавленным витамином d",
    ),
    "fortified": ("fortified",),
    "pasteurized": ("pasteurized",),
    "cow": ("cow",),
    "fat_basis": ("milkfat", "fat", "молочного жира"),
}
_WORDS = {label: term for term, labels in _TERMS.items() for label in labels}
_PRESENTATIONS = {
    "block/chunk": "block",
    "block": "block",
    "shredded": "shredded",
    "sliced": "slice",
    "cracker cuts": "slice",
    "deli style": "deli",
    "string": "string",
    "white": "white",
    "mild": "mild",
    "medium": "medium",
    "sharp": "sharp",
    "seriously sharp": "sharp",
    "all natural": "natural",
    "natural": "natural",
}
_KINDS = {"cheese", "milk", "yogurt"}
_CHEESE_VARIETIES = {"cheddar", "mozzarella", "swiss", "ricotta", "parmesan"}
_FORMATS = {"shredded", "block", "slice", "string"}
_AGES = {"mild", "medium", "sharp"}
# Structured USDA locality / sampling metadata only. Parentheses are not
# generally discarded: they can carry the actual commodity or fat claim.
_STATES = "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
_STATE = r"(?:" + "|".join(_STATES) + r")[0-9]?"
_GEO = re.compile(
    rf"\(\s*{_STATE}(?:\s*,\s*{_STATE})*\s*\)\s*(?=-?\s*(?:CY|NFY)[0-9][A-Z0-9]+\s*$)"
)
_SAMPLE_ID = re.compile(r"\s+(?:-\s*)?(?:NFY|CY)[0-9][A-Z0-9]+\s*$")
_ANALYTE = re.compile(
    r"^(?:proximates|minerals|folate|pantothenic acid|panthothenic acid|fatty acids|cholesterol|selenium|thiamin|riboflavin|niacin|choline|amino acids|sugars|retinol|tocopherols|vitamin (?:b6|b12|k|d)),\s*",
    re.I,
)
_PCT = re.compile(r"\d+(?:\.\d+)?%")
# Closed commercial annotation fragments in the primary dataset, never food
# semantics or full FoodOS labels. Longest phrases consume whole tokens.
_BRANDS = (
    "store brand/other brand",
    "store brand",
    "storebrand",
    "crystal farms",
    "shullsburg wisconsin",
    "wisconsin",
    "cracker barrel",
    "essential everyday",
    "my essentials",
    "great value",
    "food club",
    "food lion",
    "sunnyside farms",
    "shop rite",
    "shoprite",
    "laura lynn",
    "cabot",
    "tillamook",
    "sargento",
    "kraft",
    "skroger",
    "kroger",
    "schnucks",
    "fareway",
    "heb",
    "hyvee",
    "lucerne",
    "publix",
    "wegmans",
    "chobani",
    "dannon oikos",
    "fage",
    "americas choice",
    "lucerne dairy farms",
    "frigo",
    "galbani",
    "borden",
    "alta dena dairy pure",
    "deans",
    "dairy pure",
    "harris teeter",
    "kemps select",
    "market pantry",
    "prairie farms",
    "se grocers",
    "stop and shop",
    "bashas",
    "hood",
    "meijer",
    "qfc",
    "united",
)
_BRAND_PATTERN = re.compile(
    r"(?<!\w)(?:"
    + "|".join(re.escape(s) for s in sorted(_BRANDS, key=len, reverse=True))
    + r")(?!\w)"
)


def _clean(text):
    # Only a hyphen joining words is typographical ("part-skim", "low-moisture").
    # A sign before a number is a substantive qualifier and must survive lexing.
    return " ".join(
        re.sub(
            r"(?<=[^\W\d_])-(?=[^\W\d_])", " ", text.casefold().replace("ё", "е")
        ).split()
    )


def _tokens(text, *, sample=False, russian=False):
    if not isinstance(text, str) or "@" in text:
        return None
    text = _clean(text)
    text = re.sub(r"(?<=\d),(?=\d)", ".", text)
    text = re.sub(r"(\d)\s+%", r"\1%", text)
    if sample:
        # Keep punctuation until after matching disjoint neutral company names.
        text = _BRAND_PATTERN.sub(" @ ", text)
        text = re.sub(r"@\s*(?:&|and)\s*@", " @ ", text)
        text = text.replace("@", "")
    text = " ".join(re.sub(r"[(),]", " ", text).split())
    tokens = set()
    while text:
        m = _LEX.match(text)
        if not m:
            return None
        term = m[0]
        if _PCT.fullmatch(term):
            # Canonicalize decimal text exactly, without ambient Decimal precision.
            integer, _, fraction = term[:-1].partition(".")
            numeric = integer.lstrip("0") or "0"
            if fraction := fraction.rstrip("0"):
                numeric += "." + fraction
            tokens.add(numeric + "%")
        elif term in _WORDS:
            if russian != bool(re.search("[а-я]", term)):
                return None
            tokens.add(_WORDS[term])
        elif sample:
            tokens.add(_PRESENTATIONS[term])
        else:
            return None
        text = text[m.end() :].lstrip()
    if tokens & _CHEESE_VARIETIES:
        tokens.add("cheese")
    return tokens


_LEX = re.compile(
    r"(?:\d+(?:\.\d+)?%|"
    + "|".join(
        re.escape(w)
        for w in sorted(set(_WORDS) | set(_PRESENTATIONS), key=len, reverse=True)
    )
    + r")(?= |$)"
)


def _parent_shape(description):
    fields = _tokens(description)
    if not fields or len(fields & _KINDS) != 1:
        return None
    if (
        len({s for s in fields if s.endswith("%")}) > 1
        or len(fields & {"whole", "nonfat", "part_skim", "lower_fat"}) > 1
        or len(fields & {"fort_ad", "fort_d"}) > 1
    ):
        return None
    if "cheese" in fields and len(fields & _CHEESE_VARIETIES) != 1:
        return None
    if "greek" in fields and "yogurt" not in fields:
        return None
    return fields


@lru_cache(maxsize=1)
def _terms():
    path = (
        Path(__file__).resolve().parents[1]
        / "data/curation/foodos-v7/dairy-egg-foodon-terms.json"
    )
    records = json.loads(path.read_bytes())["terms"]
    pairs = sorted(records.items())
    digest = hashlib.sha256(
        json.dumps(pairs, separators=(",", ":")).encode()
    ).hexdigest()
    if digest != "cc08e7b9cce2fe6b1ccd86ce5ef12c1e0a1e5f9e9ca7a3df0623e196ff983428":
        raise ValueError(
            "Справочник терминов FoodOn расходится с закреплённой версией."
        )
    return frozenset(pairs)


def _subject_ok(s, food, shape):
    if not (
        s.description == food["description"]
        and s.category == "1"
        and s.taxa == {_TAXON + "9913"}
        and s.parents == {_TAXON + "33208"}
        and (s.source_classes, s.source_ids)
        in (
            (
                {"dairy food product"},
                {"http://purl.obolibrary.org/obo/FOODON_00001256"},
            ),
            (
                {"milk or milk based food product"},
                {"http://purl.obolibrary.org/obo/FOODON_00001257"},
            ),
        )
        and len(s.item_ids) == len(s.item_names) == 1
    ):
        return False
    name = next(iter(s.item_names))
    if (next(iter(s.item_ids)), name) not in _terms():
        return False
    ontology = _tokens(name)
    if (
        not ontology
        or ontology & _KINDS != shape & _KINDS
        or ontology & _CHEESE_VARIETIES != shape & _CHEESE_VARIETIES
    ):
        return False
    # Extra ontology facets are admitted only when compatible with the food's
    # own assertion. A 3.5% ontology cannot corroborate a 3.25% primary food.
    if "fortified" in ontology and not shape & {"fort_ad", "fort_d"}:
        return False
    if shape & {"fort_ad", "fort_d"} and not ontology & (
        {"fortified"} | shape & {"fort_ad", "fort_d"}
    ):
        return False
    if ontology - {"cow", "pasteurized", "fortified", "fat_basis"} - shape:
        return False
    # Commodity or percentage must be specific; the shared dairy superclass
    # and a taxon cannot identify plain, sweetened, or reduced-fat products.
    return bool(
        (ontology & shape) - _KINDS - {"cow", "fat_basis", "fluid", "lower_fat"}
    )


def _label(row, kind, expected_fdc):
    if (
        not row
        or row.get("data_type") != kind
        or row.get("food_category_id") != "1"
        or row.get("fdc_id") != expected_fdc
        or not _ID.fullmatch(expected_fdc)
    ):
        return None
    text = row.get("description", "")
    if kind == "sub_sample_food":
        text = _ANALYTE.sub("", text)
    text = _GEO.sub("", text)
    text = _SAMPLE_ID.sub("", text)
    text = re.sub(r"\s*\(WAVE [0-9]+[A-Z]\)\s*$", "", text, flags=re.I)
    return _tokens(text, sample=True)


def _matches(shape, observed, *, complete):
    if observed is None:
        return False
    extra = set(_PRESENTATIONS.values()) if "cheese" in shape else set()
    if observed - shape - extra:
        return False
    required = shape - {"fluid", "fat_basis", "fort_ad", "fort_d"}
    if any(field.endswith("%") for field in shape):
        required = required - {"lower_fat"}
    return not complete or required <= observed


def _branch_consistent(a, b, *, partial=False):
    return all(
        not (a & axis) or (partial and not b & axis) or a & axis == b & axis
        for axis in (_FORMATS, _AGES)
    )


def _portion(rows, units, fid, observed_formats, row_counts):
    seen = set()
    evidence = []
    for row in rows:
        unit = (units.get(row["measure_unit_id"]) or {}).get("name")
        measure = (unit, row["modifier"], row["portion_description"])
        if (
            row["fdc_id"] != fid
            or not _ID.fullmatch(row["id"])
            or row_counts[row["id"]] != 1
            or row["footnote"]
            or measure in seen
            or unit not in {"cup", "container", "slice"}
            or row["modifier"]
            or row["portion_description"] not in {"", "shredded"}
            or unit == "slice"
            and "slice" not in observed_formats
            or row["portion_description"]
            and row["portion_description"] not in observed_formats
            or not _NUM.fullmatch(row["amount"])
            or Decimal(row["amount"]) != 1
            or not _NUM.fullmatch(row["gram_weight"])
            or Decimal(row["gram_weight"]) <= 0
            or not _ID.fullmatch(row["data_points"])
        ):
            return None
        seen.add(measure)
        measure_label = " ".join(filter(None, (unit, row["portion_description"])))
        evidence.append(
            f"food_portion.csv/{row['id']} 1 {measure_label} {row['gram_weight']} g (n={row['data_points']})"
        )
    return "; ".join(sorted(evidence))


def dairy_input_portions(read, foods, subjects, samples, portions):
    candidates = {}
    for fid, s in subjects.items():
        f = foods.get(fid)
        if (
            f
            and f["fdc_id"] == fid
            and _ID.fullmatch(fid)
            and f["data_type"] == "foundation_food"
            and f["food_category_id"] == "1"
            and (shape := _parent_shape(f["description"]))
            and _subject_ok(s, f, shape)
        ):
            candidates[fid] = shape
    if not candidates:
        return {}
    units = _index(read("measure_unit.csv", "id name"), "id")
    typed = _index(read("sample_food.csv", "fdc_id"), "fdc_id")
    markets = _index(read("market_acquisition.csv", _MARKET), "fdc_id")
    components = {r["fdc_id"] for r in read("food_component.csv", _COMPONENTS)}
    subs = defaultdict(list)
    acqs = defaultdict(list)
    child_count = Counter()
    for r in read("sub_sample_food.csv", "fdc_id fdc_id_of_sample_food"):
        subs[r["fdc_id_of_sample_food"]].append(r["fdc_id"])
        child_count[r["fdc_id"]] += 1
    for r in read(
        "acquisition_samples.csv", "fdc_id_of_sample_food fdc_id_of_acquisition_food"
    ):
        acqs[r["fdc_id_of_sample_food"]].append(r["fdc_id_of_acquisition_food"])

    def branch(s, shape):
        sid = s["fdc_id"]
        root = _label(s, "sample_food", sid)
        if (
            not typed.get(sid)
            or not foods.get(sid)
            or foods[sid]["description"] != s.get("description")
            or foods[sid].get("food_category_id") != s.get("food_category_id")
            or s.get("incomplete_input_set")
            or s.get("qualified_input")
            or not _matches(shape, root, complete=True)
            or not subs[sid]
            or not acqs[sid]
            or len(acqs[sid]) != len(set(acqs[sid]))
        ):
            return False
        # Presentations and ages may differ across independent sample roots.
        # Within this sample, every explicit assertion must describe one form.
        descriptors = set(root)
        for cid in subs[sid]:
            child = _label(foods.get(cid), "sub_sample_food", cid)
            if (
                child_count[cid] != 1
                or not _matches(shape, child, complete=True)
                or not _branch_consistent(root, child)
            ):
                return False
            descriptors.update(child)
        for aid in acqs[sid]:
            child = _label(foods.get(aid), "market_acquisition", aid)
            market = markets.get(aid)
            if not (
                market
                and market["acquisition_date"]
                and _matches(shape, child, complete=True)
                and _branch_consistent(root, child)
            ):
                return False
            label = _tokens(market["brand_description"], sample=True)
            if not _matches(shape, label, complete=False) or not _branch_consistent(
                child, label, partial=True
            ):
                return False
            descriptors.update(child, label)
        return all(len(descriptors & axis) <= 1 for axis in (_FORMATS, _AGES))

    row_counts = Counter(row["id"] for rows in portions.values() for row in rows)
    result = {}
    for fid, shape in candidates.items():
        links = samples.get(fid, ())
        observed_formats = set().union(
            *(
                (_label(s, "sample_food", s["fdc_id"]) or set()) & _FORMATS
                for s in links
            )
        )
        weight = _portion(
            portions.get(fid, ()), units, fid, observed_formats, row_counts
        )
        if (
            fid not in components
            and weight
            and links
            and len({s["fdc_id"] for s in links}) == len(links)
            and not any(
                count > 1
                for count in Counter(
                    aid for sample in links for aid in acqs[sample["fdc_id"]]
                ).values()
            )
            and all(branch(s, shape) for s in links)
        ):
            result[fid] = (
                f"USDA-DAIRY-EDIBLE-INPUT-v1: food.csv/{fid}; {weight}; same-FDC FoodOn and {len(links)} sample, subsample and market branches"
            )
    return result


def vendor_dairy_form(card, names, facets):
    shape = _parent_shape(card["description_en"])
    if not (
        shape
        and card["data_type"] == "foundation_food"
        and card["state_code"] == "unspecified"
        and card.get("composition_basis") == "reported_edible_food"
        and card.get("family_method") in ("source_head", "source_subtype")
        and card.get("label_status") == "curated_full"
        and card.get("unresolved_terms_en") == ""
        and not facets
        and card["name_ru"] in names
    ):
        return False
    family = _tokens(card.get("family_evidence_en"))
    if not family or not family <= shape or family & _KINDS != shape & _KINDS:
        return False
    ru_family = _tokens(card.get("source_family_ru"), russian=True)
    if not ru_family or ru_family != family:
        return False
    for name in names:
        ru = _tokens(name, russian=True)
        if ru != shape:
            return False
    return True
