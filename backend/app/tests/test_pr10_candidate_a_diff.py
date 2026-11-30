"""Offline comparison of an actual disposable exported predecessor."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
from app.db.config import DatabaseConfig
from app.seed.r2c_breakfast_grain_diversity import seed_r2c_breakfast_grain_diversity

from scripts import read_pr10_candidate_a_diff as cli
from scripts import read_pr10_candidate_a_predecessor as exporter
from scripts.recipe_diff import (
    EVIDENCE,
    PROCESS_SHA256,
    PROPOSAL_SCHEMA,
    PROPOSED_PROCESS_SHA,
    PROPOSED_STEP,
    PROPOSED_STEP_SHA,
    STEP4_SHA256,
    DiffBlocked,
    compare_candidate_a,
    compare_ordered_instructions,
    content_projection,
    fingerprint,
    parse_json,
    validate_marker,
)


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    directory = tmp_path_factory.mktemp("diff-pilot")
    database = directory / "fixture.sqlite"
    seed_r2c_breakfast_grain_diversity(DatabaseConfig(path=database))
    original = database.read_bytes()
    receipt = exporter.seal_report(
        exporter.readback(
            sqlite_path=database, target_id="synthetic", context="disposable-test"
        ),
        "a" * 40,
    )
    assert receipt["status"] == "PREDECESSOR_MATCH"
    folder = directory / "receipt"
    exporter.write_artifacts(folder, receipt)
    assert database.read_bytes() == original
    return folder


@pytest.fixture
def report(exported):
    return parse_json((exported / "snapshot.json").read_bytes())


def proposal(report, *, change=True):
    return {
        "schema": PROPOSAL_SCHEMA,
        "mode": "REVIEW_ONLY",
        "recipe_code": report["recipe_code"],
        "base_content_sha256": report["content_sha256"],
        "predecessor_version_id": report["predecessor"]["version"]["id"],
        "expected_old_process_sha256": PROCESS_SHA256,
        "proposed_process_sha256": PROPOSED_PROCESS_SHA if change else PROCESS_SHA256,
        "operations": [
            {
                "op": "REPLACE_STEP_INSTRUCTION",
                "position": 4,
                "expected_old_instruction": report["predecessor"]["steps"][3][
                    "instruction"
                ],
                "expected_old_step_sha256": STEP4_SHA256,
                "proposed_instruction": PROPOSED_STEP,
                "proposed_step_sha256": PROPOSED_STEP_SHA,
                "evidence_reference": EVIDENCE,
            }
        ]
        if change
        else [],
    }


def reseal(report):
    report["content_sha256"] = fingerprint(content_projection(report))


def test_exact_diff_and_no_inferred_authority(report):
    original = copy.deepcopy(report)
    p = proposal(report)
    result = compare_candidate_a(report, p)
    assert result["status"] == "CHANGES_DETECTED"
    assert result["changes"] == [
        {
            "path": "steps/4/instruction",
            "position": 4,
            "before": report["predecessor"]["steps"][3]["instruction"],
            "after": PROPOSED_STEP,
            "before_sha256": STEP4_SHA256,
            "after_sha256": PROPOSED_STEP_SHA,
        }
    ]
    assert result["base_process_sha256"] == PROCESS_SHA256
    assert result["proposed_process_sha256"] == PROPOSED_PROCESS_SHA
    assert result["unchanged_step_positions"] == [1, 2, 3]
    assert result["unchanged_proposal_groups"] == [
        "equipment",
        "ingredients",
        "source_reference",
    ]
    assert result["technology_equivalence"] == "NOT_ASSESSED"
    assert result["publication_gate"] == "NO_GO_TO_CORRECTION_PUBLICATION"
    assert set(result["review_decisions"].values()) == {"NOT_PROVIDED"}
    assert result["predecessor_nutrition_only"]["available"] == {"ENERGY_KCAL": "187.3"}
    assert len(result["predecessor_nutrition_only"]["unknown"]) == 53
    assert report == original


def test_no_changes_and_byte_exact_whitespace(report):
    result = compare_candidate_a(report, proposal(report, change=False))
    assert result["status"] == "NO_CHANGES"
    assert result["changes"] == []
    assert result["unchanged_step_positions"] == [1, 2, 3, 4]
    assert (
        compare_ordered_instructions(["а б"], ["а  б"])[0]["before_sha256"]
        != compare_ordered_instructions(["а б"], ["а  б"])[0]["after_sha256"]
    )


def test_stable_fingerprint_and_context_separation(report):
    p = proposal(report)
    first = compare_candidate_a(report, p)
    report["target"]["observed_at"] = "2026-11-30T00:00:00+00:00"
    report["target"]["operator_declared_context"] = "target-snapshot"
    report["receipt_scope"] = "OPERATOR_DECLARED_TARGET_SNAPSHOT"
    report["tool"]["operator_declared_source_revision"] = "b" * 40
    second = compare_candidate_a(report, p)
    assert first["comparison_sha256"] == second["comparison_sha256"]
    assert first["receipt_scope"] == "DISPOSABLE_TEST"
    assert second["receipt_scope"] == "OPERATOR_DECLARED_TARGET_SNAPSHOT"


@pytest.mark.parametrize("change", [True, False])
def test_review_artifacts_distinguish_receipt_scope(report, tmp_path, change):
    p = proposal(report, change=change)
    synthetic = compare_candidate_a(report, p)
    report["target"]["operator_declared_context"] = "target-snapshot"
    report["receipt_scope"] = "OPERATOR_DECLARED_TARGET_SNAPSHOT"
    target = compare_candidate_a(report, p)
    assert synthetic["comparison_sha256"] == target["comparison_sha256"]
    for result, label, absent in (
        (synthetic, "Синтетический тестовый снимок.", "Целевой снимок"),
        (
            target,
            "Целевой снимок по заявлению оператора;",
            "Синтетический тестовый снимок.",
        ),
    ):
        output = tmp_path / result["receipt_scope"]
        cli.write_artifacts(output, result)
        markdown = (output / "review.md").read_text(encoding="utf-8")
        assert f"Контекст снимка: `{result['receipt_scope']}`." in markdown
        assert label in markdown
        assert absent not in markdown
        assert result["comparison_sha256"] in markdown
        marker = json.loads((output / "complete.json").read_bytes())
        assert marker["files"]["review.md"] == cli.digest_bytes(
            (output / "review.md").read_bytes()
        )
    assert "происхождение файла независимо не подтверждено." in (
        tmp_path / target["receipt_scope"] / "review.md"
    ).read_text(encoding="utf-8")


def test_blocked_review_does_not_claim_receipt_scope():
    markdown = cli._markdown(cli.blocked("INPUT_INVALID_OR_UNAVAILABLE"))
    assert "Контекст снимка: не подтверждён." in markdown
    assert "OPERATOR_DECLARED_TARGET_SNAPSHOT" not in markdown
    assert "DISPOSABLE_TEST" not in markdown


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("schema", "unknown"),
        ("recipe_code", "wrong"),
        ("base_content_sha256", "0" * 64),
        ("predecessor_version_id", "wrong"),
        ("expected_old_process_sha256", "0" * 64),
        ("proposed_process_sha256", "0" * 64),
        ("mode", "PUBLISH"),
    ],
)
def test_wrong_proposal_binding(report, key, value):
    p = proposal(report)
    p[key] = value
    with pytest.raises(DiffBlocked):
        compare_candidate_a(report, p)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("op", "REPLACE_QUANTITY"),
        ("position", 1),
        ("position", True),
        ("expected_old_instruction", "wrong"),
        ("expected_old_step_sha256", "0" * 64),
        ("proposed_instruction", PROPOSED_STEP + " "),
        ("proposed_step_sha256", "0" * 64),
        ("evidence_reference", "private-path"),
    ],
)
def test_unsupported_operation(report, key, value):
    p = proposal(report)
    p["operations"][0][key] = value
    with pytest.raises(DiffBlocked):
        compare_candidate_a(report, p)


def test_duplicate_and_extra_operations(report):
    p = proposal(report)
    p["operations"].append(copy.deepcopy(p["operations"][0]))
    with pytest.raises(DiffBlocked):
        compare_candidate_a(report, p)
    p = proposal(report)
    p["operations"][0]["quantity"] = "0"
    with pytest.raises(DiffBlocked):
        compare_candidate_a(report, p)


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("recipe", "is_active"), False),
        (("predecessor", "version", "version_number"), 2),
        (("predecessor", "version", "rights_basis"), "wrong"),
        (("predecessor", "ingredients", 0, "quantity"), "38.0000001"),
        (("predecessor", "ingredients", 0, "unit"), "ml"),
        (("predecessor", "ingredients", 0, "position"), 2),
        (("predecessor", "steps", 0, "sha256"), "0" * 64),
        (("predecessor", "steps", 0, "instruction"), "wrong"),
        (("predecessor", "process_sha256"), "0" * 64),
        (("prepared", "authority", "source_id"), "wrong"),
        (("prepared", "authority", "value_sha256"), "0" * 64),
        (("prepared", "available", "CALCIUM"), "0"),
        (("prepared", "available", "ENERGY_KCAL"), "0"),
        (("prepared", "unknown"), []),
    ],
)
def test_resealed_inconsistent_receipt_is_blocked(report, path, value):
    current = report
    for part in path[:-1]:
        current = current[part]
    current[path[-1]] = value
    reseal(report)
    with pytest.raises(DiffBlocked):
        compare_candidate_a(report, proposal(report))


@pytest.mark.parametrize("raw", [b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":1.1}', b"{"])
def test_invalid_json(raw):
    with pytest.raises(DiffBlocked):
        parse_json(raw)


def test_invalid_content_seal_and_scope(report):
    report["content_sha256"] = "0" * 64
    with pytest.raises(DiffBlocked, match="CONTENT_DIGEST_MISMATCH"):
        compare_candidate_a(report, proposal(report))
    reseal(report)
    report["receipt_scope"] = "OPERATOR_DECLARED_TARGET_SNAPSHOT"
    with pytest.raises(DiffBlocked, match="RECEIPT_SCOPE_MISMATCH"):
        compare_candidate_a(report, proposal(report))


def run_cli(folder, proposed, output):
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "scripts.read_pr10_candidate_a_diff",
            "--receipt-dir",
            str(folder),
            "--proposal",
            str(proposed),
            "--output-dir",
            str(output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_artifacts_and_nonmutation(exported, report, tmp_path):
    proposed = tmp_path / "proposal.json"
    proposed.write_text(
        json.dumps(proposal(report), ensure_ascii=False), encoding="utf-8"
    )
    before = {p.name: p.read_bytes() for p in exported.iterdir()}
    proposal_bytes = proposed.read_bytes()
    output = tmp_path / "output"
    result = run_cli(exported, proposed, output)
    assert result.returncode == 0, result.stderr + result.stdout
    diff = json.loads(result.stdout)
    assert diff["status"] == "CHANGES_DETECTED"
    assert str(tmp_path) not in result.stdout + result.stderr
    assert (output / "diff.json").read_text(encoding="utf-8") == result.stdout
    marker = json.loads((output / "complete.json").read_bytes())
    assert marker["schema"] == cli.OUTPUT_MARKER_SCHEMA
    assert marker["files"] == {
        name: cli.digest_bytes((output / name).read_bytes())
        for name in ("diff.json", "review.md")
    }
    assert {p.name: p.read_bytes() for p in exported.iterdir()} == before
    assert proposed.read_bytes() == proposal_bytes
    saved = {p.name: p.read_bytes() for p in output.iterdir()}
    for invalid in (output, exported / "out", proposed):
        result = run_cli(exported, proposed, invalid)
        assert result.returncode == 2
        assert json.loads(result.stdout)["status"] == "BLOCKED"
    assert {p.name: p.read_bytes() for p in output.iterdir()} == saved


def test_marker_mismatch_and_missing_input(exported, report, tmp_path):
    snapshot = (exported / "snapshot.json").read_bytes()
    markdown = (exported / "review.md").read_bytes()
    marker = parse_json((exported / "complete.json").read_bytes())
    with pytest.raises(DiffBlocked):
        validate_marker(snapshot, markdown + b"bad", marker)
    marker["files"]["unexpected"] = "0" * 64
    with pytest.raises(DiffBlocked):
        validate_marker(snapshot, markdown, marker)
    missing = tmp_path / "missing-private.json"
    result = run_cli(exported, missing, tmp_path / "blocked")
    assert result.returncode == 2
    assert str(missing) not in result.stdout + result.stderr
    assert json.loads(result.stdout)["comparison_sha256"] is None


def test_partial_artifacts_never_complete(report, tmp_path, monkeypatch):
    writer = cli._write_private

    def fail(path: Path, raw: bytes):
        if path.name == "review.md":
            raise OSError("private test")
        writer(path, raw)

    monkeypatch.setattr(cli, "_write_private", fail)
    output = tmp_path / "partial"
    with pytest.raises(OSError):
        cli.write_artifacts(output, compare_candidate_a(report, proposal(report)))
    assert not (output / "complete.json").exists()
