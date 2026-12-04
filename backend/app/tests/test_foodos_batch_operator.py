"""Public scientific fixtures through the batch operator and the existing composition services."""

import json
import shutil
from dataclasses import replace
from decimal import Decimal
from io import StringIO
from uuid import UUID, uuid4

import pytest
from app.domain.food_composition import (
    CompositionKind,
    CompositionNode,
    CompositionUnavailableError,
    FoodCompositionVersion,
    MassState,
)
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_composition_scope import (
    SqlAlchemyCompositionUnitOfWork,
)
from app.services.food_composition import ApplicabilityAwareCompositionCalculator
from app.tests.test_foodos_v7_publication import artifact, catalogue, seed  # noqa: F401

from scripts.foodos_batch_bundle import HeldProfile, build_batch_bundle
from scripts.foodos_publication_bundle import REGISTRY_V2, build_bundle
from scripts.foodos_publication_source import resolve_profile_source
from scripts.publish_foodos_catalogue import process_catalogue
from scripts.verify_foodos_catalogue import check_history


@pytest.fixture
def record(artifact):  # noqa: F811
    original = resolve_profile_source(artifact)
    old = build_bundle(original)
    science = {
        **original,
        "card": {
            "fdc_id": original["fdc_id"],
            "item_id": original["item_id"],
            "release_id": original["release_id"],
            "source_url": original["source_url"],
            "composition_basis": original["composition_basis"],
        },
        "source_issue": None,
        "mass_state": "RAW",
        "mass_evidence": "synthetic measured raw portion",
        "source_data_type": "Foundation",
        "ndb": None,
        "edition": "2026-10-29",
        "unknown_fields": {},
        "field_exceptions": {},
        "numeric_observations": 5,
        "numeric_outcomes": {"ACCEPTED": 5},
        "cohort_minerals": 0,
    }
    return science, old.ingredient


class FixtureIdentity:
    def __init__(self, spec):
        self.spec = spec

    def possible_name_match(self, semantic_key, stored_name):
        return self.spec.canonical_name == stored_name

    def resolve(self, science):
        return self.spec, self.spec.canonical_code, None


def test_bundle_preserves_measured_form_original_unit_and_unknown(record):
    science, spec = record
    # Fabricated public row exercises only the already-corroborated UG spelling.
    micro = {**science["fields"]["POTASSIUM"], "source_unit": "UG", "unit": "µg"}
    fields = {**science["fields"], "VITAMIN_K_PHYLLOQUINONE": micro}
    result = build_batch_bundle(
        {**science, "fields": fields}, spec, spec.canonical_code
    )
    assert result.atomic_composition.input_state is MassState.RAW
    assert result.profile.fiber_g is None
    evidence = next(
        row
        for row in json.loads(result.vector.observations_json)
        if row["source_unit"] == "UG"
    )
    assert evidence["unit"] == "µg"
    assert evidence["semantic_key"] == spec.canonical_code
    assert evidence["mass_evidence"] == science["mass_evidence"]
    assert evidence["primary_lexeme"] == micro["primary_lexeme"]
    with pytest.raises(HeldProfile, match="UNPROVEN_ATOMIC_MASS_STATE"):
        build_batch_bundle({**science, "mass_state": None}, spec, spec.canonical_code)


def test_partial_profile_requires_independent_source_evidence(record):
    science, spec = record
    fields = dict(science["fields"])
    del fields["FAT_TOTAL"]
    science = {**science, "fields": fields}
    with pytest.raises(HeldProfile, match="UNRESOLVED_PROFILE_FIELD"):
        build_batch_bundle(science, spec, spec.canonical_code)
    proof = {
        "state": "missing",
        "source_literal": None,
        "method_reference": None,
        "source_locator": "fixture/complete-source-scan",
    }
    result = build_batch_bundle(
        {**science, "unknown_fields": {"FAT_TOTAL": proof}}, spec, spec.canonical_code
    )
    bad = {**fields["PROTEIN"], "primary_lexeme": "101", "amount": "101"}
    with pytest.raises(HeldProfile, match="LEGACY_PROJECTION_OUT_OF_RANGE"):
        build_batch_bundle(
            {**science, "fields": {**fields, "PROTEIN": bad}}, spec, spec.canonical_code
        )
    assert result.profile.fat_g is None
    assert any(
        o.source_field == "fat_g" and o.source_locator == proof["source_locator"]
        for o in result.profile.observations
    )
    assert "FAT_TOTAL" not in {v.nutrient_code for v in result.vector.values}


