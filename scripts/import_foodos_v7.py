"""Stage the pinned FoodOS archive locally: python -m scripts.import_foodos_v7 ZIP OUTPUT.jsonl."""

import argparse
import hashlib
import json
import os
import sqlite3
import stat
from collections import Counter
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass
from itertools import chain
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory, TemporaryFile
from typing import BinaryIO
from zipfile import BadZipFile, ZipFile

from scripts.foodos_v7_catalog import catalog_records
from scripts.foodos_v7_observations import observation_records


@dataclass(frozen=True)
class ArchivePin:
    zip_sha256: str
    zip_size: int
    member: str
    sqlite_sha256: str
    sqlite_size: int


FOODOS_V7 = ArchivePin(
    zip_sha256="61cd80113b926561c4cb4bb89173c58c4566553207c1dac3f1da508be2a4a24c",
    zip_size=27_890_628,
    member="FoodOS_v7/FoodOS_DB_v7_runtime.sqlite",
    sqlite_sha256="f7b5617948aae454046a9ee74a2ca89ebbe01bfc13bdac4c396cc56cdac8c0b4",
    sqlite_size=146_116_608,
)
SQL_INTERFACES = {
    "foodos_catalog_v7": "view",
    "v7_paths": "view",
    "v7_card_routes": "view",
    "v7_item_facet": "table",
    "v7_search_term": "table",
    "fdc_nutrient_values": "table",
    "fdc_quality_issues": "table",
    "fdc_archive_nutrient_dictionary": "table",
    "fdc_import_releases": "table",
}


def _copy_verified(source: BinaryIO, target: BinaryIO, size: int, sha256: str) -> None:
    digest = hashlib.sha256()
    remaining = size
    while remaining:
        block = source.read(min(1024 * 1024, remaining))
        if not block:
            raise ValueError("Размер входных данных меньше закреплённого.")
        digest.update(block)
        target.write(block)
        remaining -= len(block)
    if source.read(1) or digest.hexdigest() != sha256:
        raise ValueError("Размер или SHA-256 входных данных расходится с закреплённым.")


@contextmanager
def _snapshot(archive: Path, pin: ArchivePin):
    # Copy and hash the same streams that will be read, even if the original changes.
    with TemporaryDirectory() as directory:
        database = Path(directory) / "snapshot.sqlite"
        with TemporaryFile() as sealed:
            with archive.open("rb") as source:
                _copy_verified(source, sealed, pin.zip_size, pin.zip_sha256)
            sealed.seek(0)
            with ZipFile(sealed) as bundle:
                members = bundle.infolist()
                names = {m.filename for m in members}
                if (
                    len(members) > 128
                    or sum(m.file_size for m in members) > 256 * 1024**2
                    or len(names) != len(members)
                    or pin.member not in names
                ):
                    raise ValueError("Состав ZIP расходится с ожидаемым.")
                for name in names:
                    path = PurePosixPath(name)
                    if path.is_absolute() or ".." in path.parts or "\\" in name:
                        raise ValueError("Недопустимый путь в ZIP.")
                member = bundle.getinfo(pin.member)
                if member.file_size != pin.sqlite_size:
                    raise ValueError("Размер SQLite расходится с закреплённым.")
                with bundle.open(member) as source, database.open("xb") as target:
                    _copy_verified(source, target, pin.sqlite_size, pin.sqlite_sha256)

        uri = database.resolve().as_uri() + "?mode=ro&immutable=1"
        with closing(sqlite3.connect(uri, uri=True)) as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA trusted_schema = OFF")
            connection.execute("PRAGMA query_only = ON")
            interfaces = dict(
                connection.execute("SELECT name, type FROM sqlite_schema")
            )
            if any(
                interfaces.get(name) != kind for name, kind in SQL_INTERFACES.items()
            ):
                raise ValueError("Несовместимая схема SQLite FoodOS.")
            yield connection


