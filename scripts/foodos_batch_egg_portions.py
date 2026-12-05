"""Measured edible inputs of Grade A large eggs in the pinned Foundation release."""

import hashlib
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


# USDA Foundation 2026-10-29, market_acquisition.csv. Only these reviewed
# retailer-only labels carry no food-form claim. Fingerprint the complete
# trimmed/casefolded label, retaining punctuation and every product modifier.
# The same label in another primary edition requires its own qualification.
_NEUTRAL_MARKET_LABELS = {
    "c3158a5d1b758f56ef20ec76d93603d2bf872e739d51f5f3079e3ef46181351a": frozenset(
        (
            "15d8e6d3cf2cc715e666bd390ba96fa1485ab18706e0f7cbc0f040aa870845a4",
            "2c5316e201291b44707b0bfe2bd5b910f0c90254640b129885e6e766dd8fe0d1",
            "32839cd1f2e30bd0ce4a932ede65246f75fab2b16fbc9b306315237d162d532e",
            "37ce75d679212974f57d45ade2a45283ffc577886f446bcd6b887c4db531cfdb",
            "3e43988b46ab2af7de6872292e13cded60b855d1cc2876c849a60596fc19ac9c",
            "46497eba130c2f1b626942d5e45257bdb042d8871bb4785ae93b5155e9c0a137",
            "4d9796280492c2cd6109c396953d2c8f4cd05d3ead7bfcc34a1fda7d29d45136",
            "4e8de3c3e01be5ea910a73f538e3f40cebe223410353c7594c7e570af6001728",
            "50f610210b17093bef6a97da696a618f242f005e8e8620a6a59c86441ed7f60d",
            "64954dadd3723eeb5dd0b75497dce61e722a04621c9d1d0c43a2acc16adf4773",
            "68da86e1a4e8773f74a140783ccbd0a6a071b3950c6a85d0d0cfb80d3b6257bd",
            "738f38c72cea6eb4d1ee701ae2e6aaa6d6c91acc9ada65fe4ef3cdd89784914a",
            "83a126d82f6cdfcf08dd2582637c3e8f3a07f7337bd5b58083278e658aee3e26",
            "95a0d22fb1683ecfcd67e6c41f371007b2d160301dec40b96fbe476e60996a3a",
            "a1341cecdc89a7bf14a859d6850710adfbd2bb64b37f1ca6a32a23adf892c96f",
            "a38a855129165c8250095187f6d8c48d60b268668864b3f0d1feb46695cf89ec",
            "c1db2a882db21166005b2decbabfbb1523dd94924c67897e7bce20a21c2f2157",
            "fcd68010cc4de9cf1659008076bfd7271bedfe90c5459cc511b1992dbaacc1ae",
        )
    ),
}


def _market_compatible(row, neutral_labels):
    if not row:
        return False
    label = row["brand_description"].strip().casefold()
    if re.fullmatch(r"(?:fresh )?(?:(?:white|brown) )?eggs(?: grade a)? large", label):
        return True
    return hashlib.sha256(label.encode("utf-8")).hexdigest() in neutral_labels


def _confirmed(samples, part, graph, neutral_labels):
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
            ) != "eggs grade a large" or not _market_compatible(
                market.get(aid), neutral_labels
            ):
                return False
    return any(acquisitions.get(s["fdc_id"]) for s in samples)


def egg_input_portions(read, foods, subjects, samples, portions, *, release_sha256):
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
    neutral_labels = _NEUTRAL_MARKET_LABELS.get(release_sha256, frozenset())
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
            or not _confirmed(links, part, graph, neutral_labels)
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
