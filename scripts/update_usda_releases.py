"""Discover official USDA editions and keep immutable, scoped scientific staging results."""

import argparse
import fcntl
import hashlib
import json
import os
import re
from dataclasses import asdict
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.foodos_v7_observations import _RELEASES
from scripts.usda_release_discovery import (
    FILES,
    ORIGIN,
    Release,
    ReleaseDiscoveryError,
    latest_releases,
    read_release,
)
from scripts.usda_release_observations import release_facts

_LAYERS = ("foods", "observations", "exceptions")
_ANCHORS = {
    ("foundation" if data_type == "foundation_food" else "sr_legacy"): (
        edition,
        filename,
        digest,
    )
    for data_type, _, edition, filename, digest in _RELEASES.values()
}


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _bytes(value: dict) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode()


def _blob(directory: Path, group: str, digest: str) -> Path:
    if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("Повреждён идентификатор сохранённой редакции.")
    return directory / group / (digest + (".zip" if group == "archives" else ".json"))


def _install(source: Path, target: Path, digest: str) -> None:
    target.parent.mkdir(exist_ok=True)
    try:
        os.link(source, target)
    except FileExistsError:
        if _digest(target) != digest:
            raise ValueError("Конфликт с сохранённым неизменяемым файлом.") from None


def _load(directory: Path, snapshot_sha256: str) -> tuple[dict, Path]:
    path = _blob(directory, "snapshots", snapshot_sha256)
    if _digest(path) != snapshot_sha256:
        raise ValueError("Повреждён сохранённый результат обработки USDA.")
    snap = json.loads(path.read_bytes())
    archive = _blob(directory, "archives", snap["archive_sha256"])
    if _digest(archive) != snap["archive_sha256"] or snap["kind"] != directory.name:
        raise ValueError("Архив не соответствует проверяемому результату USDA.")
    return snap, archive


def _policy() -> dict:
    root = Path(__file__).resolve().parents[1]
    paths = (
        "scripts/usda_release_observations.py",
        "scripts/usda_release_discovery.py",
        "backend/app/domain/nutrition_methodology.py",
        "data/seed/food_ingredients/nutrition.csv",
        "data/curation/pr6-nutrient-vector-a/source-manifest.json",
        "data/curation/foodos-v7/cucumber-usda-foundation-2026-10-29.json",
        "data/curation/pr6-nutrient-vector-a/legacy-v1-crosswalk.json",
        "data/curation/pr6-nutrient-vector-a/source-mappings.json",
        "data/curation/pr6-nutrient-vector-a/nutrient-registry.json",
    )
    return {path: _digest(root / path) for path in paths}


def replay_snapshot(cache: Path, kind: str, snapshot_sha256: str) -> dict:
    if kind not in FILES:
        raise ValueError("Неизвестный тип научного выпуска USDA.")
    snap, path = _load(cache / kind, snapshot_sha256)
    if snap["policy"] != _policy():
        raise ValueError(
            "Исторический replay требует закреплённой версии обработчика и правил."
        )
    facts = release_facts(
        path, dataset=kind, edition=snap["edition"], sha256=snap["archive_sha256"]
    )
    if facts != snap["facts"]:
        raise ValueError("Расхождение при воспроизведении научного выпуска USDA.")
    return snap


def _changes(before: dict, after: dict) -> dict:
    changes = {}
    for layer in _LAYERS:
        old, new = before.get(layer, {}), after[layer]
        changes[layer] = {
            "added": sorted(new.keys() - old.keys()),
            "changed": sorted(k for k in old.keys() & new.keys() if old[k] != new[k]),
            "removed": sorted(old.keys() - new.keys()),
        }
    return changes


def _correction(notice: str | None) -> str | None:
    # Only an explicit, dated correction to this CSV can authorize new bytes under the same name.
    match = re.fullmatch(
        r"An issue with the CSV download was corrected on ([0-9]{1,2}/[0-9]{1,2}/[0-9]{4})\.?",
        (notice or "").strip(),
        re.IGNORECASE | re.ASCII,
    )
    if not match:
        return None
    month, day, year = (int(value) for value in match[1].split("/"))
    return date(year, month, day).isoformat()


