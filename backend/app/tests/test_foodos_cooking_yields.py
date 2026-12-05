"""Release 2 source screening. All in-repository route data is synthetic."""

import csv
import hashlib
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pytest

from scripts import foodos_cooking_yields as yields
from scripts.publish_foodos_catalogue import run


def fixture_package(directory, monkeypatch, *, workbook_percent="72.50"):
    labels = [
        "Group",
        "NDB",
        "Description",
        "Method",
        "Percent",
        "Samples",
        "SD",
        "Minimum",
        "Maximum",
        "Moisture",
        "Fat",
        "Year",
    ]
    values = [
        "13",
        "01234",
        "Synthetic cut, trimmed",
        "Braised",
        "72.50",
        "4",
        "1.5",
        "70",
        "75",
        "",
        "",
        "2012",
    ]
    with (directory / yields.DICTIONARY).open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["Element or value display name"])
        writer.writerows([v] for v in labels)
    with (directory / yields.TABLE).open("w") as f:
        writer = csv.writer(f)
        writer.writerow(labels)
        writer.writerow(values)
    (directory / yields.METHODOLOGY).write_bytes(b"synthetic methodology")
    sheet = ET.Element(yields._NS + "worksheet")
    row = ET.SubElement(sheet, yields._NS + "row", r="8")
    values[4] = workbook_percent
    for col, value in zip("ABCDEFGHIJKL", values, strict=True):
        if value:
            cell = ET.SubElement(row, yields._NS + "c", r=f"{col}8")
            ET.SubElement(cell, yields._NS + "v").text = value
    with ZipFile(directory / yields.WORKBOOK, "w") as archive:
        archive.writestr("xl/sharedStrings.xml", "<sst/>")
        archive.writestr("xl/worksheets/sheet1.xml", ET.tostring(sheet))
    pins = {}
    for name in yields.FILES:
        content = (directory / name).read_bytes()
        pins[name] = len(content), hashlib.sha256(content).hexdigest()
    monkeypatch.setattr(yields, "FILES", pins)


@pytest.mark.parametrize("name", list(yields.FILES))
def test_release_requires_all_four_exact_pins(tmp_path, monkeypatch, name):
    fixture_package(tmp_path, monkeypatch)
    (row,) = yields.load_release(tmp_path)["01234"]
    assert row["percent"] == "72.50" and row["xlsx_row"] == 8
    member = tmp_path / name
    data = member.read_bytes()
    member.write_bytes(bytes([data[0] ^ 1]) + data[1:])
    with pytest.raises(ValueError, match="закреплённому"):
        yields.load_release(tmp_path)
    member.unlink()
    with pytest.raises(FileNotFoundError):
        yields.load_release(tmp_path)


def synthetic_route():
    route = {
        "kind": "route",
        "route_id": "TEST",
        "record_id": "test-row",
        "source_id": "US_ARS",
        "source_url": yields.SOURCE,
        "route_type": "meat_route",
        "mass_basis": "edible_input_to_hot_edible_output",
        "raw_fdc_id": 101,
        "output_fdc_id": 102,
        "method": "Braised",
        "yield_factor": "0.725",
        "retention_code": "reference only",
    }
    science = []
    links = []
    for fdc, state, suffix, ndb, role in (
        (101, "raw", "raw", "21234", "input_composition"),
        (102, "cooked", "cooked, braised", "01234", "output_composition"),
    ):
        description = "Synthetic cut, trimmed, " + suffix
        item = f"TEST-{fdc}"
        science.append(
            {
                "card": {
                    "fdc_id": fdc,
                    "item_id": item,
                    "state_code": state,
                    "description_en": description,
                    "ndb_code": ndb,
                    "composition_basis": "reported_edible_food",
                },
                "food": {"description": description, "food_category_id": "13"},
                "ndb": ndb,
                "source_issue": None,
                "mass_state": state.upper(),
                "edition": "test-v1",
                "release_sha256": "b" * 64,
            }
        )
        links.append(
            {"kind": "card_route", "route_id": "TEST", "item_id": item, "role": role}
        )
    return route, links, science


def test_screen_exact_link_and_unknown_assignment(tmp_path, monkeypatch):
    fixture_package(tmp_path, monkeypatch)
    rows = yields.load_release(tmp_path)
    route, links, source = synthetic_route()
    foreign = dict(route, route_id="OTHER", source_id="OTHER_SOURCE")
    owners = lambda _: {101: [{"is_active": True}]}
    result = yields.assess_routes(
        [route, foreign, *links], source, rows, owners, details=True
    )
    assert result["route_outcomes"] == {
        "SOURCE_OUTSIDE_RELEASE": 1,
        "SOURCE_ROW_MATCHED": 1,
    }
    selected = next(row for row in result["routes"] if row["route_id"] == "TEST")
    assert Decimal(selected["expected_hot_mass_factor"]) == Decimal("0.725")
    assert selected["measured_batch_mass_g"] is None
    assert (
        selected["primary"]["minimum"] == "70"
        and selected["primary"]["moisture_change"] is None
    )
    assert selected["holds"] == [
        "STUDY_PROTOCOL_LINK_UNPROVEN",
        "APPLICATION_PROTOCOL_UNPROVEN",
    ]
    assert result["published_transformations"] == 0
    assert "routes" not in yields.assess_routes([route, *links], source, rows)


