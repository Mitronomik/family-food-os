"""Public synthetic copies of the original SR format. Production pins stay unchanged."""

import csv
import hashlib
import io
import json
from decimal import Decimal
from uuid import UUID
from zipfile import ZipFile

import pytest
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_composition_scope import (
    SqlAlchemyCompositionReadScope,
)
from app.services.nutrition_publication import ReviewedIngredientSpec
from app.tests.test_foodos_batch_operator import (
    FixtureIdentity,
    record,  # noqa: F401
)
from app.tests.test_foodos_batch_science import scientific_case  # noqa: F401
from app.tests.test_foodos_v7_publication import artifact, catalogue, seed  # noqa: F401

from scripts import foodos_batch_sr_origin as origin
from scripts.foodos_batch_bundle import build_batch_bundle
from scripts.foodos_batch_science import _project, _resolve_field
from scripts.foodos_v7_observations import _RELEASES
from scripts.publish_foodos_catalogue import process_catalogue


@pytest.fixture
def sr_case(scientific_case):  # noqa: F811
    card, release, policy, rows, vendors = scientific_case
    release.kind = "SR Legacy"
    release.digest = next(
        spec[4] for spec in _RELEASES.values() if spec[0] == "sr_legacy_food"
    )
    fdc = str(card["fdc_id"])
    release.subtypes[fdc]["NDB_number"] = "123"
    for vendor in vendors.values():
        vendor["release_sha256"] = release.digest
    rows["1092"]["derivation_id"] = ""
    src = [
        "00123",
        "306",
        "1.230",
        "5",
        "",
        "1",
        "",
        "",
        "",
        "",
        "1.",
        "2.",
        "",
        "",
        "",
        "",
        "",
    ]
    files = {
        "NUT_DATA.txt": [src],
        "FOOD_DES.txt": [
            ["00123", "0900", release.foods[fdc]["description"], *([""] * 11)]
        ],
        "NUTR_DEF.txt": [["306", "mg", "K", "Potassium, K", "2", "1"]],
        "SRC_CD.txt": [["1", "Analytical or derived from analytical"]],
        "FOOTNOTE.txt": [],
    }
    return release, policy, rows, vendors, files


def install(path, monkeypatch, release, files):
    with ZipFile(path, "w") as archive:
        for member, lines in files.items():
            stream = io.StringIO()
            csv.writer(stream, delimiter="^", quotechar="~").writerows(lines)
            archive.writestr(member, stream.getvalue().encode("latin-1"))
    data = path.read_bytes()
    monkeypatch.setattr(origin, "ASCII_BYTES", len(data))
    monkeypatch.setattr(origin, "ASCII_SHA256", hashlib.sha256(data).hexdigest())
    release.sr_origin = origin.SRLegacyOrigin(path, release)


def resolve(case, component="1092"):
    release, policy, rows, vendors, _ = case
    return _resolve_field(
        component, [rows[component]], [vendors[component]], release, policy
    )


def test_sr_source_evidence_keeps_both_methods_and_exact_decimal(
    sr_case, tmp_path, monkeypatch
):
    release, _, _, _, files = sr_case
    assert resolve(sr_case)[1] == "SOURCE_METHOD_OUTSIDE_POLICY"
    install(tmp_path / "ascii.zip", monkeypatch, release, files)
    field, reason = resolve(sr_case)
    assert reason is None
    assert (
        field["amount"],
        field["primary_lexeme"],
        field["derivation_id"],
        field["method_code"],
    ) == ("1.23", "1.2300", "", "published_method_unspecified")
    evidence = field["method_evidence"]
    assert evidence["policy"] == origin.ORIGIN_POLICY
    assert (
        evidence["source_class"],
        evidence["source_derivation"],
        evidence["amount_lexeme"],
        evidence["source_row"],
    ) == ("1", "", "1.230", "NUT_DATA.txt/00123/306")
    assert evidence["source_sha256"] == origin.ASCII_SHA256


