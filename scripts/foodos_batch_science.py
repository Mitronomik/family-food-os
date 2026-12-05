"""Resolve scientific fields for FoodOS cards against their own pinned primary releases."""

import csv
import hashlib
import json
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from decimal import Decimal
from pathlib import Path
from sqlite3 import Connection

from app.domain.nutrient_method_adapters import REGISTRY_V2, binding_for_code
from app.domain.nutrition_methodology import ObservationMethod
from app.seed.food_ingredients import load_seed_entries

from scripts.foodos_batch_dairy import vendor_dairy_form
from scripts.foodos_batch_grain import vendor_grain_form
from scripts.foodos_batch_egg_portions import vendor_egg_form
from scripts.foodos_batch_science_sources import (
    GroupCursor,
    PrimaryRelease,
    measured_state,
)
from scripts.foodos_batch_sr_origin import ORIGIN_POLICY, SRLegacyOrigin
from scripts.foodos_v7_catalog import food_records
from scripts.foodos_v7_observations import _RELEASES, _decimal, observation_records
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
        self.origin_codes = {
            code
            for code, entry in registry.items()
            if entry
            and entry["definition_kind"] == "DIRECT_COMPONENT"
            and code not in {*_REQUIRED.values(), "ENERGY_KCAL"}
            and (
                (binding := binding_for_code(REGISTRY_V2, code)) is None
                or ObservationMethod.PUBLISHED in binding.allowed_methods
            )
        }
        self.mappings = {}
        for row in json.loads(mapping_data)["mappings"]:
            definition = registry.get(row["canonical_code"])
            if (
                row["source_name"] == "USDA_FDC"
                and (
                    row["mapping_status"] in {"EXACT", "METHOD_SPECIFIC"}
                    and row["unit_conversion_required"] is False
                    or (
                        row["source_nutrient_id"],
                        row["canonical_code"],
                        row["mapping_status"],
                        row["source_unit"],
                        row["canonical_unit"],
                        row["conversion_divisor"],
                        row["unit_conversion_required"],
                    )
                    == (
                        "1099",
                        "FLUORIDE",
                        "UNIT_CONVERSION_REQUIRED",
                        "UG",
                        "mg",
                        "1000",
                        True,
                    )
                )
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
    if (
        not method
        and not row["derivation_id"]
        and getattr(release, "sr_origin", None)
        and mapping["mapping_status"] == "EXACT"
        and mapping["canonical_code"] in policy.origin_codes
    ):
        evidence, issue = release.sr_origin.resolve(release, row, definition)
        if issue:
            return None, issue
        method = ObservationMethod.PUBLISHED.value
    if not method:
        return None, "SOURCE_METHOD_OUTSIDE_POLICY"
    method_evidence = {"method_evidence": evidence} if evidence else {}
    code = mapping["canonical_code"]
    amount = str(vendor["amount_per_100g"])
    if mapping["mapping_status"] == "UNIT_CONVERSION_REQUIRED":
        # Divide by 1000 exactly even when the input exceeds the Decimal context precision.
        sign, digits, exponent = Decimal(row["amount"]).as_tuple()
        amount = str(Decimal((sign, digits, exponent - 3)))
        method_evidence["unit_conversion"] = {
            "divisor": mapping["conversion_divisor"],
            "rule": mapping["conversion_evidence_ref"],
            "publication_hold": "V2_UNIT_CONVERSION_UNSUPPORTED",
        }
    return {
        **method_evidence,
        "amount": amount,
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
    # The first-batch receipt counts the original scientific cohort. Newly
    # recovered source classes still qualify in the full scan below it.
    by_id = {
        str(f["source_nutrient_id"]): f
        for f in fields.values()
        if f.get("method_evidence", {}).get("policy") != ORIGIN_POLICY
    }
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


def _account(base, vendor_rows, source_rows, reasons, details):
    """Count and optionally explain the same per-source decisions, one card at a time."""
    numeric = Counter()
    if details:
        decisions = []
        primary = _index(source_rows, "id")
        published = {
            (field["source_row_id"], field["source_nutrient_id"]): field
            for field in base["fields"].values()
        }
    for row in vendor_rows:
        count = row.get("numeric_count", int(row["amount_per_100g"] is not None))
        if not count:
            continue
        component = row["source_nutrient_id"]
        reason = base["source_issue"] or reasons[str(component)]
        confirmed = reason == "SOURCE_COMPONENT_CONFIRMED"
        outcomes = [(reason, 1 if confirmed else count)]
        if confirmed and count > 1:
            outcomes.append(("IDENTICAL_SOURCE_REPEAT", count - 1))
        for status, multiplicity in outcomes:
            numeric[status] += multiplicity
            if details:
                variants = row.get("conflicting_variants") or [
                    (component, row["amount_per_100g"], multiplicity)
                ]
                for source_component, amount, copies in variants:
                    fact = primary.get(row["source_row_id"])
                    if fact and (
                        fact["nutrient_id"] != str(source_component)
                        or fact["fdc_id"] != str(base["card"]["fdc_id"])
                    ):
                        fact = None
                    accepted = published.get(
                        (row["source_row_id"], source_component), {}
                    )
                    decisions.append(
                        {
                            "release_id": base["card"].get("release_id"),
                            "release_sha256": base["release_sha256"],
                            "fdc_id": base["card"]["fdc_id"],
                            "source_row_id": row["source_row_id"],
                            "source_nutrient_id": source_component,
                            "vendor_amount": amount,
                            "primary_lexeme": fact["amount"] if fact else None,
                            "derivation_id": (fact["derivation_id"] or None)
                            if fact
                            else None,
                            "method_code": accepted.get("method_code"),
                            "method_evidence": accepted.get("method_evidence"),
                            **(
                                {
                                    "unit_conversion": accepted["unit_conversion"],
                                    "source_unit": accepted["source_unit"],
                                    "mapping_status": accepted["mapping_status"],
                                    "definition_reference": accepted[
                                        "definition_reference"
                                    ],
                                    "canonical_amount": accepted["amount"],
                                    "canonical_unit": accepted["unit"],
                                }
                                if "unit_conversion" in accepted
                                else {}
                            ),
                            "qualifiers": {k: fact[k] for k in _QUALIFIERS}
                            if fact
                            else None,
                            "reason": status,
                            "multiplicity": copies,
                        }
                    )
    base["numeric_observations"] = sum(numeric.values())
    base["numeric_outcomes"] = numeric
    if details:
        base["observation_decisions"] = decisions
    return base


def _hold_card(base, reason):
    base["source_issue"] = reason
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
    "Vitamin K (phylloquinone) median value corrected on 4/18/2024": {"1185"},
    "Fatty acids, total saturated and total monounsaturated and total polyunsaturated median values corrected on 4/18/2024": {
        "1258",
        "1292",
        "1293",
    },
    "Vitamin K (phylloquinone) and Fatty acids, total monounsaturated median values corrected on 4/18/2024": {
        "1185",
        "1292",
    },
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


_NEUTRAL_SAMPLE_NOTES = {
    note.strip().rstrip(".") for note in _NEUTRAL_NOTES
} - _COMPONENT_NOTES.keys()


def _affected_components(note):
    normalized = note.strip().rstrip(".")
    parts = normalized.split(". ")
    if all(part in _COMPONENT_NOTES for part in parts):
        return set().union(*(_COMPONENT_NOTES[part] for part in parts))
    # The historical note allowlist also contains named corrections.
    # Only use the neutral fallback after resolving specific nutrient scope.
    if normalized in _NEUTRAL_SAMPLE_NOTES:
        return set()
    return None


def _project(
    card,
    release,
    policy,
    source_rows,
    vendor_rows,
    issue_ids=(),
    *,
    details=False,
    mass_card=None,
):
    reasons = {}
    base = _classify(
        card, release, policy, source_rows, vendor_rows, issue_ids, reasons, mass_card
    )
    return _account(base, vendor_rows, source_rows, reasons, details)


def _classify(
    card, release, policy, source_rows, vendor_rows, issue_ids, reasons, mass_card=None
):
    fdc = str(card["fdc_id"])
    food = release.foods.get(fdc) or {}
    subtype = release.subtypes.get(fdc) or {}
    portions = release.portions.get(fdc, [])
    base = {
        "card": card,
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
        "item_attributes": getattr(release, "item_attributes", {}).get(fdc, {}),
        "primary_taxonomy": getattr(release, "taxonomy_subjects", None),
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
        mass_card or card, food, portions, release.samples.get(fdc, [])
    )
    if (
        base["mass_state"] is None
        and mass_card
        and mass_card.get("measured_egg_labels")
        and (witness := getattr(release, "egg_portions", {}).get(fdc))
    ):
        base["mass_state"], base["mass_evidence"] = "INPUT", witness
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
    accepted_component = {}
    for component in sorted(components):
        if any(
            row.get("reason") == "DUPLICATE_SOURCE_ROW" for row in vendor[component]
        ):
            field, reason = None, "DUPLICATE_SOURCE_ROW"
        elif component in _ENERGY and component != energy:
            field, reason = None, "ALTERNATIVE_ENERGY_NOT_SELECTED"
        elif component in {"1062", "1110"} and any(
            _NUM.fullmatch(r["amount"])
            for native in (_ENERGY if component == "1062" else ("1114",))
            for r in raw.get(native, ())
        ):
            field, reason = None, "ALTERNATIVE_UNIT_NOT_SELECTED"
        elif component in affected:
            field, reason = None, "COMPONENT_SOURCE_NOTE"
        else:
            field, reason = _resolve_field(
                component, raw[component], vendor[component], release, policy
            )
        if reason:
            errors[reason] += 1
            reasons[component] = reason
            continue
        code = policy.mappings[release.kind, component]["canonical_code"]
        if code in fields or code in ambiguous:
            ambiguous.add(code)
            fields.pop(code, None)
            reasons[component] = "CANONICAL_COMPONENT_AMBIGUOUS"
            reasons[accepted_component[code]] = "CANONICAL_COMPONENT_AMBIGUOUS"
            errors["CANONICAL_COMPONENT_AMBIGUOUS"] += 1
        else:
            if note:
                field["source_food_note"] = note
            fields[code] = field
            accepted_component[code] = component
            reasons[component] = "SOURCE_COMPONENT_CONFIRMED"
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
    if (
        not base["mass_state"]
        and seed
        and mass_card
        and mass_card.get("measured_dairy_labels")
        and {"PROTEIN", "FAT_TOTAL", "CARBOHYDRATE_BY_DIFFERENCE", "ENERGY_KCAL"}
        <= fields.keys()
        and (witness := getattr(release, "dairy_portions", {}).get(fdc))
    ):
        base["mass_state"], base["mass_evidence"] = "INPUT", witness
    if (
        not base["mass_state"]
        and seed
        and mass_card
        and mass_card.get("measured_grain_labels")
        and seed["source_description"] == food["description"]
        and seed["source_data_type"] == "Foundation"
        and {"PROTEIN", "FAT_TOTAL", "CARBOHYDRATE_BY_DIFFERENCE", "ENERGY_KCAL"}
        <= fields.keys()
        and (witness := getattr(release, "grain_inputs", {}).get(fdc))
    ):
        base["mass_state"], base["mass_evidence"] = "INPUT", witness
    return base


def _staged_rows(connection, details=False):
    for row in observation_records(connection):
        if "basis_grams" not in row or type(row["fdc_id"]) is not int:
            continue
        if row.get("identical_repeats") and row["amount_per_100g"] is not None:
            row["numeric_count"] = 1 + row["identical_repeats"]
        elif row["reason"] == "DUPLICATE_SOURCE_ROW":
            # The staging record deliberately hides conflicting amounts. Count
            # their numeric source rows without selecting a duplicate's value.
            variants = connection.execute(
                "SELECT source_nutrient_id, amount_per_100g, COUNT(*) FROM fdc_nutrient_values "
                "WHERE fdc_id=? AND source_row_id IS ? AND typeof(amount_per_100g) IN ('integer','real') AND amount_per_100g >= 0 "
                "GROUP BY source_nutrient_id, amount_per_100g ORDER BY source_nutrient_id, amount_per_100g",
                (row["fdc_id"], row["source_row_id"]),
            )
            variants = [
                (
                    component if type(component) in (str, int) else None,
                    _decimal(amount),
                    copies,
                )
                for component, amount, copies in variants
            ]
            row["numeric_count"] = sum(copies for _, _, copies in variants)
            if details:
                row["conflicting_variants"] = variants
        yield row


def _dry_seed_mass_cards(connection, cards, seed_profiles, direct_names):
    result = {}
    # This evidence is available only to previously identified Foundation foods.
    # Include every vendor facet so an additional treatment cannot be filtered out.
    for seed in load_seed_entries():
        source = seed.nutrition
        if (
            seed.category_code not in {"grains", "legumes"}
            or seed.default_unit != "g"
            or source.source_name != "USDA_FDC"
            or source.source_data_type != "Foundation"
            or seed.canonical_name.casefold().split()[-1]
            not in {"сухая", "сухие", "сухой", "сухое"}
        ):
            continue
        card = cards.get(int(source.source_id))
        pin = seed_profiles.get(source.source_id)
        if (
            not card
            or card.get("data_type") != "foundation_food"
            or not pin
            or pin["source_description"] != card["description_en"]
            or pin["source_data_type"] != "Foundation"
            or direct_names(card["fdc_id"]) != {card["name_ru"]}
        ):
            continue
        facets = tuple(
            tuple(row)
            for row in connection.execute(
                "SELECT axis, code, evidence_en FROM v7_item_facet WHERE item_id = ? ORDER BY axis, code",
                (card["item_id"],),
            )
        )
        result[card["fdc_id"]] = {
            **card,
            "dry_seed_category": seed.category_code,
            "dry_seed_facets": facets,
        }
    return result


def scan_science(
    connection: Connection,
    foundation: Path,
    sr_legacy: Path,
    *,
    details: bool = False,
    sr_ascii: Path | None = None,
    direct_names: Callable[[int], set[str]] | None = None,
    grain_heads: dict | None = None,
) -> Iterator[dict]:
    """Project release-scoped nutrition from the caller's verified FoodOS snapshot, without writing."""
    cards = {r["fdc_id"]: r for r in food_records(connection) if r["kind"] == "food"}
    unresolved_issues = defaultdict(set)
    for fdc, row_id in connection.execute(
        "SELECT fdc_id, source_row_id FROM fdc_quality_issues WHERE table_name='food_nutrient.csv'"
    ):
        unresolved_issues[fdc].add(row_id)
    policy = _Policy()
    grain_seeds = {
        e.nutrition.source_id: e
        for e in load_seed_entries()
        if e.category_code == "grains"
        and e.nutrition.source_name == "USDA_FDC"
        and e.nutrition.source_data_type == "Foundation"
    }
    mass_cards = (
        _dry_seed_mass_cards(connection, cards, policy.seed, direct_names)
        if direct_names is not None
        else {}
    )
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
        if sr_ascii is not None:
            sr = next(
                release for release in releases.values() if release.kind == "SR Legacy"
            )
            sr.sr_origin = SRLegacyOrigin(sr_ascii, sr)
        # Classify from the complete primary subtype tables. A damaged supplier
        # NDB or dropped staging row cannot make a third source disappear.
        primary_cohorts = defaultdict(set)
        for release in releases.values():
            for source_id, subtype in release.subtypes.items():
                if subtype and (ndb := subtype.get("NDB_number")):
                    primary_cohorts[ndb].add((release.kind, source_id))
        staged = GroupCursor(_staged_rows(connection, details))
        for fdc, card in sorted(cards.items()):
            vendor = staged.take(fdc)
            release = releases.get(card["release_id"])
            if release is None:
                base = {
                    "card": card,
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
                yield _account(base, vendor, (), {}, details)
                continue
            mass_card = mass_cards.get(fdc)
            egg = str(fdc) in getattr(release, "egg_portions", {})
            dairy = (
                str(fdc) in getattr(release, "dairy_portions", {})
                and str(fdc) in policy.seed
            )
            grain = (
                str(fdc) in getattr(release, "grain_inputs", {})
                and str(fdc) in grain_seeds
            )
            if direct_names is not None and (egg or dairy or grain):
                facets = tuple(
                    connection.execute(
                        "SELECT axis, code FROM v7_item_facet WHERE item_id = ?",
                        (card["item_id"],),
                    )
                )
                if egg and vendor_egg_form(card, direct_names(fdc), facets):
                    mass_card = {**card, "measured_egg_labels": True}
                elif dairy and vendor_dairy_form(card, direct_names(fdc), facets):
                    mass_card = {**card, "measured_dairy_labels": True}
                elif grain and vendor_grain_form(
                    card,
                    direct_names(fdc),
                    facets,
                    grain_seeds[str(fdc)],
                    heads=grain_heads,
                ):
                    mass_card = {**card, "measured_grain_labels": True}
            scientific = _project(
                card,
                release,
                policy,
                release.groups.take(fdc),
                vendor,
                unresolved_issues[fdc],
                details=details,
                mass_card=mass_card,
            )
            ndb = scientific["ndb"]
            primary_refs = primary_cohorts.get(ndb, set())
            if len(primary_refs) > 1:
                scientific["primary_ndb_members"] = primary_refs
            yield scientific
