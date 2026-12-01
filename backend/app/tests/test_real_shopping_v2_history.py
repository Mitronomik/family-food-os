"""Real-source Shopping snapshots retain atomicity and history across MealPlan revisions."""

import sqlite3

import pytest
from app.db.config import DatabaseConfig
from app.domain.planner import PlannerSuccess
from app.domain.shopping_calculation import ShoppingCalculationError
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.seed.dc4_a3_russian_step_corrections import (
    seed_dc4_a3_russian_step_corrections,
)
from app.services.shopping_contracts import (
    ShoppingNotFoundError,
    ShoppingPersistenceConflictError,
)
from app.tests.persistence.test_shopping_composition_v1b import NOW, _internal
from app.tests.persistence.test_shopping_persistence import _service

from scripts.core_integration_recovery import _setup, commit_draft, database_snapshot


def test_real_shopping_retry_and_history_across_revisions(tmp_path):
    config = DatabaseConfig(path=tmp_path / "shopping-history.sqlite")
    seed_dc4_a3_russian_step_corrections(config)
    engine = create_sqlite_engine(config)
    try:
        setup = _setup(engine)
        home = setup.home.id
        anchor_id = setup.anchored.plan.id
        composed_id = setup.draft.plan.id
        public = _service(engine, NOW)
        legacy = public.generate(home, anchor_id)
        current = public.get_current(home, anchor_id)
        assert current.detail == legacy and not current.stale
        assert legacy.shopping_list.engine_version == "shopping-v1a"

        commit_draft(engine, setup.draft, {m.id: frozenset() for m in setup.members})
        internal = _internal(engine)
        # Fail only after the new header and at least one of its items exist.
        with sqlite3.connect(config.path) as db:
            db.execute("""
                CREATE TRIGGER reject_second_item BEFORE INSERT ON shopping_list_items
                WHEN NEW.ordinal = 2 AND EXISTS (
                    SELECT 1 FROM shopping_list_items
                    WHERE shopping_list_id = NEW.shopping_list_id AND ordinal = 1
                )
                BEGIN SELECT RAISE(ABORT, 'injected second item failure'); END
            """)
        before_fault = database_snapshot(config.path)
        with pytest.raises(ShoppingPersistenceConflictError) as fault:
            internal.generate_diagnostic(home, composed_id)
        assert "injected second item failure" in str(fault.value.__cause__)
        assert database_snapshot(config.path) == before_fault

        with sqlite3.connect(config.path) as db:
            db.execute("DROP TRIGGER reject_second_item")
        saved = internal.generate_diagnostic(home, composed_id)
        assert saved.shopping_list.engine_version == "shopping-v1b-composition"
        assert saved.shopping_list.meal_plan_id == composed_id
        assert len(saved.items) >= 2
        after_retry = database_snapshot(config.path)
        assert internal.generate_diagnostic(home, composed_id) == saved
        assert database_snapshot(config.path) == after_retry

        result, successor = setup.planner.generate_authoritative(setup.command)
        assert isinstance(result, PlannerSuccess)
        assert successor is not None
        assert successor.plan.supersedes_plan_id == composed_id
        engine.dispose()
        historical = database_snapshot(config.path)
        with pytest.raises(
            ShoppingCalculationError, match="текущая диагностическая ревизия"
        ):
            internal.generate_diagnostic(home, composed_id)
        assert internal.get_diagnostic_detail(home, saved.shopping_list.id) == saved
        stale = public.get_current(home, anchor_id)
        assert stale.stale and stale.reason == "PLAN_REVISION_CHANGED"
        assert stale.detail == legacy
        assert public.get_detail(home, legacy.shopping_list.id) == legacy
        assert public.list_history(home, anchor_id) == [legacy]
        assert public.list_history(home, composed_id) == []
        with pytest.raises(ShoppingNotFoundError):
            public.get_detail(home, saved.shopping_list.id)
        assert database_snapshot(config.path) == historical
    finally:
        engine.dispose()
