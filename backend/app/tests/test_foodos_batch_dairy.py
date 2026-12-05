"""Cross-check a measured household portion independently from recipe unit conversion."""

from types import SimpleNamespace

import pytest

from scripts.foodos_batch_dairy import dairy_input_portions, vendor_dairy_form


def fixture(product="Yogurt, Greek, plain, nonfat", label="Greek yogurt, plain nonfat"):
    def food(key, kind, text):
        return dict(fdc_id=key, data_type=kind, food_category_id="1", description=text)

    foods = {
        "1": food("1", "foundation_food", product),
        "2": food("2", "sample_food", label),
        "3": food("3", "sub_sample_food", label),
        "4": food("4", "market_acquisition", label),
    }
    tables = {
        "sample_food.csv": [{"fdc_id": "2"}],
        "sub_sample_food.csv": [{"fdc_id": "3", "fdc_id_of_sample_food": "2"}],
        "acquisition_samples.csv": [
            {"fdc_id_of_sample_food": "2", "fdc_id_of_acquisition_food": "4"}
        ],
        "market_acquisition.csv": [
            {"fdc_id": "4", "brand_description": "", "acquisition_date": "2012-01-08"}
        ],
        "measure_unit.csv": [{"id": "99", "name": "container"}],
        "food_component.csv": [],
    }
    taxonomy = SimpleNamespace(
        description=product,
        category="1",
        item_ids={"http://purl.obolibrary.org/obo/FOODON_00004409"},
        item_names={"greek yogurt"},
        taxa={"http://purl.obolibrary.org/obo/NCBITaxon_9913"},
        parents={"http://purl.obolibrary.org/obo/NCBITaxon_33208"},
        source_classes={"dairy food product"},
        source_ids={"http://purl.obolibrary.org/obo/FOODON_00001256"},
    )
    portion = dict(
        fdc_id="1",
        id="5",
        amount="1.0",
        gram_weight="156.0",
        data_points="21",
        measure_unit_id="99",
        modifier="",
        portion_description="",
        footnote="",
    )
    return foods, taxonomy, tables, portion


def witness(f):
    foods, s, tables, p = f
    return dairy_input_portions(
        lambda t, _: iter(tables[t]), foods, {"1": s}, {"1": [foods["2"]]}, {"1": [p]}
    )


def test_manufactured_input_is_not_a_volume_conversion():
    found = witness(fixture())
    assert (
        "156.0" in found["1"] and "container" in found["1"] and "cup" not in found["1"]
    )


@pytest.mark.parametrize(
    "damage",
    [
        "foodon",
        "source_foodon",
        "edition_subject",
        "component",
        "portion_fdc",
        "portion_points",
        "portion_gross",
        "missing_sample",
        "flavored",
        "extra_child",
        "wrong_fat",
        "unknown_brand",
        "missing_market",
        "negative",
        "different_subject",
        "duplicate_acquisition",
    ],
)
def test_scoped_damage_holds_dairy(damage):
    f = fixture()
    foods, s, t, p = f
    if damage == "foodon":
        s.item_ids = {"http://purl.obolibrary.org/obo/FOODON_03302458"}
    elif damage == "source_foodon":
        s.source_ids = {"http://purl.obolibrary.org/obo/FOODON_00001257"}
    elif damage == "edition_subject":
        s.description = "Yogurt, Greek, strawberry, nonfat"
    elif damage == "component":
        t["food_component.csv"] = [dict(fdc_id="1", name="packaging", is_refuse="1")]
    elif damage == "portion_fdc":
        p["fdc_id"] = "99"
    elif damage == "portion_points":
        p["data_points"] = "0"
    elif damage == "portion_gross":
        p["modifier"] = "including packaging"
    elif damage == "missing_sample":
        t["sample_food.csv"] = []
    elif damage == "flavored":
        foods["3"]["description"] += ", strawberry"
    elif damage == "extra_child":
        t["sub_sample_food.csv"].append(dict(fdc_id="93", fdc_id_of_sample_food="2"))
    elif damage == "wrong_fat":
        foods["4"]["description"] = "Greek yogurt, plain whole milk"
    elif damage == "unknown_brand":
        t["market_acquisition.csv"][0]["brand_description"] = (
            "Greek yogurt, plain nonfat, probiotic concentrate"
        )
    elif damage == "missing_market":
        t["market_acquisition.csv"] = []
    elif damage == "negative":
        foods["3"]["description"] = "Greek yogurt, not plain nonfat"
    elif damage == "different_subject":
        foods["4"]["description"] = "Milk with plain nonfat Greek yogurt"
    else:
        t["acquisition_samples.csv"] *= 2
    assert not witness(f)


