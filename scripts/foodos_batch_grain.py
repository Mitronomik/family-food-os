"""Evidence for a manufactured cereal's measured edible INPUT, before home cooking."""

import hashlib
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from scripts.foodos_batch_egg_portions import _MARKET
from scripts.usda_release_observations import _ID, _NUM, _index

_OBO = "http://purl.obolibrary.org/obo/"
_COMPONENTS = (
    "id fdc_id name pct_weight is_refuse gram_weight data_points min_year_acqured"
)
_NUTRIENTS = "id fdc_id nutrient_id amount data_points derivation_id min max median footnote min_year_acquired"
_TERMS_SHA = "9cca509e2afadb5c1ce3e185a2100ef69fadaa08c08c71c232dcb543baae5486"


@lru_cache(maxsize=1)
def _terms():
    raw = (
        Path(__file__).resolve().parents[1]
        / "data/curation/foodos-v7/foundation-grain-terms.json"
    ).read_bytes()
    if hashlib.sha256(raw).hexdigest() != _TERMS_SHA:
        raise ValueError("Нарушена целостность терминов зерновой категории USDA.")
    return {
        (_OBO + item, name, _OBO + taxon)
        for item, name, taxon in json.loads(raw)["terms"]
    }


def _shape(description):
    """Distinguish the commodity, industrial form, and every qualifier."""
    parts = description.lower().split(", ")
    if len(parts) < 2:
        return None
    if parts[0] == "flour" and parts[2:] in ([], ["whole grain"]):
        crop = parts[1]
        form = "whole flour" if parts[2:] else "flour"
        if len(parts) == 2 and crop.startswith("whole grain "):
            crop, form = crop.removeprefix("whole grain "), "whole flour"
    elif parts[1:] in (
        ["whole grain"],
        ["whole grain", "rolled", "old fashioned"],
        ["whole grain", "steel cut"],
    ):
        crop = parts[0]
        form = parts[-1]
    elif len(parts) == 2 and parts[1] == "flour":
        crop, form = parts
    else:
        return None
    return (crop, form) if re.fullmatch(r"[a-z]+", crop) else None


def _ontology(subject, food, shape):
    if (
        subject.category != "20"
        or subject.description != food["description"]
        or subject.parents != {_OBO + "NCBITaxon_35493"}
        or subject.source_classes != {"cereal grain food product"}
        or subject.source_ids != {_OBO + "FOODON_00001093"}
        or not len(subject.item_ids)
        == len(subject.item_names)
        == len(subject.taxa)
        == 1
    ):
        return None
    item, name, taxon = (
        next(iter(x)) for x in (subject.item_ids, subject.item_names, subject.taxa)
    )
    crop, form = shape
    label = {
        "whole grain": f"{crop} seed (dried)",
        "flour": f"{crop} flour",
        "whole flour": f"{crop} flour",
        "old fashioned": f"rolled {crop}",
        "steel cut": f"steel cut {crop}",
    }[form]
    if name == label and (item, name, taxon) in _terms():
        return item, name, taxon
    return None


def vendor_grain_form(card, names, facets, seed):
    if (
        seed is None
        or seed.category_code != "grains"
        or seed.default_unit != "g"
        or card.get("data_type") != "foundation_food"
        or card.get("state_code") != "unspecified"
        or facets
        or card.get("composition_basis") != "reported_edible_food"
        or card.get("family_method") != "source_head"
        or card.get("label_status") != "curated_full"
        or card.get("unresolved_terms_en") != ""
        or names != {card.get("name_ru")}
    ):
        return False
    shape = _shape(card["description_en"])
    if not shape:
        return False
    crop, form = shape
    ru = card["name_ru"].casefold()
    family = (card.get("source_family_ru") or "").casefold()
    canonical = seed.canonical_name.casefold()
    head = (card.get("family_evidence_en") or "").lower()
    if "flour" in form:
        return (
            head == "flour"
            and family == "мука"
            and card.get("family_status") == "broad_source_group"
            and ru == canonical
            and ru.startswith("мука ")
            and ("цельнозернов" in ru) == (form == "whole flour")
        )
    if not family or head != crop or card.get("family_status") != "source_family":
        return False
    if form == "whole grain":
        return ru == family + ", цельное зерно" and canonical in {
            ru,
            family + " цельное",
        }
    if form == "old fashioned":
        return (
            canonical.endswith(" хлопья")
            and ru
            == canonical + " цельнозерновые, плющеные традиционные (old-fashioned)"
        )
    return canonical == ru == family + " цельнозерновой дроблёный (steel-cut)"


def _links(rows, parent, child):
    groups = defaultdict(list)
    owners = Counter()
    for row in rows:
        groups[row[parent]].append(row[child])
        owners[row[child]] += 1
    return groups, owners


def _water_assays(read, subs):
    # The sample's own moisture analysis shows the sampled commodity was
    # actually measured. Its moisture value is not a recipe quantity or yield.
    method = _index(read("lab_method.csv", "id description technique"), "id")
    methods = {
        r["lab_method_id"]
        for r in read("lab_method_nutrient.csv", "lab_method_id nutrient_id")
        if r["nutrient_id"] == "1051"
        and (m := method.get(r["lab_method_id"]))
        and (m["description"], m["technique"]) == ("AOAC 934.06 mod", "Vacuum oven")
    }
    results = _index(
        read(
            "sub_sample_result.csv",
            "food_nutrient_id adjusted_amount lab_method_id nutrient_name",
        ),
        "food_nutrient_id",
    )
    nutrients = _index(read("food_nutrient.csv", _NUTRIENTS), "id")
    found = defaultdict(list)
    for row in nutrients.values():
        if not row or row["fdc_id"] not in subs or row["nutrient_id"] != "1051":
            continue
        r = results.get(row["id"])
        if (
            r
            and r["nutrient_name"].casefold() in {"water", "moisture"}
            and r["lab_method_id"] in methods
            and _NUM.fullmatch(row["amount"])
            and 0 < Decimal(row["amount"]) < 100
            and _NUM.fullmatch(r["adjusted_amount"])
            and Decimal(r["adjusted_amount"]) == Decimal(row["amount"])
            and not row["footnote"]
        ):
            found[row["fdc_id"]].append(row["id"])
    return found


