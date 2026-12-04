"""Public runner monitor probes unchanged archives and stages a changed release locally."""

import hashlib
import json
from dataclasses import replace
from urllib.error import URLError

import pytest
from app.tests.test_usda_release_discovery import Reply, Transport, _error
from app.tests.test_usda_release_updates import FIRST_DATE, archive, release

from scripts import monitor_usda_releases as monitor
from scripts import update_usda_releases as updates
from scripts import usda_monitor_checkpoint as checkpoint
from scripts import usda_release_discovery as discovery


def _index(monkeypatch, foundation=None):
    records = {kind: updates._anchor(kind)[0] for kind in ("foundation", "sr_legacy")}
    if foundation is not None:
        records["foundation"] = foundation
    monkeypatch.setattr(monitor, "latest_releases", lambda: records)
    return records


def _probe(monkeypatch, *replies):
    network = Transport(replies)
    monkeypatch.setattr(discovery, "build_opener", lambda handler: network)
    return network


def test_known_replicas_and_omitted_old_notice_skip_archive_bodies(
    monkeypatch, tmp_path
):
    known = updates._anchor("foundation")[0]
    records = _index(
        monkeypatch, replace(known, correction=None, label="October 2026 (CSV)")
    )

    # A conditional 200 from a replica that does not honor the request must have the verified tag and length.
    class HeaderOnly(Reply):
        def read(self, *args):
            raise AssertionError("known archive body read")

    sr = HeaderOnly(b"", {"ETag": '"65398c05-5cb0e0"', "Content-Length": "6074592"})
    network = _probe(monkeypatch, _error(304, '"6aff073c-403cd3"'), sr)
    reports = monitor.monitor(tmp_path)
    assert sr.closed and list(tmp_path.iterdir()) == []
    assert [r.full_url for r in network.requests] == [r.url for r in records.values()]
    assert (
        network.requests[1].get_header("If-none-match")
        == '"65398aeb-5cb0e0", "65398c05-5cb0e0"'
    )
    assert all(r["status"] == "MATCHING_HTTP_METADATA" for r in reports.values())
    assert reports["foundation"]["listing_changed"] is True
    assert reports["sr_legacy"]["listing_changed"] is False


def test_changed_release_is_fetched_and_staged_even_when_other_dataset_is_unavailable(
    monkeypatch, tmp_path
):
    proposed = release()
    _index(monkeypatch, proposed)
    _probe(monkeypatch, URLError("unavailable"))
    candidate = archive(FIRST_DATE, add_observations=True)
    fetched = []

    def fetch(record, *, etag=None):
        fetched.append(record)
        return candidate, '"new-archive"'

    monkeypatch.setattr(monitor, "read_release", fetch)
    reports = monitor.monitor(tmp_path)
    result = reports["foundation"]
    assert fetched == [proposed]
    assert result["status"] == "STAGED" and result["stage_status"] == "INITIAL"
    assert result["archive_sha256"] == hashlib.sha256(candidate).hexdigest()
    assert result["counts"]["observations"]["added"] >= 1
    assert (
        tmp_path / "foundation" / "snapshots" / (result["snapshot_sha256"] + ".json")
    ).is_file()
    assert reports["sr_legacy"]["status"] == "FAILED"
    assert not (tmp_path / "sr_legacy").exists()


def test_unannounced_bytes_under_accepted_name_fail_without_replacing_evidence(
    monkeypatch, tmp_path
):
    listed = _index(monkeypatch)
    network = _probe(
        monkeypatch,
        Reply(b"changed without publisher notice", {"ETag": '"other"'}),
        _error(304),
    )

    def unexpected_retry(record, *, etag=None):
        raise AssertionError(
            "staging fetched a second, possibly different representation"
        )

    monkeypatch.setattr(updates, "read_release", unexpected_retry)
    result = monitor.monitor(tmp_path)
    assert [r.full_url for r in network.requests] == [r.url for r in listed.values()]
    assert "исправлении" in result["foundation"]["detail"]
    assert result["foundation"]["status"] == "FAILED"
    assert result["sr_legacy"]["status"] == "MATCHING_HTTP_METADATA"
    assert not (tmp_path / "foundation" / "current.json").exists()


