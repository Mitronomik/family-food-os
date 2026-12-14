"""SQLite entry points with synthetic class claims over isolated catalogue versions.

Only identities, catalogue facts and transactions are real in this fixture. The
test authority simulates role/form findings. It cannot certify any dish for use.
"""

import json
from dataclasses import asdict, replace
from datetime import UTC, datetime, time

import pytest
from app.domain.initial_admission_projection import assignment_rows
from app.domain.initial_admission_receipt import (
    HistoricalMaterial,
    assignment_scope_digest,
)
from app.domain.meal_compositions import rule_snapshot_digest
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.persistence.sqlalchemy_core.initial_week import (
    create_initial_week_shopping_service,
)
from app.services.culinary_lunch import PITTA_LUNCH, culinary_decision
from app.services.initial_admission_history import HistoricalQualification
from app.services.initial_composite_week import InitialSlotUnavailable
from app.services.meal_plan_contracts import MealPlanPersistenceConflictError
from app.tests import initial_week_qualification as technical
from app.tests.persistence.test_initial_week_generation import (
    WEEK,
    _fresh_db,
    _generate,
    _receipt,
)
from app.tests.persistence.test_initial_week_generation import (
    seed as seed,  # noqa: PLC0414
)
from app.tests.test_initial_admission_receipt_migration import _data_rows


def _bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


class CulinaryEpoch(technical.TechnicalEpoch):
    revoked_fact = None

    def current_culinary_evidence(self, slot, option):
        return self.material("culinary")

    def current_culinary_attestation(self, slot, pin):
        if pin.id != self.revoked_fact and pin.id in self.documents["facts"]:
            return HistoricalMaterial(
                pin.id, pin.revision, _bytes(self.documents["facts"][pin.id])
            )
        return None

    def options_for_slot(self, slot):
        decision = culinary_decision(self.material("culinary"))
        return technical._edition_options(
            slot, self.scope, self.recipes, decision.pin().reference()
        )

    def decisions_for(self, assignment, *, inputs, graph):
        grants = super().decisions_for(assignment, inputs=inputs, graph=graph)
        evidence = self.material("culinary")
        return tuple(
            replace(
                g, decision=culinary_decision(evidence).pin(), evidence=evidence.pin()
            )
            if g.axis == "ROLE_COMPATIBILITY"
            else g
            for g in grants
        )


class CulinarySource(technical.TechnicalWeekSource):
    revoked_fact = None

    def _edition(self, revision):
        epoch = CulinaryEpoch(
            json.loads((self.path / f"edition-{revision}.json").read_bytes()), revision
        )
        epoch.revoked_fact = self.revoked_fact
        return epoch

    def restore_qualification(
        self,
        household_id,
        week_start,
        policy,
        candidates,
        decision,
        context,
        assignments,
    ):
        if decision.id != PITTA_LUNCH.code:
            return super().restore_qualification(
                household_id,
                week_start,
                policy,
                candidates,
                decision,
                context,
                assignments,
            )
        epoch = self._edition(policy.revision)
        evidence = epoch.material("culinary")
        owner = culinary_decision(evidence)
        if (
            not epoch.in_scope(household_id, week_start)
            or epoch.policy != policy
            or epoch.candidates != candidates
            or not owner.matches(decision)
        ):
            return None
        inputs, graph = json.loads(context.inputs_json), json.loads(context.graph_json)
        covered = frozenset(
            assignment_scope_digest(row)
            for row in assignments
            if "ROLE_COMPATIBILITY" in epoch.axes_for(row, inputs, graph)
        )
        return HistoricalQualification(
            "ROLE_COMPATIBILITY",
            owner,
            evidence,
            covered,
            context.input_digest,
            context.result_digest,
        )


