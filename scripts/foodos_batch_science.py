"""Resolve scientific fields for FoodOS cards against their own pinned primary releases."""

import csv
import hashlib
import json
from collections import Counter, defaultdict
from collections.abc import Iterator
from contextlib import ExitStack
from decimal import Decimal
from pathlib import Path
from sqlite3 import Connection

from backend.app.domain.nutrition_methodology import ObservationMethod
from scripts.foodos_batch_science_sources import (
    GroupCursor,
    PrimaryRelease,
    measured_state,
)
from scripts.foodos_v7_catalog import food_records
from scripts.foodos_v7_observations import _RELEASES, observation_records
from scripts.usda_release_observations import (
    _ID,
    _NEUTRAL_NOTES,
    _NUM,
    _QUALIFIERS,
    _index,
    _qualifier_error,
)

_ROOT = Path(__file__).resolve().parents[1]
_REVIEW = _ROOT / "data/curation/pr6-nutrient-vector-a"
_MINERALS = {"1087", "1089", "1090", "1091", "1092", "1093", "1095"}
_ENERGY = ("2048", "2047", "1008")
_REQUIRED = {
    "1003": "PROTEIN",
    "1004": "FAT_TOTAL",
    "1005": "CARBOHYDRATE_BY_DIFFERENCE",
    "1079": "FIBER_TOTAL_DIETARY",
}


class _Policy:
    def __init__(self):
        mapping_file = _REVIEW / "source-mappings.json"
        mapping_data = mapping_file.read_bytes()
        digest = hashlib.sha256(mapping_data).hexdigest()
        self.reference = f"{mapping_file.relative_to(_ROOT)}@sha256:{digest}"
        registry = _index(
            json.loads(
                (
                    _ROOT / "data/curation/nutrient-registry-v2/registry.json"
                ).read_bytes()
            )["entries"],
            "canonical_code",
        )
        self.mappings = {}
        for row in json.loads(mapping_data)["mappings"]:
            definition = registry.get(row["canonical_code"])
            if (
                row["source_name"] == "USDA_FDC"
                and row["mapping_status"] in {"EXACT", "METHOD_SPECIFIC"}
                and row["unit_conversion_required"] is False
                and definition
                and definition["canonical_unit"] == row["canonical_unit"]
            ):
                key = row["source_data_type"], row["source_nutrient_id"]
                self.mappings[key] = None if key in self.mappings else row
        with (_ROOT / "data/seed/food_ingredients/nutrition.csv").open(
            encoding="utf-8", newline=""
        ) as stream:
            self.seed = _index(
                (
                    r
                    for r in csv.DictReader(stream)
                    if r["source_name"] == "USDA_FDC" and r["basis_grams"] == "100"
                ),
                "source_id",
            )
        self.crosswalk = {
            (r["profile_source_id"], r["source_nutrient_id"]): r
            for r in json.loads((_REVIEW / "legacy-v1-crosswalk.json").read_bytes())[
                "rows"
            ]
            if r["legacy_mapping_status"] == "SOURCE_COMPONENT_CONFIRMED"
            and r["numeric_comparison"]["equal"]
        }

        self.reviewed = {}
        manifest = _REVIEW / "source-manifest.json"
        data = manifest.read_bytes()
        manifest_ref = (
            f"{manifest.relative_to(_ROOT)}@sha256:{hashlib.sha256(data).hexdigest()}"
        )
        for extract in json.loads(data)["fdc_selected_extracts"]:
            foods = _index(extract["food_rows"], "fdc_id")
            for row in extract["food_nutrient_rows"]:
                old = self.crosswalk.get((row["fdc_id"], row["nutrient_id"]))
                if not old or (
                    old["source_food_nutrient_id"],
                    old["source_value"],
                    old["source_derivation_id"],
                ) != (row["id"], row["amount"], row["derivation_id"]):
                    continue
                self.reviewed[extract["source_data_type"], row["id"]] = (
                    foods[row["fdc_id"]],
                    row,
                    f"{manifest_ref}#{extract['source_data_type']}/{extract['source_release']}/food_nutrient.csv/{row['id']}",
                )

    def previous_evidence(self, release, row):
        previous = self.reviewed.get((release.kind, row["id"]))
        if previous and (release.foods.get(row["fdc_id"]), row) == previous[:2]:
            return {"source_native": previous[2]}
        return None


