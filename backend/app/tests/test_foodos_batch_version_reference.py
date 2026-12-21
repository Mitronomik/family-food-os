"""Сверка с реальным синтетическим DC4, без закрытого архива и без записи."""

from collections import Counter
from copy import deepcopy
from decimal import Decimal as D
from fractions import Fraction as F

import pytest

from app.seed.fic_milk_beef import disposable_dc4_copy
from app.seed.mr_prepared_minerals import publish_mr_prepared_minerals
from app.seed.mr_prepared_portions import publish_mr_prepared_portions
from app.seed.school2022_prepared_portions import publish_school2022_prepared_portions
from app.tests import test_composite_lunch_application as lunch
from scripts import foodos_batch_version_reference as ref
from scripts.core_integration_recovery import database_snapshot


technical_week = lunch.technical_week


def test_exact_catalogue(technical_week, monkeypatch):
    cfg = technical_week[0]
    for publish in (
        publish_mr_prepared_minerals,
        publish_mr_prepared_portions,
        publish_school2022_prepared_portions,
    ):
        publish(cfg)
    with disposable_dc4_copy(cfg) as (copy, publish):
        publish()
        before = database_snapshot(copy.path)
        base = ref.audit(copy.path)
        result = ref.report(copy.path)
        assert result == ref.report(copy.path)
        assert ref.audit(copy.path) == base
        assert database_snapshot(copy.path) == before
    assert not result["may_publish"] and not result["may_assign"]
    assert result["versions"] == {"MATCHED": 51}
    assert (
        result["rows_matched"],
        result["rows_with_reference"],
        result["recipes_with_reference"],
    ) == (312, 104, 50)
    assert result["comparison_counts"] == {
        "ACCEPTED_3": 62,
        "ACCEPTED_5": 27,
        "CONFLICT": 70,
    }
    assert result["fibre_counts"] == {
        "LOGICAL_ZERO": 16,
        "HELD": 11,
        "ALREADY_PRESENT": 77,
        "NO_CURRENT_PROFILE": 208,
    }
    assert result["corroborated_zero_rows"] == 15
    recipes = result["recipes"]
    assert Counter(r["version"] for r in recipes.values()) == {1: 8, 2: 30, 3: 13}
    for key, r in recipes.items():
        assert r["version_id"] == base["recipes"][key]["declared"]["recipe_version_id"]
    birds = recipes[ref.agreement.CHICKEN]
    assert birds["version"] == 2
    assert birds["lines"][0]["fibre"]["raw_contribution_g"] == "0"
    assert (
        F(birds["lines"][0]["comparisons"][0]["accepted_reference"]) * F("115.2") / 100
        == 80
    )
    sodium, iodine = birds["lines"][3]["comparisons"]
    assert (
        F(sodium["raw_contribution"]) == F("153.6")
        and iodine["accepted_reference"] is None
    )
    chicken = recipes["BOILED_CHICKEN_MAIN_PRODUCT"]["lines"][0]
    assert not chicken["has_reference"] and chicken["carcass"]["edible_meat_g"] is None
    assert (
        recipes["HARD_BOILED_EGG"]["lines"][0]["comparisons"][0]["field"]
        == "NET_EGG_G_PER_ONE_EGG"
    )
    assert [
        line["comparisons"][0]["accepted_reference"]
        for line in recipes["SAD28_SANDWICH_CHEESE_20_10"]["lines"]
    ] == ["20", "10"]
    tomatoes = [
        line
        for r in recipes.values()
        for line in r["lines"]
        if line["product"] == "TOMATO"
    ]
    assert len(tomatoes) == 3
    for t in tomatoes:
        greenhouse, field = t["comparisons"]
        assert (
            greenhouse["status"] == "CONFLICT" and "reference_gross_g" not in greenhouse
        )
        assert field["accepted_reference"] == "85"
        assert F(field["reference_gross_g"]) * 85 == 100 * F(t["net_g"])
    pots = {
        r["source"].split(":")[-1]: r["porridge"]
        for r in recipes.values()
        if "porridge" in r
    }
    assert Counter(p["grain_status"] for p in pots.values()) == {
        "ACCEPTED_3": 7,
        "CONFLICT": 1,
        "NO_MATCHING_NORM": 2,
    }
    assert pots["54-2к"]["card_difference_g"] == "36"
    assert pots["54-24к"]["grain_status"] == "CONFLICT"
    assert pots["54-24к"]["evaporation_step"] == "COVERED_WATER_BATH"
    assert pots["54-13к"]["evaporation_step"] == "NO_SEPARATE_STEP"
    assert all(p["evaporated_water_g"] is None for p in pots.values())

    # Дефект одной карты не даёт перенести проекцию по имени.
    monkeypatch.setattr(ref, "audit", lambda _: base)
    key = ref.agreement.CHICKEN
    clean = base["recipes"][key]
    for group, field, value in [
        ("declared", "edition", "other"),
        ("declared", "source", "other"),
        ("declared", "recipe_version_id", None),
        ("declared", "version_number", 1),
        ("line", "net_g", D("115.200001")),
        ("line", "unit", "kg"),
        ("line", "position", 3),
        ("line", "food", "CHICKEN_CATEGORY_2_RAW"),
        ("recipe", "status", "NOT_CURRENT"),
        ("recipe", "inputs", []),
    ]:
        broken = deepcopy(clean)
        {"recipe": broken, "declared": broken["declared"], "line": broken["inputs"][0]}[
            group
        ][field] = value
        base["recipes"][key] = broken
        changed = ref.report(None)
        assert changed["recipes"][key] == {
            "status": "VERSION_OR_INPUT_MISMATCH",
            "lines": [],
        }
        assert changed["versions"]["MATCHED"] == 50
    base["package"] = "other"
    with pytest.raises(ValueError):
        ref.report(None)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("source_id", "748967"),
        ("version", "other"),
        ("basis_g", 1),
        ("type", "SR Legacy"),
        ("source", "other"),
    ],
)
def test_zero_is_scoped(field, value):
    profile = dict(
        source="USDA_FDC",
        type="Foundation",
        source_id="746784",
        version="2026-04-30",
        basis_g=100,
        per_basis={"fiber_g": None},
    )
    line = dict(food="SUGAR", position=1, net_g=D(2), current=profile)
    assert ref._fibre(line, [])["status"] == "LOGICAL_ZERO"
    item = dict(
        food="SUGAR",
        position=1,
        mass_g=D(2),
        source_id="1150",
        amounts=[("FIBER_TOTAL_DIETARY", "g", D("0.001"))],
    )
    assert ref._fibre(line, [item])["reason"] == "INPUT_CONFLICT"
    profile[field] = value
    assert ref._fibre(line, [])["reason"] == "PROFILE_MISMATCH"
    profile["per_basis"]["fiber_g"] = D(1)
    assert ref._fibre(line, []) == {"status": "ALREADY_PRESENT"}
