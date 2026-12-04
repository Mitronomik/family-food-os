"""Offline publication of successive official-CSV snapshots into the local update cache."""

import csv
import hashlib
import io
import json
from datetime import date
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pytest

from scripts import update_usda_releases as updates
from scripts.usda_release_discovery import Release

FDC_ID = "2346406"
POTASSIUM = f"{FDC_ID}:1092:28912105"
FAT = f"{FDC_ID}:1004:99000002"
PROTEIN = f"{FDC_ID}:1003:99000003"
FIRST_DATE = "2027-04-29"
SECOND_DATE = "2027-10-28"


def release(edition=FIRST_DATE, *, notice=None):
    filename = f"FoodData_Central_foundation_food_csv_{edition}.zip"
    label = date.fromisoformat(edition).strftime("%B %Y") + " (CSV)"
    return Release(
        kind="foundation",
        edition=edition,
        url=f"https://fdc.nal.usda.gov/fdc-datasets/{filename}",
        label=label,
        correction=notice,
    )


def archive(
    edition,
    *,
    potassium="169.6",
    add_observations=False,
    food_name="Cucumber, with peel, raw",
):
    """Build four real CSV members; row identifiers 9900000x belong only to this fixture."""

    def nutrient(row_id, component, amount, derivation):
        return (
            row_id,
            FDC_ID,
            component,
            amount,
            "8",
            derivation,
            "",
            "",
            "",
            "",
            "2022",
        )

    source_rows = [nutrient("28912105", "1092", potassium, "1")]
    if add_observations:
        source_rows.extend(
            [
                nutrient("99000002", "1004", "0.1775", "1"),
                nutrient("99000003", "1003", "0.625", "999"),
            ]
        )
    tables = {
        "food.csv": [
            [
                "fdc_id",
                "data_type",
                "description",
                "food_category_id",
                "publication_date",
            ],
            (FDC_ID, "foundation_food", food_name, "11", "2022-10-28"),
        ],
        "foundation_food.csv": [
            ("fdc_id", "NDB_number", "footnote"),
            (FDC_ID, "11205", ""),
        ],
        "nutrient.csv": [
            ["id", "name", "unit_name", "nutrient_nbr", "rank"],
            ("1092", "Potassium, K", "MG", "306", "5700.0"),
            ("1004", "Total lipid (fat)", "G", "204", "800.0"),
            ("1003", "Protein", "G", "203", "600.0"),
        ],
        "food_nutrient.csv": [
            [
                "id",
                "fdc_id",
                "nutrient_id",
                "amount",
                "data_points",
                "derivation_id",
                "min",
                "max",
                "median",
                "footnote",
                "min_year_acquired",
            ],
            *source_rows,
        ],
    }
    data = io.BytesIO()
    with ZipFile(data, "w") as stream:
        for name, rows in tables.items():
            body = io.StringIO(newline="")
            csv.writer(body, lineterminator="\n").writerows(rows)
            member = ZipInfo(f"FoodData_Central_foundation_food_csv_{edition}/{name}")
            stream.writestr(
                member, body.getvalue().encode(), compress_type=ZIP_DEFLATED
            )
    return data.getvalue()


class Publisher:
    """Replace only the remote byte transport. The cache and release parser stay real."""

    def __init__(self):
        self.payload = None
        self.etag = None
        self.calls = []

    def read(self, record, *, etag=None):
        self.calls.append((record, etag))
        return self.payload, self.etag

    def serve(self, data, etag):
        self.payload = data
        self.etag = etag


@pytest.fixture
def publisher(monkeypatch):
    source = Publisher()
    monkeypatch.setattr(updates, "read_release", source.read)
    return source


def current(cache):
    return json.loads((cache / "foundation/current.json").read_bytes())


def snapshot(cache, report):
    return json.loads(
        (
            cache / "foundation/snapshots" / f"{report['snapshot_sha256']}.json"
        ).read_bytes()
    )


def stored_archive(cache, report):
    return cache / "foundation/archives" / f"{report['archive_sha256']}.zip"


