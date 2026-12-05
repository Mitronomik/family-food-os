"""Scientific admission is per source observation, with a separate measured mass gate."""

import sqlite3
from contextlib import closing
from copy import deepcopy
from types import SimpleNamespace

import pytest

from scripts.foodos_batch_science import _dry_seed_mass_cards, _Policy, _project
from scripts.foodos_batch_science_sources import PrimaryRelease, measured_state


@pytest.fixture
def scientific_case():
    policy = _Policy()
    fdc = "990001"
    food = {
        "fdc_id": fdc,
        "description": "Plums, raw",
        "publication_date": "2021-10-28",
        "data_type": "foundation_food",
    }
    card = {
        "fdc_id": int(fdc),
        "data_type": food["data_type"],
        "description_en": food["description"],
        "ndb_code": "123",
        "publication_date": food["publication_date"],
        "source_url": f"https://fdc.nal.usda.gov/food-details/{fdc}/nutrients",
        "composition_basis": "reported_edible_food",
        "state_code": "raw",
    }
    ids = (
        "1003",
        "1004",
        "1005",
        "1079",
        "1092",
        "1107",
        "1190",
        "1106",
        "2000",
        "2048",
        "2047",
    )
    definitions = {}
    vendor, primary = {}, {}
    for i, component in enumerate(ids, 1):
        m = policy.mappings["Foundation", component]
        definitions[component] = {
            "id": component,
            "nutrient_nbr": m["source_nutrient_nbr"],
            "name": m["source_nutrient_name"],
            "unit_name": m["source_unit"],
        }
        row = {
            "id": str(i),
            "fdc_id": fdc,
            "nutrient_id": component,
            "amount": "1.2300",
            "derivation_id": "49" if component in {"1005", "2048", "2047"} else "1",
            "data_points": "5",
            "min": "1",
            "max": "2",
            "median": "",
            "footnote": "",
            "min_year_acquired": "",
        }
        primary[component] = row
        vendor[component] = {
            "kind": "observation",
            "fdc_id": int(fdc),
            "source_row_id": row["id"],
            "source_nutrient_id": int(component),
            "release_sha256": "pinned",
            "nutrient_code": m["source_nutrient_nbr"],
            "unit": m["source_unit"],
            "nutrient_name": m["source_nutrient_name"],
            "basis_grams": "100",
            "composition_basis": "reported_edible_food",
            "loq": None,
            "amount_per_100g": "1.23",
        }
    release = SimpleNamespace(
        foods={fdc: food},
        subtypes={fdc: {"NDB_number": "123", "footnote": ""}},
        portions={},
        samples={},
        definitions=definitions,
        methods={"1", "49"},
        protocols={},
        kind="Foundation",
        edition="2026-10-29",
        digest="pinned",
        prefix="release/",
        url="https://fdc.nal.usda.gov/fdc-datasets/fixture.zip",
        data_type="foundation_food",
    )
    return card, release, policy, primary, vendor


def test_new_source_form_keeps_lexeme_definition_method_and_energy(scientific_case):
    card, release, policy, raw, vendor = scientific_case
    result = _project(card, release, policy, raw.values(), vendor.values())
    fields = result["fields"]
    assert fields["ENERGY_KCAL"]["source_nutrient_id"] == 2048
    assert (
        fields["CARBOHYDRATE_BY_DIFFERENCE"]["method_code"]
        == "total_by_difference_including_fibre"
    )
    assert fields["BETA_CAROTENE"]["unit"] == "µg"
    assert fields["BETA_CAROTENE"]["source_unit"] == "UG"
    assert fields["BETA_CAROTENE"]["primary_lexeme"] == "1.2300"
    assert fields["BETA_CAROTENE"]["qualifiers"]["min"] == "1"
    assert fields["POTASSIUM"]["source_locator"].endswith("/id=" + raw["1092"]["id"])
    assert (
        "FOLATE_DFE" not in fields
        and "VITAMIN_A_RAE" not in fields
        and "SUGARS_TOTAL" not in fields
    )
    assert (
        result["numeric_observations"]
        == sum(result["numeric_outcomes"].values())
        == len(vendor)
    )
    assert result["numeric_outcomes"]["SOURCE_COMPONENT_CONFIRMED"] == len(fields)
    assert result["numeric_outcomes"]["ALTERNATIVE_ENERGY_NOT_SELECTED"] == 1
    assert result["cohort_minerals"] == 0
    assert result["mass_state"] is None


