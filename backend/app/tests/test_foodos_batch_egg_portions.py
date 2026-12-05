from copy import deepcopy
from types import SimpleNamespace

import pytest

from scripts.foodos_batch_egg_portions import egg_input_portions, vendor_egg_form


def source(part="whole"):
    names = {
        "whole": ("chicken egg", "03316061", "whole without shell"),
        "white": ("chicken egg white", "03310155", "white"),
        "yolk": ("chicken egg yolk (raw)", "02020158", "yolk"),
    }
    name, code, modifier = names[part]
    parent = f"Eggs, Grade A, Large, egg {part}"
    full = f"Egg, grade A, large, {part}, raw, fresh"

    def food(key, kind, description):
        return dict(
            fdc_id=key, data_type=kind, food_category_id="1", description=description
        )

    foods = {
        "100": food("100", "foundation_food", parent),
        "200": food("200", "sample_food", full),
        "210": food("210", "sample_food", f"Eggs, {part}"),
        "300": food("300", "sub_sample_food", f"Eggs; {part}"),
        "310": food("310", "sub_sample_food", full),
        "320": food("320", "sub_sample_food", f"Eggs; {part}"),
        "400": food("400", "market_acquisition", "Eggs, grade A, large"),
    }
    taxonomy = SimpleNamespace(
        description=parent,
        category="1",
        item_ids={f"http://purl.obolibrary.org/obo/FOODON_{code}"},
        item_names={name},
        taxa={"http://purl.obolibrary.org/obo/NCBITaxon_9031"},
        source_classes={"chicken egg food product"},
        parents={"http://purl.obolibrary.org/obo/NCBITaxon_33208"},
    )
    tables = {
        "measure_unit.csv": [dict(id="91", name="egg")],
        "sub_sample_food.csv": [
            dict(fdc_id=q, fdc_id_of_sample_food=s)
            for q, s in (("300", "200"), ("310", "210"), ("320", "210"))
        ],
        "sample_food.csv": [dict(fdc_id=i) for i in ("200", "210")],
        "acquisition_samples.csv": [
            dict(fdc_id_of_sample_food="200", fdc_id_of_acquisition_food="400")
        ],
        "market_acquisition.csv": [
            dict(fdc_id="400", brand_description="FRESH WHITE EGGS LARGE")
        ],
    }
    portions = {
        "100": [
            dict(
                id="99",
                fdc_id="100",
                amount="1.0",
                gram_weight="42.50",
                data_points="6",
                measure_unit_id="91",
                portion_description="",
                modifier=modifier,
                footnote="",
            )
        ]
    }
    return (
        foods,
        {"100": taxonomy},
        {"100": [foods["200"], foods["210"]]},
        portions,
        tables,
    )


def result(
    args,
    release_sha256="c3158a5d1b758f56ef20ec76d93603d2bf872e739d51f5f3079e3ef46181351a",
):
    foods, taxonomy, samples, portions, tables = args
    return egg_input_portions(
        lambda name, _columns: iter(tables[name]),
        foods,
        taxonomy,
        samples,
        portions,
        release_sha256=release_sha256,
    )


@pytest.mark.parametrize("part", ["whole", "white", "yolk"])
def test_witness_is_scoped_to_its_own_measured_edible_part(part):
    evidence = result(source(part))["100"]
    assert (
        "food_portion.csv/99" in evidence and "42.50" in evidence and part in evidence
    )


@pytest.mark.parametrize(
    ("table", "key", "field", "value"),
    [
        ("food", "320", "description", "Eggs, yolks"),
        ("food", "310", "description", "Eggs, whole"),
        ("food", "400", "description", "Eggs, grade B, medium"),
        ("food", "200", "description", "Egg, grade A, large, yolk, raw, fresh"),
        ("food", "100", "description", "Eggs, grade A, large, egg whole, pasteurized"),
        ("food", "100", "description", "Eggs, grade A, large, egg whole, grade B"),
        ("portion", 0, "measure_unit_id", "14"),
        ("portion", 0, "data_points", "0"),
        ("portion", 0, "amount", "2"),
        ("portion", 0, "gram_weight", "0"),
        ("portion", 0, "footnote", "May include shell"),
        ("portion", 0, "modifier", "whole with shell"),
        ("portion", 0, "fdc_id", "101"),
        ("sample", 0, "incomplete_input_set", True),
        ("sample", 0, "qualified_input", True),
        ("sample", 0, "description", "Eggs, whole"),
        ("measure_unit.csv", 0, "name", "cup"),
        (
            "market_acquisition.csv",
            0,
            "brand_description",
            "Farm grade B cooked duck eggs",
        ),
        ("market_acquisition.csv", 0, "brand_description", "Retail milk 2%"),
        ("sub_sample_food.csv", 2, "fdc_id", "999"),
        ("acquisition_samples.csv", 0, "fdc_id_of_acquisition_food", "999"),
    ],
)
def test_all_linked_primary_records_must_match(table, key, field, value):
    args = source()
    foods, _, samples, portions, tables = args
    records = {
        "food": foods,
        "portion": portions["100"],
        "sample": samples["100"],
        **tables,
    }
    records[table][key][field] = value
    assert result(args) == {}


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("taxa", {"duck"}),
        ("item_ids", {"http://purl.obolibrary.org/obo/FOODON_03310155"}),
        ("parents", {"http://purl.obolibrary.org/obo/NCBITaxon_33208", "plant"}),
        ("source_classes", set()),
        ("item_names", {"chicken egg", "duck egg"}),
    ],
)
def test_primary_taxonomy_must_be_unambiguous(field, value):
    args = source()
    setattr(args[1]["100"], field, value)
    assert result(args) == {}


