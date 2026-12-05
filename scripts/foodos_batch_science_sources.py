"""Read the pinned primary metadata accompanying FoodOS v7, in source order."""

import csv
import hashlib
import io
import re
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from functools import partial
from itertools import groupby
from operator import itemgetter
from types import MappingProxyType
from zipfile import ZipFile

from scripts.foodos_batch_dairy import dairy_input_portions
from scripts.foodos_batch_grain import grain_input_witnesses
from scripts.foodos_batch_egg_portions import egg_input_portions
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


@dataclass(frozen=True)
class PrimaryTaxonomySubject:
    description: str | None
    category: str | None
    item_ids: frozenset[str]
    item_names: frozenset[str]
    taxa: frozenset[str]
    parents: frozenset[str]
    source_classes: frozenset[str]
    source_ids: frozenset[str] = frozenset()

    @classmethod
    def from_record(cls, food, attributes):
        return cls(
            food.get("description"),
            food.get("food_category_id"),
            frozenset(attributes.get("FoodOn Ontology ID For FDC Item", ())),
            frozenset(attributes.get("FoodOn Ontology Name For FDC Item", ())),
            frozenset(attributes.get("NCBI Taxon", ())),
            frozenset(attributes.get("NCBI Taxon Parent", ())),
            frozenset(attributes.get("Ontology Name For Source", ())),
            frozenset(attributes.get("Ontology ID For Source", ())),
        )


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
        self.item_attributes = defaultdict(lambda: defaultdict(set))
        if dataset == "foundation":
            for attribute in _auxiliary(
                archive,
                self.prefix,
                "food_attribute.csv",
                "id fdc_id seq_num food_attribute_type_id name value",
            ):
                if attribute["name"] in {
                    "FoodOn Ontology ID For FDC Item",
                    "FoodOn Ontology Name For FDC Item",
                    "NCBI Taxon",
                    "NCBI Taxon Parent",
                    "Ontology Name For Source",
                    "Ontology ID For Source",
                }:
                    self.item_attributes[attribute["fdc_id"]][attribute["name"]].add(
                        attribute["value"]
                    )
        # Freeze the complete official assertion set before exposing mutable
        # projected card rows. Peers omitted by supplier staging still count.
        self.taxonomy_subjects = MappingProxyType(
            {
                fdc: PrimaryTaxonomySubject.from_record(foods.get(fdc) or {}, attrs)
                for fdc, attrs in self.item_attributes.items()
            }
        )
        self.egg_portions = {}
        self.dairy_portions = {}
        self.grain_inputs = {}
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
            for fdc in unresolved:
                for sample in self.samples[fdc]:
                    sample["incomplete_input_set"] = True
            self.egg_portions = egg_input_portions(
                partial(_auxiliary, archive, self.prefix),
                foods,
                self.taxonomy_subjects,
                self.samples,
                self.portions,
                release_sha256=self.digest,
            )
            self.grain_inputs = grain_input_witnesses(
                partial(_auxiliary, archive, self.prefix),
                foods,
                self.taxonomy_subjects,
                self.samples,
            )
            self.dairy_portions = dairy_input_portions(
                partial(_auxiliary, archive, self.prefix),
                foods,
                self.taxonomy_subjects,
                self.samples,
                self.portions,
            )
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


# Decode the primary food's comma-delimited form before accepting any mass
# witness. Only a declared food identity may precede the qualifiers; unknown
# qualifiers must not inherit a denominator from a matching label or cup.
_COOK = {"boiled", "baked", "roasted", "grilled", "steamed"}
_DRAIN = {"drained", "drained solids", "drained and rinsed"}
_INPUT_STATES = {"as sold", "ready-to-eat", "ready-to-serve"}
_OPERATIONS = {"raw", "cooked", "canned"} | _COOK | _DRAIN | _INPUT_STATES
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
    "meat only",
    "meat and skin",
    "boneless",
    "skinless",
}
_NO_SKIN = {
    "peeled",
    "without peel",
    "without skin",
    "flesh only",
    "meat only",
    "skinless",
}
_WITH_SKIN = {"unpeeled", "with peel", "with skin", "flesh and skin", "meat and skin"}
_PLANT_QUALIFIERS = {
    "mature",
    "immature",
    "fresh",
    "red",
    "green",
    "white",
    "yellow",
    "purple",
}
# Food-specific identifiers supported by the actual "food" and "sample_food"
# records of the pinned primary. None establishes a mass or state on its own.
_PLANT_TRAITS = {
    ("9", "pears"): {"bartlett"},
    ("9", "apples"): {"gala"},
    ("9", "mandarin"): {"seedless"},
    ("11", "peppers"): {"bell", "jalapeno", "seeded"},
    ("11", "arugula"): {"baby"},
    ("11", "lettuce"): {"romaine"},
    ("11", "potatoes"): {"gold"},
    ("11", "sweet potatoes"): {"orange flesh"},
}
_VENDOR_STATES = {
    "RAW": {"raw", "unspecified"},
    "DRAINED": {"canned", "cooked", "prepared", "unspecified"},
    "COOKED": {"cooked", "prepared", "unspecified"},
    "INPUT": {"ready", "prepared", "unspecified"},
}
# These words describe a preparation or denominator rather than a plain food name.
_FORM_IN_NAME = re.compile(
    r"\b(?:basis|fraction|matter|gross|experimental|uncooked|raw|drained|cooked|boiled|baked|roasted|grilled|steamed|unprepared|ready|dry|frozen|dehydrated|reconstituted|liquid|before|after|including|with|without|or)\b"
)