def _anchor(kind: str) -> tuple[Release, str]:
    edition, filename, digest = _ANCHORS[kind]
    notice = (
        "An issue with the CSV download was corrected on 11/19/2026"
        if kind == "foundation"
        else None
    )
    return Release(
        kind,
        edition,
        ORIGIN + "/fdc-datasets/" + filename,
        "October 2026 v2 (CSV)" if notice else "April 2018 (CSV)",
        notice,
    ), digest


def _check_revision(release, digest, previous, old_digest, prior_correction):
    if release.edition < previous.edition:
        raise ValueError(
            "В списке USDA более ранняя редакция. Предыдущий результат сохранён."
        )
    if release.edition == previous.edition and digest != old_digest:
        when = _correction(release.correction)
        if (
            not when
            or when < release.edition
            or (prior_correction and when <= prior_correction)
        ):
            raise ValueError(
                f"Новые байты {digest} того же выпуска {release.edition} "
                f"не подтверждены новым извещением об исправлении CSV. "
                f"Сохранён SHA-256 {old_digest}."
            )


def _save_snapshot(directory, work, archive, release, digest, policy):
    facts = release_facts(
        archive, dataset=release.kind, edition=release.edition, sha256=digest
    )
    snap = {
        "format": "usda-scientific-staging/1",
        "kind": release.kind,
        "edition": release.edition,
        "url": release.url,
        "label": release.label,
        "correction": release.correction,
        "archive_sha256": digest,
        "policy": policy,
        "facts": facts,
    }
    temp = work / "staging.json"
    temp.write_bytes(_bytes(snap))
    sha = _digest(temp)
    _install(archive, _blob(directory, "archives", digest), digest)
    _install(temp, _blob(directory, "snapshots", sha), sha)
    temp.unlink()
    return snap, sha


def update_dataset(
    cache: Path, release: Release, *, baseline: Path | None = None
) -> dict:
    return _update_dataset(cache, release, baseline=baseline, fetch=read_release)


