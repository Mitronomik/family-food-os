"""Edition pins for the USDA Cooking Yields Release 2 source policy."""

import csv
import hashlib
import io
import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from uuid import NAMESPACE_URL, UUID, uuid5
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from app.domain.nutrient_vector_backfill_v1 import canonical_json

METHODOLOGY = "USDA_CookingYields_MeatPoultry02.pdf"
METHODOLOGY_SHA256 = "69492fdf8334e8fbcf4a9204e70d685cbca5cf32f6e99a6648976db833e53765"
# Physical (one-based) PDF pages, independently checked on these exact bytes.
PDF_PAGE_COUNTS = {METHODOLOGY_SHA256: 30}


POLICY = "USDA_COOKING_YIELDS_RELEASE_2_V1"
CONTRACT_SHA256 = "2f47e3847dbcecab1fb3cf859276ffff17a95106310041e15cd45bf5feba2094"
SOURCE = (
    "https://catalog.data.gov/dataset/usda-table-of-cooking-yields-for-meat-and-poultry"
)
TABLE = "USDA_CookingYields_MeatPoultry02_0.csv"
DICTIONARY = "USDA_CookingYields_MeatPoultry02_DD.csv"
WORKBOOK = "USDA_CookingYields_MeatPoultry02.xlsx"
FILES = {
    TABLE: (
        21559,
        "e6144d36488781c3eab2428bd4fd576d85092a93fc709aa05868d20fe6ba1f4f",
    ),
    DICTIONARY: (
        1677,
        "a58e2eaca6ea1ebd2d8f24ef8130f0bc02d6621459b267278ade96e891f18870",
    ),
    METHODOLOGY: (
        100996,
        METHODOLOGY_SHA256,
    ),
    WORKBOOK: (
        35078,
        "13bd2cec633841867bf8532ed57114c81f3791b9bcd35a396dec6a1b960773ff",
    ),
}

PROCESS_CONDITIONS = frozenset(
    (
        "sample_size",
        "pretreatment",
        "heat_medium",
        "equipment",
        "endpoint",
        "weighing_interval",
        "liquid_disposition",
        "Wcr_basis",
        "Wch_basis",
    )
)

# Publication reads the latest reviewed pair. Historical receipts may resolve
# only their original pair. A replaced or unavailable pin never selects a newer
# study or assignment. No qualified extracts have been accepted in this release.
FilePin = tuple[str, int, str]


@dataclass(frozen=True)
class EvidenceEdition:
    study: FilePin | None = None
    assignment: FilePin | None = None

    def matches(self, study_digest: str, assignment_digest: str) -> bool:
        return bool(
            self.study
            and self.assignment
            and self.study[2] == study_digest
            and self.assignment[2] == assignment_digest
        )


REVIEWED_EXTRACT_EDITIONS: tuple[EvidenceEdition, ...] = ()


def current_extracts() -> EvidenceEdition:
    return (
        REVIEWED_EXTRACT_EDITIONS[-1]
        if REVIEWED_EXTRACT_EDITIONS
        else EvidenceEdition()
    )


XML_NAMESPACE = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_FIELDS = (
    "group",
    "ndb",
    "description",
    "method",
    "percent",
    "samples",
    "sd",
    "minimum",
    "maximum",
    "moisture_change",
    "fat_change",
    "year",
)


def normalized_ndb(value):
    if value and re.fullmatch(r"[0-9]{1,5}", value.strip()):
        return value.strip().zfill(5)
    return None


def _sheet_rows(content):
    # Bytes are hash-checked before the pinned workbook's XML is opened.
    with ZipFile(io.BytesIO(content)) as archive:
        strings = [
            "".join(node.itertext())
            for node in ET.fromstring(archive.read("xl/sharedStrings.xml"))
        ]
        sheet = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
        for row in sheet.iter(XML_NAMESPACE + "row"):
            cells = {}
            for cell in row.findall(XML_NAMESPACE + "c"):
                value = cell.findtext(XML_NAMESPACE + "v")
                if value is not None:
                    col = cell.attrib["r"].rstrip("0123456789")
                    cells[col] = strings[int(value)] if cell.get("t") == "s" else value
            if cells.get("L", "").strip().isdigit():
                yield (
                    int(row.attrib["r"]),
                    dict(
                        zip(
                            _FIELDS, (cells.get(c) for c in "ABCDEFGHIJKL"), strict=True
                        )
                    ),
                )


