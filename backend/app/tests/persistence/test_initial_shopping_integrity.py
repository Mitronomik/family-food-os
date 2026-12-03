"""Replay of a fresh Shopping list verifies the stored rows under the current grant."""

import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime, time
from types import SimpleNamespace
from uuid import uuid4

import pytest
from app.persistence.sqlalchemy_core.initial_week import (
    create_initial_week_shopping_service,
)
from app.services.shopping_contracts import ShoppingPersistenceError
from app.tests.initial_week_qualification import TechnicalWeekSource
from app.tests.persistence.test_initial_week_generation import (
    WEEK,
    _fresh_db,
    _generate,
)
from app.tests.persistence.test_initial_week_generation import (
    seed as seed,  # noqa: PLC0414
)
from app.tests.test_initial_admission_receipt_migration import _data_rows


@pytest.mark.parametrize(
    "damage",
    [
        "extra_item",
        "missing_item",
        "extra_root_claim",
        "extra_calculation_claim",
        "duplicate_key",
    ],
)
def test_current_replay_checks_persisted_list_integrity(seed, tmp_path, damage):
    path = tmp_path / "replay.sqlite"
    home = seed.household
    source = TechnicalWeekSource(seed.archive)
    with _fresh_db(path, seed) as engine:
        plan = _generate(engine, source, seed)
        service = create_initial_week_shopping_service(
            engine, source, clock=lambda: datetime.combine(WEEK, time(9), tzinfo=UTC)
        )
        original = service.generate_diagnostic(home, plan.plan.id)
        list_id = original.shopping_list.id
        archived = create_initial_week_shopping_service(
            engine,
            SimpleNamespace(
                restore_snapshot=source.restore_snapshot,
                restore_qualification=source.restore_qualification,
            ),
        )
        assert archived.get_diagnostic_detail(home, list_id) == original
        clean = _data_rows(path)
        assert service.generate_diagnostic(home, plan.plan.id) == original
        assert _data_rows(path) == clean
        with closing(sqlite3.connect(path)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            if damage == "extra_item":
                # This is a valid, previously unused canonical ingredient and ordinal.
                changed = db.execute(
                    """INSERT INTO shopping_list_items (
                        id, shopping_list_id, household_id, food_ingredient_id,
                        form_basis, unit, required_quantity, pantry_available_quantity,
                        purchase_quantity, ordinal
                    )
                    SELECT ?, shopping_list_id, household_id,
                        (SELECT id FROM food_ingredients WHERE id NOT IN
                            (SELECT food_ingredient_id FROM shopping_list_items
                             WHERE shopping_list_id = ?) ORDER BY id LIMIT 1),
                        form_basis, unit, required_quantity, pantry_available_quantity,
                        purchase_quantity, ?
                    FROM shopping_list_items WHERE id = ?""",
                    (
                        uuid4().hex,
                        list_id.hex,
                        len(original.items) + 1,
                        original.items[0].id.hex,
                    ),
                )
            elif damage == "missing_item":
                db.execute("DROP TRIGGER trg_shopping_list_items_delete_immutable")
                changed = db.execute(
                    "DELETE FROM shopping_list_items WHERE id = ?",
                    (original.items[-1].id.hex,),
                )
            else:
                # Neither header fingerprint covers an additional top-level claim.
                db.execute("DROP TRIGGER trg_shopping_lists_update_immutable")
                body = json.loads(original.shopping_list.provenance_json)
                if damage == "extra_root_claim":
                    body["unverified_claim"] = True
                elif damage == "extra_calculation_claim":
                    body["calculation"]["unverified_claim"] = True
                encoded = json.dumps(
                    body, ensure_ascii=False, sort_keys=True, separators=(",", ":")
                )
                if damage == "duplicate_key":
                    encoded = '{"schema":"unverified",' + encoded[1:]
                changed = db.execute(
                    "UPDATE shopping_lists SET provenance_json = ? WHERE id = ?",
                    (
                        encoded,
                        list_id.hex,
                    ),
                )
            assert changed.rowcount == 1
            db.commit()
        engine.dispose()
        damaged = _data_rows(path)
        assert damaged != clean
        with pytest.raises(ShoppingPersistenceError):
            archived.get_diagnostic_detail(home, list_id)
        with pytest.raises(ShoppingPersistenceError):
            service.generate_diagnostic(home, plan.plan.id)
        assert _data_rows(path) == damaged