def test_new_release_accepts_changed_and_new_facts_with_unknown_method_isolated(
    tmp_path, publisher
):
    first, second = release(), release(SECOND_DATE)
    old_bytes = archive(first.edition)
    new_bytes = archive(second.edition, potassium="170.25", add_observations=True)
    publisher.serve(old_bytes, '"same-etag"')
    before = updates.update_dataset(tmp_path, first)
    assert before["status"] == "INITIAL"
    assert before["archive_sha256"] == hashlib.sha256(old_bytes).hexdigest()
    before_snapshot = snapshot(tmp_path, before)
    before_facts = before_snapshot["facts"]
    assert before_facts["foods"][FDC_ID]["food_code"] == "CUCUMBER"
    assert before_facts["observations"][POTASSIUM]["amount"] == "169.6"

    publisher.serve(new_bytes, '"same-etag"')
    after = updates.update_dataset(tmp_path, second)
    assert publisher.calls[-1] == (second, None)
    assert after["status"] == "UPDATED"
    assert after["changes"]["observations"] == {
        "added": [FAT],
        "changed": [POTASSIUM],
        "removed": [],
    }
    latest = snapshot(tmp_path, after)["facts"]
    k = latest["observations"][POTASSIUM]
    assert (k["amount"], k["unit"], k["source_unit"]) == ("170.25", "mg", "MG")
    fat = latest["observations"][FAT]
    assert (fat["nutrient_code"], fat["primary_lexeme"], fat["derivation_id"]) == (
        "FAT_TOTAL",
        "0.1775",
        "1",
    )
    assert PROTEIN not in latest["observations"]
    assert (
        latest["exceptions"][f"observation:{PROTEIN}"]["reason"]
        == "DERIVATION_UNREVIEWED"
    )
    assert current(tmp_path)["snapshot_sha256"] == after["snapshot_sha256"]
    assert stored_archive(tmp_path, before).read_bytes() == old_bytes
    assert stored_archive(tmp_path, after).read_bytes() == new_bytes
    assert snapshot(tmp_path, before) == before_snapshot
    for report in (before, after):
        cold = updates.replay_snapshot(
            tmp_path, "foundation", report["snapshot_sha256"]
        )
        assert cold["facts"] == snapshot(tmp_path, report)["facts"]


def test_identical_archive_replay_and_conditional_not_modified(tmp_path, publisher):
    source = release()
    publisher.serve(None, '"no-body"')
    with pytest.raises(ValueError):
        updates.update_dataset(tmp_path, source)
    assert not (tmp_path / "foundation/current.json").exists()

    payload = archive(source.edition)
    publisher.serve(payload, '"old"')
    original = updates.update_dataset(tmp_path, source)
    publisher.serve(payload, '"new"')
    repeated = updates.update_dataset(tmp_path, source)
    assert repeated["status"] == "UNCHANGED"
    assert repeated["snapshot_sha256"] == original["snapshot_sha256"]
    assert list((tmp_path / "foundation/archives").glob("*.zip")) == [
        stored_archive(tmp_path, original)
    ]
    assert len(list((tmp_path / "foundation/snapshots").glob("*.json"))) == 1

    publisher.serve(None, '"new"')
    unchanged = updates.update_dataset(tmp_path, source)
    assert publisher.calls[-1] == (source, '"new"')
    assert unchanged["status"] == "UNCHANGED"
    assert unchanged["snapshot_sha256"] == original["snapshot_sha256"]