@pytest.mark.parametrize(
    ("damage", "reason"),
    [
        ("unit", "SOURCE_OBSERVATION_CONFLICT"),
        ("dictionary", "SOURCE_COMPONENT_DEFINITION_CONFLICT"),
        ("source_id", "SOURCE_OBSERVATION_CONFLICT"),
        ("wrong_edition", "SOURCE_OBSERVATION_CONFLICT"),
        ("method", "SOURCE_METHOD_OUTSIDE_POLICY"),
        ("qualifier", "QUALIFIER_UNREVIEWED"),
        ("amount", "SOURCE_OBSERVATION_CONFLICT"),
        ("duplicate", "OBSERVATION_MISSING_OR_AMBIGUOUS"),
    ],
)
def test_local_conflict_preserves_other_components_and_counts_numeric_rows(
    scientific_case, damage, reason
):
    card, release, policy, raw, vendor = scientific_case
    if damage == "unit":
        vendor["1092"]["unit"] = "G"
    elif damage == "dictionary":
        release.definitions["1092"]["name"] = "Phosphorus, P"
    elif damage == "source_id":
        vendor["1092"]["source_row_id"] = raw["1107"]["id"]
    elif damage == "wrong_edition":
        vendor["1092"]["release_sha256"] = "another"
    elif damage == "method":
        raw["1092"]["derivation_id"] = "49"
    elif damage == "qualifier":
        raw["1092"]["footnote"] = "less than quantitation limit"
    elif damage == "amount":
        raw["1092"]["amount"] = "1.24"
    else:
        vendor["repeat"] = deepcopy(vendor["1092"])
    r = _project(card, release, policy, raw.values(), vendor.values())
    assert "POTASSIUM" not in r["fields"] and "BETA_CAROTENE" in r["fields"]
    assert r["numeric_outcomes"][reason] >= 1
    assert (
        r["numeric_observations"] == sum(r["numeric_outcomes"].values()) == len(vendor)
    )


def test_absence_is_distinct_from_zero_held_and_alternative_energy(scientific_case):
    card, release, policy, raw, vendor = scientific_case
    del raw["1003"], vendor["1003"]
    raw["1079"]["amount"] = vendor["1079"]["amount_per_100g"] = "0"
    raw["1079"]["min"] = "0"
    raw["2048"]["derivation_id"] = "999"
    r = _project(card, release, policy, raw.values(), vendor.values())
    assert set(r["unknown_fields"]) == {"PROTEIN"}
    assert r["unknown_fields"]["PROTEIN"]["state"] == "MISSING"
    assert "ENERGY_KCAL" not in r["fields"] and "FIBER_TOTAL_DIETARY" not in r["fields"]
    assert r["numeric_outcomes"]["REPORTED_ZERO_UNRESOLVED"] == 1
    assert not _project(
        card, release, policy, raw.values(), vendor.values(), {"unresolved-orphan"}
    )["unknown_fields"]


@pytest.mark.parametrize("damage", ["food", "basis", "note"])
def test_card_conflict_accounts_for_all_its_scientific_rows(scientific_case, damage):
    card, release, policy, raw, vendor = scientific_case
    if damage == "food":
        card["description_en"] = "Plums, cooked"
    elif damage == "basis":
        card["composition_basis"] = "absolute_dry_matter"
    else:
        release.subtypes[str(card["fdc_id"])]["footnote"] = (
            "As analyzed after rehydration"
        )
    r = _project(card, release, policy, raw.values(), vendor.values())
    assert not r["fields"] and not r["unknown_fields"] and not r["mass_state"]
    assert r["numeric_outcomes"] == {r["source_issue"]: len(vendor)}


def test_mass_requires_measured_same_form_and_an_unambiguous_operation_order(
    scientific_case,
):
    card, release, _, _, _ = scientific_case
    food = release.foods[str(card["fdc_id"])]
    portion = {
        "id": "234",
        "fdc_id": food["fdc_id"],
        "amount": "1",
        "gram_weight": "98",
        "modifier": "cup",
        "portion_description": "",
        "footnote": "",
    }
    assert measured_state(card, food, [], [])[0] is None
    assert (
        measured_state(card, food, [dict(portion, modifier="with refuse")], [])[0]
        is None
    )
    assert measured_state(card, food, [portion], [])[0] == "RAW"
    assert (
        measured_state(
            card, food, [], [dict(food, fdc_id="22", description="Plums, dried")]
        )[0]
        is None
    )
    card["state_code"] = "prepared"
    assert (
        measured_state(
            card,
            dict(food, description="Beans, cooked, boiled, drained"),
            [portion],
            [],
        )[0]
        == "DRAINED"
    )
    assert (
        measured_state(
            card, dict(food, description="Beans, drained, cooked"), [portion], []
        )[0]
        is None
    )


def test_byte_identity_checked_before_any_csv_read(tmp_path):
    from contextlib import ExitStack

    source = tmp_path / "archive.zip"
    source.write_bytes(b"not the verified archive")
    with ExitStack() as stack, pytest.raises(ValueError, match="SHA-256"):
        PrimaryRelease(
            stack,
            source,
            ("foundation_food", "Foundation", "2026-10-29", "primary.zip", "0" * 64),
            set(),
        )