def _matching_record(foods, fid, kinds, shape):
    row = foods.get(fid)
    return bool(
        _ID.fullmatch(fid)
        and row
        and row["fdc_id"] == fid
        and (row["data_type"], row["food_category_id"]) in kinds
        and _shape(row["description"]) == shape
    )


def _market_matches(record, shape):
    if (
        not record
        or not all(record[k].strip() for k in ("brand_description", "acquisition_date"))
        or not any(
            (record.get(k) or "").strip() for k in ("upc_code", "acquisition_number")
        )
    ):
        return False
    # brand_description is not a food name. Where it also explicitly identifies
    # a different presentation or commodity, the acquisition contradicts the sample.
    words = set(re.findall(r"[a-z]+", record["brand_description"].lower()))
    crop, form = shape
    if words & {
        "cooked",
        "instant",
        "quick",
        "sweetened",
        "salted",
        "mixture",
        "mix",
        "flavoured",
        "flavored",
        "malted",
        "puffed",
        "toasted",
        "roasted",
        "bran",
        "pearled",
        "enriched",
        "bleached",
        "fortified",
        "pregelatinized",
    }:
        return False
    if (
        "flour" in words
        and "flour" not in form
        or "rolled" in words
        and form != "old fashioned"
    ):
        return False
    if ("steel" in words or "cut" in words) and form != "steel cut":
        return False
    # The source glossary supplies terms of cereal species; unrelated parts of
    # branded names need not be interpreted as process or ingredient claims.
    crops = {
        name.split()[0]
        for _, name, _ in _terms()
        if re.fullmatch(r"[a-z]+ (?:flour|seed)(?: \(dried\))?", name)
    }

    def singular(word):
        return word.removesuffix("s")

    return all(
        singular(word) == singular(crop) for word in words if singular(word) in crops
    )


def grain_input_witnesses(read, foods, subjects, samples):
    candidates = {}
    for fid, subject in subjects.items():
        food = foods.get(fid)
        if (
            food
            and food["fdc_id"] == fid
            and _ID.fullmatch(fid)
            and food["data_type"] == "foundation_food"
            and food["food_category_id"] == "20"
            and (shape := _shape(food["description"]))
            and (ontology := _ontology(subject, food, shape))
        ):
            candidates[fid] = (shape, ontology)
    if not candidates:
        return {}
    typed = _index(read("sample_food.csv", "fdc_id"), "fdc_id")
    market = _index(read("market_acquisition.csv", _MARKET), "fdc_id")
    components = {r["fdc_id"] for r in read("food_component.csv", _COMPONENTS)}
    subs, sub_owners = _links(
        read("sub_sample_food.csv", "fdc_id fdc_id_of_sample_food"),
        "fdc_id_of_sample_food",
        "fdc_id",
    )
    buys, buy_owners = _links(
        read(
            "acquisition_samples.csv",
            "fdc_id_of_sample_food fdc_id_of_acquisition_food",
        ),
        "fdc_id_of_sample_food",
        "fdc_id_of_acquisition_food",
    )
    assays = _water_assays(read, sub_owners)
    sample_owners = Counter(
        row["fdc_id"] for linked in samples.values() for row in linked
    )
    witnesses = {}
    for fid, (shape, ontology) in candidates.items():
        if fid in components:
            continue
        rows = samples.get(fid, ())
        seen = set()
        proof = []
        for sample in rows:
            sid = sample["fdc_id"]
            if (
                sid == fid
                or sample_owners[sid] != 1
                or sid in seen
                or not typed.get(sid)
                or sid in components
                or not _matching_record(foods, sid, {("sample_food", "20")}, shape)
                or sample["data_type"] != "sample_food"
                or sample["food_category_id"] != "20"
                or sample["description"] != foods[sid]["description"]
                or sample.get("qualified_input") is not False
                or sample.get("incomplete_input_set")
                or not subs[sid]
                or not buys[sid]
            ):
                break
            seen.add(sid)
            if any(
                sub in components
                or sub_owners[sub] != 1
                or not _matching_record(
                    foods,
                    sub,
                    {("sub_sample_food", ""), ("sub_sample_food", "20")},
                    shape,
                )
                for sub in subs[sid]
            ):
                break
            sample_assays = [a for sub in subs[sid] for a in assays[sub]]
            if not sample_assays or any(
                aid in components
                or buy_owners[aid] != 1
                or not _matching_record(
                    foods, aid, {("market_acquisition", "20")}, shape
                )
                or not _market_matches(market.get(aid), shape)
                for aid in buys[sid]
            ):
                break
            proof.append(
                (sid, sorted(subs[sid]), sorted(buys[sid]), sorted(sample_assays))
            )
        else:
            if proof:
                digest = hashlib.sha256(
                    json.dumps(sorted(proof), separators=(",", ":")).encode()
                ).hexdigest()
                witnesses[fid] = (
                    f"USDA-EDIBLE-MASS-GRAIN-v1 food.csv/{fid} {ontology}; "
                    f"input_food/sample_food/{','.join(sorted(seen, key=int))}; sub_sample_food, "
                    f"market_acquisition and matched water assays sha256={digest}"
                )
    return witnesses