@pytest.mark.parametrize(
    ("mismatch", "reason"),
    [
        ("source", "ROUTE_BASIS_UNPROVEN"),
        ("AP", "ROUTE_BASIS_UNPROVEN"),
        ("ratio", "CUT_METHOD_OR_FACTOR_CONFLICT"),
        ("grade", "CUT_METHOD_OR_FACTOR_CONFLICT"),
        ("heat", "CUT_METHOD_OR_FACTOR_CONFLICT"),
        ("bone", "CUT_METHOD_OR_FACTOR_CONFLICT"),
        ("links", "ROUTE_DIRECTION_CONFLICT"),
        ("FDC", "ENDPOINT_UNPROVEN"),
        ("NDB", "PRIMARY_ENDPOINT_CONFLICT"),
        ("state", "ENDPOINT_FORM_UNPROVEN"),
        ("group", "CUT_METHOD_OR_FACTOR_CONFLICT"),
        ("dup", "YIELD_ROW_NOT_UNIQUE_OR_MISSING"),
        ("representation", "PRIMARY_REPRESENTATION_CONFLICT"),
    ],
)
def test_local_conflicts_do_not_authorize_output(
    tmp_path, monkeypatch, mismatch, reason
):
    fixture_package(
        tmp_path,
        monkeypatch,
        workbook_percent="73" if mismatch == "representation" else "72.50",
    )
    rows = yields.load_release(tmp_path)
    route, links, source = synthetic_route()
    if mismatch == "source":
        route["source_url"] += "x"
    if mismatch == "AP":
        route["mass_basis"] = "purchased_raw"
    if mismatch == "ratio":
        route["yield_factor"] = "0.73"
    if mismatch == "heat":
        route["method"] = "Roasted"
    if mismatch in {"grade", "bone"}:
        source[0]["food"]["description"] = source[0]["card"]["description_en"] = (
            f"Synthetic cut, trimmed, other {mismatch}, raw"
        )
    if mismatch == "links":
        links[0]["role"] = links[1]["role"]
    if mismatch == "FDC":
        route["output_fdc_id"] = 107
    if mismatch == "NDB":
        source[1]["ndb"] = "99999"
    if mismatch == "state":
        source[1]["card"]["state_code"] = "raw"
    if mismatch == "group":
        source[1]["food"]["food_category_id"] = "14"
    if mismatch == "dup":
        rows["01234"] *= 2
    result = yields.assess_routes([route, *links], source, rows)
    assert result["route_outcomes"] == {reason: 1}
    assert result["published_transformations"] == 0


def test_apply_requires_source_and_database_before_opening_inputs():
    with pytest.raises(ValueError, match="применения укажите"):
        run(
            archive=Path("unused"),
            cooking_yields=Path("missing"),
            foundation=Path("s1"),
            sr_legacy=Path("s2"),
            apply=True,
        )


def test_primary_limits_and_missing_canonical_input_are_separate(tmp_path, monkeypatch):
    fixture_package(tmp_path, monkeypatch)
    rows = yields.load_release(tmp_path)
    (row,) = rows["01234"]
    row.update(year="1975", method="Broiled or Grilled", samples=None)
    route, links, source = synthetic_route()
    route["method"] = row["method"]
    cooked = source[1]
    cooked["food"]["description"] = cooked["card"]["description_en"] = (
        "Synthetic cut, trimmed, cooked, grilled"
    )
    source[0]["mass_state"] = None
    result = yields.assess_routes(
        [route, *links], source, rows, lambda ids: {}, details=True
    )
    (screened,) = result["routes"]
    assert screened["outcome"] == "SOURCE_ROW_MATCHED"
    assert set(screened["holds"]) == {
        "AH102_OUTSIDE_FIRST_CLASS",
        "REPEATED_SAMPLE_UNPROVEN",
        "SINGLE_METHOD_UNPROVEN",
        "ENDPOINT_MASS_UNPROVEN",
        "CANONICAL_OWNER_UNPROVEN",
        "STUDY_PROTOCOL_LINK_UNPROVEN",
        "APPLICATION_PROTOCOL_UNPROVEN",
    }
    assert screened["measured_batch_mass_g"] is None
