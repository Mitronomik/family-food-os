"""Inspect the two official listings and stage changed USDA data on the runner."""

import argparse
import json
import sys
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, build_opener

from scripts.update_usda_releases import _anchor, update_dataset
from scripts.usda_release_discovery import (
    FILES,
    ReleaseDiscoveryError,
    _USDAOnlyRedirect,
    latest_releases,
)

# HTTP validators observed for the previously hash-verified public archives.
# Key by digest so an anchor update cannot silently inherit another archive's validator.
_VALIDATORS = {
    "c3158a5d1b758f56ef20ec76d93603d2bf872e739d51f5f3079e3ef46181351a": (
        ('"6aff073c-403cd3"',),
        4209875,
    ),
    "b80817294b8850530aaedf2e515c02593b1824f763a0ff356e5c2081643e6fd0": (
        ('"65398aeb-5cb0e0"', '"65398c05-5cb0e0"'),
        6074592,
    ),
}


def _matches_anchor(release, digest):
    if digest not in _VALIDATORS:
        return False
    etags, size = _VALIDATORS[digest]
    # The origin has served identical SR bytes from replicas with different strong ETags.
    request = Request(
        release.url,
        headers={"If-None-Match": ", ".join(etags), "Accept-Encoding": "identity"},
    )
    try:
        response = build_opener(_USDAOnlyRedirect()).open(request, timeout=20)
    except HTTPError as exc:
        with exc:
            if exc.code == 304:
                tag = exc.headers.get("ETag")
                return tag is None or tag in etags
            raise ValueError(f"USDA вернул HTTP {exc.code}.") from exc
    with response:
        if response.status != 200:
            raise ValueError(f"Неполный ответ USDA (HTTP {response.status}).")
        # Close without reading the body. Staging owns the complete GET and SHA check on a mismatch.
        return (
            response.headers.get("ETag") in etags
            and response.headers.get("Content-Length") == str(size)
            and response.headers.get("Content-Encoding", "identity").lower()
            == "identity"
        )


def monitor(cache: Path) -> dict[str, dict]:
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
        release = releases[kind]
        try:
            accepted, digest = _anchor(kind)
            same_resource = (release.edition, release.url) == (
                accepted.edition,
                accepted.url,
            )
            if (
                same_resource
                and release.correction in (None, accepted.correction)
                and _matches_anchor(accepted, digest)
            ):
                reports[kind] = {
                    "status": "MATCHING_HTTP_METADATA",
                    "edition": release.edition,
                    "accepted_archive_sha256": digest,
                    "listing_changed": release != accepted,
                }
                continue
            staged = update_dataset(cache, release)
            counts = {
                layer: {change: len(keys) for change, keys in changes.items()}
                for layer, changes in staged["changes"].items()
            }
            reports[kind] = {
                "status": "STAGED",
                "edition": release.edition,
                "stage_status": staged["status"],
                "archive_sha256": staged["archive_sha256"],
                "snapshot_sha256": staged["snapshot_sha256"],
                "counts": counts,
            }
        except (OSError, ValueError, HTTPException) as exc:
            reports[kind] = {"status": "FAILED", "detail": str(exc)}
    return reports


def main():
    parser = argparse.ArgumentParser(
        description="Проверить публикации USDA и обработать изменившиеся выпуски."
    )
    parser.add_argument("--cache", type=Path, required=True)
    reports = monitor(parser.parse_args().cache)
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