def test_component_protocol_or_previous_receipt_is_specific_to_the_primary_row(
    scientific_case,
):
    card, release, policy, raw, vendor = scientific_case
    food = release.foods[str(card["fdc_id"])]
    protocol = {
        "protocol": "AOAC 991.43",
        "sample_subsample_result_method": [("3", "4", "5", "1008", "AOAC 991.43")],
    }
    release.protocols[food["fdc_id"], "1079"] = protocol
    r = _project(card, release, policy, raw.values(), vendor.values())
    assert r["fields"]["FIBER_TOTAL_DIETARY"]["method_evidence"] == protocol
    assert "SUGARS_TOTAL" not in r["fields"]
    # Reuse of a previously accepted source-native observation must preserve
    # every primary field; the older source does not establish a laboratory assay.
    release.protocols.clear()
    row = raw["1079"]
    row["derivation_id"] = "4"
    policy.reviewed[release.kind, row["id"]] = (
        food.copy(),
        row.copy(),
        "pinned-reviewed-source/row",
    )
    vendor["1079"]["normalized"] = {
        "nutrient_code": "FIBER_TOTAL_DIETARY",
        "amount": row["amount"],
        "derivation_id": "4",
        "method_code": "published_method_unspecified",
    }
    r = _project(card, release, policy, raw.values(), vendor.values())
    assert r["fields"]["FIBER_TOTAL_DIETARY"]["method_evidence"] == {
        "source_native": "pinned-reviewed-source/row"
    }
    row["median"] = "1.21"
    assert (
        "FIBER_TOTAL_DIETARY"
        not in _project(card, release, policy, raw.values(), vendor.values())["fields"]
    )


def test_repeated_numeric_records_do_not_inflate_fields(scientific_case):
    card, release, policy, raw, vendor = scientific_case
    vendor["1092"]["numeric_count"] = 3
    r = _project(card, release, policy, raw.values(), vendor.values())
    assert r["fields"]["POTASSIUM"]["primary_lexeme"] == "1.2300"
    assert r["numeric_outcomes"]["IDENTICAL_SOURCE_REPEAT"] == 2
    assert (
        sum(r["numeric_outcomes"].values())
        == r["numeric_observations"]
        == len(vendor) + 2
    )


def test_primary_assay_trace_rejects_mismatched_component_and_incomplete_samples():
    import csv
    import io
    from zipfile import ZipFile

    from scripts.foodos_batch_science_sources import _sample_protocols
    from scripts.usda_release_observations import _HEADERS

    archive = io.BytesIO()
    with ZipFile(archive, "w") as z:

        def table(name, header, *rows):
            stream = io.StringIO(newline="")
            csv.writer(stream).writerows((header, *rows))
            z.writestr(name + ".csv", stream.getvalue())

        table(
            "sub_sample_food",
            ("fdc_id", "fdc_id_of_sample_food"),
            ("31", "21"),
            ("32", "22"),
            ("33", "23"),
        )
        table(
            "lab_method",
            ("id", "description", "technique"),
            ("5", "AOAC 991.43", "Enzymatic-gravimetric"),
            ("6", "AOAC 961.15", "Microbiological"),
        )
        # Both procedures happen to be linked to USDA 1079 in the real October
        # vocabulary. That link does not turn a vitamin assay into a fibre measurement.
        table(
            "lab_method_nutrient",
            ("lab_method_id", "nutrient_id"),
            ("5", "1079"),
            ("6", "1079"),
        )
        table(
            "sub_sample_result",
            ("food_nutrient_id", "adjusted_amount", "lab_method_id", "nutrient_name"),
            ("400", "1.2", "5", "Total dietary fiber"),
            ("401", "1.4", "6", "Pyridoxine Hydrochloride"),
        )
        table(
            "food_nutrient",
            _HEADERS["food_nutrient.csv"],
            ("400", "31", "1079", "1.2", "", "1", "", "", "", "", ""),
            ("401", "32", "1079", "1.4", "", "1", "", "", "", "", ""),
        )
    with ZipFile(archive) as z:
        r = _sample_protocols(
            z,
            "",
            {
                "11": [{"fdc_id": "21"}],
                "12": [{"fdc_id": "21"}, {"fdc_id": "22"}],
                "13": [{"fdc_id": "21"}, {"fdc_id": "23"}],
            },
        )
    assert r == {
        ("11", "1079"): {
            "protocol": "AOAC 991.43",
            "sample_subsample_result_method": [("21", "31", "400", "5", "AOAC 991.43")],
        }
    }


def test_named_source_correction_is_local_and_unknown_food_note_holds(scientific_case):
    card, release, policy, raw, vendor = scientific_case
    info = release.subtypes[str(card["fdc_id"])]
    info["footnote"] = (
        "6/18/2026: one individual sample value incorrectly attributed to fructose reassigned to sucrose. Fructose, sucrose, and total sugar values have been corrected."
    )
    r = _project(card, release, policy, raw.values(), vendor.values())
    assert r["fields"]["POTASSIUM"]["source_food_note"] == info["footnote"]
    assert "SUGARS_TOTAL" not in r["fields"]
    assert r["numeric_outcomes"]["COMPONENT_SOURCE_NOTE"] == 1
    info["footnote"] += " The sampled food was also changed."
    assert (
        _project(card, release, policy, raw.values(), vendor.values())["source_issue"]
        == "EDIBLE_BASIS_OR_SOURCE_NOTE_UNRESOLVED"
    )