@pytest.mark.parametrize(
    ("damage", "expected"),
    [
        ("source", "SR_ASCII_ORIGIN_OUTSIDE_POLICY"),
        ("derivation", "SR_ASCII_ORIGIN_OUTSIDE_POLICY"),
        ("duplicate", "SR_ASCII_AMBIGUOUS_KEY"),
        ("other_fdc", "SR_ASCII_AMBIGUOUS_KEY"),
        ("other_nutrient", "SR_ASCII_IDENTITY_CONFLICT"),
        ("duplicate_food", "SR_ASCII_IDENTITY_CONFLICT"),
        ("name", "SR_ASCII_IDENTITY_CONFLICT"),
        ("unit", "SR_ASCII_IDENTITY_CONFLICT"),
        ("source_dictionary", "SR_ASCII_ORIGIN_OUTSIDE_POLICY"),
        ("amount", "SR_ASCII_AMOUNT_CONFLICT"),
        ("no_samples", "SR_ASCII_QUALIFIER_UNRESOLVED"),
        ("sample_count", "SR_ASCII_QUALIFIER_UNRESOLVED"),
        ("min", "SR_ASCII_QUALIFIER_UNRESOLVED"),
        ("max", "SR_ASCII_QUALIFIER_UNRESOLVED"),
        ("ref", "SR_ASCII_QUALIFIER_UNRESOLVED"),
        ("fortification", "SR_ASCII_QUALIFIER_UNRESOLVED"),
        ("statistics", "SR_ASCII_QUALIFIER_UNRESOLVED"),
        ("food_note", "SR_ASCII_QUALIFIER_UNRESOLVED"),
        ("component_note", "SR_ASCII_QUALIFIER_UNRESOLVED"),
        ("precision", "SR_ASCII_PRECISION_CONFLICT"),
        ("fdc_method", "SOURCE_METHOD_OUTSIDE_POLICY"),
        ("zero", "REPORTED_ZERO_UNRESOLVED"),
        ("loq", "SOURCE_OBSERVATION_CONFLICT"),
    ],
)
def test_bad_original_field_holds_only_that_observation(
    sr_case, tmp_path, monkeypatch, damage, expected
):
    release, _, rows, vendors, files = sr_case
    values = files["NUT_DATA.txt"]
    indexes = {
        "source": (5, "4"),
        "derivation": (6, "AS"),
        "amount": (2, "1.24"),
        "no_samples": (3, "0"),
        "sample_count": (3, "6"),
        "min": (10, ""),
        "max": (11, "3."),
        "ref": (7, "33333"),
        "fortification": (8, "Y"),
        "statistics": (15, "1"),
    }
    if damage in indexes:
        i, v = indexes[damage]
        values[0][i] = v
    elif damage == "duplicate":
        values.append(values[0].copy())
    elif damage == "other_fdc":
        release.subtypes["12345"] = {"NDB_number": "00123"}
    elif damage == "other_nutrient":
        release.definitions["91999"] = {**release.definitions["1092"], "id": "91999"}
    elif damage == "duplicate_food":
        files["FOOD_DES.txt"].append(files["FOOD_DES.txt"][0].copy())
    elif damage == "name":
        files["FOOD_DES.txt"][0][2] += ", cooked"
    elif damage == "unit":
        files["NUTR_DEF.txt"][0][1] = "g"
    elif damage == "source_dictionary":
        files["SRC_CD.txt"][0][1] = "Estimated"
    elif damage in {"food_note", "component_note"}:
        files["FOOTNOTE.txt"].append(
            [
                "00123",
                "1",
                "N",
                "306" if damage == "component_note" else "",
                "source note",
            ]
        )
    elif damage == "precision":
        files["NUTR_DEF.txt"][0][4] = "1"
    elif damage == "fdc_method":
        rows["1092"]["derivation_id"] = "3"
    elif damage == "zero":
        rows["1092"]["amount"] = "0"
        vendors["1092"]["amount_per_100g"] = "0"
        rows["1092"].update(min="", max="")
    elif damage == "loq":
        vendors["1092"]["loq"] = "0.1"
    install(tmp_path / "ascii.zip", monkeypatch, release, files)
    assert resolve(sr_case) == (None, expected)
    assert resolve(sr_case, "1004")[1] is None


