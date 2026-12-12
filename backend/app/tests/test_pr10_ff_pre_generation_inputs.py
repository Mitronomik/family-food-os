"""PR10-FF pre-run materialization; no Planner selection or self-approved pin."""

import json
from copy import deepcopy
from decimal import Decimal
from pathlib import Path

import pytest

from scripts import pr10_ff_pre_generation_inputs as inputs


def test_materialization_is_pre_generation_and_caller_pin_is_required(
    tmp_path, monkeypatch
):
    from app.domain import planner as domain_planner
    from app.services import planner as planner_module

    def forbidden(*args, **kwargs):
        pytest.fail("real Planner week generation is forbidden before A/B review")

    monkeypatch.setattr(
        planner_module.PlannerService, "generate_authoritative", forbidden
    )
    monkeypatch.setattr(domain_planner, "generate_week", forbidden)
    destination = tmp_path / "proposals"
    result = inputs.materialize_pre_generation(destination)
    assert result["planner_generation_performed"] == "NO"
    fixed = (
        Path(__file__).resolve().parents[3]
        / "docs/family-food/evidence/pr10-ff-forward-input-v1"
    )
    for filename in ("publication-A-PROPOSED.json", "planner-B-PROPOSED.json"):
        assert (destination / filename).read_bytes() == (fixed / filename).read_bytes()
    a = json.loads((destination / "publication-A-PROPOSED.json").read_text())
    b = json.loads((destination / "planner-B-PROPOSED.json").read_text())
    assert len(a["publications"]) == 58
    assert len(a["stages"]) == 12
    assert len(b["members"]) == 3
    assert len(b["candidate_inputs"]) == len(b["candidate_admissions"]) == 51
    assert sum(len(row["opportunities"]) for row in b["members"]) == 42
    assert b["pantry"] == b["history"] == b["fixed_events"] == []
    evidence = inputs.validate_externally_pinned_proposals(
        destination,
        expected_a_sha256=result["publication_A_sha256_OBSERVED_NOT_PIN"],
        expected_b_sha256=result["planner_B_sha256_OBSERVED_NOT_PIN"],
        expected_source_commit=inputs.SOURCE_COMMIT,
        expected_stage_membership=a["stages"],
    )
    assert evidence["candidate_count"] == 51
    assert evidence["no_Planner_generation"] is True

    with pytest.raises(inputs.PreflightNoGo, match="external A/B raw SHA"):
        inputs.validate_externally_pinned_proposals(
            destination,
            expected_a_sha256="f" * 64,
            expected_b_sha256=result["planner_B_sha256_OBSERVED_NOT_PIN"],
            expected_source_commit=inputs.SOURCE_COMMIT,
            expected_stage_membership=a["stages"],
        )
    with pytest.raises(inputs.PreflightNoGo, match="output directory must be empty"):
        inputs.materialize_pre_generation(destination)
    with pytest.raises(inputs.PreflightNoGo, match="source commit differs"):
        inputs.materialize_pre_generation(
            tmp_path / "wrong-revision",
            expected_base="0" * 40,
        )


def test_no_unreviewed_profile_or_version_key_is_accepted(tmp_path):
    a, profiles = inputs.build_source_proposal()
    assert list(profiles) == [1, 2, 3]
    assert len(a["publications"]) == 58
    assert sum(len(v) for v in a["stages"].values()) == 58
    assert (
        len([item for item in a["approved_ids"] if item["kind"] == "HOUSEHOLD_MEMBER"])
        == 3
    )
    with pytest.raises(inputs.PreflightNoGo, match="ordinal"):
        inputs._member_profile(4)
    with pytest.raises(inputs.PreflightNoGo, match="nonfinite"):
        inputs._decimal(__import__("decimal").Decimal("NaN"))


@pytest.fixture(scope="module")
def grounded_proposals(tmp_path_factory):
    """Build once from approved source, not a fabricated candidate week."""
    destination = tmp_path_factory.mktemp("pr10_ff_source") / "proposals"
    results = inputs.materialize_pre_generation(destination)
    a = json.loads((destination / "publication-A-PROPOSED.json").read_bytes())
    b = json.loads((destination / "planner-B-PROPOSED.json").read_bytes())
    provider = inputs.load_pinned_publication_manifest(
        destination / "publication-A-PROPOSED.json",
        expected_sha256=results["publication_A_sha256_OBSERVED_NOT_PIN"],
        expected_source_commit=inputs.SOURCE_COMMIT,
        expected_stage_membership=a["stages"],
        correction_path=inputs.dc4.CORRECTIONS_PATH,
        expected_correction_sha256=inputs.CORRECTION_SHA256,
        expected_correction_blob_sha1=inputs.CORRECTION_GIT_BLOB,
    )
    source_candidate_truth, source_admission_truth = (
        inputs._independent_candidate_truth(provider)
    )
    assert b["candidate_inputs"] == source_candidate_truth
    assert b["candidate_admissions"] == source_admission_truth
    return destination, results, a, b, (source_candidate_truth, source_admission_truth)