def _confirmed_plant_traits(base, qualifiers, food, samples):
    if (
        not qualifiers <= _PLANT_TRAITS.get((food.get("food_category_id"), base), set())
        or not samples
    ):
        return False
    for sample in samples:
        terms = [t.strip() for t in sample["description"].casefold().split(",")]
        if (
            sample.get("data_type") != "sample_food"
            or sample.get("qualified_input")
            or sample.get("incomplete_input_set")
            or not _ID.fullmatch(sample["fdc_id"])
            or sample["fdc_id"] == food["fdc_id"]
            or terms[0] != base
            or not qualifiers <= set(terms[1:])
        ):
            return False
    return True


def _operation_state(operations):
    if operations == ["raw"]:
        return "RAW"
    if (
        len(operations) == 1 or (len(operations) == 2 and operations[0] == "canned")
    ) and operations[-1] in _INPUT_STATES:
        return "INPUT"
    if not operations:
        return None
    drained = operations[-1] in _DRAIN
    cooking = operations[:-1] if drained else operations
    if drained and cooking[:1] == ["canned"]:
        cooking = cooking[1:]
    if drained and not cooking:
        return "DRAINED"
    # Allow one cooking method, optionally introduced by the generic 'cooked'.
    if (
        cooking == ["cooked"]
        or (len(cooking) == 1 and cooking[0] in _COOK)
        or (len(cooking) == 2 and cooking[0] == "cooked" and cooking[1] in _COOK)
    ):
        return "DRAINED" if drained else "COOKED"
    return None


def _primary_mass_state(card, food, samples):
    name = food["description"].strip().casefold()
    base, *terms = (term.strip() for term in name.split(","))
    if not base or _GROSS.search(name) or _FORM_IN_NAME.search(base):
        return None
    # Terms on either side of the state verb qualify the same measured food.
    # A packing medium describes a previous step. It can be disregarded for
    # the denominator only when the declared final operation removes it.
    if terms and terms[-1] in _DRAIN:
        terms = [
            "canned" if term in {"canned in water", "canned in oil"} else term
            for term in terms
        ]
    allowed = _EDIBLE_QUALIFIERS | _OPERATIONS
    if (
        base == "fish"
        and food.get("food_category_id") == "15"
        and terms[:1] == ["tuna"]
    ):
        allowed |= {"tuna", "light", "white"}
    if food.get("food_category_id") in {"9", "11"}:
        allowed |= _PLANT_QUALIFIERS
    unknown = set(terms) - allowed
    if unknown and not _confirmed_plant_traits(base, unknown, food, samples):
        return None
    qualifiers = set(terms)
    if {"mature", "immature"} <= qualifiers:
        return None
    if (qualifiers & _NO_SKIN and qualifiers & _WITH_SKIN) or {
        "with salt",
        "without salt",
    } <= qualifiers:
        return None
    state = _operation_state([term for term in terms if term in _OPERATIONS])
    return state if state and card["state_code"] in _VENDOR_STATES[state] else None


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


def _fresh_raw_sample_evidence(card, food, terms, samples):
    # A linked Foundation sample may spell out freshness for the same plain
    # raw produce. The parent and every sample must agree on the entire head.
    head = terms[0]
    group = food.get("food_category_id")
    if (
        group not in {"9", "11"}
        or food.get("data_type") != "foundation_food"
        or card.get("data_type") != "foundation_food"
        or card["state_code"] != "raw"
        or card.get("family_status") != "catalog_family"
        or card.get("family_method") != "source_head"
        or card.get("unresolved_terms_en") != ""
        or (card.get("family_evidence_en") or "").strip().casefold() != head
        or terms[1:] != ["raw"]
        or not re.fullmatch(r"[a-z]+", head)
        or head
        in {
            "cocktail",
            "concentrate",
            "extract",
            "juice",
            "mix",
            "mixture",
            "nectar",
            "powder",
            "pulp",
            "puree",
            "sauce",
            "soup",
            "syrup",
        }
        or not samples
    ):
        return None
    ids = set()
    for sample in samples:
        sample_id = sample["fdc_id"]
        parts = [term.strip().casefold() for term in sample["description"].split(",")]
        if (
            sample.get("data_type") != "sample_food"
            or sample.get("food_category_id") != group
            or sample.get("qualified_input") is not False
            or sample.get("incomplete_input_set")
            or not _ID.fullmatch(sample_id)
            or sample_id == food["fdc_id"]
            or sample_id in ids
            or parts != [head, "fresh", "raw"]
        ):
            return None
        ids.add(sample_id)
    sample_ids = ",".join(sorted(ids, key=int))
    return (
        f"USDA-EDIBLE-MASS-v2: food.csv/{food['fdc_id']}; "
        f"input_food.csv/{food['fdc_id']}->sample_food/{sample_ids} "
        "(all linked samples confirm the same fresh raw produce)"
    )


