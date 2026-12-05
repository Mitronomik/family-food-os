"""Cross-check a measured household portion independently from recipe unit conversion."""

from decimal import ROUND_DOWN, localcontext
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


def milk_fixture():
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
    return f, card


def test_milk_is_its_declared_product_and_measure():
    f, card = milk_fixture()
    foods, _, tables, _ = f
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


def swiss_fixture(label="Swiss cheese"):
    f = fixture("Cheese, swiss", label)
    f[1].item_names = {"swiss cheese"}
    f[1].item_ids = {"http://purl.obolibrary.org/obo/FOODON_03303659"}
    return f


@pytest.mark.parametrize(
    "strength,accepted", [("-2%", False), ("2.4%", False), ("2.0%", True)]
)
def test_fat_percent_retains_sign_and_precision_across_languages(strength, accepted):
    f, card = milk_fixture()
    f[0]["4"]["description"] = "Milk, " + strength
    ru = card["name_ru"]
    with localcontext() as context:
        context.prec = 1
        context.rounding = ROUND_DOWN
        assert bool(witness(f)) == accepted
        assert vendor_dairy_form(card, {ru, ru.replace("2%", strength)}, []) == accepted


def test_whole_milk_percentage_must_equal_ontology_even_at_low_precision():
    f, _ = milk_fixture()
    desc = "Milk, whole, 3.25% fat, with added vitamin D"
    f[0]["1"]["description"] = f[1].description = desc
    for key in ("2", "3", "4"):
        f[0][key]["description"] = "Whole milk, 3.25%"
    f[1].item_names = {"cow whole milk 3.5% fat (vitamin d fortified)"}
    f[1].item_ids = {"http://purl.obolibrary.org/obo/FOODON_03000467"}
    with localcontext() as context:
        context.prec = 1
        context.rounding = ROUND_DOWN
        assert not witness(f)


@pytest.mark.parametrize("layer", ["2", "3", "4"])
def test_category_is_required_for_each_linked_source_food(layer):
    f = fixture()
    f[0][layer]["food_category_id"] = "8"
    assert not witness(f)


@pytest.mark.parametrize(
    "sub, purchase, brand",
    [
        ("sliced", "shredded", ""),
        ("mild", "sharp", ""),
        ("sliced", "", "shredded"),
        ("sharp", "", "mild"),
        ("sliced shredded", "", ""),
    ],
)
def test_an_unspecified_parent_cannot_reconcile_incompatible_linked_descriptions(
    sub, purchase, brand
):
    f = swiss_fixture()
    f[0]["3"]["description"] += " " + sub
    f[0]["4"]["description"] += " " + purchase
    f[2]["market_acquisition.csv"][0]["brand_description"] = brand
    assert not witness(f)


@pytest.mark.parametrize("independent_card", [False, True])
def test_separate_sample_branches_preserve_independent_forms(independent_card):
    foods, s, t, p = swiss_fixture("Swiss cheese, sliced")
    for first, second in [("2", "6"), ("3", "7"), ("4", "8")]:
        foods[second] = {
            **foods[first],
            "fdc_id": second,
            "description": "Swiss cheese, shredded",
        }
    t["sample_food.csv"].append({"fdc_id": "6"})
    t["sub_sample_food.csv"].append({"fdc_id": "7", "fdc_id_of_sample_food": "6"})
    t["acquisition_samples.csv"].append(
        {"fdc_id_of_sample_food": "6", "fdc_id_of_acquisition_food": "8"}
    )
    t["market_acquisition.csv"].append(
        {
            **t["market_acquisition.csv"][0],
            "fdc_id": "8",
            "brand_description": "shredded",
        }
    )
    subjects, samples, portions = {"1": s}, {"1": [foods["2"], foods["6"]]}, {"1": [p]}
    if independent_card:
        foods["9"] = {**foods["1"], "fdc_id": "9"}
        subjects["9"] = s
        samples = {"1": [foods["2"]], "9": [foods["6"]]}
        portions["9"] = [{**p, "fdc_id": "9", "id": "10"}]
        foods["3"]["description"] = "Swiss cheese, shredded"
    results = dairy_input_portions(
        lambda name, _: iter(t[name]), foods, subjects, samples, portions
    )
    assert results.keys() == ({"9"} if independent_card else {"1"})


@pytest.mark.parametrize(
    "english,russian",
    [
        ("Cheese, Swiss, Mozzarella", "Сыр швейцарский моцарелла"),
        ("Cheese", "Сыр"),
        ("Swiss cheese, Greek", "Сыр швейцарский греческий"),
        ("Swiss cheese, yogurt", "Сыр швейцарский йогурт"),
    ],
)
def test_one_supported_cheese_variety_and_kind_must_be_unambiguous(english, russian):
    f = swiss_fixture(english)
    f[0]["1"]["description"] = f[1].description = english
    assert not witness(f)
    _, card = milk_fixture()
    card.update(
        description_en=english,
        name_ru=russian,
        family_evidence_en="Cheese",
        source_family_ru="Сыр",
    )
    assert not vendor_dairy_form(card, {russian}, [])