@pytest.mark.parametrize(
    ("description", "vendor_state", "bad_portion"),
    [
        ("Beans, cooked, boiled, drained", "prepared", "cup including packing liquid"),
        ("Beans, cooked, boiled", "prepared", "1 cup dry, uncooked"),
        ("Plums, raw", "raw", "whole fruit with pit"),
        ("Plums, raw", "raw", "cup, unidentified sampling basis"),
    ],
)
def test_mass_witness_qualifiers_must_all_match(
    scientific_case, description, vendor_state, bad_portion
):
    card, release, *_ = scientific_case
    food = {**release.foods[str(card["fdc_id"])], "description": description}
    card["state_code"] = vendor_state
    portion = {
        "fdc_id": food["fdc_id"],
        "id": "3",
        "amount": "1",
        "gram_weight": "100",
        "modifier": "cup",
        "portion_description": bad_portion,
        "footnote": "",
    }
    sample = {**food, "fdc_id": "42", "data_type": "sample_food"}
    different = {**sample, "description": f"{description}, {bad_portion}"}
    assert measured_state(card, food, [portion], [different]) == (None, None)
    assert measured_state(
        card, food, [portion], [{**sample, "qualified_input": True}]
    ) == (None, None)
    state, evidence = measured_state(card, food, [portion], [sample])
    assert state and "sample_food/42" in evidence
    alternative = {**portion, "id": "30", "portion_description": ""}
    state, evidence = measured_state(card, food, [portion, alternative], [different])
    assert state and "food_portion.csv/30" in evidence


def test_sample_matching_an_unknown_form_qualifier_is_still_held(scientific_case):
    card, release, *_ = scientific_case
    food = {
        **release.foods[str(card["fdc_id"])],
        "description": "Plums, raw, experimental fraction",
    }
    sample = {**food, "data_type": "sample_food", "fdc_id": "42"}
    assert measured_state(card, food, [], [sample]) == (None, None)
    food["description"] = sample["description"] = "Plums, raw, with peel"
    assert measured_state(card, food, [], [sample])[0] == "RAW"


@pytest.mark.parametrize("punctuation", ["", "."])
def test_scoped_selenium_note_holds_only_selenium(scientific_case, punctuation):
    card, release, policy, raw, vendor = scientific_case
    mapping = policy.mappings["Foundation", "1103"]
    release.definitions["1103"] = {
        "nutrient_nbr": mapping["source_nutrient_nbr"],
        "name": mapping["source_nutrient_name"],
        "unit_name": mapping["source_unit"],
    }
    raw["1103"] = {**raw["1092"], "nutrient_id": "1103", "id": "22"}
    vendor["1103"] = {
        **vendor["1092"],
        "source_nutrient_id": 1103,
        "source_row_id": "22",
        "nutrient_code": mapping["source_nutrient_nbr"],
        "nutrient_name": mapping["source_nutrient_name"],
        "unit": mapping["source_unit"],
    }
    release.subtypes[str(card["fdc_id"])]["footnote"] = (
        "Selenium median value corrected on 4/18/2024" + punctuation
    )
    r = _project(card, release, policy, raw.values(), vendor.values(), details=True)
    assert "SELENIUM" not in r["fields"] and "POTASSIUM" in r["fields"]
    assert [
        d["reason"]
        for d in r["observation_decisions"]
        if d["source_nutrient_id"] == 1103
    ] == ["COMPONENT_SOURCE_NOTE"]


def test_decision_details_reconcile_source_keys_primary_facts_and_repeats(
    scientific_case,
):
    from collections import Counter

    card, release, policy, raw, vendor = scientific_case
    card["release_id"] = "foundation-synthetic"
    vendor["1092"]["numeric_count"] = 3
    del raw["1004"]
    r = _project(card, release, policy, raw.values(), vendor.values(), details=True)
    summary = Counter()
    for d in r["observation_decisions"]:
        assert (d["release_id"], d["release_sha256"], d["fdc_id"]) == (
            card["release_id"],
            release.digest,
            card["fdc_id"],
        )
        summary[d["reason"]] += d["multiplicity"]
    assert summary == r["numeric_outcomes"]
    selected = [
        d for d in r["observation_decisions"] if d["source_nutrient_id"] == 1092
    ]
    assert [(d["reason"], d["multiplicity"]) for d in selected] == [
        ("SOURCE_COMPONENT_CONFIRMED", 1),
        ("IDENTICAL_SOURCE_REPEAT", 2),
    ]
    assert {d["vendor_amount"] for d in selected} == {"1.23"}
    assert (
        selected[0]["primary_lexeme"] == "1.2300"
        and selected[0]["qualifiers"]["min"] == "1"
    )
    missing = next(
        d for d in r["observation_decisions"] if d["source_nutrient_id"] == 1004
    )
    assert (
        missing["primary_lexeme"]
        is missing["derivation_id"]
        is missing["qualifiers"]
        is None
    )
    assert "observation_decisions" not in _project(
        card, release, policy, raw.values(), vendor.values()
    )
    card["description_en"] = "Another food"
    rejected = _project(
        card, release, policy, raw.values(), vendor.values(), details=True
    )
    assert all(
        d["reason"] == "PRIMARY_FOOD_IDENTITY_CONFLICT"
        for d in rejected["observation_decisions"]
    )
    assert (
        sum(d["multiplicity"] for d in rejected["observation_decisions"])
        == rejected["numeric_observations"]
    )