def _dry_input_evidence(card, food, samples):
    group = {"grains": "20", "legumes": "16"}.get(card.get("dry_seed_category"))
    if not group or group != food.get("food_category_id") or not samples:
        return None
    description = food["description"]
    head, *terms = description.casefold().split(", ")
    if (
        terms not in (["dry"], ["dry", "raw"])
        or _GROSS.search(description.casefold())
        or _FORM_IN_NAME.search(head)
    ):
        return None
    raw = terms == ["dry", "raw"]
    family = card.get("source_family_ru") or ""
    suffix = r"сух(?:ая|ие|ой|ое)"
    if raw:
        suffix += r", (?:без приготовления|сыр(?:ая|ые|ой|ое))"
    facets = [("form", "dry", "dry")]
    if raw:
        facets.append(("thermal", "raw", "raw"))
    if (
        food.get("data_type") != "foundation_food"
        or card.get("data_type") != "foundation_food"
        or card.get("description_en") != description
        or card.get("composition_basis") != "reported_edible_food"
        or card.get("state_code") != ("raw" if raw else "dry")
        or card.get("family_status") not in {"source_family", "catalog_family"}
        or card.get("family_method") != "source_head"
        or card.get("label_status") != "curated_full"
        or card.get("unresolved_terms_en") != ""
        or (card.get("family_evidence_en") or "").casefold() != head
        or not re.fullmatch(r"[a-z]+(?: [a-z]+)*", head)
        or re.search(
            r"\b(?:flour|meal|powder|milled|ground|puffed|flaked|soaked|salted|cooked|mix|blend)\b",
            head,
        )
        or not family
        or not re.fullmatch(
            re.escape(family) + r",? " + suffix,
            card.get("name_ru") or "",
            re.IGNORECASE,
        )
        or card.get("dry_seed_facets") != tuple(facets)
    ):
        return None
    sample_ids = set()
    exact = False
    for sample in samples:
        sample_id = sample["fdc_id"]
        parts = sample["description"].casefold().split(", ")
        # A brown pulse subsample can corroborate the dry state of its parent
        # only alongside an exact unqualified sample. Preserve all linked IDs.
        same = parts == [head, *terms]
        if (
            sample.get("data_type") != "sample_food"
            or sample.get("food_category_id") != group
            or sample.get("qualified_input") is not False
            or sample.get("incomplete_input_set")
            or not _ID.fullmatch(sample_id)
            or sample_id == food["fdc_id"]
            or sample_id in sample_ids
            or not (same or (group == "16" and parts == [head, "brown", *terms]))
        ):
            return None
        sample_ids.add(sample_id)
        exact |= same
    if not exact:
        return None
    return (
        f"USDA-EDIBLE-MASS-v3: food.csv/{food['fdc_id']}; "
        f"input_food.csv/{food['fdc_id']}->sample_food/{','.join(sorted(sample_ids, key=int))} "
        "(same dry input form; all linked samples checked)"
    )


def measured_state(card, food, portions, samples):
    """The source descriptor identifies the sample. Independent weights or sample links establish its basis."""
    state = _primary_mass_state(card, food, samples)
    if not state:
        if evidence := _dry_input_evidence(card, food, samples):
            return "INPUT", evidence
        return None, None
    name = food["description"].strip().casefold()
    fdc = food["fdc_id"]
    terms = [t.strip() for t in name.split(",")]
    trait = set(terms[1:]) & _PLANT_TRAITS.get(
        (food.get("food_category_id"), terms[0]), set()
    )
    trait_proof = (
        f"; input_food.csv/{fdc}->sample_food (all linked samples confirm plant traits)"
        if trait
        else ""
    )
    for row in samples:
        if (
            row.get("data_type") == "sample_food"
            and not row.get("qualified_input", False)
            and _ID.fullmatch(row["fdc_id"])
            and row["fdc_id"] != fdc
            and row["description"].strip().casefold() == name
        ):
            return (
                state,
                f"USDA-EDIBLE-MASS-v1: food.csv/{fdc}; input_food.csv/{fdc}->sample_food/{row['fdc_id']} (same measured form){trait_proof}",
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
                f"USDA-EDIBLE-MASS-v1: food.csv/{fdc}; food_portion.csv/{row['id']} (gram_weight of the reported form){trait_proof}",
            )
    if state == "RAW":
        evidence = _fresh_raw_sample_evidence(card, food, terms, samples)
        if evidence:
            return state, evidence
    return None, None
