"""Fresh Shopping V2 rechecks the edition before any deduplication or purchase."""

import json
import shutil
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID

import pytest
from app.db.config import DatabaseConfig
from app.domain.shopping_calculation import ShoppingCalculationError, ShoppingStatus
from app.domain.shopping_composition_calculation import ENGINE_VERSION, SCHEMA_V2
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.persistence.sqlalchemy_core.initial_week import (
    _InitialWeekShoppingUnitOfWork,
    create_initial_composite_week_service,
    create_initial_week_shopping_service,
)
from app.persistence.sqlalchemy_core.pantry_uow import (
    SqlAlchemyPantryReadScope,
    SqlAlchemyPantryUnitOfWork,
)
from app.persistence.sqlalchemy_core.shopping_uow import (
    SqlAlchemyShoppingReadScope,
    SqlAlchemyShoppingUnitOfWork,
)
from app.services.initial_admission_history import InitialAdmissionHistoryUnavailable
from app.services.initial_week_qualification import CurrentAdmissionUnavailable
from app.services.pantry import PantryService
from app.services.shopping import ShoppingService
from app.services.shopping_contracts import ShoppingNotFoundError
from app.services.shopping_diagnostic import DiagnosticCompositionShoppingService
from app.tests.initial_week_qualification import CHICKEN, GOULASH, TechnicalWeekSource
from app.tests.persistence.test_initial_week_generation import (
    WEEK,
    _fresh_db,
    _generate,
    _receipt,
)
from app.tests.persistence.test_initial_week_generation import (
    seed as seed,  # noqa: PLC0414
)
from app.tests.persistence.test_initial_week_transactions import (
    _LeasedTestSource,
    _withdraw,
)
from app.tests.test_initial_admission_receipt_migration import _data_rows
from app.tests.test_real_shopping_v2 import _dated_needs


def test_fresh_week_uses_pinned_member_servings_and_fefo_before_current_dedup(
    seed, tmp_path
):
    path = tmp_path / "shopping.sqlite"
    owner = tmp_path / "source.sqlite"
    with closing(sqlite3.connect(owner)) as db:
        db.execute("CREATE TABLE current_grant (edition TEXT)")
        db.execute("INSERT INTO current_grant VALUES ('1')")
        db.commit()
    source = _LeasedTestSource(seed.archive, owner)
    home = seed.household
    now = datetime.combine(WEEK, time(9), tzinfo=UTC)
    with _fresh_db(path, seed) as engine:
        catalogue = create_food_catalogue_service(engine)
        potato = catalogue.get_by_code("POTATO").id
        chicken = catalogue.get_by_code("CHICKEN_CATEGORY_2_RAW").id
        extras = {seed.members[0]: frozenset({potato}), seed.members[1]: frozenset()}
        saved = _generate(engine, source, seed, extras=extras)
        pid = saved.plan.id
        receipt = _receipt(engine, source, home, pid)
        recorded = json.loads(receipt.payload_json)["inputs"]["members"]
        assert {r["member_id"]: r["additional"] for r in recorded} == {
            str(seed.members[0]): [str(potato)],
            str(seed.members[1]): [],
        }
        pantry = PantryService(
            lambda: SqlAlchemyPantryUnitOfWork(engine),
            lambda: SqlAlchemyPantryReadScope(engine),
            clock=lambda: now,
        )
        late, early, expired = [
            pantry.add_stock(
                home,
                food_ingredient_id=chicken,
                unit="g",
                quantity=quantity,
                purchased_on=WEEK - timedelta(days=2),
                expires_on=WEEK + timedelta(days=offset),
            )
            for quantity, offset in (("180", 1), ("90", 0), ("800", -1))
        ]
        before = Counter(_data_rows(path))
        service = create_initial_week_shopping_service(
            engine, source, clock=lambda: now
        )
        result = service.generate_diagnostic(home, pid)
        header = result.shopping_list
        assert header.engine_version == ENGINE_VERSION and header.as_of_date == WEEK
        assert header.status is ShoppingStatus.COMPLETE and not result.unresolved
        actual = json.loads(header.provenance_json)
        assert actual["schema"] == SCHEMA_V2
        demands = _dated_needs(DatabaseConfig(path=path), pid)
        assert {
            (
                UUID(row["meal_event_id"]),
                UUID(row["food_ingredient_id"]),
                row["unit"],
            ): Decimal(row["unrounded_required"])
            for row in actual["event_demands"]
        } == demands
        assert all(
            demands[(event.id, chicken, "g")] == Decimal(214) for event in saved.events
        )
        items = {i.food_ingredient_id: i for i in result.items}
        item = items[chicken]
        assert (
            item.required_quantity,
            item.pantry_available_quantity,
            item.purchase_quantity,
        ) == (Decimal(1498), Decimal(270), Decimal(1228))
        assert items[seed.beef].required_quantity == Decimal(74)
        first, second = sorted(saved.events, key=lambda e: e.local_date)[:2]
        assert {
            (UUID(row["meal_event_id"]), UUID(row["pantry_item_id"])): Decimal(
                row["quantity"]
            )
            for row in actual["allocations"]
        } == {
            (first.id, early.id): Decimal(90),
            (first.id, late.id): Decimal(124),
            (second.id, late.id): Decimal(56),
        }
        assert {(r["pantry_item_id"], r["code"]) for r in actual["warnings"]} == {
            (str(expired.id), "EXPIRED_STOCK")
        }
        (comp,) = actual["compositions"]
        assert comp["meal_event_id"] == str(first.id)
        assert {
            c["recipe_version_id"]: {
                r["member_id"]: Decimal(r["portion_servings"])
                for r in c["member_servings"]
            }
            for c in comp["components"]
        } == {
            seed.versions[CHICKEN]: {str(m): Decimal(1) for m in seed.members},
            seed.versions[GOULASH]: {str(seed.members[1]): Decimal(1)},
        }
        assert service.generate_diagnostic(home, pid) == result
        after = Counter(_data_rows(path))
        assert not before - after
        assert (
            len(
                [
                    r
                    for r in after - before
                    if r.startswith('INSERT INTO "shopping_lists"')
                ]
            )
            == 1
        )
        assert all(r.startswith('INSERT INTO "shopping_') for r in after - before)
        _withdraw(owner)
        engine.dispose()
        assert _receipt(engine, source, home, pid) == receipt
        assert service.get_diagnostic_detail(home, header.id) == result

        with pytest.raises(CurrentAdmissionUnavailable):
            service.generate_diagnostic(home, pid)
        assert Counter(_data_rows(path)) == after

        # Give the public reader valid historical evidence as well: its own
        # visibility rule continues to hide this internal V2 list.
        public = ShoppingService(
            lambda: SqlAlchemyShoppingUnitOfWork(engine),
            lambda: SqlAlchemyShoppingReadScope(
                engine, initial_admission_archive=source
            ),
            clock=lambda: now,
        )
        with pytest.raises(ShoppingNotFoundError):
            public.get_detail(home, header.id)
        assert public.list_history(home, pid) == []
        with pytest.raises(ShoppingCalculationError):
            public.get_current(home, pid)