def test_corrected_archive_requires_new_publisher_notice_and_preserves_history(
    tmp_path, publisher
):
    ordinary = release(SECOND_DATE)
    publisher.serve(archive(ordinary.edition), '"old"')
    original = updates.update_dataset(tmp_path, ordinary)
    previous = current(tmp_path)
    replacement = archive(ordinary.edition, potassium="172.35")
    publisher.serve(replacement, '"new"')
    with pytest.raises(ValueError):
        updates.update_dataset(tmp_path, ordinary)
    assert current(tmp_path) == previous
    publisher_note = release(
        SECOND_DATE,
        notice="The CSV download was unchanged; an issue with the JSON download was corrected on 11/29/2027.",
    )
    with pytest.raises(ValueError, match="исправлении CSV"):
        updates.update_dataset(tmp_path, publisher_note)
    assert current(tmp_path) == previous
    corrected = release(
        SECOND_DATE, notice="An issue with the CSV download was corrected on 11/19/2027"
    )
    amended = updates.update_dataset(tmp_path, corrected)
    assert amended["status"] == "UPDATED"
    assert amended["archive_sha256"] == hashlib.sha256(replacement).hexdigest()
    assert amended["changes"]["observations"]["changed"] == [POTASSIUM]
    assert (
        updates.replay_snapshot(tmp_path, "foundation", original["snapshot_sha256"])[
            "facts"
        ]["observations"][POTASSIUM]["amount"]
        == "169.6"
    )

    corrected_receipt = updates.replay_snapshot(
        tmp_path, "foundation", amended["snapshot_sha256"]
    )
    assert corrected_receipt["correction"] == corrected.correction
    # The notice can vanish from the live index while a CDN retains the same bytes.
    publisher.serve(None, '"new"')
    assert (
        updates.update_dataset(tmp_path, ordinary)["snapshot_sha256"]
        == amended["snapshot_sha256"]
    )
    assert current(tmp_path)["release"]["correction"] == corrected.correction

    publisher.serve(archive(ordinary.edition, potassium="173.9"), '"again"')
    with pytest.raises(ValueError):
        updates.update_dataset(tmp_path, corrected)
    assert current(tmp_path)["snapshot_sha256"] == amended["snapshot_sha256"]


@pytest.mark.parametrize("target", ["archive", "snapshot"])
def test_corrupt_cached_artifact_rejected_before_conditional_fetch(
    tmp_path, publisher, target
):
    source = release()
    publisher.serve(archive(source.edition), '"original"')
    original = updates.update_dataset(tmp_path, source)
    path = (
        stored_archive(tmp_path, original)
        if target == "archive"
        else tmp_path / "foundation/snapshots" / f"{original['snapshot_sha256']}.json"
    )
    path.write_bytes(b"corrupt")
    publisher.serve(None, '"original"')
    calls = len(publisher.calls)
    with pytest.raises(ValueError):
        updates.update_dataset(tmp_path, source)
    assert len(publisher.calls) == calls
    assert current(tmp_path)["snapshot_sha256"] == original["snapshot_sha256"]
    with pytest.raises(ValueError):
        updates.replay_snapshot(tmp_path, "foundation", original["snapshot_sha256"])


def test_failed_current_commit_keeps_last_version_and_allows_clean_retry(
    tmp_path, publisher, monkeypatch
):
    first, second = release(), release(SECOND_DATE)
    publisher.serve(archive(first.edition), '"first"')
    initial = updates.update_dataset(tmp_path, first)
    old_pointer = (tmp_path / "foundation/current.json").read_bytes()
    publisher.serve(archive(second.edition, potassium="171.21"), '"second"')
    replace = updates.os.replace

    def interrupt(source, dest):
        if Path(dest) == tmp_path / "foundation/current.json":
            raise OSError("injected final pointer replacement failure")
        return replace(source, dest)

    with monkeypatch.context() as fault:
        fault.setattr(updates.os, "replace", interrupt)
        with pytest.raises(OSError, match="injected"):
            updates.update_dataset(tmp_path, second)
    assert (tmp_path / "foundation/current.json").read_bytes() == old_pointer
    assert (
        updates.replay_snapshot(tmp_path, "foundation", initial["snapshot_sha256"])[
            "facts"
        ]["observations"][POTASSIUM]["amount"]
        == "169.6"
    )
    retried = updates.update_dataset(tmp_path, second)
    assert retried["status"] == "UPDATED"
    assert current(tmp_path)["snapshot_sha256"] == retried["snapshot_sha256"]