def _update_dataset(
    cache: Path, release: Release, *, baseline: Path | None = None, fetch
) -> dict:
    if release.kind not in FILES:
        raise ValueError("Неизвестный тип научного выпуска USDA.")
    directory = cache / release.kind
    directory.mkdir(parents=True, exist_ok=True)
    current = directory / "current.json"
    with (
        (directory / "update.lock").open("a+b") as lock,
        TemporaryDirectory(dir=directory) as tmp,
    ):
        fcntl.flock(lock, fcntl.LOCK_EX)
        work = Path(tmp)
        previous, old_digest = _anchor(release.kind)
        prior_correction = _correction(previous.correction)
        old_snap, old_sha, old_etag = None, None, None
        policy = _policy()
        if current.exists():
            pointer = json.loads(current.read_bytes())
            if not isinstance(pointer, dict) or set(pointer) != {
                "release",
                "archive_sha256",
                "snapshot_sha256",
                "etag",
            }:
                raise ValueError("Повреждена ссылка на текущий выпуск USDA.")
            old_sha = pointer["snapshot_sha256"]
            old_snap, archive = _load(directory, old_sha)
            try:
                previous = Release(**pointer["release"])
            except (TypeError, KeyError) as exc:
                raise ValueError("Повреждены сведения о выпуске USDA.") from exc
            old_digest = pointer["archive_sha256"]
            if (previous.kind, previous.edition, previous.url, old_digest) != (
                old_snap["kind"],
                old_snap["edition"],
                old_snap["url"],
                old_snap["archive_sha256"],
            ):
                raise ValueError(
                    "Текущая ссылка USDA расходится с закреплённой редакцией."
                )
            if (previous.label, previous.correction) != (
                old_snap["label"],
                old_snap["correction"],
            ):
                raise ValueError("Извещение издателя расходится с сохранённым снимком.")
            prior_correction = _correction(previous.correction)
            if previous.url == release.url:
                old_etag = pointer["etag"]
        elif baseline is not None:
            # Hash a private copy. A mutable path supplied by the operator never becomes our archive inode.
            archive = work / "baseline.zip"
            if baseline.stat().st_size > 64 * 1024**2:
                raise ValueError("Слишком большой исходный архив USDA.")
            archive.write_bytes(baseline.read_bytes())
            if _digest(archive) != old_digest:
                raise ValueError("Исходный архив не совпал с принятой редакцией #351.")
            old_snap, old_sha = _save_snapshot(
                directory, work, archive, previous, old_digest, policy
            )

        payload, etag = fetch(release, etag=old_etag)
        if payload is None:
            if old_snap is None or not old_etag or previous.url != release.url:
                raise ValueError("Ответ 304 без проверенной локальной копии.")
            digest = old_digest
        else:
            digest = hashlib.sha256(payload).hexdigest()
            archive = work / "download.zip"
            archive.write_bytes(payload)

        _check_revision(release, digest, previous, old_digest, prior_correction)
        # Preserve the notice that authorized these bytes. The publisher can later
        # remove it or announce a correction before a cached CDN copy changes.
        if release.edition == previous.edition and digest == old_digest:
            release = previous
        if (
            old_snap
            and old_digest == digest
            and previous.edition == release.edition
            and old_snap["policy"] == policy
            and (release.label, release.correction)
            == (previous.label, previous.correction)
        ):
            snap, sha = old_snap, old_sha
        else:
            snap, sha = _save_snapshot(
                directory, work, archive, release, digest, policy
            )
        pointer = {
            "release": asdict(release),
            "archive_sha256": digest,
            "snapshot_sha256": sha,
            "etag": etag,
        }
        ready = work / "current.json"
        ready.write_bytes(_bytes(pointer))
        os.replace(ready, current)
        return {
            "status": "UNCHANGED"
            if old_sha == sha
            else ("UPDATED" if old_snap else "INITIAL"),
            "archive_sha256": digest,
            "snapshot_sha256": sha,
            "changes": _changes(old_snap["facts"] if old_snap else {}, snap["facts"]),
        }


def main():
    parser = argparse.ArgumentParser(
        description="Сравнить официальные выпуски USDA и сохранить проверяемые изменения."
    )
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--baseline-foundation", type=Path)
    parser.add_argument("--baseline-sr-legacy", type=Path)
    parser.add_argument(
        "--replay",
        nargs=2,
        metavar=("DATASET", "SNAPSHOT_SHA256"),
        help="Воспроизвести сохранённый снимок без сети.",
    )
    args = parser.parse_args()
    if args.replay:
        try:
            snap = replay_snapshot(args.cache, *args.replay)
        except (OSError, ValueError) as exc:
            parser.exit(1, f"Снимок не воспроизведён. {exc}\n")
        print(
            json.dumps(
                {
                    "status": "REPLAY",
                    "dataset": snap["kind"],
                    "edition": snap["edition"],
                    "snapshot_sha256": args.replay[1],
                    "archive_sha256": snap["archive_sha256"],
                },
                sort_keys=True,
            )
        )
        return
    failed = False
    try:
        releases = latest_releases()
    except ReleaseDiscoveryError as exc:
        failed = True
        print(exc)
        releases = exc.available
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Не удалось получить список выпусков. {exc}\n")
    for kind, release in releases.items():
        try:
            result = update_dataset(
                args.cache, release, baseline=getattr(args, "baseline_" + kind)
            )
            counts = {
                layer: {name: len(keys) for name, keys in diff.items()}
                for layer, diff in result["changes"].items()
            }
            print(
                json.dumps(
                    {**result, "dataset": kind, "changes": counts},
                    ensure_ascii=False,
                    sort_keys=True,
                )
            )
        except (OSError, ValueError) as exc:
            failed = True
            print(f"Выпуск {kind} не обновлён. {exc}")
    raise SystemExit(int(failed))


if __name__ == "__main__":
    main()