def _verify_changed_b(tmp_path, source, changed_b):
    """Simulate a new matching *self-supplied* B SHA; semantics must still fail."""
    _, _, a, _, _ = source
    directory = tmp_path / "bad-b"
    directory.mkdir()
    a_bytes = inputs.canonical_bytes(a)
    b_bytes = inputs.canonical_bytes(changed_b)
    (directory / "publication-A-PROPOSED.json").write_bytes(a_bytes)
    (directory / "planner-B-PROPOSED.json").write_bytes(b_bytes)
    return inputs.validate_externally_pinned_proposals(
        directory,
        expected_a_sha256=inputs.sha(a_bytes),
        expected_b_sha256=inputs.sha(b_bytes),
        expected_source_commit=inputs.SOURCE_COMMIT,
        expected_stage_membership=a["stages"],
    )


def test_exact_planner_boundary_compatibility_keeps_original_source_pin(monkeypatch):
    """The 2026-10-30 frozen pin is never replaced by a mutable HEAD digest."""
    path = "backend/app/services/planner.py"
    frozen = "1dde67b026b3c2cab99622482979f3e1fe2d0751"
    boundary = "269fa7f21679024c944ded49d74bc8f8b94ffc74"
    assert inputs.PINNED_SOURCE_BLOBS[path] == frozen
    assert inputs.COMPATIBLE_PLANNER_INPUT_BOUNDARY_BLOBS == {
        (path, frozen): frozenset(
            {
                boundary,
                "c6a59ba3d6dd5eca0ddf02eb05999eebdc4c23dd",
                "33f8ceccd45c7135e1b9932af32727da744b998b",
            }
        ),
        (
            "backend/app/services/recipe_nutrition_v2.py",
            "239f487b6d0af47a0b5ee79ea7e7c969069be267",
        ): frozenset(
            {
                "7d754da44852e673c147b002a088fbd397e58f45",
                "83010336d879257eb504310a06b9e25c8f65fa93",
                "cc6ab616af631ab367c5b23477e765d55316bca7",
                "101902cc900d2b736dd72fd1a50648d87f6a181b",
                "7295fd637d70ef1e80892728597e4c4e6363f8f3",
            }
        ),
        (
            "backend/app/persistence/sqlalchemy_core/recipe_nutrition_v2.py",
            "f851a6c4dac9882e6fced28b8f69df73dba2573c",
        ): frozenset(
            {
                "321ac12d23e774d9a8608b726b87b20d0ebd85c7",
                "11411de63824f1cc900cd66fd25d5d0ff936f79f",
            }
        ),
        # #369 preserves the historical v1 publication receipt after a successor.
        (
            "backend/app/seed/r1f_prepared_output.py",
            "ad984ba43b73f5abb1e9ec1721ae5c3af4aac5f8",
        ): frozenset({"c93b231db417a2701aa8ab1a8f1ba6fc86fb7006"}),
        (
            "backend/app/seed/r3d_final_dc3_batch.py",
            "c07e9c99c058c21f5f950b6e228b688e274742db",
        ): frozenset({"3fc99f81f6e17b55b4213933330fac0c3aee2cab"}),
    }
    # Check the *real current* blob with full non-optional source coverage.
    inputs._assert_source_integrity()

    # Even if an attacker re-pins the frozen source, the compatibility exception
    # must not authorize a new blob or bypass the existing negative test.
    monkeypatch.setattr(
        inputs,
        "PINNED_SOURCE_BLOBS",
        {**inputs.PINNED_SOURCE_BLOBS, path: "0" * 40},
    )
    with pytest.raises(inputs.PreflightNoGo, match="source Git blob drift"):
        inputs._assert_source_integrity()