def test_committed_unit_readback_then_replay_and_mass_guard(
    record,
    catalogue,  # noqa: F811
    seed,  # noqa: F811
    tmp_path,
):
    science, spec = record
    writer = create_sqlite_engine(catalogue)
    reader = create_sqlite_engine(catalogue)
    try:
        # A held neighbouring record cannot stop publication of a valid independent unit.
        data = [{**science, "mass_state": None}, science]
        identities = FixtureIdentity(spec)
        first = process_catalogue(data, identities, writer=writer, reader=reader)
        assert first["profile_exceptions"] == {"UNPROVEN_ATOMIC_MASS_STATE": 1}
        assert first["counts"]["new_profiles"] == 1
        assert sum(first["new_values_by_nutrient"].values()) == 5
        second = process_catalogue(data, identities, writer=writer, reader=reader)
        old, new = first["receipts"][0], second["receipts"][0]
        assert old == {**new, "outcome": "CREATED"} and new["outcome"] == "REPLAY"

        assert (
            check_history(seed, catalogue.path, first, second)["replayed_receipts"] == 1
        )
        untouched = tmp_path / "untouched.sqlite"
        shutil.copyfile(seed, untouched)
        with pytest.raises(ValueError, match="профилю целевой БД"):
            check_history(seed, untouched, first, second)

        with SqlAlchemyCompositionUnitOfWork(writer) as scope:
            leaf = scope.compositions.get(UUID(old["composition_version_id"]))
            correct = CompositionNode(uuid4(), 0, leaf.id, Decimal(50), MassState.RAW)
            root = FoodCompositionVersion(
                uuid4(),
                leaf.food_ingredient_id,
                2,
                CompositionKind.COMPOSITE,
                MassState.INPUT,
                leaf.provenance,
                nodes=(correct,),
            )
            scope.compositions.add_versions((root,))
            calculator = ApplicabilityAwareCompositionCalculator(
                scope.compositions, scope.nutrient_vectors, scope.nutrient_registry
            )
            result = calculator.calculate(
                root.id, registry_version=REGISTRY_V2, nutrient_codes=("POTASSIUM",)
            )
            assert result.output_mass_g == Decimal(50) and result.nutrients[
                0
            ].amount == Decimal("84.8")
            wrong = replace(
                root,
                id=uuid4(),
                version=3,
                nodes=(replace(correct, id=uuid4(), mass_state=MassState.COOKED),),
            )
            with pytest.raises(CompositionUnavailableError) as error:
                scope.compositions.add_versions((wrong,))
            assert error.value.issue_code == "NODE_MASS_STATE_MISMATCH"
    finally:
        reader.dispose()
        writer.dispose()


def test_detailed_decisions_reconcile_to_each_source_row(record):
    science, spec = record
    reason = "METHOD_OUTSIDE_SCOPE"
    decisions = [
        {
            "source_row_id": str(i),
            "source_nutrient_id": i,
            "reason": "ACCEPTED",
            "multiplicity": 1,
        }
        for i in range(5)
    ]
    decisions.append(
        {
            "source_row_id": "unresolved",
            "source_nutrient_id": 1008,
            "reason": reason,
            "multiplicity": 2,
        }
    )
    row = {
        **science,
        "numeric_observations": 7,
        "numeric_outcomes": {"ACCEPTED": 5, reason: 2},
        "observation_decisions": decisions,
    }
    trace = StringIO()
    result = process_catalogue((row,), FixtureIdentity(spec), observation_trace=trace)
    evidence = json.loads("{" + trace.getvalue() + "}")
    assert evidence[str(science["card"]["fdc_id"])] == decisions
    assert (
        result["classifications"][str(science["card"]["fdc_id"])]["profile"]
        == "CANDIDATE"
    )
    with pytest.raises(RuntimeError, match="Построчные решения"):
        process_catalogue(
            ({**row, "numeric_outcomes": {"ACCEPTED": 7}},),
            FixtureIdentity(spec),
            observation_trace=StringIO(),
        )