def _write_line(stream, record):
    stream.write(
        json.dumps(
            record,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    )
    stream.write("\n")


def _digest(path: Path) -> bytes:
    # A replay target must be an ordinary file, including under a racing writer.
    descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(descriptor, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Для воспроизведения нужен обычный файл результата.")
        return hashlib.file_digest(stream, "sha256").digest()


def _policy_inputs() -> dict[str, str]:
    root = Path(__file__).resolve().parents[1]
    mapping = Path("data/curation/pr6-nutrient-vector-a")
    paths = [
        Path("scripts/import_foodos_v7.py"),
        Path("scripts/foodos_v7_catalog.py"),
        Path("scripts/foodos_v7_observations.py"),
        Path("backend/app/domain/nutrient_vector_backfill_v1.py"),
        Path("backend/app/domain/nutrition_methodology.py"),
        *(
            mapping / name
            for name in (
                "source-manifest.json",
                "source-mappings.json",
                "legacy-v1-crosswalk.json",
                "nutrient-registry.json",
            )
        ),
    ]
    return {path.as_posix(): _digest(root / path).hex() for path in paths}


def stage_archive(
    archive: Path, output: Path, *, pin: ArchivePin = FOODOS_V7
) -> dict[str, int]:
    """Publish one private immutable staging file, or reproduce an identical one."""
    counts = Counter()
    normalized_fields = Counter()
    value_states = Counter()
    exception_reasons = Counter()
    with TemporaryDirectory(dir=output.parent) as directory:
        staged = Path(directory) / "staging.jsonl"
        try:
            with (
                _snapshot(archive, pin) as connection,
                staged.open("x", encoding="utf-8", newline="\n") as stream,
            ):
                _write_line(
                    stream,
                    {
                        "kind": "source",
                        "input": asdict(pin),
                        "format": "foodos-staging/1",
                        "policy": "FamilyFoodOS/#352",
                        "policy_inputs_sha256": _policy_inputs(),
                        "scientific_source": "USDA FoodData Central",
                        "scientific_source_locator": "https://fdc.nal.usda.gov/download-datasets/",
                        "scientific_source_terms": "https://fdc.nal.usda.gov/faq/",
                        "scope": "internal_staging",
                        "attestation": "USDA_NUMERIC_PARITY_351"
                        if pin == FOODOS_V7
                        else "UNATTESTED_INPUT",
                    },
                )
                for record in chain(
                    catalog_records(connection), observation_records(connection)
                ):
                    counts[record["kind"]] += 1
                    if record.get("normalized"):
                        normalized_fields[record["normalized"]["nutrient_code"]] += 1
                    if record.get("value_state"):
                        value_states[record["value_state"]] += 1
                    if record["kind"] == "exception":
                        exception_reasons[record["reason"]] += 1
                    _write_line(stream, record)
                _write_line(
                    stream,
                    {
                        "kind": "summary",
                        "counts": dict(counts),
                        "normalized_fields": dict(normalized_fields),
                        "value_states": dict(value_states),
                        "exception_reasons": dict(exception_reasons),
                    },
                )
        except (BadZipFile, sqlite3.DatabaseError) as error:
            raise ValueError(
                "Повреждённый архив или несовместимая схема входных данных."
            ) from error
        staged.chmod(0o600)
        try:
            # Both paths are on one filesystem. Concurrent publication cannot overwrite history.
            os.link(staged, output)
        except FileExistsError:
            if _digest(output) != _digest(staged):
                raise ValueError(
                    "Конфликт с существующим результатом staging."
                ) from None
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(
        description="Локальный импорт закреплённой SQLite FoodOS v7."
    )
    parser.add_argument("archive", type=Path)
    parser.add_argument(
        "output", type=Path, help="Закрытый локальный файл JSONL для воспроизведения."
    )
    args = parser.parse_args()
    try:
        counts = stage_archive(args.archive, args.output)
    except (ValueError, OSError) as error:
        parser.exit(1, f"Импорт не выполнен. {error}\n")
    print(json.dumps(counts, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