def test_git_blob_integrity_fails_closed_on_changed_source(monkeypatch):
    expected_path = "backend/app/services/planner.py"
    original_sha = inputs.PINNED_SOURCE_BLOBS[expected_path]
    monkeypatch.setattr(
        inputs,
        "PINNED_SOURCE_BLOBS",
        {expected_path: "0" * 40},
    )
    with pytest.raises(inputs.PreflightNoGo, match="source Git blob drift"):
        inputs._assert_source_integrity()
    assert len(original_sha) == 40


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ("planner_config", "PlannerConfig values"),
        ("week_end", "week_end differs"),
        ("candidate_order", "candidate order/source"),
        ("nutrition", "candidate order/source"),
        ("admission", "candidate admission semantics"),
        ("roles", "accepted member pattern"),
        ("shares", "accepted member pattern"),
        ("hidden_pantry", "hidden Pantry"),
        ("hidden_history", "hidden Pantry"),
        ("source_version", "candidate order/source"),
        ("rights", "candidate order/source"),
        ("energy_target", "reference-energy"),
    ],
)
def test_semantic_mutation_is_rejected_even_with_matching_new_sha(
    tmp_path, grounded_proposals, mutation, message, monkeypatch
):
    _, _, _, accepted, source_truth = grounded_proposals
    # One independently re-read SQLite nutrition/source snapshot is sufficient
    # for adversarial comparisons. The production validator still calls the
    # real independent read; only repeated negative tests reuse that witness.
    monkeypatch.setattr(
        inputs,
        "_independent_candidate_truth",
        lambda _provider: deepcopy(source_truth),
    )
    b = deepcopy(accepted)
    if mutation == "planner_config":
        b["planner_config"]["repetition_weight"] = "0"
    elif mutation == "week_end":
        b["week_end"] = "2026-11-09"
    elif mutation == "candidate_order":
        b["candidate_inputs"][0], b["candidate_inputs"][1] = (
            b["candidate_inputs"][1],
            b["candidate_inputs"][0],
        )
    elif mutation == "nutrition":
        b["candidate_inputs"][0]["kcal_per_base_serving"] = "999999"
    elif mutation == "admission":
        b["candidate_admissions"][0]["exact_energy_ready"] = False
    elif mutation == "roles":
        b["members"][0]["opportunities"][0]["role"] = "DINNER"
    elif mutation == "shares":
        b["members"][0]["opportunities"][0]["energy_share"] = "0.5"
    elif mutation == "hidden_pantry":
        b["pantry"] = ["HIDDEN_FOOD"]
    elif mutation == "hidden_history":
        b["history"] = ["HIDDEN_PLAN"]
    elif mutation == "source_version":
        b["candidate_inputs"][0]["source_version"] = "UNREVIEWED"
    elif mutation == "rights":
        b["candidate_inputs"][0]["rights_basis"] = "UNREVIEWED NEW RIGHTS"
    elif mutation == "energy_target":
        b["members"][0]["reference_energy_kcal"] = "50000"
    with pytest.raises(inputs.PreflightNoGo, match=message):
        _verify_changed_b(tmp_path, grounded_proposals, b)


def test_mutated_source_manifest_with_self_pinned_new_a_sha_fails(
    tmp_path, grounded_proposals
):
    _, _, approved_a, approved_b, _ = grounded_proposals
    a = deepcopy(approved_a)
    a["publications"][0]["seed_projection"]["source_name"] = "FABRICATED"
    directory = tmp_path / "bad-a"
    directory.mkdir()
    raw_a = inputs.canonical_bytes(a)
    b = deepcopy(approved_b)
    b["publication_manifest_sha256"] = inputs.sha(raw_a)
    raw_b = inputs.canonical_bytes(b)
    (directory / "publication-A-PROPOSED.json").write_bytes(raw_a)
    (directory / "planner-B-PROPOSED.json").write_bytes(raw_b)
    with pytest.raises((inputs.PreflightNoGo, ValueError)):
        inputs.validate_externally_pinned_proposals(
            directory,
            expected_a_sha256=inputs.sha(raw_a),
            expected_b_sha256=inputs.sha(raw_b),
            expected_source_commit=inputs.SOURCE_COMMIT,
            expected_stage_membership=a["stages"],
        )


def test_semantic_decimal_truth_rejects_nonfinite():
    with pytest.raises(inputs.PreflightNoGo, match="nonfinite"):
        inputs._decimal(Decimal("Infinity"))


