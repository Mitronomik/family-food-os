"""Measured edible inputs of Grade A large eggs in the pinned Foundation release."""

import re
from collections import Counter, defaultdict
from decimal import Decimal

from scripts.usda_release_observations import _ID, _NUM, _index

_FOODON = "http://purl.obolibrary.org/obo/FOODON_"
_TAXON = "http://purl.obolibrary.org/obo/NCBITaxon_"
_PARENT = re.compile(r"eggs, grade a, large, egg (whole|white|yolk)")
# Each FoodOn identifier denotes a part. Species, size and sample treatment
# remain independent checks; these are not food identifiers or gram defaults.
_PARTS = {
    "whole": ("03316061", "chicken egg", "whole without shell"),
    "white": ("03310155", "chicken egg white", "white"),
    "yolk": ("02020158", "chicken egg yolk (raw)", "yolk"),
}
_MARKET = "fdc_id brand_description expiration_date label_weight location acquisition_date sales_type sample_lot_nbr sell_by_date store_city store_name store_state upc_code acquisition_number"


def _sample_labels(part):
    full = f"egg grade a large {part} raw fresh"
    short = {f"eggs {part}", f"egg {part}"}
    if part != "whole":
        short.add(f"eggs {part}s")
    return full, short


def _label(food, kind):
    if not food or food.get("data_type") != kind or food.get("food_category_id") != "1":
        return ""
    return " ".join(re.sub("[,;]", " ", food["description"].casefold()).split())


def _market_compatible(row):
    # Retailer-only labels do not establish form. Where the label states a
    # product/size/treatment, accept only the corresponding shell-egg wording.
    if not row:
        return False
    label = row["brand_description"].casefold()
    if re.search(
        r"[0-9%]|\b(?:milk|cream|flour|blend|mix|oil|substitute|eggs?|duck|quail|goose|turkey|chicken|grade|small|medium|large|jumbo|yolks?|whites?|cooked|frozen|salted|sugared|pasteuri[sz]ed|powdered|dried|liquid)\b",
        label,
    ):
        return bool(
            re.fullmatch(
                r"(?:fresh )?(?:(?:white|brown) )?eggs(?: grade a)? large",
                label.strip(),
            )
        )
    return True


def _confirmed(samples, part, graph):
    subtypes, children, acquisitions, foods, market = graph
    full, short = _sample_labels(part)
    if not samples or len({s["fdc_id"] for s in samples}) != len(samples):
        return False
    for sample in samples:
        sid = sample["fdc_id"]
        label = _label(sample, "sample_food")
        if (
            not subtypes.get(sid)
            or not _ID.fullmatch(sid)
            or sample.get("incomplete_input_set")
            or sample.get("qualified_input")
            or label not in {full, *short}
        ):
            return False
        sub = children.get(sid, [])
        links = acquisitions.get(sid, [])
        if (
            not sub
            or len(set(links)) != len(links)
            or not all(_ID.fullmatch(k) for k in (*sub, *links))
        ):
            return False
        labels = {_label(foods.get(cid), "sub_sample_food") for cid in sub}
        if not labels <= {full, *short}:
            return False
        # A partial sample label needs an explicitly qualified child on this
        # same branch. An unrelated sample cannot corroborate it.
        if (label != full or not links) and full not in labels:
            return False
        for aid in links:
            if _label(
                foods.get(aid), "market_acquisition"
            ) != "eggs grade a large" or not _market_compatible(market.get(aid)):
                return False
    return any(acquisitions.get(s["fdc_id"]) for s in samples)


