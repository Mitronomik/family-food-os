"""Resolve a pinned supplier card to an ingredient under the #356 identity policy."""

import json
import re
import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from io import BytesIO, TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

from app.domain.food_ingredients import normalize_unicode_search_key
from app.seed.food_ingredients import load_seed_entries
from app.services.nutrition_publication import (
    PublicationIngredientAction,
    ReviewedIngredientSpec,
)

from scripts.foodos_v7_catalog import food_records
from scripts.foodos_v7_observations import _RELEASES, _REVIEW
from scripts.import_foodos_v7 import FOODOS_V7, _copy_verified


@dataclass(frozen=True)
class PlantForm:
    species: str
    synonyms: tuple[str, ...]
    russian: tuple[str, ...]
    category: str
    group: str
    part: str

    @property
    def key(self):
        return f"plant-v1/{self.category}/{self.species}/{self.part}/raw/unpreserved/single/edible"

    @property
    def code(self):
        return f"{self.species.upper()}_RAW"

    def matches_name(self, value):
        # Public botanical vocabulary and Russian grammar. Private names stay
        # inside the verified supplier archive, including in tests.
        plant = "|".join(re.escape(word) for word in self.russian)
        raw = r"сыр(?:ая|ой|ое|ые)"
        return bool(
            re.fullmatch(
                rf"(?:(?:{plant})[ ,]+{raw}(?: продукт)?|{raw} (?:{plant}))",
                _key(value),
            )
        )


# Source descriptions must match the complete production; an unparsed salt,
# variety, processing or tissue modifier cannot disappear during comparison.
_PLANTS = (
    PlantForm(
        "feijoa",
        ("feijoa", "pineapple guava", "guavasteen", "acca sellowiana"),
        ("фейхоа",),
        "fruit",
        "9",
        "fruit",
    ),
    PlantForm(
        "cherimoya",
        ("cherimoya", "cherimolia", "annona cherimola"),
        ("черимойя", "черимоя"),
        "fruit",
        "9",
        "fruit",
    ),
    PlantForm(
        "kohlrabi",
        ("kohlrabi", "turnip cabbage", "german turnip"),
        ("кольраби",),
        "vegetables",
        "11",
        "stem",
    ),
)
_RAW = {f"{plant.species}, raw": plant for plant in _PLANTS}
# Broader words identify possible collisions only. E.g. an unspecified
# "annona" is insufficient to identify a particular accepted fruit.
_POSSIBLE_WORDS = {
    "feijoa": r"фейхоа|акк[аиу] селлов[а-я]*|ананас[а-я]* гуав[а-я]*|гуав[а-я]* ананас[а-я]*",
    "cherimoya": r"черимо(?:й?[яиюе]|йей)|аннон[а-я]*|черимол[а-я]*|custard[- ]apple",
    "kohlrabi": r"кольраби|капустн[а-я]* реп[а-я]*|репн[а-я]* капуст[а-я]*",
}
_SPECIES_WORD = {
    plant: re.compile(
        r"(?<!\w)(?:"
        + "|".join(re.escape(word) + "s?" for word in plant.synonyms)
        + "|"
        + _POSSIBLE_WORDS[plant.species]
        + r")(?!\w)"
    )
    for plant in _PLANTS
}
_PLANT_BY_KEY = {plant.key: plant for plant in _PLANTS}
_COOKED_DESCRIPTIONS = {
    plant: {
        f"{alias}, cooked, boiled, drained, {seasoning}"
        for alias in plant.synonyms
        for seasoning in ("with salt", "without salt")
    }
    for plant in _PLANTS
}
_COOKED_NAMES = {
    plant: re.compile(
        r"(?:(?:"
        + "|".join(plant.russian)
        + r")[ ,]+(?:отварн|варен)(?:ая|ый|ое|ые)"
        + r"|(?:отварн|варен)(?:ая|ый|ое|ые) (?:"
        + "|".join(plant.russian)
        + r"))(?: (?:с солью|без соли))?"
    )
    for plant in _PLANTS
}

