"""Read the approved Release 2 hot-mass source and screen FoodOS route candidates."""

import csv
import hashlib
import io
import re
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from app.domain.food_composition import exact_product
from app.persistence.sqlalchemy_core.foodos_cooking_yields import apply_qualified
from app.persistence.sqlalchemy_core.foodos_publication import FoodOSPublicationConflict

from scripts import foodos_yield_application as applications
from scripts.foodos_v7_catalog import ENDPOINT, LINKS, ROUTES
from scripts.import_foodos_v7 import FOODOS_V7

POLICY = "USDA_COOKING_YIELDS_RELEASE_2_V1"
CONTRACT_SHA256 = "2f47e3847dbcecab1fb3cf859276ffff17a95106310041e15cd45bf5feba2094"
SOURCE = (
    "https://catalog.data.gov/dataset/usda-table-of-cooking-yields-for-meat-and-poultry"
)
TABLE = "USDA_CookingYields_MeatPoultry02_0.csv"
DICTIONARY = "USDA_CookingYields_MeatPoultry02_DD.csv"
METHODOLOGY = "USDA_CookingYields_MeatPoultry02.pdf"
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
        "69492fdf8334e8fbcf4a9204e70d685cbca5cf32f6e99a6648976db833e53765",
    ),
    WORKBOOK: (
        35078,
        "13bd2cec633841867bf8532ed57114c81f3791b9bcd35a396dec6a1b960773ff",
    ),
}
_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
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
_SINGLE_METHODS = {
    "braised",
    "broiled",
    "grilled",
    "roasted",
    "pan-broiled",
    "pan-fried",
}


def _words(value):
    return " ".join(value.split()).casefold()


def _method(value):
    return _words(value).replace("pan broiled", "pan-broiled")


def _ndb(value):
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
        for row in sheet.iter(_NS + "row"):
            cells = {}
            for cell in row.findall(_NS + "c"):
                value = cell.findtext(_NS + "v")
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


