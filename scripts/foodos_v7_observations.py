"""Read USDA observations from an already verified FoodOS staging snapshot."""

import hashlib
import json
import re
import sqlite3
from collections import defaultdict
from collections.abc import Iterator
from decimal import Decimal
from itertools import groupby
from operator import itemgetter
from pathlib import Path

from backend.app.domain.nutrient_vector_backfill_v1 import REGISTRY_VERSION, disposition
from backend.app.domain.nutrition_methodology import ObservationMethod
from scripts.foodos_v7_catalog import food_records

_REVIEW = Path(__file__).resolve().parents[1] / "data/curation/pr6-nutrient-vector-a"
_RELEASES = {
    "fdc_foundation_c3158a5d1b758f56ef20": (
        "foundation_food",
        "Foundation",
        "2026-10-29",
        "FoodData_Central_foundation_food_csv_2026-10-29.zip",
        "c3158a5d1b758f56ef20ec76d93603d2bf872e739d51f5f3079e3ef46181351a",
    ),
    "fdc_sr_b80817294b8850530aae": (
        "sr_legacy_food",
        "SR Legacy",
        "2018-04",
        "FoodData_Central_sr_legacy_food_csv_2018-04.zip",
        "b80817294b8850530aaedf2e515c02593b1824f763a0ff356e5c2081643e6fd0",
    ),
}
# Rechecked against the October archive above: project each of the 102 foods,
# 63 vocabulary entries and 587 food_nutrient rows of the accepted April extract
# from the new official CSV, with ALL columns. This digest binds just those rows.
_FOUNDATION_SUBSET = "78da246708624ce79736313e9708e887ab4c593903eefa3d8c07ec0083789084"


def _indexed(rows, key):
    """Distinguish ambiguous keys even in a source without uniqueness constraints."""
    result = {}
    for row in rows:
        k = key(row)
        result[k] = None if k in result else row
    return result