def _method(component, derivation, methods, mapping_status):
    if derivation not in methods:
        return None
    if component == "1005":
        return (
            ObservationMethod.TOTAL_BY_DIFFERENCE.value if derivation == "49" else None
        )
    if component in _ENERGY:
        return ObservationMethod.PUBLISHED.value if derivation == "49" else None
    # Derivation 1 is the source's analytical statement. The V2 envelope claims
    # only a published method; sample-level laboratory protocols are not implied.
    if mapping_status == "METHOD_SPECIFIC" and component not in {
        "1003",
        "1004",
        "1079",
    }:
        # A generic analytical code does not establish a starch, sugar, B6,
        # folate-equivalence or retinol-equivalence protocol. Keep that field held.
        return None
    if derivation == "1" or (component == "1003" and derivation == "49"):
        return ObservationMethod.PUBLISHED.value
    return None


def _resolve_field(component, raws, staged, release, policy):
    mapping = policy.mappings.get((release.kind, component))
    if not mapping:
        return None, "COMPONENT_MAPPING_UNRESOLVED"
    if len(raws) != 1 or len(staged) != 1:
        return None, "OBSERVATION_MISSING_OR_AMBIGUOUS"
    row, vendor = raws[0], staged[0]
    definition = release.definitions.get(component)
    if not definition or (
        definition["nutrient_nbr"],
        definition["name"],
        definition["unit_name"],
    ) != (
        mapping["source_nutrient_nbr"],
        mapping["source_nutrient_name"],
        mapping["source_unit"],
    ):
        return None, "SOURCE_COMPONENT_DEFINITION_CONFLICT"
    if (
        vendor["kind"] != "observation"
        or not _ID.fullmatch(row["id"])
        or vendor["source_row_id"] != row["id"]
        or vendor["release_sha256"] != release.digest
        or vendor["nutrient_code"] != definition["nutrient_nbr"]
        or vendor["unit"] != definition["unit_name"]
        or vendor["nutrient_name"] != definition["name"]
        or vendor["basis_grams"] != "100"
        or vendor["composition_basis"] != "reported_edible_food"
        or vendor["loq"] is not None
        or not _NUM.fullmatch(row["amount"])
        or vendor["amount_per_100g"] is None
        or Decimal(vendor["amount_per_100g"]) != Decimal(row["amount"])
    ):
        return None, "SOURCE_OBSERVATION_CONFLICT"
    error = _qualifier_error(row)
    if error:
        return None, error
    if Decimal(row["amount"]) == 0:
        return None, "REPORTED_ZERO_UNRESOLVED"
    previous = policy.previous_evidence(release, row)
    normalized = vendor.get("normalized") or {}
    replay = (
        previous
        and normalized.get("nutrient_code") == mapping["canonical_code"]
        and normalized.get("derivation_id") == row["derivation_id"]
        and normalized.get("amount") == row["amount"]
    )
    method = _method(
        component, row["derivation_id"], release.methods, mapping["mapping_status"]
    )
    evidence = previous if replay else None
    if replay:
        method = normalized["method_code"]
    elif mapping["mapping_status"] == "METHOD_SPECIFIC" and component in {
        "1079",
        "1009",
        "2000",
        "1175",
    }:
        protocol = release.protocols.get((row["fdc_id"], component))
        if row["derivation_id"] != "1" or "1" not in release.methods:
            method = None
        elif component == "1079" and previous:
            evidence = previous
            method = ObservationMethod.PUBLISHED.value
        elif protocol:
            evidence = protocol
            method = ObservationMethod.PUBLISHED.value
        else:
            return None, "COMPONENT_ASSAY_NOT_ESTABLISHED"
    if not method:
        return None, "SOURCE_METHOD_OUTSIDE_POLICY"
    method_evidence = {"method_evidence": evidence} if evidence else {}
    code = mapping["canonical_code"]
    return {
        **method_evidence,
        "amount": str(vendor["amount_per_100g"]),
        "source_unit": definition["unit_name"],
        "unit": mapping["canonical_unit"],
        "primary_lexeme": row["amount"],
        "source_row_id": row["id"],
        "source_nutrient_id": int(component),
        "nutrient_name": definition["name"],
        "derivation_id": row["derivation_id"],
        "source_locator": f"{release.url}#{release.prefix}food_nutrient.csv/id={row['id']}",
        "mapping_status": mapping["mapping_status"],
        "method_code": method,
        "definition_reference": f"{policy.reference}#{release.kind}/{mapping['source_release']}/{component}/{code}",
        "qualifiers": {k: row[k] for k in _QUALIFIERS},
    }, None