def egg_input_portions(read, foods, subjects, samples, portions):
    """Return one reproducible INPUT witness per fully corroborated primary food."""
    candidates = {}
    for fid, subject in subjects.items():
        food = foods.get(fid)
        if (
            not food
            or food["data_type"] != "foundation_food"
            or food["food_category_id"] != "1"
        ):
            continue
        match = _PARENT.fullmatch(food["description"].casefold())
        if not match:
            continue
        part = match[1]
        code, name, modifier = _PARTS[part]
        if (
            food["fdc_id"] == fid
            and _ID.fullmatch(fid)
            and subject.description == food["description"]
            and subject.category == "1"
            and subject.item_ids == {_FOODON + code}
            and subject.item_names == {name}
            and subject.taxa == {_TAXON + "9031"}
            and subject.parents == {_TAXON + "33208"}
            and subject.source_classes == {"chicken egg food product"}
        ):
            candidates[fid] = (part, modifier)
    if not candidates:
        return {}
    wanted = {s["fdc_id"] for f in candidates for s in samples.get(f, [])}
    subtypes = _index(read("sample_food.csv", "fdc_id"), "fdc_id")
    children = defaultdict(list)
    child_counts = Counter()
    for r in read("sub_sample_food.csv", "fdc_id fdc_id_of_sample_food"):
        cid = r["fdc_id"]
        child_counts[cid] += 1
        if r["fdc_id_of_sample_food"] in wanted:
            children[r["fdc_id_of_sample_food"]].append(cid)
    acquisitions = defaultdict(list)
    for r in read(
        "acquisition_samples.csv", "fdc_id_of_sample_food fdc_id_of_acquisition_food"
    ):
        if r["fdc_id_of_sample_food"] in wanted:
            acquisitions[r["fdc_id_of_sample_food"]].append(
                r["fdc_id_of_acquisition_food"]
            )
    market = _index(read("market_acquisition.csv", _MARKET), "fdc_id")
    units = _index(read("measure_unit.csv", "id name"), "id")
    graph = subtypes, children, acquisitions, foods, market
    evidence = {}
    for fid, (part, modifier) in candidates.items():
        links = samples.get(fid, [])
        ps = portions.get(fid, [])
        if len(ps) != 1 or any(
            child_counts[c] != 1 for s in links for c in children[s["fdc_id"]]
        ):
            continue
        row = ps[0]
        if (
            row["fdc_id"] != fid
            or not _ID.fullmatch(row["id"])
            or row["footnote"]
            or row["portion_description"]
            or row["modifier"].casefold() != modifier
            or not _NUM.fullmatch(row["amount"])
            or Decimal(row["amount"]) != 1
            or not _NUM.fullmatch(row["gram_weight"])
            or Decimal(row["gram_weight"]) <= 0
            or not _ID.fullmatch(row["data_points"])
            or (units.get(row["measure_unit_id"]) or {}).get("name") != "egg"
            or not _confirmed(links, part, graph)
        ):
            continue
        evidence[fid] = (
            f"USDA-EDIBLE-EGG-INPUT-v1: food.csv/{fid}; food_portion.csv/{row['id']} "
            f"(1 egg, {modifier}, {row['gram_weight']} g, {row['data_points']} measurements); "
            f"food_attribute.csv/{fid}; input_food.csv/{fid} -> {len(links)} sample_food; "
            "sub_sample_food and acquisition_samples checked against the same measured part"
        )
    return evidence


_RUSSIAN_PART = {
    "whole": r"целое",
    "white": r"(?:яичный )?белок",
    "yolk": r"(?:яичный )?желток",
}
_SIZE = r"(?:крупн(?:ое|ого)|размер(?:а)? large)"
_GRADE = r"класс(?:а| качества(?: usda)?)? a"


def _russian_form(label, part):
    # Both supplier dictionaries can describe one form in different word
    # orders. Consume every term; the optional bilingual gloss must agree.
    words = " ".join(label.casefold().replace(",", " ").split())
    body = words.removesuffix(" (grade a large)")
    p = _RUSSIAN_PART[part]
    egg = r"(?:яйцо|яйца)"
    return bool(
        re.fullmatch(
            rf"(?:{p} {_SIZE} {egg}|{p} {egg} {_SIZE}|{_SIZE} {p} {egg}|{egg} {p} {_SIZE}) {_GRADE}",
            body,
        )
    )


def vendor_egg_form(card, names, facets):
    """Match the measured parent to all direct supplier labels and facets."""
    match = _PARENT.fullmatch(card["description_en"].casefold())
    return bool(
        match
        and card["data_type"] == "foundation_food"
        and card["state_code"] == "unspecified"
        and card.get("family_evidence_en") == "Eggs"
        and card.get("family_method") == "source_head"
        and card.get("label_status") == "curated_full"
        and card.get("unresolved_terms_en") == ""
        and not facets
        and card["name_ru"] in names
        and all(_russian_form(label, match[1]) for label in names)
    )
