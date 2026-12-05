from dataclasses import replace
from types import SimpleNamespace

import pytest

from scripts.foodos_batch_grain import _shape, grain_input_witnesses, vendor_grain_form
from scripts.foodos_batch_science_sources import PrimaryTaxonomySubject

OBO = "http://purl.obolibrary.org/obo/"


HEADS = {
    en: {(ru, ())}
    for en, ru in {
        "oats": "овес",
        "oat flour": "овсяная мука",
        "millet": "просо",
        "flour": "мука",
        "rye flour": "ржаная мука",
        "sorghum flour": "мука из сорго",
        "buckwheat": "гречиха",
    }.items()
}


def evidence():
    description = "Flour, rye"
    food = dict(
        fdc_id="1",
        data_type="foundation_food",
        description=description,
        food_category_id="20",
    )
    sample = dict(food, fdc_id="2", description="rye, flour", data_type="sample_food")
    foods = {
        "1": food,
        "2": sample,
        "3": dict(sample, fdc_id="3", data_type="sub_sample_food"),
        "4": dict(sample, fdc_id="4", data_type="market_acquisition"),
    }
    s = PrimaryTaxonomySubject(
        description,
        "20",
        frozenset({OBO + "FOODON_03302492"}),
        frozenset({"rye flour"}),
        frozenset({OBO + "NCBITaxon_4550"}),
        frozenset({OBO + "NCBITaxon_35493"}),
        frozenset({"cereal grain food product"}),
        frozenset({OBO + "FOODON_00001093"}),
    )
    rows = {
        "sample_food.csv": [dict(fdc_id="2")],
        "input_food.csv": [dict(fdc_id="1", fdc_of_input_food="2")],
        "sub_sample_food.csv": [dict(fdc_id="3", fdc_id_of_sample_food="2")],
        "acquisition_samples.csv": [
            dict(fdc_id_of_sample_food="2", fdc_id_of_acquisition_food="4")
        ],
        "market_acquisition.csv": [
            dict(
                fdc_id="4",
                brand_description="Rye Flour",
                acquisition_date="2022-10-28",
                upc_code="123",
            )
        ],
        "food_component.csv": [],
        "food_nutrient.csv": [
            dict(
                fdc_id="3",
                id="5",
                nutrient_id="1051",
                amount="10.9",
                footnote="",
                derivation_id="1",
                data_points="1",
                min_year_acquired="",
                min="",
                max="",
                median="",
            )
        ],
        "sub_sample_result.csv": [
            dict(
                food_nutrient_id="5",
                nutrient_name="water",
                adjusted_amount="10.9",
                lab_method_id="6",
            )
        ],
        "lab_method.csv": [
            dict(id="6", description="AOAC 934.06 mod", technique="Vacuum oven")
        ],
        "lab_method_nutrient.csv": [dict(nutrient_id="1051", lab_method_id="6")],
    }
    return foods, {"1": s}, {"1": [dict(sample, qualified_input=False)]}, rows


def witness(
    f, release_sha256="c3158a5d1b758f56ef20ec76d93603d2bf872e739d51f5f3079e3ef46181351a"
):
    foods, subjects, samples, rows = f
    return grain_input_witnesses(
        lambda t, _: iter(rows[t]),
        foods,
        subjects,
        samples,
        release_sha256=release_sha256,
    )


