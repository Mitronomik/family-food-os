"""Build genuine Candidate A fixtures in the pinned, isolated 0045 checkout."""

import json
import os
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

import pytest

PIN = "f7c60c4cbdb582136602759978f1395da3d2718f"
SCHEMA_0045 = "0045_household_member_food_exclusions"
ROOT = Path(__file__).resolve().parents[3]


def generate(checkout: Path, output: Path) -> None:
    assert sys.version_info[:2] == (3, 12)
    assert (
        subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=checkout, text=True
        ).strip()
        == PIN
    )
    assert os.environ["AI_ENABLED"] == "false"
    sys.path[:0] = [str(checkout / "backend"), str(checkout)]

    from app.db import migration_lineage, migrations
    from app.db.config import DatabaseConfig
    from app.seed import r2c_breakfast_grain_diversity as seed

    from scripts import read_pr10_candidate_a_diff as diff_cli
    from scripts import read_pr10_candidate_a_predecessor as exporter
    from scripts import recipe_diff as diff

    for module in (migration_lineage, migrations, seed, diff_cli, exporter, diff):
        assert Path(module.__file__).resolve().is_relative_to(checkout)
    assert migrations.expected_migration_ids()[-1] == SCHEMA_0045
    path = output / "fixture.sqlite"
    seed.seed_r2c_breakfast_grain_diversity(DatabaseConfig(path=path))
    assert set(migrations.expected_migration_ids()) == migrations.current_migrations(
        DatabaseConfig(path=path)
    )
    original = path.read_bytes()
    for scope in ("disposable-test", "target-snapshot"):
        receipt = exporter.seal_report(
            exporter.readback(sqlite_path=path, target_id="synthetic", context=scope),
            PIN,
        )
        assert receipt["status"] == "PREDECESSOR_MATCH"
        assert receipt["target"]["schema_revision"] == SCHEMA_0045
        assert receipt["target"]["recorded_schema_revision"] == SCHEMA_0045
        receipt_dir = output / scope
        exporter.write_artifacts(receipt_dir, receipt)
        snapshot = (receipt_dir / "snapshot.json").read_bytes()
        review = (receipt_dir / "review.md").read_bytes()
        marker = diff.parse_json((receipt_dir / "complete.json").read_bytes())
        diff.validate_marker(snapshot, review, marker)
        parsed = diff.parse_json(snapshot)
        assert parsed["content_sha256"] == diff.fingerprint(
            diff.content_projection(parsed)
        )
        for change in (False, True):
            proposal = {
                "schema": diff.PROPOSAL_SCHEMA,
                "mode": "REVIEW_ONLY",
                "recipe_code": parsed["recipe_code"],
                "base_content_sha256": parsed["content_sha256"],
                "predecessor_version_id": parsed["predecessor"]["version"]["id"],
                "expected_old_process_sha256": diff.PROCESS_SHA256,
                "proposed_process_sha256": (
                    diff.PROPOSED_PROCESS_SHA if change else diff.PROCESS_SHA256
                ),
                "operations": [
                    {
                        "op": "REPLACE_STEP_INSTRUCTION",
                        "position": 4,
                        "expected_old_instruction": parsed["predecessor"]["steps"][3][
                            "instruction"
                        ],
                        "expected_old_step_sha256": diff.STEP4_SHA256,
                        "proposed_instruction": diff.PROPOSED_STEP,
                        "proposed_step_sha256": diff.PROPOSED_STEP_SHA,
                        "evidence_reference": diff.EVIDENCE,
                    }
                ]
                if change
                else [],
            }
            stem = f"{scope}-{'changed' if change else 'unchanged'}"
            proposal_path = output / f"{stem}.json"
            proposal_path.write_bytes(diff.canonical_bytes(proposal))
            proposal_path.chmod(0o600)
            result = diff_cli.read_diff(receipt_dir, proposal_path)
            assert result["status"] == ("CHANGES_DETECTED" if change else "NO_CHANGES")
            assert result["proposal_sha256"] == diff.fingerprint(proposal)
            diff_cli.write_artifacts(output / stem, result)
            marker = diff.parse_json((output / stem / "complete.json").read_bytes())
            assert marker == {
                "schema": diff_cli.OUTPUT_MARKER_SCHEMA,
                "files": {
                    name: diff.digest_bytes((output / stem / name).read_bytes())
                    for name in ("diff.json", "review.md")
                },
            }
        assert (receipt_dir / "snapshot.json").read_bytes() == snapshot
        assert (receipt_dir / "review.md").read_bytes() == review
    assert path.read_bytes() == original
    print(
        json.dumps(
            {
                "revision": PIN,
                "schema": SCHEMA_0045,
                "python": sys.version.split()[0],
                "dependencies": {
                    name: version(name) for name in ("SQLAlchemy", "fastapi", "pytest")
                },
                "profiles": 4,
            }
        )
    )


@pytest.fixture(scope="session")
def historical_candidate_a(tmp_path_factory):
    directory = tmp_path_factory.mktemp("historical-candidate-a")
    checkout = directory / "checkout"
    output = directory / "output"
    output.mkdir(mode=0o700)
    ref = subprocess.run(
        ["git", "cat-file", "-e", f"{PIN}^{{commit}}"], cwd=ROOT, check=False
    )
    if ref.returncode:
        pytest.fail(f"Historical Candidate A fixture requires local Git commit {PIN}")
    subprocess.run(
        ["git", "worktree", "add", "--detach", str(checkout), PIN],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    try:
        child = subprocess.run(
            [
                sys.executable,
                "-I",
                str(Path(__file__).resolve()),
                str(checkout),
                str(output),
            ],
            cwd=checkout,
            env={**os.environ, "AI_ENABLED": "false"},
            capture_output=True,
            text=True,
            check=False,
        )
        assert child.returncode == 0, (
            f"Historical Candidate A setup failed:\n{child.stderr}"
        )
        assert json.loads(child.stdout)["revision"] == PIN
        print(child.stdout.strip())
        yield output
    finally:
        subprocess.run(
            ["git", "worktree", "remove", str(checkout)],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )


if __name__ == "__main__":
    generate(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