def _cohort(seed, fields, policy):
    if not seed or seed["canonical_code"] == "CUCUMBER":
        return 0
    by_id = {str(f["source_nutrient_id"]): f for f in fields.values()}
    for key in ("1003", "1004", "1005", seed["energy_nutrient_id"]):
        historical = policy.crosswalk.get((seed["source_id"], key))
        row = by_id.get(key)
        if (
            not historical
            or not row
            or row["derivation_id"] not in {"1", "49"}
            or (
                historical["source_food_nutrient_id"],
                historical["source_value"],
                historical["source_derivation_id"],
            )
            != (row["source_row_id"], row["primary_lexeme"], row["derivation_id"])
        ):
            return 0
    return len(_MINERALS & by_id.keys())


def _numeric_rows(rows):
    # #351 counts numeric source observations; invalid numeric literals and
    # orphan quality records are separate diagnostics, not more numeric rows.
    return sum(
        row.get("numeric_count", int(row["amount_per_100g"] is not None))
        for row in rows
    )


def _hold_card(base, reason):
    base["source_issue"] = reason
    if base["numeric_observations"]:
        base["numeric_outcomes"][reason] = base["numeric_observations"]
    return base


# Entire, source-scoped sentences in the pinned Foundation edition. A new
# sentence can change the food or its denominator and therefore stays held.
# A named correction to another component never removes an independent field.
_FATTY_ACID_CLASSES = {
    "1258",
    "1292",
    "1293",
    "1257",
}
_COMPONENT_NOTES = {
    "Glutathione median value corrected on 4/18/2024": {"2069"},
    "Beta-glucan values corrected in 10/2024 update": {"1068", "2058"},
    "Fatty acids, total trans and total saturated and total monounsaturated and total polyunsaturated median values corrected on 4/18/2024": _FATTY_ACID_CLASSES,
    "Vitamin K (phylloquinone) and Fatty acids, total saturated and total monounsaturated and total polyunsaturated median values corrected on 4/18/2024": _FATTY_ACID_CLASSES
    | {"1185"},
    "Selenium median value corrected on 4/18/2024": {"1103"},
    "This food was previously listed with a measurement of zero for all Beta-glucan values": {
        "1068",
        "2058",
    },
    "The food and its samples have been updated with the correct Beta-glucan values on 10/12/2023": {
        "1068",
        "2058",
    },
    "6/18/2026: one individual sample value incorrectly attributed to fructose reassigned to sucrose": {
        "1012",
        "1010",
        "2000",
    },
    "Fructose, sucrose, and total sugar values have been corrected": {
        "1012",
        "1010",
        "2000",
    },
}


def _affected_components(note):
    if note in _NEUTRAL_NOTES:
        return set()
    parts = note.rstrip(".").split(". ")
    if all(part in _COMPONENT_NOTES for part in parts):
        return set().union(*(_COMPONENT_NOTES[part] for part in parts))
    return None