def test_wrong_ascii_pin_is_rejected_before_parsing(sr_case, tmp_path):
    path = tmp_path / "ascii.zip"
    path.write_bytes(b"not an archive")
    with pytest.raises(ValueError, match="SHA-256"):
        origin.SRLegacyOrigin(path, sr_case[0])


def test_fluoride_is_scientific_only_without_holding_independent_fields(
    sr_case,
    scientific_case,  # noqa: F811
    record,  # noqa: F811
):
    release, policy, rows, vendors, _ = sr_case
    mapping = policy.mappings["SR Legacy", "1099"]
    release.definitions["1099"] = {
        "nutrient_nbr": mapping["source_nutrient_nbr"],
        "name": mapping["source_nutrient_name"],
        "unit_name": mapping["source_unit"],
    }
    primary = {
        **rows["1092"],
        "nutrient_id": "1099",
        "amount": "100.000",
        "derivation_id": "1",
        "min": "",
        "max": "",
    }
    vendor = {
        **vendors["1092"],
        "source_nutrient_id": 1099,
        "nutrient_name": mapping["source_nutrient_name"],
        "nutrient_code": mapping["source_nutrient_nbr"],
        "amount_per_100g": "100",
        "unit": "UG",
    }
    field, reason = _resolve_field("1099", [primary], [vendor], release, policy)
    assert reason is None
    assert field["unit_conversion"] == {
        "divisor": "1000",
        "rule": "INFOODS-CONVERSIONS",
        "publication_hold": "V2_UNIT_CONVERSION_UNSUPPORTED",
    }
    assert (
        Decimal(field["amount"]),
        field["unit"],
        field["primary_lexeme"],
        field["source_unit"],
    ) == (Decimal(".1"), "mg", "100.000", "UG")
    science, ingredient = record
    card = {**scientific_case[0], "item_id": "FI_TEST_FLUORIDE"}
    projected = _project(card, release, policy, [primary], [vendor], details=True)
    trace = io.StringIO()
    process_catalogue([projected], FixtureIdentity(ingredient), observation_trace=trace)
    [decision] = json.loads("{" + trace.getvalue() + "}")[str(card["fdc_id"])]
    assert decision["reason"] == "SOURCE_COMPONENT_CONFIRMED"
    assert (decision["primary_lexeme"], decision["source_unit"]) == ("100.000", "UG")
    assert (Decimal(decision["canonical_amount"]), decision["canonical_unit"]) == (
        Decimal("0.1"),
        "mg",
    )
    assert decision["mapping_status"] == "UNIT_CONVERSION_REQUIRED"
    assert (
        decision["definition_reference"]
        == f"{policy.reference}#SR Legacy/2018-04/1099/FLUORIDE"
    )
    assert decision["unit_conversion"] == field["unit_conversion"]
    old = build_batch_bundle(science, ingredient, "same")
    assert (
        build_batch_bundle(
            {**science, "fields": {**science["fields"], "FLUORIDE": field}},
            ingredient,
            "same",
        )
        == old
    )