def test_conflicting_vendor_values_keep_distinct_original_amounts(
    monkeypatch, scientific_case
):
    import sqlite3

    from scripts import foodos_batch_science as science

    card, release, policy, raw, vendor = scientific_case
    card["release_id"] = "foundation-synthetic"
    fdc = card["fdc_id"]
    failed = {
        **vendor["1092"],
        "reason": "DUPLICATE_SOURCE_ROW",
        "source_nutrient_id": None,
        "amount_per_100g": None,
    }
    monkeypatch.setattr(science, "observation_records", lambda _: iter((failed,)))
    with sqlite3.connect(":memory:") as db:
        db.execute(
            "CREATE TABLE fdc_nutrient_values(fdc_id,source_row_id,source_nutrient_id,amount_per_100g REAL)"
        )
        db.executemany(
            "INSERT INTO fdc_nutrient_values VALUES(?,?,?,?)",
            [
                (fdc, failed["source_row_id"], 1092, 1.23),
                (fdc, failed["source_row_id"], 1092, 1.24),
                (fdc, failed["source_row_id"], 1092, 1.24),
            ],
        )
        staged = list(science._staged_rows(db, details=True))
    result = _project(card, release, policy, raw.values(), staged, details=True)
    records = result["observation_decisions"]
    assert [
        (r["source_nutrient_id"], r["vendor_amount"], r["multiplicity"])
        for r in records
    ] == [(1092, "1.23", 1), (1092, "1.24", 2)]
    assert {r["reason"] for r in records} == {"DUPLICATE_SOURCE_ROW"}
    assert {r["primary_lexeme"] for r in records} == {"1.2300"}
    assert result["numeric_outcomes"] == {"DUPLICATE_SOURCE_ROW": 3}


@pytest.mark.parametrize(
    "portion_label", ["fruit without peel", "fruit without skin and seeds"]
)
def test_weighed_trimmed_fruit_is_an_edible_raw_witness(scientific_case, portion_label):
    card, release, *_ = scientific_case
    food = {**release.foods[str(card["fdc_id"])], "food_category_id": "9"}
    portion = {
        "id": "30",
        "fdc_id": food["fdc_id"],
        "amount": "1",
        "gram_weight": "42",
        "data_points": "12",
        "modifier": portion_label,
        "portion_description": "",
        "footnote": "",
    }
    state, evidence = measured_state(card, food, [portion], [])
    assert state == "RAW" and "food_portion.csv/30" in evidence
    for other in ("whole fruit with pit", portion_label + ", packing liquid"):
        assert measured_state(card, food, [{**portion, "modifier": other}], []) == (
            None,
            None,
        )
    for altered in (
        {"food_category_id": "11"},
        {"description": "Plum juice, raw"},
        {"description": "Plums, with skin, raw"},
    ):
        assert measured_state(card, {**food, **altered}, [portion], []) == (None, None)
    for missing in (
        {"data_points": "0"},
        {"data_points": ""},
        {"gram_weight": "0"},
        {"portion_description": "incl. pits"},
    ):
        assert measured_state(card, food, [{**portion, **missing}], []) == (None, None)


@pytest.mark.parametrize(
    ("description", "vendor_state", "state"),
    [
        ("Plums, raw", "raw", "RAW"),
        ("Plums, raw, experimental fraction", "raw", None),
        ("Plums, dry matter basis, raw", "raw", None),
        ("Plums, raw, dry matter basis", "raw", None),
        ("Plums, with skin, raw, without peel", "raw", None),
        ("Beans, cooked, boiled, drained", "prepared", "DRAINED"),
        ("Beans, cooked, drained, boiled", "prepared", None),
        ("Beans, drained, cooked, drained", "prepared", None),
        ("Beans, cooked, boiled, drained, experimental fraction", "prepared", None),
        ("Beans, canned, drained solids", "canned", "DRAINED"),
        ("Beans, roasted, with salt", "cooked", "COOKED"),
        ("Beans, boiled, raw", "cooked", None),
        ("Beans, cooked, gross weight including liquid", "cooked", None),
        ("Beans, cooked, boiled, as sold", "prepared", None),
        ("Beans, as sold", "ready", "INPUT"),
        ("Beans, as sold, rehydrated", "ready", None),
        ("Beans, as sold, dry matter basis", "ready", None),
        ("Beans, experimental fraction, ready-to-serve", "ready", None),
    ],
)
def test_primary_denominator_applies_before_both_equal_weight_witnesses(
    scientific_case, description, vendor_state, state
):
    card, release, *_ = scientific_case
    food = {**release.foods[str(card["fdc_id"])], "description": description}
    card["state_code"] = vendor_state
    portion = {
        "fdc_id": food["fdc_id"],
        "id": "21",
        "amount": "1",
        "gram_weight": "100",
        "modifier": "cup",
        "portion_description": "",
        "footnote": "",
    }
    sample = {**food, "fdc_id": "25", "data_type": "sample_food"}
    assert measured_state(card, food, [portion], [])[0] == state
    assert measured_state(card, food, [], [sample])[0] == state