_RAW_QUALIFIER = re.compile(
    r"\b(?:сыр(?:ой|ая|ое|ые|ом|ую|ых|ого|ым|ыми)|необработанн[а-я]*|uncooked|raw)\b"
    r"|\bбез (?:тепловой|термической) обработки\b"
)
_SOURCE_FIELDS = ("data_type", "description", "food_category_id", "publication_date")


def _key(value):
    try:
        return normalize_unicode_search_key(value)
    except ValueError:
        return ""


def _dictionary(archive):
    # Parse the verified image, never reopen the caller's path after verification.
    with BytesIO() as image:
        with archive.open("rb") as source:
            _copy_verified(source, image, FOODOS_V7.zip_size, FOODOS_V7.zip_sha256)
        image.seek(0)
        names = defaultdict(set)
        heads = defaultdict(set)
        qualifiers = defaultdict(set)
        with ZipFile(image) as package:
            for path in package.namelist():
                if path == "FoodOS_v7/classifier/qualifiers.txt":
                    with (
                        package.open(path) as raw,
                        TextIOWrapper(raw, encoding="utf-8-sig") as text,
                    ):
                        for line in text:
                            if line.strip() and not line.startswith("#"):
                                sources, russian = line.strip().split("|")
                                for term in sources.split("="):
                                    qualifiers[_key(term)].add(_key(russian))
                if path in (
                    "FoodOS_v7/classifier/heads.txt",
                    "FoodOS_v7/classifier/extra_heads.txt",
                ):
                    with (
                        package.open(path) as raw,
                        TextIOWrapper(raw, encoding="utf-8-sig") as text,
                    ):
                        for line in text:
                            if not line.strip() or line.startswith("#"):
                                continue
                            sources, russian, *aliases = line.strip().split("|")
                            for source in sources.split("="):
                                heads[_key(source)].add(
                                    (
                                        _key(russian),
                                        tuple(_key(v) for v in aliases[0].split(";"))
                                        if aliases
                                        else (),
                                    )
                                )
                if not re.fullmatch(r"FoodOS_v7/classifier/[a-z_]+_names\.tsv", path):
                    continue
                with (
                    package.open(path) as raw,
                    TextIOWrapper(raw, encoding="utf-8-sig") as text,
                ):
                    for line in text:
                        columns = line.rstrip("\r\n").split("\t")
                        if (
                            len(columns) >= 2
                            and columns[0].isascii()
                            and columns[0].isdigit()
                        ):
                            names[int(columns[0])].add(columns[1].strip())
        return names, heads, qualifiers


def _reuse(seed):
    return ReviewedIngredientSpec(
        PublicationIngredientAction.REUSE_EXISTING,
        seed.canonical_code,
        seed.canonical_name,
        seed.category_code,
        seed.default_unit,
        seed.density_g_per_ml,
        seed.edible_fraction,
        seed.allergens_reviewed,
        seed.allergen_codes,
        seed.storage_profile_code,
    )