def test_recovered_field_survives_cold_vector_read_and_same_edition_stays_sealed(
    sr_case,
    scientific_case,  # noqa: F811
    catalogue,  # noqa: F811
    tmp_path,
    monkeypatch,
):
    release, policy, rows, vendors, files = sr_case
    # Exercise every compatible exact direct definition in the pinned SR policy
    # using the real reader/calculator. Codes without an intake-method binding
    # are inspected solely on the source-native ATOMIC path.
    components = {}
    for (kind, component), mapping in policy.mappings.items():
        if kind != "SR Legacy" or not mapping or mapping["mapping_status"] != "EXACT":
            continue
        code = mapping["canonical_code"]
        if code not in policy.origin_codes:
            continue
        components[component] = code
        if component == "1092":
            continue
        number = mapping["source_nutrient_nbr"]
        name = mapping["source_nutrient_name"]
        unit = mapping["source_unit"]
        release.definitions[component] = {
            "id": component,
            "nutrient_nbr": number,
            "name": name,
            "unit_name": unit,
        }
        rows[component] = {
            **rows["1092"],
            "nutrient_id": component,
            "id": str(10000 + int(component)),
        }
        vendors[component] = {
            **vendors["1092"],
            "source_nutrient_id": int(component),
            "source_row_id": rows[component]["id"],
            "nutrient_name": name,
            "unit": unit,
            "nutrient_code": number,
        }
        files["NUTR_DEF.txt"].append([number, unit, "", name, "2", "1"])
        original = files["NUT_DATA.txt"][0].copy()
        original[1] = number
        files["NUT_DATA.txt"].append(original)
    install(tmp_path / "ascii.zip", monkeypatch, release, files)
    field, reason = resolve(sr_case)
    assert reason is None
    fdc = next(iter(release.foods))
    release.edition, release.data_type = "2018-04", "sr_legacy_food"
    release.foods[fdc]["data_type"] = release.data_type
    card = {
        **scientific_case[0],
        "data_type": release.data_type,
        "item_id": "FI_TEST_SR_ORIGIN",
        "release_id": "SR_TEST",
    }
    release.definitions["1008"] = {
        "id": "1008",
        "nutrient_nbr": "208",
        "name": "Energy",
        "unit_name": "KCAL",
    }
    selected = ("1003", "1004", "1005", *components)
    science = _project(
        card,
        release,
        policy,
        [rows[c] for c in selected],
        [vendors[c] for c in selected],
    )
    # The source has no energy measurement. This fixture supplies a raw mass witness.
    science.update(mass_state="RAW", mass_evidence="Synthetic measured raw portion.")
    assert {"POTASSIUM", "MAGNESIUM", "VITAMIN_K_PHYLLOQUINONE", "WATER"} <= set(
        components.values()
    )
    assert {
        code
        for code, f in science["fields"].items()
        if f.get("method_evidence", {}).get("policy") == origin.ORIGIN_POLICY
    } == set(components.values())
    spec = ReviewedIngredientSpec(
        "CREATE_REVIEWED", "TEST_SR_PLUM", "Тестовая сырая слива", "fruit", "g"
    )
    writer, reader = create_sqlite_engine(catalogue), create_sqlite_engine(catalogue)
    try:
        identities = FixtureIdentity(spec)
        first = process_catalogue([science], identities, writer=writer, reader=reader)
        assert first["counts"]["new_profiles"] == 1, first["profile_exceptions"]
        assert first["accepted_sr_origin_by_nutrient"] == {
            code: 1 for code in components.values()
        }
        receipt = first["receipts"][0]
        with SqlAlchemyCompositionReadScope(reader) as scope:
            vector = scope.nutrient_vectors.get(UUID(receipt["profile_id"]))
            evidence = next(
                r
                for r in json.loads(vector.observations_json)
                if r["nutrient_code"] == "POTASSIUM"
            )
            assert (
                evidence["derivation_id"] == ""
                and evidence["method_evidence"] == field["method_evidence"]
            )
        changed = {
            **science,
            "fields": {k: v for k, v in science["fields"].items() if k != "POTASSIUM"},
        }
        conflict = process_catalogue(
            [changed], identities, writer=writer, reader=reader
        )
        assert not conflict["receipts"] and conflict["profile_exceptions"] == {
            "WRITER_CONFLICT": 1
        }
        replay = process_catalogue([science], identities, writer=writer, reader=reader)
        assert replay["receipts"][0] == {**receipt, "outcome": "REPLAY"}
    finally:
        reader.dispose()
        writer.dispose()
