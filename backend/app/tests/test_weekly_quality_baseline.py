"""Reject damaged persistence evidence for an otherwise valid frozen week."""

import json
import os
from pathlib import Path

import pytest

from scripts.pr10_ff_two_process_proof import compare
from scripts.weekly_quality_baseline import measure


@pytest.fixture(scope="module")
def weekly_proof(tmp_path_factory):
    # The proof workflow has already run the two workers. Standalone pytest runs
    # reproduce the same week once, sharing only its immutable receipts.
    if directory := os.environ.get("WEEKLY_QUALITY_TEST_PROOF_DIR"):
        return Path(directory)
    directory = tmp_path_factory.mktemp("weekly-proof")
    assert compare(directory) == 0
    return directory


@pytest.mark.parametrize(
    "damage",
    [
        "missing_household",
        "missing_selections",
        "missing_serving",
        "duplicate_event",
        "duplicate_serving",
    ],
)
def test_incomplete_persisted_week_is_rejected(
    weekly_proof, tmp_path, monkeypatch, damage
):
    monkeypatch.setenv("AI_ENABLED", "false")
    receipt = json.loads((weekly_proof / "process-1.json").read_bytes())
    witness = receipt["persisted_fk_witness_v2"]
    first, second = witness["event_rows"][:2]
    if damage == "missing_household":
        witness["household_id"] = None
    elif damage == "missing_selections":
        witness["member_selection_rows"] = []
    elif damage == "missing_serving":
        first["serving_rows"][0]["serving_id"] = None
    elif damage == "duplicate_event":
        second["event_id"] = first["event_id"]
        for serving in second["serving_rows"]:
            serving["event_id"] = second["event_id"]
    else:
        second["serving_rows"][0]["serving_id"] = first["serving_rows"][0]["serving_id"]
    (tmp_path / "process-1.json").write_text(json.dumps(receipt), encoding="utf-8")
    for name in ("process-2.json", "comparison.json"):
        (tmp_path / name).write_bytes((weekly_proof / name).read_bytes())
    with pytest.raises(ValueError):
        measure(tmp_path)