class _Reviewed:
    def __init__(self):
        def read(name):
            return json.loads((_REVIEW / name).read_bytes())

        self.foods = {}
        self.rows = {}
        self.fields = {}
        self.expected = defaultdict(dict)
        for extract in read("source-manifest.json")["fdc_selected_extracts"]:
            kind = extract["source_data_type"]
            if kind == "Foundation":
                subset = {
                    k: sorted(
                        extract[k],
                        key=lambda r: int(r["fdc_id" if k == "food_rows" else "id"]),
                    )
                    for k in ("food_rows", "nutrient_rows", "food_nutrient_rows")
                }
                encoded = json.dumps(
                    subset, sort_keys=True, ensure_ascii=False, separators=(",", ":")
                )
                if hashlib.sha256(encoded.encode()).hexdigest() != _FOUNDATION_SUBSET:
                    raise ValueError("Foundation source-subset receipt differs")
            for food in extract["food_rows"]:
                self.foods[kind, int(food["fdc_id"])] = food["description"]
            for row in extract["food_nutrient_rows"]:
                self.rows[
                    kind, int(row["fdc_id"]), row["id"], int(row["nutrient_id"])
                ] = row
        for row in read("legacy-v1-crosswalk.json")["rows"]:
            key = row["profile_source_data_type"], int(row["profile_source_id"])
            self.expected[key][row["legacy_field"]] = row
            if row["source_nutrient_id"] is not None:
                self.fields[
                    *key, row["source_food_nutrient_id"], int(row["source_nutrient_id"])
                ] = row
        self.maps = _indexed(
            (
                m
                for m in read("source-mappings.json")["mappings"]
                if m["mapping_status"] in {"EXACT", "METHOD_SPECIFIC"}
            ),
            lambda m: (
                m["source_data_type"],
                m["source_release"],
                m["source_nutrient_id"],
                m["canonical_code"],
            ),
        )
        self.definitions = {
            n["canonical_code"]: n for n in read("nutrient-registry.json")["entries"]
        }

    def apply(self, record, description, kind, card_reason):
        fdc = record["fdc_id"]
        key = kind, fdc, record["source_row_id"], record["source_nutrient_id"]
        old = self.rows.get(key)
        field = self.fields.get(key)
        if self.foods.get((kind, fdc)) != description:
            record["reason"] = (
                "FOOD_FORM_MISMATCH"
                if (kind, fdc) in self.foods
                else "FOOD_MAPPING_UNREVIEWED"
            )
            return
        if not old:
            record["reason"] = "OBSERVATION_OUTSIDE_REVIEWED_EXTRACT"
            return
        if not old["amount"] or Decimal(old["amount"]) != Decimal(
            record["amount_per_100g"]
        ):
            record["reason"] = "PRIMARY_AMOUNT_MISMATCH"
            return
        record["primary_lexeme"] = old["amount"]
        record["derivation_id"] = old["derivation_id"] or None
        record["qualifiers"] = {
            k: old[k]
            for k in (
                "data_points",
                "min",
                "max",
                "median",
                "footnote",
                "min_year_acquired",
            )
        }
        if not field:
            record["reason"] = "COMPONENT_NOT_SELECTED_FOR_PROFILE"
            return
        record["field"] = field["legacy_field"]
        status = disposition(field)
        if status != "SOURCE_COMPONENT_CONFIRMED":
            record["reason"] = status
            return
        if card_reason:
            record["reason"] = card_reason
            return
        if not record["derivation_id"]:
            record["reason"] = "DERIVATION_UNAVAILABLE"
            return
        mapping = self.maps.get(
            (
                kind,
                field["profile_source_version"],
                str(record["source_nutrient_id"]),
                field["target_nutrient_code"],
            )
        )
        if (
            not mapping
            or mapping["source_name"] != "USDA_FDC"
            or mapping["unit_conversion_required"]
            or field["profile_basis_grams"] != "100"
            or mapping["source_nutrient_nbr"] != record["nutrient_code"]
            or mapping["source_nutrient_name"] != record["nutrient_name"]
            or mapping["source_unit"] != record["unit"]
            or mapping["canonical_unit"]
            != self.definitions[field["target_nutrient_code"]]["canonical_unit"]
            or field["source_derivation_id"] != record["derivation_id"]
            or field["source_value"] != record["primary_lexeme"]
            or not field["numeric_comparison"]["equal"]
            or record["loq"] is not None
        ):
            record["reason"] = "METHOD_OR_MAPPING_MISMATCH"
            return
        record["normalized"] = {
            "food_code": field["food_ingredient_code"],
            "field": field["legacy_field"],
            "nutrient_code": mapping["canonical_code"],
            "unit": mapping["canonical_unit"],
            "amount": old["amount"],
            "mapping_status": mapping["mapping_status"],
            "registry_version": REGISTRY_VERSION,
            "historical_mapping_release": mapping["source_release"],
            "source_component_name": record["nutrient_name"],
            "method_code": ObservationMethod.TOTAL_BY_DIFFERENCE.value
            if record["source_nutrient_id"] == 1005
            else ObservationMethod.PUBLISHED.value,
            "source_receipt": field["audit_identity"],
            "derivation_id": record["derivation_id"],
        }
        record["reason"] = None


def _decimal(value):
    # sqlite3 returns Python float for REAL. Its shortest round-trip spelling is
    # a vendor numeric projection; the original CSV spelling is a separate field.
    if type(value) not in (int, float):
        return None
    d = Decimal(str(value))
    return format(d, "f") if d.is_finite() and d >= 0 else None


def _release_error(food, released):
    spec = _RELEASES.get(food["release_id"])
    if not spec or released is None:
        return "UNVERIFIED_RELEASE"
    data_type, _, _, filename, digest = spec
    if (
        food["data_type"] != data_type
        or released["filename"] != filename
        or released["sha256"] != digest
        or released["status"] != "user_supplied_archive_imported"
        or released["source_url"] != "https://fdc.nal.usda.gov/fdc-datasets/" + filename
    ):
        return "RELEASE_METADATA_MISMATCH"
    return None


def _card_states(connection, foods):
    by_fdc = {
        row["fdc_id"]: row for row in food_records(connection) if row["kind"] == "food"
    }
    result = {}
    for fdc, food in foods.items():
        card = by_fdc.get(fdc)
        if (
            not food
            or not card
            or any(
                card[k] != food[k]
                for k in ("release_id", "data_type", "description_en")
            )
        ):
            result[fdc] = (None, "UNRESOLVED_CARD_IDENTITY")
        elif card["composition_basis"] != "reported_edible_food":
            result[fdc] = (card["composition_basis"], "INCOMPATIBLE_COMPOSITION_BASIS")
        elif card["state_code"] != "raw" or not re.search(
            r"\braw\b", food["description_en"] or "", flags=re.IGNORECASE
        ):
            # This first canonical projection is limited to accepted raw foods.
            # A supplier's state hint alone cannot establish the input state.
            result[fdc] = (card["composition_basis"], "UNREVIEWED_INPUT_STATE")
        else:
            result[fdc] = (card["composition_basis"], None)
    return result