def release_rows(content: dict[str, bytes]):
    if set(content) != set(FILES):
        raise ValueError("Набор файлов не соответствует закреплённому выпуску USDA.")
    for name, (size, digest) in FILES.items():
        data = content[name]
        if (
            not isinstance(data, bytes)
            or len(data) != size
            or hashlib.sha256(data).hexdigest() != digest
        ):
            raise ValueError(
                f"Файл {name} не соответствует закреплённому выпуску USDA."
            )
    dictionary_rows = csv.DictReader(
        io.StringIO(content[DICTIONARY].decode("utf-8-sig"))
    )
    headers = [r["Element or value display name"].strip() for r in dictionary_rows]
    csv_rows = csv.reader(io.StringIO(content[TABLE].decode("utf-8-sig")))
    if [v.strip() for v in next(csv_rows)] != headers:
        raise ValueError("Колонки первичной таблицы USDA расходятся со словарём.")
    sheets = defaultdict(list)
    for locator, row in _sheet_rows(content[WORKBOOK]):
        sheets[normalized_ndb(row["ndb"])].append((locator, row))
    result = defaultdict(list)
    for number, values in enumerate(csv_rows, start=2):
        row = dict(zip(_FIELDS, (v.strip() or None for v in values), strict=True))
        key = normalized_ndb(row["ndb"])
        matches = [
            (loc, other)
            for loc, other in sheets[key]
            if all(
                normalized_words(row[k] or "") == normalized_words(other[k] or "")
                for k in ("group", "description", "method", "year", "samples")
            )
            and Decimal(row["percent"]) == Decimal(other["percent"])
        ]
        result[key].append(
            {
                **row,
                "ndb": key,
                "csv_row": number,
                "xlsx_row": matches[0][0] if len(matches) == 1 else None,
                "xlsx_statistics": {
                    k: matches[0][1][k] for k in ("sd", "minimum", "maximum")
                }
                if len(matches) == 1
                else None,
            }
        )
    return result


def normalized_words(value):
    return " ".join(value.split()).casefold()


def extract_rows(raw: bytes, pin: FilePin, field: str):
    _, size, digest = pin
    if (
        type(raw) is not bytes
        or len(raw) != size
        or hashlib.sha256(raw).hexdigest() != digest
    ):
        raise ValueError("Закреплённая выписка протокола или назначения повреждена.")
    grouped = {}
    entries = json.loads(raw)
    if not isinstance(entries, list):
        raise ValueError("Закреплённая выписка должна содержать список строк.")  # noqa: TRY004
    for entry in entries:
        if isinstance(entry, dict) and type(entry.get(field)) in (str, int):
            grouped.setdefault(entry[field], []).append(entry)
    return grouped, digest


@dataclass(frozen=True)
class SourceMaterial:
    """Bounded operator input, verified against the policy, never returned as recipe facts."""

    primary: tuple[tuple[str, bytes], ...] = field(repr=False)
    study: bytes = field(repr=False)
    assignments: bytes = field(repr=False)


def assignment_matches_route(
    assignment, route_id, raw_fi, raw_fdc, hot_fi, hot_fdc
) -> bool:
    """Compare the whole directed input_composition -> output_composition source assertion."""
    return (
        isinstance(route_id, str)
        and bool(route_id.strip())
        and type(assignment.get("raw_fdc_id")) is int
        and type(assignment.get("hot_fdc_id")) is int
        and isinstance(raw_fi, str)
        and bool(raw_fi.strip())
        and isinstance(hot_fi, str)
        and bool(hot_fi.strip())
        and raw_fi != hot_fi
        and type(raw_fdc) is int
        and type(hot_fdc) is int
        and raw_fdc > 0
        and hot_fdc > 0
        and raw_fdc != hot_fdc
        and (
            assignment.get("route_id"),
            assignment.get("raw_fi"),
            assignment.get("raw_fdc_id"),
            assignment.get("hot_fi"),
            assignment.get("hot_fdc_id"),
        )
        == (route_id, raw_fi, raw_fdc, hot_fi, hot_fdc)
    )


@dataclass(frozen=True)
class PublishedIds:
    composition: UUID
    model: UUID
    transformation: UUID
    node: UUID
    step: UUID


def published_ids(atomic_id: UUID, route_id: str, application: str) -> PublishedIds:
    ns = uuid5(
        NAMESPACE_URL,
        canonical_json(
            ["familyfoodos/usda-release2", str(atomic_id), route_id, application]
        ),
    )
    transform = uuid5(
        NAMESPACE_URL,
        canonical_json(["familyfoodos/usda-release2/assignment", application]),
    )
    return PublishedIds(
        uuid5(ns, "composition"),
        uuid5(ns, "yield"),
        transform,
        uuid5(ns, "raw-node"),
        uuid5(ns, "step"),
    )
