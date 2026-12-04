"""Inspect the two official listings and stage changed USDA data on the runner."""

import argparse
import hashlib
import json
import sys
from http.client import HTTPException
from pathlib import Path

from scripts.update_usda_releases import _check_revision, _correction, _update_dataset
from scripts.usda_monitor_checkpoint import (
    Checkpoint,
    anchors,
    restore,
    save,
    validate_listing,
    validate_record,
)
from scripts.usda_release_discovery import (
    FILES,
    MAX_ARCHIVE_BYTES,
    ReleaseDiscoveryError,
    _get,
    latest_releases,
    read_release,
)


def _check_dataset(cache, release, previous):
    validate_listing(previous.release.kind, release)
    observed = None
    if release.edition < previous.release.edition:
        raise ValueError("В списке USDA более ранняя редакция, чем сохранённая.")
    if (
        release.url == previous.release.url
        and release.correction in (None, previous.release.correction)
        and previous.etags
    ):
        observed = _get(
            release.url, MAX_ARCHIVE_BYTES, previous.etags, known_size=previous.size
        )
        if observed[0] is None:
            return {
                "status": "MATCHING_HTTP_METADATA",
                "edition": release.edition,
                "accepted_archive_sha256": previous.sha256,
                "listing_changed": release != previous.release,
            }, previous
    if observed is None:
        observed = read_release(release)
    payload, etag = observed
    digest = hashlib.sha256(payload).hexdigest()
    _check_revision(
        release,
        digest,
        previous.release,
        previous.sha256,
        _correction(previous.release.correction),
    )
    # A lagging replica can omit the notice or show a new notice before it serves
    # new bytes. Keep the decision bound to the previously verified representation.
    same_bytes = (
        release.edition == previous.release.edition and digest == previous.sha256
    )
    effective = previous.release if same_bytes else release
    next_record = Checkpoint(effective, digest, (etag,) if etag else (), len(payload))

    validate_record(release.kind, next_record)

    def fetch_candidate(record, *, etag):
        return observed

    staged = _update_dataset(cache, effective, fetch=fetch_candidate)
    counts = {
        layer: {change: len(keys) for change, keys in changes.items()}
        for layer, changes in staged["changes"].items()
    }
    return {
        "status": "STAGED",
        "edition": release.edition,
        "stage_status": staged["status"],
        "archive_sha256": staged["archive_sha256"],
        "snapshot_sha256": staged["snapshot_sha256"],
        "counts": counts,
    }, next_record


def monitor(
    cache: Path, records: dict[str, Checkpoint] | None = None
) -> dict[str, dict]:
    if records is None:
        records = anchors()
    try:
        releases = latest_releases()
    except ReleaseDiscoveryError as exc:
        releases = exc.available
    except (OSError, ValueError, HTTPException) as exc:
        return {kind: {"status": "FAILED", "detail": str(exc)} for kind in FILES}
    reports = {}
    for kind in FILES:
        if kind not in releases:
            reports[kind] = {
                "status": "FAILED",
                "detail": "Отсутствует однозначная текущая строка USDA.",
            }
            continue
        try:
            reports[kind], records[kind] = _check_dataset(
                cache, releases[kind], records[kind]
            )
        except (OSError, ValueError, HTTPException) as exc:
            reports[kind] = {"status": "FAILED", "detail": str(exc)}
    return reports


def main():
    parser = argparse.ArgumentParser(
        description="Проверить публикации USDA и обработать изменившиеся выпуски."
    )
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--prior-key")
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--run-key")
    args = parser.parse_args()
    if bool(args.prior) != bool(args.prior_key) or bool(args.checkpoint) != bool(
        args.run_key
    ):
        parser.error("Нужны файл checkpoint и соответствующий идентификатор запуска.")
    records = restore(args.prior, args.prior_key) if args.prior else anchors()
    reports = monitor(args.cache, records)
    if args.checkpoint:
        save(args.checkpoint, args.run_key, records)
    # stdout is used as the job summary. Keep publisher-controlled errors in the log.
    print("### USDA Foundation Foods и SR Legacy\n")
    for kind, report in reports.items():
        fields = dict(report)
        error = fields.pop("detail", None)
        if error is not None:
            print(
                json.dumps({"dataset": kind, "detail": error}, ensure_ascii=False),
                file=sys.stderr,
            )
        print(f"- **{kind}** `{json.dumps(fields, sort_keys=True)}`")
    return int(any(report["status"] == "FAILED" for report in reports.values()))


if __name__ == "__main__":
    raise SystemExit(main())
