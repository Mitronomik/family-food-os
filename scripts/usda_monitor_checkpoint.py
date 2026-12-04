"""Public metadata retained between runs of the USDA monitor on main."""

import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from scripts.update_usda_releases import _anchor, _check_revision, _correction
from scripts.usda_release_discovery import (
    FILES,
    MAX_ARCHIVE_BYTES,
    Release,
    _edition,
    _strong_etag,
)

# Both SR validators were observed in complete GETs with the same verified SHA.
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


@dataclass(frozen=True)
class Checkpoint:
    release: Release
    sha256: str
    etags: tuple[str, ...]
    size: int | None


def anchors():
    result = {}
    for kind in FILES:
        release, digest = _anchor(kind)
        etags, size = _VALIDATORS.get(digest, ((), None))
        result[kind] = Checkpoint(release, digest, etags, size)
    return result


def restore(path: Path, producer: str) -> dict[str, Checkpoint]:
    if path.stat().st_size > 8192:
        raise ValueError("Недопустимый размер checkpoint USDA.")
    obj = json.loads(path.read_bytes())
    if (
        obj["format"] != 1
        or obj["producer"] != producer
        or set(obj["datasets"]) != FILES.keys()
    ):
        raise ValueError("Checkpoint USDA принадлежит другому запуску или неполон.")
    result = {}
    for kind, raw in obj["datasets"].items():
        release = Release(**raw["release"])
        tags = raw["etags"]
        size = raw["size"]
        if (
            release.kind != kind
            or _edition(release.url, kind) != release.edition
            or not isinstance(release.label, str)
            or len(release.label) > 256
            or (
                release.correction is not None
                and (
                    not isinstance(release.correction, str)
                    or len(release.correction) > 512
                )
            )
            or not re.fullmatch(r"[a-f0-9]{64}", raw["sha256"])
            or not isinstance(tags, list)
            or len(tags) > 2
            or any(_strong_etag(t) is None for t in tags)
            or size is not None
            and (type(size) is not int or not 1 <= size <= MAX_ARCHIVE_BYTES)
        ):
            raise ValueError("Недопустимая запись в checkpoint USDA.")
        anchor, digest = _anchor(kind)
        _check_revision(
            release, raw["sha256"], anchor, digest, _correction(anchor.correction)
        )
        result[kind] = Checkpoint(release, raw["sha256"], tuple(tags), size)
    return result


def save(path, producer, records):
    content = json.dumps(
        {
            "format": 1,
            "producer": producer,
            "datasets": {k: asdict(v) for k, v in records.items()},
        },
        ensure_ascii=False,
        sort_keys=True,
    ).encode()
    if len(content) > 8192:
        raise ValueError("Превышен размер публичного checkpoint USDA.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def _gh(endpoint):
    return json.loads(
        subprocess.run(
            ["gh", "api", endpoint], check=True, capture_output=True, timeout=20
        ).stdout
    )


def retained(repository, run_id, attempt):
    """False requires positive job evidence that this attempt never published its checkpoint."""
    base = f"repos/{repository}/actions/runs/{run_id}"
    name = f"usda-public-checkpoint-{run_id}-{attempt}"
    listing = _gh(f"{base}/artifacts?name={name}")
    if listing["total_count"]:
        items = listing["artifacts"]
        if (
            listing["total_count"] != 1
            or len(items) != 1
            or items[0]["name"] != name
            or items[0]["expired"]
            or not 0 < items[0]["size_in_bytes"] <= 16384
        ):
            raise ValueError(
                "Артефакт USDA недоступен. Восстановите подтверждённый checkpoint."
            )
        return True
    jobs = _gh(f"{base}/attempts/{attempt}/jobs")
    if jobs["total_count"] == 1 and len(jobs["jobs"]) == 1:
        steps = jobs["jobs"][0].get("steps", [])
        uploads = [
            s
            for s in steps
            if s["name"] == "Retain the last verified edition of each dataset"
        ]
        if len(uploads) == 1 and uploads[0]["conclusion"] in (
            "skipped",
            "failure",
            "cancelled",
        ):
            # No published artifact and the upload did not succeed. Replay the preceding evidence.
            return False
    raise ValueError(
        "Нет ожидаемого артефакта или доказательства неуспешной отправки. "
        "Восстановите последний подтверждённый checkpoint; автоматический сброс запрещён."
    )


def predecessor(runs, number, run_id, attempt, repository, *, has_checkpoint=retained):
    """Walk contiguous run numbers/attempts; missing successful artifacts stop the chain."""
    by_number = {r["run_number"]: r for r in runs}

    def on_main(row):
        return row["head_branch"] == "main" and row["event"] in (
            "schedule",
            "workflow_dispatch",
        )

    if any(n > number and on_main(row) for n, row in by_number.items()):
        raise ValueError("Существует более новый запуск мониторинга main.")
    for previous in range(number, 0, -1):
        if previous == number:
            prior_id, last_attempt = run_id, attempt - 1
        else:
            row = by_number.get(previous)
            if row is None:
                raise ValueError(
                    "Разрыв истории запусков USDA. Требуется восстановить checkpoint."
                )
            if not on_main(row):
                continue
            if (
                row["head_repository"]["full_name"] != repository
                or row["status"] != "completed"
            ):
                raise ValueError(
                    "Предыдущий запуск main не завершён или принадлежит другому репозиторию."
                )
            prior_id, last_attempt = int(row["id"]), int(row["run_attempt"])
        for n in range(last_attempt, 0, -1):
            if has_checkpoint(repository, prior_id, n):
                return prior_id, n
    return None


if __name__ == "__main__":
    prior = predecessor(
        json.load(sys.stdin),
        int(os.environ["GITHUB_RUN_NUMBER"]),
        int(os.environ["GITHUB_RUN_ID"]),
        int(os.environ["GITHUB_RUN_ATTEMPT"]),
        os.environ["GITHUB_REPOSITORY"],
    )
    print("run=" + (str(prior[0]) if prior else ""))
    print("key=" + (f"{prior[0]}-{prior[1]}" if prior else ""))