@pytest.mark.parametrize(
    "damage",
    [
        "qualified",
        "orphan",
        "wrong_item",
        "wrong_taxon",
        "wrong_source",
        "no_samples",
        "duplicate_sample",
        "refuse",
        "cut",
        "gross_sub",
        "sub_owner",
        "purchase_owner",
        "brand_quick",
        "brand_other_crop",
        "other_purchase",
        "no_market",
        "no_assay",
        "method",
        "aliased_nutrient",
        "assay_value",
        "flour_substitute",
        "duplicate_method",
        "incomplete",
    ],
)
def test_failed_measured_grain_condition_holds(damage):
    f = evidence()
    foods, subjects, samples, rows = f
    if damage == "qualified":
        samples["1"][0]["qualified_input"] = True
    if damage == "incomplete":
        samples["1"][0]["incomplete_input_set"] = True
    if damage == "orphan":
        del foods["2"]
    if damage == "wrong_item":
        subjects["1"] = replace(subjects["1"], item_ids={OBO + "FOODON_03307110"})
    if damage == "wrong_taxon":
        subjects["1"] = replace(subjects["1"], taxa={OBO + "NCBITaxon_4479"})
    if damage == "wrong_source":
        subjects["1"] = replace(subjects["1"], source_ids={OBO + "FOODON_03302492"})
    if damage == "no_samples":
        samples.clear()
    if damage == "duplicate_sample":
        samples["1"] *= 2
    if damage == "refuse":
        rows["food_component.csv"] = [dict(fdc_id="1")]
    if damage == "cut":
        samples["1"][0]["description"] = "rye, whole grain"
    if damage == "gross_sub":
        foods["3"]["description"] = "rye, flour, whole package"
    if damage == "sub_owner":
        rows["sub_sample_food.csv"].append(dict(fdc_id="3", fdc_id_of_sample_food="8"))
    if damage == "purchase_owner":
        rows["acquisition_samples.csv"] *= 2
    if damage == "brand_quick":
        rows["market_acquisition.csv"][0]["brand_description"] = "Instant oatmeal"
    if damage == "brand_other_crop":
        rows["market_acquisition.csv"][0]["brand_description"] = "Millet flour"
    if damage == "other_purchase":
        foods["4"]["description"] = "rye, flour, enriched"
    if damage == "no_market":
        rows["market_acquisition.csv"].clear()
    if damage == "no_assay":
        rows["food_nutrient.csv"].clear()
    if damage == "method":
        rows["lab_method.csv"][0]["technique"] = "unspecified"
    if damage == "aliased_nutrient":
        rows["sub_sample_result.csv"][0]["nutrient_name"] = "protein"
    if damage == "assay_value":
        rows["sub_sample_result.csv"][0]["adjusted_amount"] = "10.8"
    if damage == "flour_substitute":
        foods["1"]["description"] = "Flour, rye, pre-gelatinized"
    if damage == "duplicate_method":
        rows["lab_method.csv"] *= 2
    assert not witness(f)


def test_all_sample_branches_participate_and_no_portion_is_assumed():
    f = evidence()
    proof = witness(f)["1"]
    assert "food.csv/1" in proof and "sample_food/2" in proof and "sha256=" in proof
    f[2]["1"].append(dict(f[2]["1"][0], fdc_id="9"))
    assert not witness(f)


@pytest.mark.parametrize(
    ("en", "ru", "family", "canonical", "group", "expected"),
    [
        (
            "Flour, rye",
            "Мука ржаная",
            "Мука",
            "Мука ржаная",
            "broad_source_group",
            True,
        ),
        (
            "Flour, sorghum",
            "Мука из сорго",
            "Мука",
            "Мука из сорго",
            "broad_source_group",
            True,
        ),
        (
            "Flour, rye",
            "Мука ржаная",
            "Мука",
            "Мука пшеничная",
            "broad_source_group",
            False,
        ),
        (
            "Millet, whole grain",
            "Просо, цельное зерно",
            "Просо",
            "Просо цельное",
            "source_family",
            True,
        ),
        (
            "Buckwheat, whole grain",
            "Гречиха, цельное зерно",
            "Гречиха",
            "Гречневая крупа",
            "source_family",
            False,
        ),
        (
            "Oats, whole grain, rolled, old fashioned",
            "Овсяные хлопья цельнозерновые, плющеные традиционные (old-fashioned)",
            "Овёс",
            "Овсяные хлопья",
            "source_family",
            True,
        ),
        (
            "Oats, whole grain, rolled, old fashioned",
            "Овсяные хлопья быстрого приготовления",
            "Овёс",
            "Овсяные хлопья",
            "source_family",
            False,
        ),
        (
            "Flour, rye, whole grain",
            "Мука ржаная",
            "Мука",
            "Мука ржаная",
            "broad_source_group",
            False,
        ),
    ],
)
def test_seed_and_scoped_vendor_translation(en, ru, family, canonical, group, expected):
    card = dict(
        description_en=en,
        name_ru=ru,
        data_type="foundation_food",
        state_code="unspecified",
        composition_basis="reported_edible_food",
        family_method="source_head",
        label_status="curated_full",
        family_status=group,
        unresolved_terms_en="",
        source_family_ru=family,
        family_evidence_en=en.split(",")[0],
    )
    seed = SimpleNamespace(
        canonical_name=canonical, category_code="grains", default_unit="g"
    )
    assert vendor_grain_form(card, {ru}, (), seed, heads=HEADS) is expected
    assert not vendor_grain_form(card, {ru, "Другая форма"}, (), seed, heads=HEADS)
    assert not vendor_grain_form(
        card, {ru}, (("thermal", "cooked"),), seed, heads=HEADS
    )