def _source_id(value):
    return value if type(value) in (str, int) else None


def _text(value):
    return value if isinstance(value, str) else None


def _positive_id(value):
    return type(value) is int and value > 0


def _issue_reason(issue):
    if issue is None:
        return "AMBIGUOUS_SOURCE_ISSUE"
    if (
        not _text(issue["issue_type"])
        or not issue["issue_type"].strip()
        or not _source_id(issue["issue_id"])
        or not _positive_id(issue["fdc_id"])
        or not _text(issue["source_row_id"])
        or not _text(issue["release_id"])
        or (issue["raw_value"] is not None and not isinstance(issue["raw_value"], str))
    ):
        return "INVALID_SOURCE_ISSUE"
    return issue["issue_type"].upper()


def _compare_repeats(rows):
    first = next(rows)
    repeats = 0
    conflict = False
    for other in rows:
        repeats += 1
        if tuple(first) != tuple(other):
            conflict = True
    return first, repeats, conflict


def observation_records(connection: sqlite3.Connection) -> Iterator[dict]:
    """Stream source facts; only their enclosing verified snapshot confers parity."""
    reviewed = _Reviewed()
    releases = _indexed(
        connection.execute(
            "SELECT release_id, filename, sha256, source_url, status FROM fdc_import_releases"
        ),
        itemgetter("release_id"),
    )
    foods = _indexed(
        connection.execute(
            "SELECT fdc_id, description_en, data_type, release_id FROM fdc_foods ORDER BY fdc_id"
        ),
        itemgetter("fdc_id"),
    )
    definitions = _indexed(
        connection.execute(
            "SELECT release_id, nutrient_id, nutrient_code, unit, name FROM fdc_archive_nutrient_dictionary"
        ),
        itemgetter("release_id", "nutrient_id"),
    )
    issues = _indexed(
        connection.execute(
            "SELECT issue_id, release_id, fdc_id, source_row_id, issue_type, raw_value FROM fdc_quality_issues WHERE table_name='food_nutrient.csv'"
        ),
        itemgetter("release_id", "fdc_id", "source_row_id"),
    )
    card_states = _card_states(connection, foods)
    present = defaultdict(set)
    components_seen = defaultdict(set)
    rows = connection.execute("""
        SELECT fdc_id, source_row_id, source_nutrient_id, nutrient_code, unit, nutrient_name,
               amount_per_100g, value_status, loq FROM fdc_nutrient_values
        ORDER BY fdc_id, source_row_id, source_nutrient_id
    """)
    for (fdc, source_id), group in groupby(rows, itemgetter("fdc_id", "source_row_id")):
        row, repeats, multiple = _compare_repeats(group)
        food = foods.get(fdc)
        release = food["release_id"] if food else None
        issue_key = release, fdc, source_id
        basis, card_reason = card_states.get(fdc, (None, "UNRESOLVED_CARD_IDENTITY"))
        release_reason = (
            _release_error(food, releases.get(release))
            if food
            else "UNKNOWN_OR_AMBIGUOUS_FOOD"
        )
        nutrient = row["source_nutrient_id"]
        record = {
            "kind": "exception",
            "release_id": _text(release),
            "fdc_id": _source_id(fdc),
            "source_row_id": _source_id(source_id),
            "source_nutrient_id": _source_id(nutrient),
            "nutrient_code": _text(row["nutrient_code"]),
            "nutrient_name": _text(row["nutrient_name"]),
            "unit": _text(row["unit"]),
            "value_status": _text(row["value_status"]),
            "amount_per_100g": _decimal(row["amount_per_100g"]),
            "basis_grams": "100",
            "composition_basis": _text(basis),
            "source_table": "food_nutrient.csv",
            "release_sha256": _RELEASES[release][4] if not release_reason else None,
            "loq": _decimal(row["loq"]),
            "primary_lexeme": None,
            "normalized": None,
            "value_state": "UNKNOWN",
            "reason": release_reason,
            "derivation_id": None,
        }
        if repeats and not multiple:
            record["identical_repeats"] = repeats
        if multiple:
            # No variant gets to select the displayed facts by insertion order.
            for field in (
                "source_nutrient_id",
                "nutrient_code",
                "nutrient_name",
                "unit",
                "amount_per_100g",
                "loq",
                "value_status",
            ):
                record[field] = None
            record["reason"] = "DUPLICATE_SOURCE_ROW"
            issues.pop(issue_key, None)
        elif release_reason:
            pass
        elif (
            not isinstance(source_id, str)
            or not source_id.isascii()
            or not source_id.isdecimal()
            or source_id.startswith("0")
            or type(fdc) is not int
            or fdc <= 0
            or type(nutrient) is not int
            or nutrient <= 0
        ):
            record["reason"] = "INVALID_SOURCE_KEY"
        elif issue_key in issues:
            issue = issues.pop(issue_key)
            record["reason"] = _issue_reason(issue)
            if issue is not None:
                record["issue_id"] = _source_id(issue["issue_id"])
                record["primary_lexeme"] = _text(issue["raw_value"])
            record["value_state"] = "INVALID"
        else:
            definition = definitions.get((release, nutrient))
            if (
                not definition
                or not all(
                    record[k] for k in ("nutrient_code", "unit", "nutrient_name")
                )
                or (
                    row["nutrient_code"],
                    row["unit"],
                    row["nutrient_name"],
                )
                != (definition["nutrient_code"], definition["unit"], definition["name"])
            ):
                record["reason"] = "NUTRIENT_DICTIONARY_MISMATCH"
            elif (
                row["value_status"] != "official_archive_value"
                or record["amount_per_100g"] is None
            ):
                record["reason"] = "INVALID_NUMERIC_AMOUNT"
                record["value_state"] = "INVALID"
            elif row["loq"] is not None:
                record["reason"] = "QUANTITATION_LIMIT_UNRESOLVED"
            else:
                record["kind"] = "observation"
                record["value_state"] = (
                    "REPORTED_ZERO_UNRESOLVED"
                    if row["amount_per_100g"] == 0
                    else "REPORTED_POSITIVE"
                )
                kind = _RELEASES[release][1]
                reviewed.apply(record, food["description_en"], kind, card_reason)
                if record["reason"] == "PRIMARY_AMOUNT_MISMATCH":
                    record["kind"] = "exception"
        if food and not release_reason:
            if (_RELEASES[release][1], fdc) in reviewed.expected:
                components_seen[fdc].add(nutrient)
            field = reviewed.fields.get(
                (_RELEASES[release][1], fdc, source_id, nutrient)
            )
            if field:
                present[fdc].add(field["legacy_field"])
        yield record

    for (release, fdc, source_id), issue in sorted(
        issues.items(), key=lambda pair: tuple(str(v) for v in pair[0])
    ):
        yield {
            "kind": "exception",
            "release_id": _text(release),
            "fdc_id": _source_id(fdc),
            "source_row_id": _source_id(source_id),
            "source_nutrient_id": None,
            "issue_id": _source_id(issue["issue_id"]) if issue else None,
            "primary_lexeme": _text(issue["raw_value"])
            if issue and issue["raw_value"]
            else None,
            "normalized": None,
            "value_state": "UNKNOWN",
            "reason": _issue_reason(issue),
        }

    for fdc, food in foods.items():
        if not _positive_id(fdc):
            yield {
                "kind": "exception",
                "source_object": "fdc_foods",
                "fdc_id": _source_id(fdc),
                "release_id": _text(food["release_id"]) if food else None,
                "normalized": None,
                "value_state": "UNKNOWN",
                "reason": "INVALID_SOURCE_KEY",
            }
            continue
        if not food or _release_error(food, releases.get(food["release_id"])):
            continue
        key = _RELEASES[food["release_id"]][1], fdc
        if card_states[fdc][1] or reviewed.foods.get(key) != food["description_en"]:
            continue
        for field, receipt in sorted(reviewed.expected[key].items()):
            if field in present[fdc]:
                continue
            # Historical missing fibre has no recorded source nutrient ID.
            expected_id = int(receipt["source_nutrient_id"] or 1079)
            found_component = expected_id in components_seen[fdc]
            yield {
                "kind": "exception",
                "release_id": food["release_id"],
                "fdc_id": _source_id(fdc),
                "source_row_id": None,
                "source_nutrient_id": None,
                "field": field,
                "food_code": receipt["food_ingredient_code"],
                "normalized": None,
                "value_state": "UNKNOWN" if found_component else "MISSING",
                "reason": "EXPECTED_SOURCE_ROW_UNRESOLVED"
                if found_component
                else "MISSING_EXPECTED_COMPONENT",
            }