def test_missing_latest_listing_cannot_turn_into_success(monkeypatch, tmp_path):
    sr = updates._anchor("sr_legacy")[0]

    def partial():
        raise monitor.ReleaseDiscoveryError("missing foundation", {"sr_legacy": sr})

    monkeypatch.setattr(monitor, "latest_releases", partial)
    _probe(monkeypatch, _error(304))
    result = monitor.monitor(tmp_path)
    assert result["foundation"]["status"] == "FAILED"
    assert result["sr_legacy"]["status"] == "MATCHING_HTTP_METADATA"


def test_weekly_artifact_retains_previous_truth_on_two_clean_runners(
    monkeypatch, tmp_path
):
    a = release()
    b = release("2027-10-28")
    records = checkpoint.anchors()
    sr = records["sr_legacy"]
    _index(monkeypatch, a)
    _probe(monkeypatch, URLError("temporary SR failure"))
    first_bytes = archive(a.edition)
    monkeypatch.setattr(monitor, "read_release", lambda r: (first_bytes, '"a1"'))
    first = monitor.monitor(tmp_path / "runner-1", records)
    assert first["foundation"]["status"] == "STAGED" and records["sr_legacy"] == sr
    path = tmp_path / "run1" / "checkpoint.json"
    checkpoint.save(path, "123-1", records)
    assert path.stat().st_size < 8192
    old = checkpoint.restore(path, "123-1")
    changed = archive(a.edition, potassium="180")
    _probe(monkeypatch, Reply(changed, {"ETag": '"a2"'}), _error(304))
    second = monitor.monitor(tmp_path / "runner-2", old)
    assert second["foundation"]["status"] == "FAILED"
    assert second["sr_legacy"]["status"] == "MATCHING_HTTP_METADATA"
    assert old == records and not (tmp_path / "runner-2").exists()
    second_path = tmp_path / "run2" / "checkpoint.json"
    checkpoint.save(second_path, "456-1", old)
    recovered = checkpoint.restore(second_path, "456-1")
    _index(monkeypatch, b)
    next_bytes = archive(b.edition, potassium="180")
    monkeypatch.setattr(monitor, "read_release", lambda r: (next_bytes, '"b"'))
    _probe(monkeypatch, _error(304))
    third = monitor.monitor(tmp_path / "runner-3", recovered)
    assert third["foundation"]["status"] == "STAGED"
    assert recovered["foundation"].sha256 == hashlib.sha256(next_bytes).hexdigest()


def test_expired_wrong_origin_and_damaged_checkpoint_cannot_bootstrap(tmp_path):
    path = tmp_path / "checkpoint.json"
    with pytest.raises(FileNotFoundError):
        checkpoint.restore(path, "123-1")
    checkpoint.save(path, "123-1", checkpoint.anchors())
    with pytest.raises(ValueError):
        checkpoint.restore(path, "123-2")
    obj = json.loads(path.read_bytes())
    del obj["datasets"]["foundation"]
    path.write_text(json.dumps(obj))
    with pytest.raises(ValueError):
        checkpoint.restore(path, "123-1")


def test_predecessor_requires_contiguous_history_of_the_same_main_workflow():
    repo = "Mitronomik/family-food-os"
    main = {
        "run_number": 1,
        "id": 123,
        "run_attempt": 2,
        "event": "schedule",
        "head_branch": "main",
        "status": "completed",
        "head_repository": {"full_name": repo},
    }
    skipped = {**main, "run_number": 2, "head_branch": "feature-only", "id": 456}

    def select(*args):
        return checkpoint.predecessor(
            *args, has_checkpoint=lambda repo, run, attempt: True
        )

    assert select([], 1, 123, 1, repo) is None
    assert select([main, skipped], 3, 789, 1, repo) == (123, 2)
    assert select([main], 1, 123, 3, repo) == (123, 2)
    with pytest.raises(ValueError, match="Разрыв"):
        select([main], 3, 789, 1, repo)
    with pytest.raises(ValueError, match="более новый"):
        select([main, {**skipped, "head_branch": "main"}], 1, 123, 3, repo)