def _project(card, release, policy, source_rows, vendor_rows, issue_ids=()):
    fdc = str(card["fdc_id"])
    food = release.foods.get(fdc) or {}
    subtype = release.subtypes.get(fdc) or {}
    portions = release.portions.get(fdc, [])
    base = {
        "card": card,
        "numeric_observations": _numeric_rows(vendor_rows),
        "numeric_outcomes": Counter(),
        "food": food,
        "portions": portions,
        "fields": {},
        "field_exceptions": Counter(),
        "unknown_fields": {},
        "cohort_minerals": 0,
        "edition": release.edition,
        "release_sha256": release.digest,
        "source_data_type": release.kind,
        "archive_url": release.url,
        "source_issue": None,
        "mass_state": None,
        "mass_evidence": None,
        "ndb": subtype.get("NDB_number"),
    }
    if (
        not food
        or not subtype
        or food["description"] != card["description_en"]
        or food["data_type"] != card["data_type"]
        or release.data_type != food["data_type"]
        or food["publication_date"] != card["publication_date"]
        or (subtype["NDB_number"] or "") != (card["ndb_code"] or "")
        or card["source_url"]
        != f"https://fdc.nal.usda.gov/food-details/{fdc}/nutrients"
    ):
        return _hold_card(base, "PRIMARY_FOOD_IDENTITY_CONFLICT")
    note = subtype.get("footnote", "")
    affected = _affected_components(note)
    if card["composition_basis"] != "reported_edible_food" or affected is None:
        return _hold_card(base, "EDIBLE_BASIS_OR_SOURCE_NOTE_UNRESOLVED")
    base["mass_state"], base["mass_evidence"] = measured_state(
        card, food, portions, release.samples.get(fdc, [])
    )
    raw, vendor = defaultdict(list), defaultdict(list)
    for row in source_rows:
        raw[row["nutrient_id"]].append(row)
    for row in vendor_rows:
        vendor[str(row["source_nutrient_id"])].append(row)
    components = raw.keys() | vendor.keys()
    seed = policy.seed.get(fdc)
    if seed and (
        seed["source_description"] != food["description"]
        or seed["source_data_type"] != release.kind
    ):
        return _hold_card(base, "EXISTING_SOURCE_FORM_CONFLICT")
    available_energy = _ENERGY if release.kind == "Foundation" else ("1008",)
    energy = (
        seed["energy_nutrient_id"]
        if seed
        else next((i for i in available_energy if i in components), None)
    )
    if energy and energy not in available_energy:
        return _hold_card(base, "UNSUPPORTED_EXISTING_ENERGY_ID")
    fields, errors = base["fields"], base["field_exceptions"]
    ambiguous = set()
    numeric = base["numeric_outcomes"]
    accepted_count = {}
    for component in sorted(components):
        count = _numeric_rows(vendor[component])
        if any(
            row.get("reason") == "DUPLICATE_SOURCE_ROW" for row in vendor[component]
        ):
            errors["DUPLICATE_SOURCE_ROW"] += 1
            if count:
                numeric["DUPLICATE_SOURCE_ROW"] += count
            continue
        if component in _ENERGY and component != energy:
            errors["ALTERNATIVE_ENERGY_NOT_SELECTED"] += 1
            if count:
                numeric["ALTERNATIVE_ENERGY_NOT_SELECTED"] += count
            continue
        if component in affected:
            field, reason = None, "COMPONENT_SOURCE_NOTE"
        else:
            field, reason = _resolve_field(
                component, raw[component], vendor[component], release, policy
            )
        if reason:
            errors[reason] += 1
            if count:
                numeric[reason] += count
            continue
        code = policy.mappings[release.kind, component]["canonical_code"]
        if code in fields or code in ambiguous:
            ambiguous.add(code)
            fields.pop(code, None)
            errors["CANONICAL_COMPONENT_AMBIGUOUS"] += 1
            numeric["CANONICAL_COMPONENT_AMBIGUOUS"] += count + accepted_count.pop(
                code, 0
            )
        else:
            if note:
                field["source_food_note"] = note
            fields[code] = field
            accepted_count[code] = 1
            if count > 1:
                numeric["IDENTICAL_SOURCE_REPEAT"] += count - 1
    if accepted_count:
        numeric["SOURCE_COMPONENT_CONFIRMED"] = sum(accepted_count.values())
    required = dict(_REQUIRED)
    # A missing selected energy pin cannot be inferred from an available alternative.
    if not (components & set(_ENERGY)):
        required[energy or available_energy[0]] = "ENERGY_KCAL"
    unresolved_ids = set(issue_ids) - {row["id"] for row in source_rows}
    if not unresolved_ids and all(_ID.fullmatch(i) for i in components):
        for component, code in required.items():
            if component not in components and release.definitions.get(component):
                base["unknown_fields"][code] = {
                    "state": "MISSING",
                    "source_literal": None,
                    "method_reference": None,
                    "source_locator": f"{release.url}#{release.prefix}food_nutrient.csv/fdc_id={fdc}/nutrient_id={component}",
                }
    if note in _NEUTRAL_NOTES:
        base["cohort_minerals"] = _cohort(seed, fields, policy)
    return base