@pytest.mark.parametrize(
    "damage",
    [
        "alternative_portion",
        "missing_source_portion",
        "duplicate_subsample",
        "missing_subtype",
        "no_acquisitions",
    ],
)
def test_alternative_and_absent_witnesses_hold_the_dependent_part(damage):
    args = source()
    _, _, _, portions, tables = args
    if damage == "alternative_portion":
        portions["100"].append(dict(portions["100"][0], id="89", gram_weight="50"))
    elif damage == "missing_source_portion":
        portions["100"].clear()
    elif damage == "duplicate_subsample":
        tables["sub_sample_food.csv"].append(deepcopy(tables["sub_sample_food.csv"][0]))
    elif damage == "missing_subtype":
        tables["sample_food.csv"].pop()
    else:
        tables["acquisition_samples.csv"].clear()
    assert result(args) == {}


@pytest.mark.parametrize(
    ("extra", "accepted"),
    [
        ("Яйцо целое крупное класса A", True),
        ("Белок крупного яйца класса A", False),
        ("Целое яйцо размера Large класса B", False),
        ("Крупное целое яйцо класса A варёное", False),
        ("Целое яйцо размера Large класса A (Grade B, Large)", False),
        ("Целое яйцо размера Large класса A (Grade A, Medium)", False),
    ],
)
def test_every_direct_label_must_agree_with_the_egg_part(extra, accepted):
    label = "Крупное целое яйцо класса A"
    card = dict(
        description_en="Eggs, Grade A, Large, egg whole",
        data_type="foundation_food",
        state_code="unspecified",
        family_evidence_en="Eggs",
        family_method="source_head",
        label_status="curated_full",
        unresolved_terms_en="",
        name_ru=label,
    )
    assert vendor_egg_form(card, {label, extra}, ()) is accepted
    assert not vendor_egg_form(card, {extra}, ())
    assert not vendor_egg_form(card, {label}, (("thermal", "cooked"),))
    for key, value in (
        ("data_type", "sr_legacy_food"),
        ("state_code", "cooked"),
        ("family_evidence_en", "Egg substitutes"),
        ("family_method", "inferred"),
        ("label_status", "partial"),
        ("unresolved_terms_en", "salted"),
    ):
        assert not vendor_egg_form({**card, key: value}, {label}, ())


@pytest.mark.parametrize(
    "text",
    [
        "HARD-BOILED",
        "Scrambled",
        "dehydrated albumen",
        "salt added",
        "pickled",
        "ostrich",
        "Unqualified supplier",
        "",
        "CUB scrambled",
    ],
)
def test_unreviewed_market_text_holds_the_measured_input(text):
    case = source()
    case[-1]["market_acquisition.csv"][0]["brand_description"] = text
    assert result(case) == {}


@pytest.mark.parametrize("text", ["CUB", "FRESH WHITE EGGS LARGE"])
def test_reviewed_neutral_or_explicit_shell_egg_label_allows_measured_input(text):
    case = source()
    case[-1]["market_acquisition.csv"][0]["brand_description"] = text
    assert "100" in result(case)


def test_neutral_label_cannot_travel_to_an_unreviewed_primary_edition():
    case = source()
    row = case[-1]["market_acquisition.csv"][0]
    row["brand_description"] = "CUB"
    assert result(case, release_sha256="different edition") == {}
    row["brand_description"] = "Fresh white eggs large"
    assert "100" in result(case, release_sha256="different edition")


def test_unknown_acquisition_only_holds_its_own_food():
    foods, taxonomy, samples, portions, tables = source()
    # Another otherwise compatible food has its own sample and market purchase.
    foods["101"] = dict(foods["100"], fdc_id="101")
    foods["201"] = dict(foods["200"], fdc_id="201")
    foods["301"] = dict(foods["300"], fdc_id="301")
    foods["401"] = dict(foods["400"], fdc_id="401")
    taxonomy["101"] = taxonomy["100"]
    samples["101"] = [foods["201"]]
    portions["101"] = [dict(portions["100"][0], fdc_id="101", id="98")]
    tables["sample_food.csv"].append(dict(fdc_id="201"))
    tables["sub_sample_food.csv"].append(
        dict(fdc_id="301", fdc_id_of_sample_food="201")
    )
    tables["acquisition_samples.csv"].append(
        dict(fdc_id_of_sample_food="201", fdc_id_of_acquisition_food="401")
    )
    tables["market_acquisition.csv"].append(
        dict(fdc_id="401", brand_description="pickled")
    )
    assert set(result((foods, taxonomy, samples, portions, tables))) == {"100"}
