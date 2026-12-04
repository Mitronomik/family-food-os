"""Exercise USDA form, definition and source-row boundaries on release ZIP bytes."""

import csv
import hashlib
import io
from zipfile import ZipFile

import pytest

from backend.app.tests.test_usda_release_updates import (
    FAT,
    FDC_ID,
    FIRST_DATE,
    POTASSIUM,
    archive,
)
from scripts.usda_release_observations import release_facts


@pytest.fixture
def tables():
    with ZipFile(io.BytesIO(archive(FIRST_DATE, add_observations=True))) as z:
        return {
            name.split("/")[-1]: list(csv.reader(io.StringIO(z.read(name).decode())))
            for name in z.namelist()
        }


def inspect(tmp_path, tables, dataset="foundation"):
    path = tmp_path / "release.zip"
    with ZipFile(path, "w") as z:
        for name, rows in tables.items():
            content = io.StringIO(newline="")
            csv.writer(content).writerows(rows)
            z.writestr(
                f"FoodData_Central_{dataset}_food_csv_{FIRST_DATE}/{name}",
                content.getvalue(),
            )
    return release_facts(
        path,
        dataset=dataset,
        edition=FIRST_DATE,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )


@pytest.mark.parametrize(
    ("table", "field", "invalid", "reason"),
    [
        ("food_nutrient.csv", "amount", "0.000", "REPORTED_ZERO_UNRESOLVED"),
        ("food_nutrient.csv", "amount", "", "MISSING_AMOUNT"),
        ("food_nutrient.csv", "amount", "<0.2", "INVALID_OR_CENSORED_AMOUNT"),
        ("food_nutrient.csv", "max", "10", "CONFLICTING_QUALIFIERS"),
        (
            "food_nutrient.csv",
            "footnote",
            "estimated on a dry matter basis",
            "QUALIFIER_UNREVIEWED",
        ),
        ("food_nutrient.csv", "derivation_id", "49", "DERIVATION_UNREVIEWED"),
        ("nutrient.csv", "unit_name", "G", "NUTRIENT_DEFINITION_MISMATCH"),
        ("nutrient.csv", "name", "Phosphorus, P", "NUTRIENT_DEFINITION_MISMATCH"),
    ],
)
def test_invalid_potassium_isolated_from_known_fat(
    tmp_path, tables, table, field, invalid, reason
):
    rows = tables[table]
    rows[1][rows[0].index(field)] = invalid
    facts = inspect(tmp_path, tables)
    assert facts["exceptions"][f"observation:{POTASSIUM}"]["reason"] == reason
    assert POTASSIUM not in facts["observations"]
    assert facts["observations"][FAT]["amount"] == "0.1775"
    assert f"missing:{FDC_ID}:1092" not in facts["exceptions"]


@pytest.mark.parametrize(
    ("table", "field", "value"),
    [
        ("food.csv", "data_type", "sr_legacy_food"),
        ("food.csv", "description", "Cucumber, peeled, raw"),
        ("food.csv", "food_category_id", "1"),
        ("food.csv", "publication_date", "2000-01-01"),
        ("foundation_food.csv", "footnote", "Amounts are per 100 g dry matter"),
    ],
)
def test_changed_food_identity_or_basis_blocks_its_observations(
    tmp_path, tables, table, field, value
):
    rows = tables[table]
    rows[1][rows[0].index(field)] = value
    facts = inspect(tmp_path, tables)
    assert f"food:{FDC_ID}" in facts["exceptions"]
    assert not facts["foods"] and not facts["observations"]


def test_distinct_source_identity_and_ambiguous_release_keys(tmp_path, tables):
    rows = tables["food_nutrient.csv"]
    # The retained USDA protein row cannot be presented as potassium, even when
    # its numeric value, current vocabulary and derivation look plausible.
    rows[1][0] = "28912851"
    facts = inspect(tmp_path, tables)
    key = f"{FDC_ID}:1092:28912851"
    assert key not in facts["observations"]
    assert (
        facts["exceptions"]["observation:" + key]["reason"]
        == "SOURCE_ROW_ID_REASSIGNED"
    )
    assert FAT in facts["observations"]
    rows[1][0] = "28912105"
    rows.append(list(rows[1]))
    facts = inspect(tmp_path, tables)
    assert (
        facts["exceptions"]["observation:" + POTASSIUM]["reason"]
        == "AMBIGUOUS_OBSERVATION"
    )
    rows.pop()
    tables["nutrient.csv"].append(["9999", "Other definition", "MG", "306", "900"])
    facts = inspect(tmp_path, tables)
    assert (
        facts["exceptions"]["observation:" + POTASSIUM]["reason"]
        == "NUTRIENT_DEFINITION_MISMATCH"
    )
    assert FAT in facts["observations"]


def sr_tables(tables):
    tables.pop("foundation_food.csv")
    tables["sr_legacy_food.csv"] = [["fdc_id", "NDB_number"], ["170284", "20005"]]
    tables["food.csv"][1] = [
        "170284",
        "sr_legacy_food",
        "Barley, pearled, raw",
        "20",
        "2019-04-01",
    ]
    tables["nutrient.csv"][1:] = [
        ["1092", "Potassium, K", "MG", "306", "5700.0"],
        ["1008", "Energy", "KCAL", "208", "300.0"],
    ]
    rows = tables["food_nutrient.csv"]
    # New independent analytical observation, plus the historical calculated energy row.
    rows[1:] = [
        ["99000999", "170284", "1092", "280.00", "13", "1", "", "", "", "", ""],
        ["1509520", "170284", "1008", "352", "0", "49", "", "", "", "", ""],
    ]
    tables["food_nutrient_derivation.csv"] = [
        ["id", "code", "description", "source_id"],
        ["1", "A", "Analytical", "1"],
        ["49", "NC", "Calculated", "2"],
    ]
    tables["food_nutrient_source.csv"] = [
        ["id", "code", "description"],
        ["1", "1", "Analytical or derived from analytical"],
        ["2", "4", "Calculated or imputed"],
    ]
    return tables


@pytest.mark.parametrize(
    ("table", "field", "replacement"),
    [
        ("food_nutrient_derivation.csv", "source_id", "2"),
        ("food_nutrient_source.csv", "description", "Imputed"),
    ],
)
def test_sr_derivation_requires_release_specific_definition(
    tmp_path, tables, table, field, replacement
):
    sr_tables(tables)
    k = "170284:1092:99000999"
    energy = "170284:1008:1509520"
    first = inspect(tmp_path, tables, "sr_legacy")
    assert first["observations"][k]["primary_lexeme"] == "280.00"
    assert first["observations"][k]["food_code"] == "BARLEY_PEARLED"
    rows = tables[table]
    rows[1][rows[0].index(field)] = replacement
    facts = inspect(tmp_path, tables, "sr_legacy")
    assert k not in facts["observations"]
    assert facts["exceptions"]["observation:" + k]["reason"] == "DERIVATION_UNREVIEWED"
    assert facts["observations"][energy] == first["observations"][energy]