def _staged_rows(connection):
    for row in observation_records(connection):
        if "basis_grams" not in row or type(row["fdc_id"]) is not int:
            continue
        if row.get("identical_repeats") and row["amount_per_100g"] is not None:
            row["numeric_count"] = 1 + row["identical_repeats"]
        elif row["reason"] == "DUPLICATE_SOURCE_ROW":
            # The staging record deliberately hides conflicting amounts. Count
            # their numeric source rows without selecting a duplicate's value.
            row["numeric_count"] = connection.execute(
                "SELECT COUNT(*) FROM fdc_nutrient_values WHERE fdc_id=? AND source_row_id IS ? "
                "AND typeof(amount_per_100g) IN ('integer','real') AND amount_per_100g >= 0",
                (row["fdc_id"], row["source_row_id"]),
            ).fetchone()[0]
        yield row


def scan_science(
    connection: Connection, foundation: Path, sr_legacy: Path
) -> Iterator[dict]:
    """Project release-scoped nutrition from the caller's verified FoodOS snapshot, without writing."""
    cards = {r["fdc_id"]: r for r in food_records(connection) if r["kind"] == "food"}
    unresolved_issues = defaultdict(set)
    for fdc, row_id in connection.execute(
        "SELECT fdc_id, source_row_id FROM fdc_quality_issues WHERE table_name='food_nutrient.csv'"
    ):
        unresolved_issues[fdc].add(row_id)
    policy = _Policy()
    with ExitStack() as stack:
        releases = {
            key: PrimaryRelease(
                stack,
                foundation if spec[0] == "foundation_food" else sr_legacy,
                spec,
                {str(f) for f, c in cards.items() if c["release_id"] == key},
            )
            for key, spec in _RELEASES.items()
        }
        staged = GroupCursor(_staged_rows(connection))
        for fdc, card in sorted(cards.items()):
            vendor = staged.take(fdc)
            release = releases.get(card["release_id"])
            if release is None:
                yield {
                    "card": card,
                    "numeric_observations": _numeric_rows(vendor),
                    "numeric_outcomes": {"UNVERIFIED_RELEASE": _numeric_rows(vendor)},
                    "food": {},
                    "portions": [],
                    "fields": {},
                    "unknown_fields": {},
                    "field_exceptions": {},
                    "cohort_minerals": 0,
                    "edition": None,
                    "release_sha256": None,
                    "source_data_type": None,
                    "archive_url": None,
                    "source_issue": "UNVERIFIED_RELEASE",
                    "mass_state": None,
                    "mass_evidence": None,
                    "ndb": None,
                }
                continue
            yield _project(
                card,
                release,
                policy,
                release.groups.take(fdc),
                vendor,
                unresolved_issues[fdc],
            )