def test_registered_acquisition_can_identify_a_sample_without_a_retail_barcode():
    f = evidence()
    purchase = f[-1]["market_acquisition.csv"][0]
    purchase.update(upc_code="", acquisition_number="sample-purchase-7")
    assert witness(f)
    purchase["acquisition_number"] = ""
    assert not witness(f)


def test_whole_grain_qualifier_survives_sample_word_order():
    assert _shape("Flour, oat, whole grain") == _shape("Flour, whole grain oat")
    assert _shape("Flour, oat") != _shape("Flour, whole grain oat")


def test_measured_moisture_has_the_same_usda_component_and_decimal_value():
    f = evidence()
    assay = f[-1]["sub_sample_result.csv"][0]
    assay.update(nutrient_name="Moisture", adjusted_amount="10.900")
    assert witness(f)
    assay["adjusted_amount"] = "approx. 10.9"
    assert not witness(f)


@pytest.mark.parametrize(
    "title",
    [
        "Brown Rice Flour",
        "Whole Wheat Flour",
        "100% corn flour",
        "Rye flour with added sugar",
        "pre-gelatinized rye flour",
        "whole grain rye flour",
        "prepared rye porridge",
        "сухая смесь для блинов",
        "Rice flour",
        "Unverified producer",
    ],
)
def test_unparsed_market_claims_cannot_prove_plain_rye_flour(title):
    f = evidence()
    f[-1]["market_acquisition.csv"][0]["brand_description"] = title
    assert not witness(f)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("derivation_id", "49"),
        ("data_points", "0"),
        ("id", "broken"),
        ("min", "11"),
        ("max", "8"),
        ("median", "29"),
        ("min", "unreported"),
        ("min_year_acquired", "unresolved"),
        ("data_points", "123456789"),
    ],
)
def test_only_locatable_analytical_sample_results_with_supported_range(field, value):
    f = evidence()
    row = f[-1]["food_nutrient.csv"][0]
    row.update(
        derivation_id="1", data_points="1", min="10.9", max="10.9", median="10.9"
    )
    assert witness(f)
    row[field] = value
    if field == "id":
        f[-1]["sub_sample_result.csv"][0]["food_nutrient_id"] = value
    assert not witness(f)


def test_wrong_vendor_crop_family_cannot_authorize_rolled_oats():
    card = dict(
        description_en="Oats, whole grain, rolled, old fashioned",
        name_ru="Овсяные хлопья цельнозерновые, плющеные традиционные (old-fashioned)",
        data_type="foundation_food",
        state_code="unspecified",
        composition_basis="reported_edible_food",
        family_method="source_head",
        label_status="curated_full",
        family_status="source_family",
        unresolved_terms_en="",
        source_family_ru="Рис",
        family_evidence_en="Oats",
    )
    seed = SimpleNamespace(
        canonical_name="Овсяные хлопья", category_code="grains", default_unit="g"
    )
    assert not vendor_grain_form(card, {card["name_ru"]}, (), seed, heads=HEADS)


def test_sample_with_another_official_parent_is_held_even_if_its_parent_was_not_staged():
    f = evidence()
    link = dict(fdc_id="1", fdc_of_input_food="2")
    f[-1]["input_food.csv"] = [link, dict(link, fdc_id="713")]
    assert not witness(f)
    f[2]["713"] = [dict(f[2]["1"][0])]
    assert not witness(f)


def test_registered_mark_requires_its_own_primary_anchor():
    from scripts.foodos_batch_grain import _brand_titles

    f = evidence()
    purchase = f[-1]["market_acquisition.csv"][0]
    purchase["brand_description"] = "King Arthur"
    assert not witness(f)
    locator = next(
        ident for name, _, ident in _brand_titles()["brands"] if name == "king arthur"
    )
    f[0][locator] = dict(f[0]["4"], fdc_id=locator)
    f[-1]["market_acquisition.csv"].append(dict(purchase, fdc_id=locator))
    assert witness(f)
    assert not witness(f, release_sha256="e" * 64)
    f[-1]["market_acquisition.csv"][-1]["brand_description"] = (
        "King Arthur, Brown Rice Flour"
    )
    assert not witness(f)
