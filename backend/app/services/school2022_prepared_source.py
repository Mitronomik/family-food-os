"""Approved School2022 prepared-portion scientific fields and their immutable source pins."""

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

RULE = "SCHOOL2022_PREPARED_PORTION_FIELDS_V1"
EDITION_SHA256 = "c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d"
PROJECTION_SHA256 = "7238f94b51ef0781098beecb8a5a412a97a680808ae1c8464e20e7b81f8bcfcc"
PINS_SHA256 = "12ad0263e508611c35ca77d3381c070798ed5fdfa789aee32a149bf366662cfc"
PACKAGE = "data/curation/school2022-prepared-nutrition-v1"
ACTIVE_EDITIONS = frozenset({EDITION_SHA256})
HISTORICAL_READABLE_EDITIONS = frozenset({EDITION_SHA256})

# Column order follows the individual table headers, including K before Ca.
COLUMN_CODES = (
    "FAT_TOTAL",
    "THIAMIN",
    "RIBOFLAVIN",
    "SODIUM",
    "POTASSIUM",
    "CALCIUM",
    "MAGNESIUM",
    "PHOSPHORUS",
    "IRON",
    "IODINE",
    "SELENIUM",
)
NAMED_OUTPUT = "SOURCE_CARD_ONE_PORTION_NAMED_OUTPUT"
UNLABELLED_TOTAL = "HOLD_UNLABELLED_TOTALS_NO_AUTOMATIC_BASIS"


@dataclass(frozen=True)
class ParentPin:
    version: int
    seed_sha256: str
    energy_metadata_sha256: str
    energy_values_sha256: str


@dataclass(frozen=True)
class SchoolCard:
    card: str
    recipe_code: str
    recipe_name: str
    lineage: tuple[ParentPin, ...]
    output_g: Decimal
    energy_kcal: Decimal
    additions: tuple[tuple[str, Decimal], ...]
    hold_reason: str | None

    @property
    def parent_version_number(self) -> int:
        return self.lineage[-1].version

    @property
    def review_reference(self) -> str:
        # The pins document also seals the projection, which contains original lexemes and pages.
        return f"{PACKAGE}/source-and-parent-pins.json@sha256:{PINS_SHA256}#cards.{self.card}"

    @property
    def admitted_amounts(self) -> dict[str, Decimal]:
        return dict(self.additions)

    @property
    def held_fields(self) -> tuple[tuple[str, str], ...]:
        if self.hold_reason is None:
            return ()
        return tuple((code, self.hold_reason) for code in COLUMN_CODES)


@lru_cache(maxsize=1)
def _load(projection: bytes, metadata: bytes) -> tuple[SchoolCard, ...]:
    if (
        hashlib.sha256(projection).hexdigest() != PROJECTION_SHA256
        or hashlib.sha256(metadata).hexdigest() != PINS_SHA256
    ):
        raise ValueError("Нарушена целостность исходных строк или версий School2022.")
    manifest = json.loads(metadata)
    if (
        manifest["document_sha256"] != EDITION_SHA256
        or manifest["projection_sha256"] != PROJECTION_SHA256
    ):
        raise ValueError(
            "Не совпадают редакция источника и таблица выходов School2022."
        )
    cards = []
    for line in projection.decode("utf-8").splitlines():
        card, _first, _macro, _micro, basis, output, energy, *fields = line.split("|")
        pin = manifest["cards"][card]
        if basis not in (NAMED_OUTPUT, UNLABELLED_TOTAL):
            raise ValueError("Неизвестное основание строки выхода School2022.")
        amounts = tuple(
            (code, Decimal(lexeme.replace(",", ".")))
            for code, lexeme in zip(COLUMN_CODES, fields, strict=True)
        )
        cards.append(
            SchoolCard(
                card=card,
                recipe_code=pin["recipe_code"],
                recipe_name=pin["recipe_name"],
                lineage=tuple(ParentPin(**row) for row in pin["lineage"]),
                output_g=Decimal(output.replace(",", ".")),
                energy_kcal=Decimal(energy.replace(",", ".")),
                additions=amounts if basis == NAMED_OUTPUT else (),
                hold_reason=None if basis == NAMED_OUTPUT else basis,
            )
        )
    return tuple(cards)


def school_cards() -> tuple[SchoolCard, ...]:
    location = Path(__file__).resolve().parents[3] / PACKAGE
    return _load(
        (location / "portion-rows.txt").read_bytes(),
        (location / "source-and-parent-pins.json").read_bytes(),
    )


def school_card_for_recipe(recipe_code: str) -> SchoolCard | None:
    return next((row for row in school_cards() if row.recipe_code == recipe_code), None)
