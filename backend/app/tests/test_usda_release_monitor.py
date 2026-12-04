"""Public runner monitor probes unchanged archives and stages a changed release locally."""

import hashlib
from dataclasses import replace
from urllib.error import URLError

from app.tests.test_usda_release_discovery import Reply, Transport, _error
from app.tests.test_usda_release_updates import FIRST_DATE, archive, release

from scripts import monitor_usda_releases as monitor
from scripts import update_usda_releases as updates


def _index(monkeypatch, foundation=None):
    records = {kind: updates._anchor(kind)[0] for kind in ("foundation", "sr_legacy")}
    if foundation is not None:
        records["foundation"] = foundation
    monkeypatch.setattr(monitor, "latest_releases", lambda: records)
    return records


def _probe(monkeypatch, *replies):
    network = Transport(replies)
    monkeypatch.setattr(monitor, "build_opener", lambda handler: network)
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

    monkeypatch.setattr(updates, "read_release", fetch)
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
    _probe(
        monkeypatch,
        Reply(b"", {"ETag": '"other"', "Content-Length": "4209875"}),
        _error(304),
    )
    fetched = []

    def fetch(record, *, etag=None):
        fetched.append(record)
        return b"changed without publisher notice", '"other"'

    monkeypatch.setattr(updates, "read_release", fetch)
    result = monitor.monitor(tmp_path)
    assert fetched == [listed["foundation"]]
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