def test_all_direct_source_names_must_retain_qualifiers():
    card = dict(
        description_en="Yogurt, Greek, plain, nonfat",
        name_ru="Йогурт греческий натуральный, обезжиренный",
        family_method="source_head",
        family_evidence_en="Yogurt",
        source_family_ru="Йогурт",
        state_code="unspecified",
        data_type="foundation_food",
        label_status="curated_full",
        unresolved_terms_en="",
        composition_basis="reported_edible_food",
    )
    direct = {card["name_ru"], "Обезжиренный греческий йогурт без вкусовых добавок"}
    assert vendor_dairy_form(card, direct, [])
    for bad in (
        "Йогурт греческий клубничный",
        "Йогурт греческий обезжиренный",
        "Йогурт натуральный без лактозы",
        "Не греческий обезжиренный йогурт без вкусовых добавок",
    ):
        assert not vendor_dairy_form(card, direct | {bad}, [])
    assert not vendor_dairy_form(card, direct, [("thermal", "cooked")])


def test_milk_is_its_declared_product_and_measure():
    f = fixture(
        "Milk, reduced fat, fluid, 2% milkfat, with added vitamin A and vitamin D",
        "Milk, 2%",
    )
    foods, subject, tables, portion = f
    subject.item_ids = {"http://purl.obolibrary.org/obo/FOODON_03311236"}
    subject.item_names = {"lowfat cow milk (2%, fortified, pasteurized)"}
    subject.source_classes = {"milk or milk based food product"}
    subject.source_ids = {"http://purl.obolibrary.org/obo/FOODON_00001257"}
    tables["measure_unit.csv"][0]["name"] = "cup"
    portion.update(gram_weight="245.0", data_points="3")
    card = dict(
        description_en=foods["1"]["description"],
        name_ru="Молоко питьевое пониженной жирности, 2% молочного жира, с добавлением витаминов A и D",
        family_method="source_head",
        family_evidence_en="Milk",
        source_family_ru="Молоко",
        data_type="foundation_food",
        state_code="unspecified",
        label_status="curated_full",
        unresolved_terms_en="",
        composition_basis="reported_edible_food",
    )
    direct = {
        card["name_ru"],
        "Жидкое молоко пониженной жирности, 2% молочного жира, с добавленными витаминами A и D",
    }
    assert vendor_dairy_form(card, direct, [])
    assert not vendor_dairy_form(
        card, direct | {card["name_ru"].replace("2%", "1%")}, []
    )
    assert not vendor_dairy_form(
        card, direct | {card["name_ru"].replace(" A и D", " D")}, []
    )
    assert "245.0" in witness(f)["1"]
    for row in (foods["3"], foods["4"]):
        row["description"] = "Milk, 1%"
        assert not witness(f)
        row["description"] = "Milk, 2%"
    tables["market_acquisition.csv"][0]["brand_description"] = "1% milk"
    assert not witness(f)


def test_one_rule_recognizes_separate_cheese_with_fully_resolved_commercial_terms():
    f = fixture("Cheese, swiss", "Swiss cheese, sliced")
    foods, subject, tables, portion = f
    subject.item_names = {"swiss cheese"}
    subject.item_ids = {"http://purl.obolibrary.org/obo/FOODON_03303659"}
    tables["measure_unit.csv"][0]["name"] = "slice"
    assert "slice" in witness(f)["1"]
    tables["market_acquisition.csv"][0]["brand_description"] = "SLICED SWISS C"
    assert not witness(f)
    tables["market_acquisition.csv"][0]["brand_description"] = ""
    foods["3"]["description"] = "Swiss cheese, shredded"
    assert not witness(f)
    foods["3"]["description"] = "Swiss cheese, sliced"
    portion["portion_description"] = "shredded"
    assert not witness(f)