def test_cultivar_is_neutral_only_for_its_kind_and_consistent_primary_samples(
    scientific_case,
):
    card, release, *_ = scientific_case
    food = {
        **release.foods[str(card["fdc_id"])],
        "description": "Pears, raw, bartlett",
        "food_category_id": "9",
    }
    portion = {
        "fdc_id": food["fdc_id"],
        "id": "21",
        "amount": "1",
        "gram_weight": "100",
        "modifier": "slices",
        "portion_description": "",
        "footnote": "",
    }
    samples = [
        {
            **food,
            "fdc_id": "22",
            "data_type": "sample_food",
            "description": "Pears, Bartlett, Region 1",
        },
        {
            **food,
            "fdc_id": "23",
            "data_type": "sample_food",
            "description": "Pears, Bartlett, Region 2",
        },
    ]
    state, evidence = measured_state(card, food, [portion], samples)
    assert state == "RAW" and "all linked samples confirm plant traits" in evidence
    for bad in (
        [],
        [samples[0], {**samples[1], "qualified_input": True}],
        [samples[0], {**samples[1], "description": "Pears, Bosc"}],
        [{**samples[0], "incomplete_input_set": True}],
    ):
        assert measured_state(card, food, [portion], bad) == (None, None)
    assert measured_state(
        card,
        {**food, "description": "Pears, raw, unidentified variety"},
        [portion],
        samples,
    ) == (None, None)
    assert measured_state(
        card, {**food, "food_category_id": "11"}, [portion], samples
    ) == (None, None)


def test_packing_water_requires_a_proven_terminal_drain(scientific_case):
    card, release, *_ = scientific_case
    card["state_code"] = "canned"
    base = {**release.foods[str(card["fdc_id"])], "food_category_id": "15"}
    portion = {
        "id": "35",
        "fdc_id": base["fdc_id"],
        "amount": "1",
        "gram_weight": "100",
        "modifier": "cup",
        "portion_description": "",
        "footnote": "",
    }

    def state(name):
        return measured_state(card, {**base, "description": name}, [portion], [])[0]

    assert state("Fish, tuna, light, canned in water, drained solids") == "DRAINED"
    assert state("Fish, tuna, light, drained solids, canned in water") is None
    assert (
        state(
            "Fish, tuna, light, canned in water, drained solids, packing liquid returned"
        )
        is None
    )


def test_plain_raw_produce_with_only_fresh_sample_qualifier(scientific_case):
    card, release, *_ = scientific_case
    # The fixture contains a Foundation source in its original reported form.
    # Require the supplier's family head, complete USDA head and sample links.
    card = {
        **card,
        "family_status": "catalog_family",
        "family_method": "source_head",
        "unresolved_terms_en": "",
        "family_evidence_en": "Plums",
    }
    food = {**release.foods[str(card["fdc_id"])], "food_category_id": "9"}
    sample = {
        "fdc_id": "984",
        "data_type": "sample_food",
        "description": "Plums, fresh, raw",
        "food_category_id": "9",
        "qualified_input": False,
    }
    second = {**sample, "fdc_id": "9"}
    status = measured_state(card, food, [], [sample, second])
    assert status[0] == "RAW" and "sample_food/9,984" in status[1]
    assert status == measured_state(card, food, [], [second, sample])
    for altered in (
        {"description": "Plums, red, fresh, raw"},
        {"description": "Plums, raw, frozen"},
        {"description": "Plums puree, fresh, raw"},
        {"description": "Plums, fresh"},
        {"description": "Plums, fresh, raw, with refuse"},
        {"fdc_id": food["fdc_id"]},
        {"fdc_id": sample["fdc_id"]},
        {"fdc_id": "invalid"},
        {"data_type": "foundation_food"},
        {"food_category_id": "11"},
        {"qualified_input": True},
        {"qualified_input": None},
        {"incomplete_input_set": True},
    ):
        assert measured_state(card, food, [], [sample, {**second, **altered}]) == (
            None,
            None,
        )
    for altered in (
        {"description": "Plums, red, raw"},
        {"description": "Plums with pits, raw"},
        {"food_category_id": "14"},
        {"data_type": "sr_legacy_food"},
    ):
        assert measured_state(card, {**food, **altered}, [], [sample]) == (None, None)
    for altered in (
        {"state_code": "unspecified"},
        {"family_status": "ambiguous"},
        {"family_method": "broad_source_group"},
        {"unresolved_terms_en": "with seeds"},
        {"family_evidence_en": "Plum"},
        {"data_type": "sr_legacy_food"},
    ):
        assert measured_state({**card, **altered}, food, [], [sample]) == (None, None)
    assert measured_state(card, food, [], []) == (None, None)

    for head in ("Plum juice", "Puree", "Fruit cocktail", "Soup"):
        assert measured_state(
            {**card, "family_evidence_en": head},
            {**food, "description": head + ", raw"},
            [],
            [{**sample, "description": head + ", fresh, raw"}],
        ) == (None, None)
    vegetable = {**food, "description": "Radishes, raw", "food_category_id": "11"}
    witness = {
        **sample,
        "description": "Radishes, fresh, raw",
        "food_category_id": "11",
    }
    assert (
        measured_state(
            {**card, "family_evidence_en": "Radishes"}, vegetable, [], [witness]
        )[0]
        == "RAW"
    )


