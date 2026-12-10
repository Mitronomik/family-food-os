"""Apply the approved prepared-portion mineral decisions to an existing local catalogue."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from app.db.config import DatabaseConfig
from app.seed.mr_prepared_minerals import publish_mr_prepared_minerals


def run_publication(publish, description: str):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--database", required=True, type=Path)
    args = parser.parse_args()
    if not args.database.is_file():
        parser.error("Укажите существующий файл базы данных.")
    results = publish(DatabaseConfig(path=args.database))
    print(
        json.dumps(
            [asdict(r) for r in results],
            default=str,
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return int(any(r.status == "CONFLICT" for r in results))


def main():
    return run_publication(publish_mr_prepared_minerals, __doc__)


if __name__ == "__main__":
    raise SystemExit(main())
