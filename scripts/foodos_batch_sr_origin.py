"""Read the pinned SR Legacy ASCII source class for an otherwise unlabelled FDC row."""

import csv
import hashlib
import io
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile

from scripts.foodos_v7_observations import _RELEASES, _indexed

ASCII_SHA256 = "79705f75a7306d0910ad16dd4d66a5caf602dad528b99b77c7a510bfaf3d6e14"
ASCII_BYTES = 5806796
ORIGIN_POLICY = "SR_LEGACY_ASCII_PUBLISHED_1"
_SOURCE_CLASS = "Analytical or derived from analytical"
_SR_DIGEST = next(spec[4] for spec in _RELEASES.values() if spec[0] == "sr_legacy_food")


def _rows(archive, member, columns):
    with (
        archive.open(member) as binary,
        io.TextIOWrapper(binary, encoding="latin-1", newline="") as stream,
    ):
        for row in csv.reader(stream, delimiter="^", quotechar="~", strict=True):
            if len(row) != columns:
                raise ValueError(f"Некорректная запись SR Legacy {member}.")
            yield row


def _same_numeric(a, b):
    return not a and not b or bool(a and b and Decimal(a) == Decimal(b))


class SRLegacyOrigin:
    """NDB + nutrient number are source keys; both releases must agree uniquely."""

    def __init__(self, path: Path, release):
        if release.kind != "SR Legacy" or release.digest != _SR_DIGEST:
            raise ValueError(
                "Исходный класс ASCII требует проверенный выпуск FDC SR Legacy."
            )
        with path.open("rb") as stream:
            data = stream.read(ASCII_BYTES + 1)
        if len(data) != ASCII_BYTES or hashlib.sha256(data).hexdigest() != ASCII_SHA256:
            raise ValueError(
                "Размер или SHA-256 исходного архива SR Legacy ASCII не совпадает."
            )
        self.ndbs = Counter(
            r["NDB_number"].zfill(5)
            for r in release.subtypes.values()
            if r and r["NDB_number"]
        )
        self.numbers = Counter(
            r["nutrient_nbr"] for r in release.definitions.values() if r
        )
        with ZipFile(io.BytesIO(data)) as archive:
            self.foods = _indexed(_rows(archive, "FOOD_DES.txt", 14), lambda r: r[0])
            self.definitions = _indexed(
                _rows(archive, "NUTR_DEF.txt", 6), lambda r: r[0]
            )
            self.source_codes = _indexed(
                _rows(archive, "SRC_CD.txt", 2), lambda r: r[0]
            )
            self.notes = {(r[0], r[3]) for r in _rows(archive, "FOOTNOTE.txt", 5)}
            self.values = {}
            for row in _rows(archive, "NUT_DATA.txt", 17):
                ndb, number = row[:2]
                group = self.values.setdefault(ndb, {})
                # Keep only the original evidence needed for accepted rows. Every key
                # is retained so a duplicate cannot rescue a conflicting statement.
                if number in group:
                    group[number] = "SR_ASCII_AMBIGUOUS_KEY"
                elif row[5] != "1" or row[6]:
                    group[number] = "SR_ASCII_ORIGIN_OUTSIDE_POLICY"
                elif (
                    not row[3].isdigit()
                    or int(row[3]) <= 0
                    or any(row[i] for i in (7, 8, 15))
                ):
                    group[number] = "SR_ASCII_QUALIFIER_UNRESOLVED"
                else:
                    group[number] = (row[2], row[3], row[5], row[6], row[10], row[11])

    def resolve(self, release, row, definition):
        fdc = row["fdc_id"]
        raw_ndb = release.subtypes[fdc]["NDB_number"]
        if (
            not re.fullmatch(r"[0-9]{1,5}", raw_ndb or "")
            or self.ndbs[raw_ndb.zfill(5)] != 1
        ):
            return None, "SR_ASCII_AMBIGUOUS_KEY"
        ndb = raw_ndb.zfill(5)
        number = definition["nutrient_nbr"]
        food = self.foods.get(ndb)
        original = self.definitions.get(number)
        if (
            self.numbers[number] != 1
            or not original
            or not food
            or food[2] != release.foods[fdc]["description"]
            or original[3] != definition["name"]
            or original[1].replace("µ", "u").upper() != definition["unit_name"].upper()
        ):
            return None, "SR_ASCII_IDENTITY_CONFLICT"
        value = self.values.get(ndb, {}).get(number)
        if isinstance(value, str):
            return None, value
        if not value:
            return None, "SR_ASCII_OBSERVATION_MISSING"
        amount, points, source, derivation, low, high = value
        if self.source_codes.get(source) != [source, _SOURCE_CLASS]:
            return None, "SR_ASCII_ORIGIN_OUTSIDE_POLICY"
        # USDA NUTR_DEF column Num_Dec declares the decimal places of NUTR_DATA.
        # Extra trailing zeros preserve a value; meaningful extra digits do not.
        decimals = original[4]
        if not re.fullmatch(r"[0-9]", decimals) or len(
            amount.partition(".")[2].rstrip("0")
        ) > int(decimals):
            return None, "SR_ASCII_PRECISION_CONFLICT"
        if Decimal(amount) != Decimal(row["amount"]):
            return None, "SR_ASCII_AMOUNT_CONFLICT"
        if (
            (ndb, "") in self.notes
            or (ndb, number) in self.notes
            or not all(
                _same_numeric(a, b)
                for a, b in (
                    (points, row["data_points"]),
                    (low, row["min"]),
                    (high, row["max"]),
                )
            )
        ):
            return None, "SR_ASCII_QUALIFIER_UNRESOLVED"
        return {
            "policy": ORIGIN_POLICY,
            "source": "doi:10.15482/USDA.ADC/1529216",
            "source_sha256": ASCII_SHA256,
            "source_row": f"NUT_DATA.txt/{ndb}/{number}",
            "source_class": source,
            "source_class_description": _SOURCE_CLASS,
            "source_derivation": derivation,
            "amount_lexeme": amount,
            "decimal_places": decimals,
            "data_points": points,
            "min": low,
            "max": high,
        }, None