def _dry_case(category="grains"):
    grains = category == "grains"
    head = "Wild rice" if grains else "Lentils"
    group = "20" if grains else "16"
    desc = head + (", dry, raw" if grains else ", dry")
    state = "raw" if grains else "dry"
    family = "Дикий рис" if grains else "Чечевица"
    card = {
        "fdc_id": 321,
        "data_type": "foundation_food",
        "description_en": desc,
        "state_code": state,
        "composition_basis": "reported_edible_food",
        "family_status": "source_family",
        "family_method": "source_head",
        "label_status": "curated_full",
        "family_evidence_en": head,
        "unresolved_terms_en": "",
        "source_family_ru": family,
        "name_ru": family + (", сухой, сырой" if grains else " сухая"),
        "dry_seed_category": category,
        "dry_seed_facets": (("form", "dry", "dry"),)
        + ((("thermal", "raw", "raw"),) if grains else ()),
    }
    food = {
        "fdc_id": "321",
        "data_type": "foundation_food",
        "description": desc,
        "food_category_id": group,
    }
    sample = {
        **food,
        "data_type": "sample_food",
        "fdc_id": "901",
        "qualified_input": False,
    }
    return card, food, sample


@pytest.mark.parametrize("category", ["grains", "legumes"])
def test_dry_seed_input_needs_the_entire_independent_sample_set(category):
    card, food, sample = _dry_case(category)
    second = {**sample, "fdc_id": "12"}
    if category == "legumes":
        second["description"] = "Lentils, brown, dry"
        assert measured_state(card, food, [], [second]) == (None, None)
    state, evidence = measured_state(card, food, [], [sample, second])
    assert state == "INPUT" and "sample_food/12,901" in evidence
    assert (state, evidence) == measured_state(card, food, [], [second, sample])
    for change in (
        {"description": food["description"] + ", salted"},
        {"description": food["description"].replace("dry", "soaked")},
        {"description": "Lentils, cooked"},
        {"description": "Lentils, milled, dry"},
        {"data_type": "foundation_food"},
        {"food_category_id": "12"},
        {"qualified_input": True},
        {"incomplete_input_set": True},
        {"fdc_id": sample["fdc_id"]},
        {"fdc_id": food["fdc_id"]},
        {"fdc_id": ""},
    ):
        assert measured_state(card, food, [], [sample, {**second, **change}]) == (
            None,
            None,
        )


def test_dry_seed_input_never_infers_mass_from_unqualified_or_altered_card():
    card, food, sample = _dry_case()
    for change in (
        {"dry_seed_category": None},
        {"dry_seed_category": "legumes"},
        {"dry_seed_facets": ()},
        {"dry_seed_facets": (*card["dry_seed_facets"], ("form", "puffed", "puffed"))},
        {"name_ru": "Дикий рис, сухой, варёный"},
        {"source_family_ru": "Рис"},
        {"state_code": "cooked"},
        {"label_status": "partial"},
        {"family_method": "guess"},
        {"family_status": "broad"},
        {"unresolved_terms_en": "salted"},
        {"family_evidence_en": "Rice"},
        {"composition_basis": "dry matter"},
        {"data_type": "sr_legacy_food"},
    ):
        assert measured_state({**card, **change}, food, [], [sample]) == (None, None)
    for head in (
        "Milled rice",
        "Rice flour",
        "Puffed rice",
        "Ground rice",
        "Rice blend",
        "Rice as purchased",
        "Rice with shells",
        "Roasted rice",
        "Rice dry matter",
    ):
        desc = head + ", dry, raw"
        assert measured_state(
            {**card, "description_en": desc, "family_evidence_en": head},
            {**food, "description": desc},
            [],
            [{**sample, "description": desc}],
        ) == (None, None)
    assert measured_state(card, food, [], []) == (None, None)


