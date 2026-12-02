"""Historical replay of a hand-seeded technical week on disposable databases."""

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from uuid import UUID

import pytest
from app.db.config import DatabaseConfig
from app.domain.initial_admission_projection import assignment_rows, semantic_projection
from app.domain.initial_admission_receipt import (
    assignment_scope_digest,
    make_initial_receipt,
)
from app.domain.meal_compositions import MealCourseKind, rule_snapshot_digest
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.meal_plan_repositories import (
    SqlAlchemyMealPlanRepository,
)
from app.persistence.sqlalchemy_core.meal_plan_tables import (
    meal_plan_initial_admission_receipts_table,
)
from app.persistence.sqlalchemy_core.meal_plan_uow import (
    SqlAlchemyMealPlanReadScope,
)
from app.persistence.sqlalchemy_core.reference_methodology_uow import (
    SqlAlchemyReferenceMethodologyUnitOfWork,
)
from app.services.initial_admission_history import (
    HistoricalMaterial,
    HistoricalPin,
    HistoricalQualification,
    InitialAdmissionHistoryInvalid,
    InitialAdmissionHistoryUnavailable,
    verify_historical_admission,
)
from app.tests.persistence.test_meal_plan_composition_persistence import (
    _compose,
    _setup,
)
from app.tests.persistence.test_meal_plan_reference_methodology_repository import (
    _detail,
    _reference,
)
from sqlalchemy import insert


