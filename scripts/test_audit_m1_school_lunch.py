"""Offline negative controls with synthetic layouts and ingredient rows."""

from copy import deepcopy
from hashlib import sha256
from unittest.mock import patch

import pytest

from scripts import audit_m1_school_lunch as audit


def test_wrong_archive_never_reaches_poppler(tmp_path):
    path = tmp_path / "other.zip"
    path.write_bytes(b"other")
    with (
        patch.object(audit.subprocess, "run") as run,
        pytest.raises(ValueError, match="v0.3"),
    ):
        audit.report(path)
    run.assert_not_called()


def test_cards_are_bounded_by_the_exact_source_span():
    pin = {
        "identifier_line": 3,
        "card_end_page": 2,
        "card_end_line": 1,
        "recipe_code": "example",
        "source_card_sha256": sha256(b"title\ncode\nstep\n").hexdigest(),
    }
    audit._verify_card(["outside\ntitle\ncode", "step\nnext"], 1, pin)
    with pytest.raises(ValueError):
        audit._verify_card(["outside\ntitle\ncode", "other\nnext"], 1, pin)


def test_lunch_not_breakfast_or_a_similar_suffix():
    day = "54-21м A\nИтого за Завтрак 1\n54-21м-20 A\n54-1м B\nИтого за Обед 2\n"
    with patch.object(audit, "TABLES", ((1, 1),)):
        assert list(audit._lunches([day * 12], {"54-21м", "54-1м"})) == [["54-1м"]] * 12
        for bad in (day * 11, (day * 12).replace("54-1м", "54-?", 1)):
            with pytest.raises(ValueError):
                list(audit._lunches([bad], {"54-1м"}))


def test_source_rows_do_not_transfer_across_forms_or_steps():
    source = {"payload": {"process_text": "A"}}
    base = {"recipe_id": "test", "table": "mass_macronutrients"}
    quantity = {"resolved_unit": "g", "resolved_quantity": "2"}
    ingredient = {
        "id": "test:row:1",
        "payload": {
            **base,
            "source_label": "raw",
            "quantities": {"net_mass_g": quantity, "gross_mass_g": quantity},
        },
    }
    output = {"id": "test:row:2", "payload": base}
    card = {
        "source_recipe_id": "test",
        "source_card_canonical_json_sha256": audit._digest(source),
        "source_process_text_sha256": sha256(b"A").hexdigest(),
        "source_output_row_canonical_json_sha256": audit._digest(output),
        "ingredients": [
            {"source_label": "raw", "food_code": "A", "net_g": "2", "gross_g": "2"}
        ],
    }
    row = {"product": "A", "net_g": "2", "projection_v1_index": 1}

    def check(facts, publication=card):
        return audit._inputs(publication, source, [ingredient, output], facts)

    assert check([row]) == 1
    for bad in (
        [],
        [row, row],
        [{**row, "net_g": "3"}],
        [{**row, "product": "B"}],
        [{**row, "projection_v1_index": 2}],
    ):
        with pytest.raises(ValueError):
            check(bad)
    with pytest.raises(ValueError):
        check([row], {**card, "source_process_text_sha256": "other"})


def test_one_observation_and_two_different_portion_bases():
    items = []
    pages = [""] * 236
    day = "Суббота, 1 неделя"
    for page, table in ((222, "6"), (236, "11")):
        pages[page - 1] = (
            day
            + "\nИтого за Завтрак 10\n54-21м A 60 19,3 1,5 0,7 92,9\nИтого за Обед 20"
        )
        for i in range(8):
            cells = (
                ["54-21м", "A", "60", "19,3", "1,5", "0,7", "92,9"]
                if i == 0
                else ["Пром.", str(i)]
            )
            items.append(
                {
                    "locator": {"pdf_page": page},
                    "payload": {
                        "source_recipe_id": audit.SCHOOL + audit.TARGET
                        if i == 0
                        else None,
                        "meal": "Обед",
                        "day": day,
                        "menu_table": table,
                        "raw_cells": cells,
                        "role": "food",
                    },
                }
            )
    output = {
        "values": {
            k: {"raw": v}
            for k, v in zip(
                ("net_mass_g", "protein_g", "fat_g", "carbohydrate_g", "energy_kcal"),
                ("80", "25,7", "1,9", "0,9", "123,8"),
                strict=True,
            )
        }
    }
    result = audit._observations(items, pages, output)
    assert result["distinct_menus"] == 1 and result["menu_to_card_mass_ratio"] == "3/4"
    assert result["scaled_fat_g_exact"] == "57/40"
    assert result["menu_fields_g_p_f_c_kcal"][2] == "1,5"
    assert result["card_fields_g_p_f_c_kcal"][2] == "1,9"
    for index in (0, -1):
        changed = deepcopy(items)
        changed[index]["payload"]["raw_cells"][-1] = "0"
        with pytest.raises(ValueError):
            audit._observations(changed, pages, output)