def test_transient_restore_failure_reuses_last_published_run_not_anchor(monkeypatch):
    repo = "Mitronomik/family-food-os"
    runs = [
        {
            "run_number": n,
            "id": n * 100,
            "run_attempt": 1,
            "event": "schedule",
            "head_branch": "main",
            "head_repository": {"full_name": repo},
            "status": "completed",
        }
        for n in (1, 2)
    ]

    def gh(endpoint):
        if endpoint.endswith("/artifacts?name=usda-public-checkpoint-100-1"):
            return {
                "total_count": 1,
                "artifacts": [
                    {
                        "name": "usda-public-checkpoint-100-1",
                        "expired": False,
                        "size_in_bytes": 400,
                    }
                ],
            }
        if endpoint.endswith("/jobs"):
            return {
                "total_count": 1,
                "jobs": [
                    {
                        "steps": [
                            {
                                "name": "Retain the last verified edition of each dataset",
                                "conclusion": "skipped",
                            }
                        ]
                    }
                ],
            }
        return {"total_count": 0, "artifacts": []}

    monkeypatch.setattr(checkpoint, "_gh", gh)
    assert checkpoint.predecessor(runs, 3, 300, 1, repo) == (100, 1)
    assert checkpoint.predecessor(runs, 2, 200, 2, repo) == (100, 1)

    def lost(endpoint):
        if endpoint.endswith("/jobs"):
            return {
                "total_count": 1,
                "jobs": [
                    {
                        "steps": [
                            {
                                "name": "Retain the last verified edition of each dataset",
                                "conclusion": "success",
                            }
                        ]
                    }
                ],
            }
        return {"total_count": 0, "artifacts": []}

    monkeypatch.setattr(checkpoint, "_gh", lost)
    with pytest.raises(ValueError, match="Нет ожидаемого"):
        checkpoint.predecessor(runs, 3, 300, 1, repo)


@pytest.mark.parametrize(
    ("field", "length", "valid"),
    [
        ("label", 256, True),
        ("label", 257, False),
        ("correction", 512, True),
        ("correction", 513, False),
    ],
)
def test_candidate_text_roundtrips_or_rejects_only_its_dataset(
    monkeypatch, tmp_path, field, length, valid
):
    candidate = replace(release(), **{field: "x" * length})
    _index(monkeypatch, candidate)
    _probe(monkeypatch, _error(304))
    payload = archive(candidate.edition)
    monkeypatch.setattr(monitor, "read_release", lambda r: (payload, '"new"'))
    records = checkpoint.anchors()
    old = records["foundation"]
    result = monitor.monitor(tmp_path / "stage", records)
    assert result["foundation"]["status"] == ("STAGED" if valid else "FAILED")
    assert result["sr_legacy"]["status"] == "MATCHING_HTTP_METADATA"
    if valid:
        assert getattr(records["foundation"].release, field) == "x" * length
    else:
        assert records["foundation"] == old
        assert not (tmp_path / "stage" / "foundation" / "current.json").exists()
    path = tmp_path / "retained" / "checkpoint.json"
    checkpoint.save(path, "123-1", records)
    assert checkpoint.restore(path, "123-1") == records


def test_per_dataset_encoded_budget_and_shared_writer_reader_validation(tmp_path):
    records = checkpoint.anchors()
    tag = '"' + chr(92) * 250 + '"'
    for kind, old in records.items():
        wide = replace(old.release, label="🟢" * 256, correction="🟢" * 512)
        records[kind] = replace(old, release=wide, etags=(tag,))
    path = tmp_path / "checkpoint.json"
    checkpoint.save(path, "123-1", records)
    assert 7500 < path.stat().st_size <= 8192
    assert checkpoint.restore(path, "123-1") == records
    before = path.read_bytes()
    oversized = replace(records["foundation"], etags=(tag, '"' + chr(92) * 249 + '"'))
    with pytest.raises(ValueError, match="размер записи"):
        checkpoint.save(path, "123-1", {**records, "foundation": oversized})
    assert path.read_bytes() == before
    obj = json.loads(before)
    obj["datasets"]["foundation"]["etags"] = list(oversized.etags)
    obj["datasets"]["sr_legacy"]["release"]["label"] = "April 2018 (CSV)"
    path.write_text(json.dumps(obj, ensure_ascii=False))
    assert path.stat().st_size < 8192
    with pytest.raises(ValueError, match="размер записи"):
        checkpoint.restore(path, "123-1")


def test_control_character_in_source_notice_rejects_only_the_candidate(
    monkeypatch, tmp_path
):
    records = checkpoint.anchors()
    before = records.copy()
    _index(monkeypatch, replace(release(), correction="notice\u0001"))
    network = _probe(monkeypatch, _error(304))
    reports = monitor.monitor(tmp_path, records)
    assert reports["foundation"]["status"] == "FAILED"
    assert reports["sr_legacy"]["status"] == "MATCHING_HTTP_METADATA"
    assert records == before
    assert [r.full_url for r in network.requests] == [before["sr_legacy"].release.url]