def _bytes(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def _pin(material):
    return HistoricalPin(
        material.id, material.revision, hashlib.sha256(material.content).hexdigest()
    )


class TechnicalArchive:
    """Immutable test editions, independent of stored receipts and the database."""

    def __init__(self, path):
        self.data = json.loads(Path(path).read_bytes())

    def material(self, name):
        row = self.data["documents"][name]
        return HistoricalMaterial(name, row["edition"], _bytes(row["content"]))

    def restore_snapshot(self, household, week, kind, pin, context):
        if (
            str(household) != self.data["household"]
            or week.isoformat() != self.data["week"]
            or json.loads(context.inputs_json)["planner_version"] != "technical-v1"
            or json.loads(context.inputs_json)["config_version"] != self.data["config"]
            or pin.id != kind
        ):
            return None
        return self.material(kind) if kind in self.data["documents"] else None

    def restore_qualification(
        self, household, week, policy, candidates, decision, context, assignments
    ):
        if (
            str(household) != self.data["household"]
            or week.isoformat() != self.data["week"]
        ):
            return None
        if policy != _pin(self.material("policy")) or candidates != _pin(
            self.material("candidates")
        ):
            return None
        if decision.id not in self.data["documents"]:
            return None
        grant = self.material(decision.id)
        record = json.loads(grant.content)
        evidence = self.material(record["evidence"])
        inputs = json.loads(context.inputs_json)
        graph = json.loads(context.graph_json)
        subjects = {m["member_id"]: m for m in inputs["members"]}
        slots = {(s["day"], s["event_position"]): s for s in graph["events"]}
        allowed = {
            assignment_scope_digest(row)
            for row in assignments
            if row["source_kind"] in record["kinds"]
            and row["recipe_version_id"] in record["recipes"]
            and slots[row["day"], row["event_position"]]["role"] == "LUNCH"
            and (
                record["axis"] != "STRUCTURE"
                or slots[row["day"], row["event_position"]]["rule_snapshot_sha256"]
                in record["structures"]
            )
            and not set(
                subjects[row["member_id"]]["stored"]
                + subjects[row["member_id"]]["additional"]
            ).intersection(record["foods"][row["recipe_version_id"]])
        }
        return HistoricalQualification(
            record["axis"],
            grant,
            evidence,
            frozenset(allowed),
            context.input_digest,
            context.result_digest,
        )


def _technical_graph(tmp_path):
    config, engine, home, people, prior, recipes, selections = _setup(
        tmp_path, members=2
    )
    successor = _compose(prior, people, recipes, selections)
    pins = []
    with SqlAlchemyReferenceMethodologyUnitOfWork(engine) as scope:
        for person in people:
            reference = _reference(home, person)
            scope.selections.add(reference)
            pattern = next(
                s for s in selections.values() if s.selection.member_id == person.id
            )
            pin = _detail(home, person, pattern, reference).reference_methodology_pins[
                0
            ]
            pins.append(replace(pin, plan_id=successor.plan.id))
        scope.commit()
    delta = timedelta(days=7)
    detail = replace(
        successor,
        plan=replace(
            successor.plan,
            week_start=prior.plan.week_start + delta,
            revision_number=1,
            supersedes_plan_id=None,
        ),
        events=tuple(
            replace(e, local_date=e.local_date + delta) for e in successor.events
        ),
        reference_methodology_pins=tuple(sorted(pins, key=lambda pin: pin.member_id)),
    )
    return config, engine, detail


def _evidence(path, detail, edition, config):
    rows = assignment_rows(detail)
    recipes = sorted({row["recipe_version_id"] for row in rows})
    with closing(sqlite3.connect(config.path)) as db:
        foods_by_recipe = {
            recipe: [
                str(UUID(row[0]))
                for row in db.execute(
                    "SELECT food_ingredient_id FROM food_recipe_ingredients WHERE recipe_version_id=? ORDER BY position",
                    (UUID(recipe).hex,),
                )
            ]
            for recipe in recipes
        }
    assert all(foods_by_recipe.values())
    documents = {
        "policy": {
            "edition": edition,
            "content": {
                "algorithm": "technical-v1",
                "config": detail.plan.config_version,
            },
        },
        "candidates": {
            "edition": "1",
            "content": {"recipes": recipes, "ordering": "uuid", "tie": "first"},
        },
        "evidence": {
            "edition": edition,
            "content": {"technical_fixture_edition": edition, "recipes": recipes},
        },
    }
    axes = (
        "COMPOSITION",
        "ROLE_COMPATIBILITY",
        "TECHNOLOGY",
        "PORTION",
        "NUTRITION",
        "STRUCTURE",
    )
    for axis in axes:
        kinds = (
            ["COOK_COMPOSITION"]
            if axis == "STRUCTURE"
            else ["COOK_RECIPE", "COOK_COMPOSITION"]
        )
        documents[axis] = {
            "edition": edition,
            "content": {
                "axis": axis,
                "structures": [
                    rule_snapshot_digest(c.rule) for c in detail.compositions
                ],
                "foods": foods_by_recipe,
                "evidence": "evidence",
                "kinds": kinds,
                "recipes": recipes,
            },
        }
    path.write_bytes(
        _bytes(
            {
                "household": str(detail.plan.household_id),
                "week": detail.plan.week_start.isoformat(),
                "config": detail.plan.config_version,
                "documents": documents,
            }
        )
    )
    archive = TechnicalArchive(path)
    methodologies = {
        p.member_id: p.reference_methodology_selection_id
        for p in detail.reference_methodology_pins
    }
    members = [
        {
            "member_id": str(p.member_id),
            "selection_id": str(p.selection_id),
            "methodology_id": str(methodologies[p.member_id]),
            "stored": [],
            "additional": [],
            "targets": [
                {"code": "ENERGY", "unit": "kcal", "period": "DAY", "value": None}
            ],
        }
        for p in detail.member_selections
    ]
    inputs = {
        "planner_version": "technical-v1",
        "config_version": detail.plan.config_version,
        "canonical_version": 1,
        "household_id": str(detail.plan.household_id),
        "week_start": detail.plan.week_start.isoformat(),
        "members": members,
        "candidates": asdict(_pin(archive.material("candidates"))),
        "policy": asdict(_pin(archive.material("policy"))),
    }
    bindings = []
    scopes = {axis: [] for axis in axes}
    for row in rows:
        binding = {
            key: value
            for key, value in row.items()
            if key not in {"recipe_version_id", "portion"}
        }
        required = axes if row["source_kind"] == "COOK_COMPOSITION" else axes[:-1]
        binding["bases"] = [{"id": axis, "revision": edition} for axis in required]
        bindings.append(binding)
        for axis in required:
            scopes[axis].append(assignment_scope_digest(row))
    bases = [
        {
            **asdict(_pin(archive.material(axis))),
            "axis": axis,
            "evidence": asdict(_pin(archive.material("evidence"))),
            "scope": scopes[axis],
        }
        for axis in axes
    ]
    return make_initial_receipt(detail, inputs=inputs, bases=bases, bindings=bindings)


def _load(config, home, plan_id, archive):
    engine = create_sqlite_engine(config)
    try:
        with SqlAlchemyMealPlanReadScope(
            engine, initial_admission_archive=archive
        ) as scope:
            return scope.plans.get_detail(home, plan_id)
    finally:
        engine.dispose()


def test_restore_historical_admission_in_another_process(tmp_path, monkeypatch):
    from app.services.backup import backup_sqlite_database

    from launcher.restore.contracts import RestoreOutcome
    from launcher.restore.engine import execute_restore
    from launcher.tests.restore_fixtures import (
        make_workspace,
        request_for,
        stub_services,
    )

    config, engine, detail = _technical_graph(tmp_path)
    path = tmp_path / "synthetic-archive.json"
    receipt = _evidence(path, detail, "1", config)
    alternative = _evidence(tmp_path / "second-edition.json", detail, "2", config)
    assert receipt.result_digest == alternative.result_digest
    assert receipt.payload_sha256 != alternative.payload_sha256
    try:
        with engine.begin() as connection:
            # Physical test fixture for the reader, separate from the primary writer.
            SqlAlchemyMealPlanRepository(connection)._insert_detail(detail)
            connection.execute(
                insert(meal_plan_initial_admission_receipts_table).values(
                    plan_id=detail.plan.id,
                    payload_json=receipt.payload_json,
                    payload_sha256=receipt.payload_sha256,
                )
            )
    finally:
        engine.dispose()

    source = TechnicalArchive(path)
    args = (config, detail.plan.household_id, detail.plan.id)
    stored = _load(*args, source)
    assert stored.plan == detail.plan and set(stored.servings) == set(detail.servings)
    assert semantic_projection(stored) == semantic_projection(detail)
    # No current qualification source is wired into the Shopping writer.
    from app.tests.persistence.test_shopping_composition_v1b import _internal

    shopping_engine = create_sqlite_engine(config)
    try:
        with pytest.raises(InitialAdmissionHistoryUnavailable):
            _internal(shopping_engine).generate_diagnostic(
                detail.plan.household_id, detail.plan.id
            )
    finally:
        shopping_engine.dispose()
    with pytest.raises(InitialAdmissionHistoryUnavailable):
        _load(*args, None)
    with pytest.raises(InitialAdmissionHistoryInvalid):
        _load(*args, TechnicalArchive(tmp_path / "second-edition.json"))

    backup = backup_sqlite_database(config.path, tmp_path / "backups").backup_path
    workspace = make_workspace(monkeypatch, tmp_path / "isolated-restore")
    context = workspace.context()
    try:
        restore = execute_restore(
            request_for(backup),
            context,
            services=stub_services(workspace.database_path),
        )
    finally:
        context.release()
    assert restore.outcome is RestoreOutcome.COMPLETED
    restored = DatabaseConfig(workspace.database_path)
    assert _load(restored, detail.plan.household_id, detail.plan.id, source) == stored
    root = Path(__file__).resolve().parents[4]
    subprocess.run(
        [
            sys.executable,
            "-m",
            "app.tests.persistence.test_initial_admission_history",
            str(restored.path),
            str(detail.plan.household_id),
            str(detail.plan.id),
            str(path),
        ],
        check=True,
        cwd=root,
        env={
            **os.environ,
            "PYTHONPATH": os.pathsep.join((str(root / "backend"), str(root))),
        },
    )

    # Even authentic source bytes can apply to a narrower set of recipients.
    class NarrowScope(TechnicalArchive):
        def restore_qualification(
            self, household, week, policy, candidates, decision, context, assignments
        ):
            grant = super().restore_qualification(
                household, week, policy, candidates, decision, context, assignments
            )
            if grant is not None and grant.axis == "PORTION":
                eligible = sorted(grant.applicable_assignments)
                assert len(eligible) > 1
                return replace(grant, applicable_assignments=frozenset(eligible[1:]))
            return grant

    with pytest.raises(InitialAdmissionHistoryInvalid):
        _load(*args, NarrowScope(path))
    del source.data["documents"]["PORTION"]
    with pytest.raises(InitialAdmissionHistoryUnavailable):
        _load(*args, source)
    source = TechnicalArchive(path)
    source.data["documents"]["evidence"]["content"]["technical_fixture_edition"] = (
        "other"
    )
    with pytest.raises(InitialAdmissionHistoryInvalid):
        _load(*args, source)


@pytest.mark.parametrize("difference", ["stored", "additional", "course"])
def test_historical_scope_depends_on_actual_structure_and_member_inputs(
    tmp_path, difference
):
    config, engine, detail = _technical_graph(tmp_path)
    engine.dispose()
    path = tmp_path / "source.json"
    initial = _evidence(path, detail, "1", config)
    archive = TechnicalArchive(path)
    verify_historical_admission(detail, initial, archive)
    body = json.loads(initial.payload_json)
    if difference == "course":
        (comp,) = detail.compositions
        requirements = tuple(
            replace(r, kind=MealCourseKind.SIDE)
            if r.kind is MealCourseKind.DESSERT
            else r
            for r in comp.rule.requirements
        )
        parts = tuple(
            replace(c, course=MealCourseKind.SIDE)
            if c.course is MealCourseKind.DESSERT
            else c
            for c in comp.components
        )
        changed = replace(
            comp, rule=replace(comp.rule, requirements=requirements), components=parts
        )
        detail = replace(detail, compositions=(changed,))
    else:
        facts = archive.data["documents"]["COMPOSITION"]["content"]["foods"]
        body["inputs"]["members"][0][difference] = next(iter(facts.values()))
    candidate = make_initial_receipt(
        detail, inputs=body["inputs"], bases=body["bases"], bindings=body["bindings"]
    )
    with pytest.raises(InitialAdmissionHistoryInvalid):
        verify_historical_admission(detail, candidate, archive)


if __name__ == "__main__":
    database, household, plan, archive_path = sys.argv[1:]
    result = _load(
        DatabaseConfig(Path(database)),
        UUID(household),
        UUID(plan),
        TechnicalArchive(archive_path),
    )
    assert result is not None and result.plan.id == UUID(plan) and result.compositions