@pytest.mark.parametrize(
    "change",
    ["absent", "archive_only", "historical_file", "edition", "exclusions", "profile"],
)
def test_new_shopping_needs_matching_current_grants_and_member_scope(
    seed, tmp_path, change
):
    path = tmp_path / "no-current-shopping.sqlite"
    original = TechnicalWeekSource(seed.archive)
    home = seed.household
    member = seed.members[0]
    with _fresh_db(path, seed) as engine:
        potato = create_food_catalogue_service(engine).get_by_code("POTATO").id
        extras = {member: frozenset({potato}), seed.members[1]: frozenset()}
        saved = _generate(engine, original, seed, extras=extras)
        pid = saved.plan.id
        receipt = _receipt(engine, original, home, pid)

        authority = original
        if change == "absent":
            authority = None
        elif change == "archive_only":
            authority = SimpleNamespace(
                restore_snapshot=original.restore_snapshot,
                restore_qualification=original.restore_qualification,
            )
            # Its history is usable, but it has no current-qualification entry.
            assert _receipt(engine, authority, home, pid) == receipt
        elif change == "historical_file":
            # The current A/2 files exist and its owner can acquire the lease.
            # The A/1 candidate, decisions and evidence have gone offline.
            path_without_a1 = tmp_path / "edition-2-only"
            path_without_a1.mkdir()
            shutil.copyfile(
                seed.archive / "edition-2.json", path_without_a1 / "edition-2.json"
            )
            authority = TechnicalWeekSource(path_without_a1, "2")
            with authority.hold_current(home, WEEK) as current:
                assert current.candidates.revision == "2"
        elif change == "edition":
            # A/2 accepts identical assignments. Old A/1 is still restorable.
            authority = TechnicalWeekSource(seed.archive, "2")
            assert _receipt(engine, authority, home, pid) == receipt
        elif change == "exclusions":
            # Keep the effective union unchanged. The source of a current
            # HouseholdMember preference nevertheless changed after planning.
            assert create_household_service(engine).replace_member_excluded_food_ids(
                home,
                member,
                expected=frozenset({seed.beef}),
                selected=frozenset({seed.beef, potato}),
            )
        elif change == "profile":
            create_household_service(engine).update_household_member(
                home, member, {"weight_kg": Decimal("81.5")}
            )
        before = _data_rows(path)
        assert not any(row.startswith('INSERT INTO "shopping_') for row in before)
        service = create_initial_week_shopping_service(
            engine, authority, clock=lambda: datetime.combine(WEEK, time(9), tzinfo=UTC)
        )
        refusal = (
            InitialAdmissionHistoryUnavailable
            if change in ("absent", "historical_file")
            else CurrentAdmissionUnavailable
        )
        with pytest.raises(refusal):
            service.generate_diagnostic(home, pid)
        assert _data_rows(path) == before
        assert _receipt(engine, original, home, pid) == receipt


def test_current_shopping_uses_its_own_locked_catalogue(seed, tmp_path):
    """A healthy copy of the archived catalogue cannot stand in for changed local facts."""
    original = TechnicalWeekSource(seed.archive)
    local_path = tmp_path / "shopping.sqlite"
    with (
        _fresh_db(local_path, seed) as local,
        _fresh_db(tmp_path / "unmodified.sqlite", seed) as other,
    ):
        plan = _generate(local, original, seed)
        with closing(sqlite3.connect(local_path)) as db:
            db.execute("DROP TRIGGER recipe_prepared_nutrition_authorities_no_update")
            changed = db.execute(
                "UPDATE recipe_prepared_nutrition_authorities SET source_document_sha256=? WHERE recipe_version_id=?",
                ("c" * 64, UUID(seed.versions[CHICKEN]).hex),
            )
            assert changed.rowcount == 1
            db.commit()
        service = DiagnosticCompositionShoppingService(
            lambda: _InitialWeekShoppingUnitOfWork(local, original),
            lambda: SqlAlchemyShoppingReadScope(
                local, initial_admission_archive=original
            ),
            initial_week_service=create_initial_composite_week_service(other, original),
        )
        before = _data_rows(local_path)
        with pytest.raises(CurrentAdmissionUnavailable):
            service.generate_diagnostic(seed.household, plan.plan.id)
        assert _data_rows(local_path) == before