class CatalogueIdentities:
    """One local index over a verified v7 database and the accepted platform seed."""

    def __init__(self, connection: sqlite3.Connection, archive: Path):
        self._names, self.heads, self.qualifiers = _dictionary(archive)
        self._seeds = {
            int(s.nutrition.source_id): s
            for s in load_seed_entries()
            if s.nutrition.source_name == "USDA_FDC"
        }
        self._seed_names = defaultdict(set)
        for fdc, seed in self._seeds.items():
            for name in (seed.canonical_name, *(a.alias for a in seed.aliases)):
                self._seed_names[_key(name)].add(fdc)
        manifest = json.loads((_REVIEW / "source-manifest.json").read_bytes())
        self._legacy = {
            int(row["fdc_id"]): (dataset["source_data_type"], row)
            for dataset in manifest["fdc_selected_extracts"]
            for row in dataset["food_rows"]
        }
        self._cards = {
            r["item_id"]: r for r in food_records(connection) if r["kind"] == "food"
        }
        self._terms = defaultdict(set)
        self._owners = defaultdict(set)
        self._ndbs = defaultdict(set)
        self._species = defaultdict(set)
        self._possible_existing = defaultdict(set)
        self._platform_species = {
            plant: {
                fdc
                for name, fdcs in self._seed_names.items()
                if self.possible_name_match(plant.key, name)
                for fdc in fdcs
            }
            for plant in _PLANTS
        }
        # Include disqualified cards here: a duplicate or conflicting source
        # row can still be evidence against creating a new identity.
        for item, fdc, name, english, ndb, state in connection.execute(
            "SELECT item_id, fdc_id, name_ru, description_en, ndb_code, state_code FROM foodos_catalog_v7"
        ):
            if type(fdc) is not int or fdc <= 0 or not isinstance(item, str):
                continue
            key = _key(name)
            if key:
                self._owners[key].add(item)
                self._possible_existing[item].update(self._seed_names.get(key, ()))
            if isinstance(ndb, str) and ndb:
                self._ndbs[ndb].add((item, fdc))
            desc = _key(english)
            for plant in _PLANTS:
                # These complete SR descriptions identify two other fruits in
                # the same genus. An unqualified genus/market name by itself
                # cannot distinguish them. A contradictory species remains a hold.
                if (
                    plant.species == "cherimoya"
                    and desc
                    in (
                        "custard-apple, (bullock's-heart), raw",
                        "sugar-apples, (sweetsop), raw",
                    )
                    and not re.search(r"черим|cherim", key)
                ):
                    continue
                if desc in _COOKED_DESCRIPTIONS[plant]:
                    if state != "cooked" or _RAW_QUALIFIER.search(key):
                        self._species[plant].add((item, fdc))
                    continue
                if self.possible_name_match(
                    plant.key, desc
                ) or self.possible_name_match(plant.key, name):
                    self._species[plant].add((item, fdc))
        for item, term in connection.execute(
            "SELECT item_id, term FROM v7_search_term"
        ):
            if not isinstance(item, str) or not re.search(
                "[А-Яа-яЁё]", term if isinstance(term, str) else ""
            ):
                continue
            if key := _key(term):
                self._owners[key].add(item)
                self._terms[item].add(key)
                for plant in _PLANTS:
                    if plant.matches_name(term):
                        card = self._cards.get(item)
                        if card:
                            self._species[plant].add((item, card["fdc_id"]))
        for item, card in self._cards.items():
            fdc = card["fdc_id"]
            if fdc in self._seeds:
                self._possible_existing[item].add(fdc)

    def direct_names(self, fdc):
        return self._names.get(fdc, set())

    def seed_edition(self, fdc):
        seed = self._seeds.get(fdc)
        return seed.nutrition.source_version if seed else None

    def seed_spec(self, fdc):
        seed = self._seeds.get(fdc)
        return _reuse(seed) if seed is not None else None

    @staticmethod
    def possible_name_match(semantic_key: str, stored_name: str) -> bool:
        """Conservative comparison used under the writer's reserved transaction."""
        plant = _PLANT_BY_KEY.get(semantic_key)
        if plant is None:
            return False
        name = _key(stored_name)
        return bool(
            _SPECIES_WORD[plant].search(name)
            and name not in _COOKED_DESCRIPTIONS[plant]
            and not _COOKED_NAMES[plant].fullmatch(name)
        )

    def resolve(self, science: dict):
        card = science["card"]
        item = card["item_id"]
        fdc = card["fdc_id"]
        primary = science["food"]
        if self._cards.get(item) != card:
            return None, None, "CARD_IDENTITY_CONFLICT"
        release = _RELEASES.get(card["release_id"])
        if (
            not primary
            or not release
            or release[0] != card["data_type"]
            or science.get("source_data_type", release[1]) != release[1]
            or science.get("edition", release[2]) != release[2]
            or science.get("release_sha256", release[4]) != release[4]
            or primary["fdc_id"] != str(fdc)
            or primary["data_type"] != card["data_type"]
            or primary["description"] != card["description_en"]
            or primary["publication_date"] != card["publication_date"]
            or card["source_url"]
            != f"https://fdc.nal.usda.gov/food-details/{fdc}/nutrients"
            or (science["ndb"] or None) != (card["ndb_code"] or None)
        ):
            return None, None, "SOURCE_IDENTITY_MISMATCH"
        if card["composition_basis"] != "reported_edible_food":
            return None, None, "UNSUPPORTED_IDENTITY_BASIS"
        desc = _key(primary["description"])
        plant = _RAW.get(desc)
        if fdc in self._seeds:
            seed = self._seeds[fdc]
            previous = self._legacy.get(fdc)
            if (
                not previous
                or previous[0] != release[1]
                or seed.nutrition.source_data_type != release[1]
                or any(previous[1][k] != primary[k] for k in _SOURCE_FIELDS)
                or any(
                    re.search(rf"\b{stage}\b", desc) and card["state_code"] != stage
                    for stage in ("raw", "cooked", "uncooked")
                )
                or self._possible_existing[item] != {fdc}
                or any(
                    owner in self._seeds and owner != fdc
                    for _, owner in self._ndbs.get(card["ndb_code"], ())
                )
            ):
                return None, None, "PREVIOUS_FOOD_CONFLICT"
            key = (
                plant.key
                if plant
                and primary["food_category_id"] == plant.group
                and card["state_code"] == "raw"
                else (
                    f"legacy-v1/{seed.category_code}/{desc}/{card['state_code']}/reported-edible"
                )
            )
            return _reuse(seed), key, None
        if (
            not plant
            or primary["food_category_id"] != plant.group
            or card["state_code"] != "raw"
        ):
            return None, None, "UNRESOLVED_PLANT_FORM"
        if (
            card["family_scope"] == "DISCOVERY_ONLY"
            or card["unresolved_terms_en"]
            or self._names.get(fdc) != {card["name_ru"]}
            or not plant.matches_name(card["name_ru"])
        ):
            return None, plant.key, "UNCONFIRMED_RUSSIAN_FORM"
        if (
            self._possible_existing[item]
            or self._platform_species[plant]
            or self._owners[_key(card["name_ru"])] != {item}
            or self._species[plant] != {(item, fdc)}
            or (card["ndb_code"] and self._ndbs[card["ndb_code"]] != {(item, fdc)})
        ):
            return None, plant.key, "POSSIBLE_EXISTING_IDENTITY"
        return (
            ReviewedIngredientSpec(
                PublicationIngredientAction.CREATE_REVIEWED,
                plant.code,
                card["name_ru"],
                plant.category,
                "g",
            ),
            plant.key,
            None,
        )

    def search(self, query: str):
        query = _key(query)
        if not query:
            return []
        hits = []
        for item, card in self._cards.items():
            name = _key(card["name_ru"])
            terms = self._terms[item]
            if query in (item.casefold(), str(card["fdc_id"])):
                rank = 0
            elif query == name:
                rank = 1
            elif query in terms:
                rank = 2
            elif query in name:
                rank = 3
            elif any(query in term for term in terms):
                rank = 4
            else:
                continue
            hits.append(
                (
                    rank,
                    item,
                    {
                        "item_id": item,
                        "fdc_id": card["fdc_id"],
                        "name_ru": card["name_ru"],
                        "form": card["state_code"],
                        "food_code_candidates": sorted(
                            self._seeds[f].canonical_code
                            for f in self._possible_existing[item]
                        ),
                    },
                )
            )
        return [row for _, _, row in sorted(hits)]
