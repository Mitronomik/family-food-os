"""Private source bytes are optional in CI. Exercise actual DC4 and pinned MR cards."""

import hashlib
import json
import os
from decimal import Decimal as D
from pathlib import Path

import pytest
from scripts import foodos_batch_source_losses as audit
from scripts.core_integration_recovery import database_snapshot

from app.seed.mr_prepared_minerals import publish_mr_prepared_minerals
from app.seed.mr_prepared_portions import publish_mr_prepared_portions
from app.seed.school2022_prepared_portions import publish_school2022_prepared_portions
from app.tests.test_composite_lunch_application import (
    technical_week as technical_week,  # noqa: PLC0414
)


def test_catalogue(technical_week, monkeypatch):
    cfg = technical_week[0]
    publish_mr_prepared_minerals(cfg)
    publish_mr_prepared_portions(cfg)
    publish_school2022_prepared_portions(cfg)
    before = database_snapshot(cfg.path)
    if os.getenv("DC4_SCHOOL_PACKAGE"):
        package = Path(os.environ["DC4_SCHOOL_PACKAGE"])
        result = audit.report(cfg.path, package)
        assert result == audit.report(cfg.path, package)
        assert len(result["school_1_5"]["loss_pct"]) == 16
        school = [r for r in result["recipes"].values() if "finished_parts" in r]
        assert len(school) == 38
        assert sum(len(r["preparation"]) for r in school) == 240
        assert sum(len(r["stages"]) for r in school) == 10
        assert sum(bool(r["finished_parts"]) for r in school) == 3
        assert all(len(r["source_micro"]["cells"]) == 14 for r in school)

    base = audit.audit(cfg.path)
    for code in base["recipes"]:
        if code.startswith("SCHOOL"):
            base["recipes"][code] = {"status": "VERSION_MISMATCH"}
    monkeypatch.setattr(audit, "audit", lambda _: base)
    monkeypatch.setattr(audit, "_school", lambda _: ({}, {}))
    result = audit.report(cfg.path, None)
    recipes = result["recipes"]
    assert len(recipes) == 51
    assert result["school_1_5"]["do_not_reapply"]
    assert all(
        r == {"status": "VERSION_MISMATCH"}
        for k, r in recipes.items()
        if k.startswith("SCHOOL")
    )
    others = [r for r in recipes.values() if r["status"] == "SOURCE_REVIEW_ONLY"]
    assert len(others) == 13
    assert all(r["nutrient_retention"] is r["evaporation_g"] is None for r in others)
    assert sum(len(r["stages"]) for r in others) == 7
    soup = recipes["MR2019_1_2A_VEGETARIAN_CABBAGE_SOUP"]
    assert soup["source_micro"]["cells"]["B1"]["status"] == "MALFORMED"
    assert (
        recipes["HARD_BOILED_EGG"]["source_micro"]["cells"]["A"]["status"]
        == "UNIT_REVIEW"
    )
    assert (
        recipes["MR2019_2_14_BOILED_CHICKEN_CATEGORY_1"]["declared"]["fields"][-1][
            "amount"
        ]
        is None
    )
    assert (
        recipes["MR2019_6_9_VERMICELLI_HARD_CHEESE"]["source_micro"]["cells"]["Ca"][
            "status"
        ]
        == "SOURCE_SERIES_CONFLICT"
    )
    assert (
        recipes["MR2019_6_19_BAKED_MACARONI_HARD_CHEESE"]["source_micro"]["cells"]["P"][
            "status"
        ]
        == "SOURCE_SERIES_CONFLICT"
    )
    ragout = recipes["MR2019_2_11_BEEF_VEGETABLE_RAGOUT"]
    assert [s["difference_g"] for s in ragout["stages"]] == [31, 50]
    assert all(
        x["status"] == "BRANCH_UNRESOLVED"
        for x in ragout["source_micro"]["cells"].values()
    )
    assert all(x["amount"] is None for x in ragout["declared"]["fields"])
    assert (
        recipes["BOILED_CHICKEN_MAIN_PRODUCT"]["preparation"][0]["difference_g"] == 48
    )
    assert recipes["SAD28_SANDWICH_CHEESE_20_10"]["preparation"][1]["difference_g"] == 1
    assert database_snapshot(cfg.path) == before


def test_pinned_input(tmp_path, monkeypatch):
    (tmp_path / "raw").mkdir()
    (tmp_path / "normalized").mkdir()
    pdf = tmp_path / "raw/source.pdf"
    pdf.write_bytes(b"synthetic")
    with pytest.raises(ValueError, match="source.pdf"):
        audit._school(tmp_path)
    monkeypatch.setattr(audit, "SCHOOL", hashlib.sha256(pdf.read_bytes()).hexdigest())
    files = {}
    for name in audit.FILES:
        path = tmp_path / "normalized" / f"{name}.jsonl"
        payload = (
            {"nutrient": "protein", "published_loss_percent": "6"}
            if name.startswith("source_")
            else {"recipe_id": "card"}
        )
        path.write_text(json.dumps({"payload": payload}))
        files[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    monkeypatch.setattr(audit, "FILES", files)
    rows, losses = audit._school(tmp_path)
    assert len(rows["card"]) == 2 and losses == {"protein": "6"}
    path.write_text("changed")
    with pytest.raises(ValueError, match="source_retention"):
        audit._school(tmp_path)


def test_separate_intermediates_and_unsigned_totals():
    def row(**payload):
        return {"id": "test", "locator": {"pdf_page": 1}, "payload": payload}

    micro = row(
        table="micronutrients",
        role="output",
        values={"x": {"raw": "0", "state": "published_zero"}},
        units={"x": "mg"},
    )
    prep = row(
        table="mass_macronutrients",
        role="ingredient",
        source_label="x",
        quantities={
            "gross_mass_g": {"resolved_quantity": "90"},
            "net_mass_g": {"resolved_quantity": "80"},
        },
    )
    semi = row(raw="Масса полуфабриката: 17,5×5", values=["17.5", "5"])
    blank = row(raw="Масса полуфабриката:", values=[])
    portion = {"source": "test", "output_g": D(80)}
    r = audit._school_card(portion, [prep, micro, semi, blank], [D(80)])
    assert r["preparation"][0]["difference_g"] == 10
    assert r["source_micro"]["cells"]["x"]["status"] == "published_zero"
    assert [x["difference_pct_of_start"] for x in r["stages"]] == [D("8.57")]
    part = row(raw="Масса соуса", values=["40"])
    with pytest.raises(ValueError, match="Сумма частей"):
        audit._school_card(portion, [part, micro], [])
    with pytest.raises(ValueError, match="масс нетто"):
        audit._school_card(portion, [prep, micro], [D(90)])
    portion["source"] = "ru-school2022:recipe:54-1т"
    micro["payload"].update(role="ingredient_or_intermediate", source_label="")
    r = audit._school_card(portion, [micro, part, part], [])
    assert not r["stages"] and len(r["finished_parts"]) == 2
    assert r["source_micro"]["cells"]["x"]["status"] == "UNLABELLED_TOTAL"