def _publish(source_dir, original, edition):
    # Preissue a full technical week independently of the generated graph.
    docs = json.loads((original / f"edition-{edition}.json").read_bytes())
    scope = docs["policy"]["scope"]
    recipes = docs["candidates"]["recipes"]
    main, side = recipes[technical.CHICKEN], recipes[technical.GOULASH]
    side["course"] = "SIDE"
    side["synthetic_batch_factors"] = ["2"]
    for row in scope["slots"].values():
        row.update(
            composed=True,
            courses=[technical.CHICKEN, technical.GOULASH],
            rule=rule_snapshot_digest(PITTA_LUNCH),
        )
        for offers in row["members"].values():
            offers.update({main["version"]: "1.000000", side["version"]: "1.000000"})
    bundle = {
        "members": {
            m: {"profile": s["profile_digest"]} for m, s in scope["subjects"].items()
        },
        "versions": {
            r["version"]: {
                "recipe_source": r["source_pin"],
                "course": r["course"],
                "form": "TOASTED_PITTA_WITH_READY_HOUMOUS"
                if r is main
                else "FRESH_LETTUCE_TOMATO_CUCUMBER_RED_PEPPER_SALAD",
            }
            for r in (main, side)
        },
    }
    docs["facts"] = {}
    for group in bundle.values():
        for subject, row in group.items():
            name = "test-fact-" + subject
            body = [PITTA_LUNCH.code, 1, subject, row.copy()]
            docs["facts"][name] = body
            row["basis"] = asdict(HistoricalMaterial(name, edition, _bytes(body)).pin())
    docs["culinary"] = bundle
    docs["evidence"].update(scope=scope, catalogue=recipes)
    epoch = CulinaryEpoch(docs, edition)
    for axis in (*technical.AXES, "STRUCTURE"):
        docs[axis]["evidence_sha256"] = epoch.material("evidence").pin().sha256
    ref = culinary_decision(epoch.material("culinary")).pin().reference()
    docs["candidates"]["initial_slot_pools_v1"] = technical._publish_slot_pools(
        scope, recipes, ref
    )
    (source_dir / f"edition-{edition}.json").write_bytes(_bytes(docs))


def test_sqlite_class_fresh_replay_conflict_shopping_and_historical_read(
    seed, tmp_path, monkeypatch
):
    monkeypatch.setattr(technical, "_rule", lambda composed: PITTA_LUNCH)
    for revision in ("1", "2"):
        _publish(tmp_path, seed.archive, revision)
    source = CulinarySource(tmp_path)
    path = tmp_path / "culinary.sqlite"
    with _fresh_db(path, seed) as engine:
        homes = create_household_service(engine)
        # Both artificial recipients get both versions; also prove that the real
        # saved exclusion overrides the class before setting up this positive case.
        with pytest.raises(MealPlanPersistenceConflictError):
            _generate(engine, source, seed)
        homes.replace_member_excluded_food_ids(
            seed.household,
            seed.members[0],
            expected=frozenset({seed.beef}),
            selected=frozenset(),
        )
        saved = _generate(engine, source, seed)
        assert _generate(engine, source, seed) == saved
        receipt = _receipt(engine, source, seed.household, saved.plan.id)
        basis = next(
            b
            for b in json.loads(receipt.payload_json)["bases"]
            if b["id"] == PITTA_LUNCH.code
        )
        assert set(basis["scope"]) == {
            assignment_scope_digest(r) for r in assignment_rows(saved)
        }
        with pytest.raises(MealPlanPersistenceConflictError):
            _generate(engine, CulinarySource(tmp_path, "2"), seed)
        shopping = create_initial_week_shopping_service(
            engine, source, clock=lambda: datetime.combine(WEEK, time(9), tzinfo=UTC)
        )
        result = shopping.generate_diagnostic(seed.household, saved.plan.id)
        assert result.shopping_list.meal_plan_id == saved.plan.id
        before = _data_rows(path)
        source.revoked_fact = "test-fact-" + seed.versions[technical.GOULASH]
        with pytest.raises(InitialSlotUnavailable) as generation:
            _generate(engine, source, seed)
        with pytest.raises(InitialSlotUnavailable) as purchase:
            shopping.generate_diagnostic(seed.household, saved.plan.id)
        for error in (generation.value, purchase.value):
            assert (error.day, error.position) == (WEEK, 1)
            assert error.reasons == ("CULINARY_EVIDENCE_UNAVAILABLE",)
            assert str(error) == (
                f"{WEEK:%d.%m.%Y}, приём пищи №1. "
                "Не удалось подтвердить применимость кулинарного правила."
            )
        assert _receipt(engine, source, seed.household, saved.plan.id) == receipt
        assert _data_rows(path) == before