def test_changed_food_form_revokes_only_new_use_and_keeps_history(tmp_path, publisher):
    first, second = release(), release(SECOND_DATE)
    publisher.serve(archive(first.edition), '"first"')
    before = updates.update_dataset(tmp_path, first)
    publisher.serve(
        archive(second.edition, food_name="Cucumber, peeled, raw"), '"second"'
    )
    after = updates.update_dataset(tmp_path, second)
    latest = snapshot(tmp_path, after)["facts"]
    assert POTASSIUM not in latest["observations"]
    assert POTASSIUM in after["changes"]["observations"]["removed"]
    assert latest["exceptions"][f"food:{FDC_ID}"]["reason"] == "FOOD_FORM_UNREVIEWED"
    assert (
        updates.replay_snapshot(tmp_path, "foundation", before["snapshot_sha256"])[
            "facts"
        ]["observations"][POTASSIUM]["amount"]
        == "169.6"
    )


def test_first_import_of_pinned_edition_rejects_substituted_bytes(tmp_path, publisher):
    source = release(
        "2026-10-29",
        notice="An issue with the CSV download was corrected on 11/19/2026",
    )
    publisher.serve(archive(source.edition), '"arbitrary-valid-transport"')
    with pytest.raises(ValueError):
        updates.update_dataset(tmp_path, source)
    assert not (tmp_path / "foundation/current.json").exists()


def test_older_listing_cannot_move_a_newer_current_backwards(tmp_path, publisher):
    new, old = release(SECOND_DATE), release()
    publisher.serve(archive(new.edition), '"current"')
    updates.update_dataset(tmp_path, new)
    current_bytes = (tmp_path / "foundation/current.json").read_bytes()
    publisher.serve(archive(old.edition), '"older"')
    with pytest.raises(ValueError):
        updates.update_dataset(tmp_path, old)
    assert (tmp_path / "foundation/current.json").read_bytes() == current_bytes


def test_concurrent_replays_install_one_scientific_snapshot(tmp_path, publisher):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    source = release()
    publisher.serve(archive(source.edition), '"verified"')
    ready = Barrier(2)

    def update():
        ready.wait(timeout=10)
        return updates.update_dataset(tmp_path, source)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(update) for _ in range(2)]
        results = [f.result(timeout=15) for f in futures]
    assert sorted(result["status"] for result in results) == ["INITIAL", "UNCHANGED"]
    assert {r["snapshot_sha256"] for r in results} == {
        current(tmp_path)["snapshot_sha256"]
    }
    assert len(list((tmp_path / "foundation/snapshots").iterdir())) == 1


def test_withdrawn_observation_is_missing_in_next_edition_and_replays_in_old_one(
    tmp_path, publisher
):
    prior, latest = release(), release(SECOND_DATE)
    publisher.serve(archive(prior.edition, add_observations=True), '"prior"')
    before = updates.update_dataset(tmp_path, prior)
    publisher.serve(archive(latest.edition), '"latest"')
    after = updates.update_dataset(tmp_path, latest)
    assert after["changes"]["observations"]["removed"] == [FAT]
    latest_facts = snapshot(tmp_path, after)["facts"]
    assert FAT not in latest_facts["observations"]
    assert (
        latest_facts["exceptions"][f"missing:{FDC_ID}:1004"]["reason"]
        == "MISSING_COMPONENT"
    )
    old = updates.replay_snapshot(tmp_path, "foundation", before["snapshot_sha256"])
    assert old["facts"]["observations"][FAT]["amount"] == "0.1775"


def test_invalid_calendar_date_on_a_new_edition_preserves_current(tmp_path, publisher):
    first = release()
    publisher.serve(archive(first.edition), '"prior"')
    before = updates.update_dataset(tmp_path, first)
    invalid = release(
        SECOND_DATE, notice="An issue with the CSV download was corrected on 02/30/2028"
    )
    publisher.serve(archive(invalid.edition), '"new"')
    with pytest.raises(ValueError):
        updates.update_dataset(tmp_path, invalid)
    assert current(tmp_path)["snapshot_sha256"] == before["snapshot_sha256"]