def test_dry_evidence_preserves_the_pinned_supplier_card(scientific_case, monkeypatch):
    original, release, policy, primary, vendor = scientific_case
    dry, _, _ = _dry_case()
    fdc = original["fdc_id"]
    text = "Wild rice, dry, raw"
    source = SimpleNamespace(
        source_id=str(fdc), source_name="USDA_FDC", source_data_type="Foundation"
    )
    seed = SimpleNamespace(
        canonical_name="Рис дикий сухой",
        category_code="grains",
        default_unit="g",
        nutrition=source,
    )
    monkeypatch.setattr(
        "scripts.foodos_batch_science.load_seed_entries", lambda: (seed,)
    )
    card = {
        **original,
        **dry,
        "fdc_id": fdc,
        "description_en": text,
        "item_id": "test-item",
    }
    facets = card.pop("dry_seed_facets")
    del card["dry_seed_category"]
    unchanged = dict(card)
    release.foods[str(fdc)].update(description=text, food_category_id="20")
    release.samples[str(fdc)] = [
        {
            "fdc_id": "1234",
            "data_type": "sample_food",
            "description": text,
            "food_category_id": "20",
            "qualified_input": False,
        }
    ]
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.execute(
            "CREATE TABLE v7_item_facet(item_id, axis, code, evidence_en)"
        )
        connection.executemany(
            "INSERT INTO v7_item_facet VALUES ('test-item', ?, ?, ?)", facets
        )
        direct_names = {fdc: {card["name_ru"]}}.__getitem__
        for pin in (
            {},
            {
                str(fdc): {
                    "source_description": "Wild rice, cooked",
                    "source_data_type": "Foundation",
                }
            },
            {str(fdc): {"source_description": text, "source_data_type": "SR Legacy"}},
        ):
            assert not _dry_seed_mass_cards(connection, {fdc: card}, pin, direct_names)
        pin = {str(fdc): {"source_description": text, "source_data_type": "Foundation"}}
        swapped = {
            **card,
            "source_family_ru": "Горох",
            "name_ru": "Горох, сухой, сырой",
        }
        assert not _dry_seed_mass_cards(connection, {fdc: swapped}, pin, direct_names)
        for names in (set(), {card["name_ru"], swapped["name_ru"]}):
            assert not _dry_seed_mass_cards(
                connection, {fdc: card}, pin, {fdc: names}.__getitem__
            )
        evidence = _dry_seed_mass_cards(connection, {fdc: card}, pin, direct_names)[fdc]
    assert card == unchanged and evidence is not card
    result = _project(
        card, release, policy, primary.values(), vendor.values(), mass_card=evidence
    )
    assert result["card"] == unchanged and result["mass_state"] == "INPUT"


@pytest.mark.parametrize(
    ("primary_ok", "vendor_ok", "expected"),
    [(True, True, "INPUT"), (True, False, None), (False, True, None)],
)
def test_egg_witness_reaches_batch_projection_only_for_confirmed_forms(
    scientific_case, primary_ok, vendor_ok, expected
):
    card, release, policy, raw, vendor = scientific_case
    fdc = str(card["fdc_id"])
    description = "Eggs, Grade A, Large, egg whole"
    release.foods[fdc].update(description=description, food_category_id="1")
    card.update(description_en=description, state_code="unspecified")
    release.egg_portions = {fdc: "verified source portion"} if primary_ok else {}
    result = _project(
        card,
        release,
        policy,
        raw.values(),
        vendor.values(),
        mass_card={**card, "measured_egg_labels": vendor_ok},
    )
    assert result["mass_state"] == expected
    assert result["mass_evidence"] == ("verified source portion" if expected else None)
    assert "PROTEIN" in result["fields"]


def test_measured_dairy_requires_four_accepted_fields_and_independent_labels(
    scientific_case,
):
    card, release, policy, primary, vendor = scientific_case
    fdc = str(card["fdc_id"])
    description = "Yogurt, Greek, plain, nonfat"
    card.update(state_code="unspecified", description_en=description)
    release.foods[fdc]["description"] = description
    release.dairy_portions = {fdc: "verified source measure"}
    policy.seed[fdc] = dict(
        canonical_code="TEST_DAIRY",
        source_id=fdc,
        source_description=description,
        source_data_type="Foundation",
        energy_nutrient_id="2048",
    )
    measured = {**card, "measured_dairy_labels": True}
    del primary["1079"], vendor["1079"]

    def evaluate(mass_card):
        return _project(
            card,
            release,
            policy,
            list(primary.values()),
            list(vendor.values()),
            mass_card=mass_card,
        )

    assert evaluate(None)["mass_state"] is None
    result = evaluate(measured)
    assert (
        result["mass_state"] == "INPUT"
        and result["mass_evidence"] == "verified source measure"
    )
    assert "FIBER_TOTAL_DIETARY" not in result["fields"]
    del primary["1003"], vendor["1003"]
    assert evaluate(measured)["mass_state"] is None
