"""Explicit operator CLI for independently approved School2022 V2 entries."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from app.db.config import DatabaseConfig
from app.seed.school2022_corpus_prepared import publish_corpus


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    args = parser.parse_args()
    if not args.database.is_file():
        parser.exit(2, "Existing catalogue database required.\n")
    receipts = publish_corpus(DatabaseConfig(path=args.database))
    print(
        json.dumps(
            {
                "status": "NO_ADMITTED_MANIFEST" if not receipts else "BATCH_RECEIPTS",
                "fresh": sum(r.status == "FRESH" for r in receipts),
                "replay": sum(r.status == "EXACT_REPLAY" for r in receipts),
                "conflicts": sum(r.status == "CONFLICT" for r in receipts),
                "receipts": [asdict(r) for r in receipts],
            },
            default=str,
            ensure_ascii=False,
        )
    )
    if not receipts or any(r.status == "CONFLICT" for r in receipts):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