def test_recipe_diagnostic_allowance_rejects_another_normal_reader_blob(monkeypatch):
    recipe = "backend/app/services/recipe_nutrition_v2.py"
    assert (
        inputs.PINNED_SOURCE_BLOBS[recipe] == "239f487b6d0af47a0b5ee79ea7e7c969069be267"
    )
    original = Path.read_bytes

    def changed(path):
        raw = original(path)
        if path.as_posix().endswith(recipe):
            return raw + b"\n# a different source tree"
        return raw

    monkeypatch.setattr(Path, "read_bytes", changed)
    with pytest.raises(inputs.PreflightNoGo, match="source Git blob drift"):
        inputs._assert_source_integrity()


@pytest.mark.parametrize(
    "path_suffix",
    [
        "backend/app/seed/r1f_prepared_output.py",
        "backend/app/seed/r3d_final_dc3_batch.py",
        "backend/app/persistence/sqlalchemy_core/recipe_nutrition_v2.py",
    ],
)
def test_mr_source_drift_has_no_compatibility_allowance(monkeypatch, path_suffix):
    original = Path.read_bytes

    def changed(path):
        content = original(path)
        return content + b"\n" if path.as_posix().endswith(path_suffix) else content

    monkeypatch.setattr(Path, "read_bytes", changed)
    with pytest.raises(inputs.PreflightNoGo, match="source Git blob drift"):
        inputs._assert_source_integrity()


def test_school_reader_combination_rejects_partial_historical_revert(monkeypatch):
    restored = "backend/app/seed/r3a_school2022_main_batch.py"
    source_blob = inputs._source_blob

    def mixed_source(root, relative):
        if relative == restored:
            return inputs.PINNED_SOURCE_BLOBS[restored]
        return source_blob(root, relative)

    monkeypatch.setattr(inputs, "_source_blob", mixed_source)
    with pytest.raises(inputs.PreflightNoGo, match="source Git blob drift"):
        inputs._assert_source_integrity()


def test_original_source_tree_does_not_depend_on_school_reader_helpers(monkeypatch):
    def original_source(root, relative):
        return inputs.PINNED_SOURCE_BLOBS[relative]

    monkeypatch.setattr(inputs, "_source_blob", original_source)
    inputs._assert_source_integrity()


@pytest.mark.parametrize("relative", sorted(inputs.SCHOOL2022_LEGACY_DEPENDENCIES))
def test_school_reader_rejects_changed_dependency(monkeypatch, relative):
    read_bytes = Path.read_bytes

    def changed(path):
        content = read_bytes(path)
        return content + b"\n" if path.as_posix().endswith(relative) else content

    monkeypatch.setattr(Path, "read_bytes", changed)
    with pytest.raises(
        inputs.PreflightNoGo, match=f"source Git blob drift: {relative}"
    ):
        inputs._assert_source_integrity()


def test_school_v2_combination_rejects_partial_persistence_revert(monkeypatch):
    restored = "backend/app/persistence/sqlalchemy_core/recipe_nutrition_v2.py"
    source_blob = inputs._source_blob

    def mixed_source(root, relative):
        if relative == restored:
            return inputs.PINNED_SOURCE_BLOBS[restored]
        return source_blob(root, relative)

    monkeypatch.setattr(inputs, "_source_blob", mixed_source)
    with pytest.raises(inputs.PreflightNoGo, match="source Git blob drift"):
        inputs._assert_source_integrity()


def test_school_legacy_combination_remains_accepted(monkeypatch):
    def legacy_source(root, relative):
        if relative in inputs.SCHOOL2022_LEGACY_READERS:
            return inputs.SCHOOL2022_LEGACY_READERS[relative][1]
        if relative in inputs.SCHOOL2022_LEGACY_DEPENDENCIES:
            return inputs.SCHOOL2022_LEGACY_DEPENDENCIES[relative]
        return inputs.PINNED_SOURCE_BLOBS[relative]

    monkeypatch.setattr(inputs, "_source_blob", legacy_source)
    inputs._assert_source_integrity()


def test_school_v2_rejects_changed_policy_dependency(monkeypatch):
    relative = "backend/app/services/school2022_corpus_prepared.py"
    source_blob = inputs._source_blob

    def changed(root, path):
        if path == relative:
            return "0" * 40
        return source_blob(root, path)

    monkeypatch.setattr(inputs, "_source_blob", changed)
    with pytest.raises(
        inputs.PreflightNoGo, match=f"source Git blob drift: {relative}"
    ):
        inputs._assert_source_integrity()