def load_release(directory):
    content = {}
    for name, (size, digest) in FILES.items():
        with (directory / name).open("rb") as source:
            data = source.read(size + 1)
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(
                f"Файл {name} не соответствует закреплённому выпуску USDA."
            )
        content[name] = data
    dictionary_rows = csv.DictReader(
        io.StringIO(content[DICTIONARY].decode("utf-8-sig"))
    )
    headers = [r["Element or value display name"].strip() for r in dictionary_rows]
    csv_rows = csv.reader(io.StringIO(content[TABLE].decode("utf-8-sig")))
    if [v.strip() for v in next(csv_rows)] != headers:
        raise ValueError("Колонки первичной таблицы USDA расходятся со словарём.")
    sheets = defaultdict(list)
    for locator, row in _sheet_rows(content[WORKBOOK]):
        sheets[_ndb(row["ndb"])].append((locator, row))
    result = defaultdict(list)
    for number, values in enumerate(csv_rows, start=2):
        row = dict(zip(_FIELDS, (v.strip() or None for v in values), strict=True))
        key = _ndb(row["ndb"])
        matches = [
            (loc, other)
            for loc, other in sheets[key]
            if all(
                _words(row[k] or "") == _words(other[k] or "")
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


def _source_row(route, raw, cooked, rows):
    if route["source_id"] != "US_ARS":
        return None, "SOURCE_OUTSIDE_RELEASE"
    if (
        route["source_url"] != SOURCE
        or route["route_type"] != "meat_route"
        or route["mass_basis"] != "edible_input_to_hot_edible_output"
    ):
        return None, "ROUTE_BASIS_UNPROVEN"
    if not raw or not cooked or raw["card"]["fdc_id"] == cooked["card"]["fdc_id"]:
        return None, "ENDPOINT_UNPROVEN"
    if any(
        s["source_issue"]
        or s["food"].get("description") != s["card"]["description_en"]
        or _ndb(s["ndb"]) != _ndb(s["card"]["ndb_code"])
        or not _ndb(s["ndb"])
        or s["card"]["composition_basis"] != "reported_edible_food"
        for s in (raw, cooked)
    ):
        return None, "PRIMARY_ENDPOINT_CONFLICT"
    if (raw["card"]["state_code"], cooked["card"]["state_code"]) != ("raw", "cooked"):
        return None, "ENDPOINT_FORM_UNPROVEN"
    candidates = rows.get(_ndb(cooked["ndb"]), ())
    if len(candidates) != 1:
        return None, "YIELD_ROW_NOT_UNIQUE_OR_MISSING"
    row = candidates[0]
    if row["xlsx_row"] is None:
        return None, "PRIMARY_REPRESENTATION_CONFLICT"
    head = _words(row["description"])
    method = _method(row["method"])
    cooked_methods = method.split(" or ")
    if (
        str(int(row["group"])) != raw["food"].get("food_category_id")
        or raw["food"].get("food_category_id") != cooked["food"].get("food_category_id")
        or _words(raw["food"]["description"]) != head + ", raw"
        or _method(cooked["food"]["description"])
        not in {head + ", cooked, " + m for m in cooked_methods}
        or _method(route["method"]) != method
        or Decimal(route["yield_factor"])
        != exact_product(Decimal(row["percent"]), Decimal("0.01"))
    ):
        return None, "CUT_METHOD_OR_FACTOR_CONFLICT"
    return row, None


def _publish_route(
    writer, row, route, raw, cooked, proof, evidence_directory, primary_pins
):
    def recheck():
        # Both independently pinned byte sources and the release
        # are recaptured before mutating the DB.
        approved_rows = load_release(evidence_directory)
        current_row, error = _source_row(route, raw, cooked, approved_rows)
        if error or current_row != row:
            return None
        pending, verified = applications.qualify(
            route,
            row,
            raw,
            cooked,
            applications.load_applications(evidence_directory),
            primary_pins,
            proof["assignment"]["application_reference"],
        )
        return None if pending else verified

    return apply_qualified(
        writer,
        row,
        route,
        proof,
        POLICY,
        CONTRACT_SHA256,
        recheck,
    )


def assess_routes(
    records,
    science,
    rows,
    links_for_fdcs=None,
    *,
    details=False,
    evidence_directory=None,
    writer=None,
):
    evidence = applications.load_applications(evidence_directory)
    primary_pins = {name: pin[1] for name, pin in FILES.items()}
    policy_digest = hashlib.sha256(
        Path(__file__).read_bytes() + Path(applications.__file__).read_bytes()
    ).hexdigest()
    publication_outcomes = Counter()
    routes = {}
    errors = defaultdict(set)
    links = defaultdict(set)
    for record in records:
        kind = record["kind"]
        if kind == "route":
            routes[record["route_id"]] = record
        elif kind == "card_route":
            links[record["route_id"]].add((record["item_id"], record["role"]))
        elif kind == "exception" and record["source_object"] in {ROUTES, LINKS}:
            errors[record.get("route_id")].add(record["reason"])
    endpoints = {
        r[k]
        for r in routes.values()
        if r["source_id"] == "US_ARS"
        for k in ENDPOINT.values()
        if r[k] is not None
    }
    source = {
        s["card"]["fdc_id"]: {
            k: s[k]
            for k in (
                "card",
                "food",
                "ndb",
                "source_issue",
                "mass_state",
                "edition",
                "release_sha256",
            )
        }
        for s in science
        if s["card"]["fdc_id"] in endpoints
    }
    owners = links_for_fdcs(tuple(sorted(endpoints))) if links_for_fdcs else None
    outcomes, holds, decisions = Counter(), Counter(), []
    for rid in sorted(routes.keys() | errors.keys(), key=str):
        route = routes.get(rid)
        details_row = {"route_id": rid}
        if route is None or rid in errors:
            outcome = "SUPPLIER_RELATION_CONFLICT"
            details_row["relation_exceptions"] = sorted(errors[rid])
        else:
            raw, cooked = (
                source.get(route[k]) for k in ("raw_fdc_id", "output_fdc_id")
            )
            row, outcome = _source_row(route, raw, cooked, rows)
            if row and links[rid] != {
                (raw["card"]["item_id"], "input_composition"),
                (cooked["card"]["item_id"], "output_composition"),
            }:
                row, outcome = None, "ROUTE_DIRECTION_CONFLICT"
            if row:
                outcome = "SOURCE_ROW_MATCHED"
                common_holds = []
                if row["year"] == "1975":
                    common_holds.append("AH102_OUTSIDE_FIRST_CLASS")
                samples = row["samples"] or ""
                if not samples.isascii() or not samples.isdigit() or int(samples) <= 1:
                    common_holds.append("REPEATED_SAMPLE_UNPROVEN")
                if _method(row["method"]) not in _SINGLE_METHODS:
                    common_holds.append("SINGLE_METHOD_UNPROVEN")
                if raw["mass_state"] != "RAW" or cooked["mass_state"] != "COOKED":
                    common_holds.append("ENDPOINT_MASS_UNPROVEN")
                if owners is None:
                    common_holds.append("CANONICAL_OWNER_NOT_CHECKED")
                elif (
                    len(owners.get(raw["card"]["fdc_id"], ())) != 1
                    or not owners[raw["card"]["fdc_id"]][0]["is_active"]
                ):
                    common_holds.append("CANONICAL_OWNER_UNPROVEN")
                decisions_for_route = []
                for reference in evidence[1].get(rid, {}) or ("",):
                    reasons, proof = applications.qualify(
                        route, row, raw, cooked, evidence, primary_pins, reference
                    )
                    reasons.extend(common_holds)
                    decision = {
                        "application_reference": reference or None,
                        "holds": reasons,
                    }
                    if not reasons and proof is not None:
                        if (
                            owners[raw["card"]["fdc_id"]][0]["food_ingredient_id"]
                            != proof["assignment"]["food_id"]
                        ):
                            reasons.append("APPLICATION_SUBJECT_UNPROVEN")
                        elif writer is None:
                            publication_outcomes["AWAITING_DATABASE_VERIFICATION"] += 1
                        else:
                            try:
                                receipt = _publish_route(
                                    writer,
                                    row,
                                    route,
                                    raw,
                                    cooked,
                                    proof,
                                    evidence_directory,
                                    primary_pins,
                                )
                                publication_outcomes[receipt["outcome"]] += 1
                                decision["receipt"] = receipt
                            except FoodOSPublicationConflict as exc:
                                reasons.append(exc.reason)
                    holds.update(reasons)
                    decisions_for_route.append(decision)
                if len(decisions_for_route) == 1:
                    details_row.update(decisions_for_route[0])
                else:
                    details_row["assignments"] = decisions_for_route
                reasons = list(
                    dict.fromkeys(
                        r for decision in decisions_for_route for r in decision["holds"]
                    )
                )
                details_row.update(
                    record_id=route["record_id"],
                    primary=row,
                    expected_hot_mass_factor=str(
                        exact_product(Decimal(row["percent"]), Decimal("0.01"))
                    ),
                    measured_batch_mass_g=None,
                    retention_reference=route["retention_code"],
                    holds=reasons,
                    endpoints=[
                        {
                            "role": role,
                            "fdc": s["card"]["fdc_id"],
                            "fi": s["card"]["item_id"],
                            "ndb": s["ndb"],
                            "edition": s["edition"],
                            "release_sha256": s["release_sha256"],
                            "catalogue_mass_state": s["mass_state"],
                        }
                        for role, s in [("raw", raw), ("hot", cooked)]
                    ],
                )
        outcomes[outcome] += 1
        if details:
            decisions.append({**details_row, "outcome": outcome})
    report = {
        "policy": POLICY,
        "contract_sha256": CONTRACT_SHA256,
        "screening_rules_sha256": policy_digest,
        "source_doi": "10.15482/USDA.ADC/1409031",
        "foodos_zip_sha256": FOODOS_V7.zip_sha256,
        "foodos_sqlite_sha256": FOODOS_V7.sqlite_sha256,
        "source_sha256": {k: v[1] for k, v in FILES.items()},
        "primary_rows": sum(map(len, rows.values())),
        "route_outcomes": dict(outcomes),
        "application_holds": dict(holds),
        "qualification_sources": {
            "study_sha256": evidence[2],
            "assignment_sha256": evidence[3],
        },
        "publication_outcomes": dict(publication_outcomes),
        "published_transformations": publication_outcomes["CREATED"],
    }
    if details:
        report["routes"] = decisions
    return report
