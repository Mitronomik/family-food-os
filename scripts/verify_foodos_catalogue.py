"""Compare two quiescent synthetic catalogues after applying and replaying FoodOS."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import UUID

from app.db.config import DatabaseConfig
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    create_recipe_nutrition_v2_service,
)


def _read_only(path: Path):
    return sqlite3.connect(path.resolve(strict=True).as_uri() + "?mode=ro", uri=True)


def _tables(connection):
    return {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    }


def _stable_receipts(report):
    keys = ("ingredient_id", "profile_id", "composition_version_id", "nutrient_values")
    receipts = {r["fdc_id"]: tuple(r[k] for k in keys) for r in report["receipts"]}
    if len(receipts) != len(report["receipts"]):
        raise ValueError("Идентификатор FDC повторяется в квитанциях.")
    return receipts


def check_history(before, after, applied, replayed):
    if before.samefile(after):
        raise ValueError("Нужны два самостоятельных снимка каталога.")
    if (
        applied["mode"] != "APPLY"
        or replayed["mode"] != "APPLY"
        or not applied["receipts"]
        or _stable_receipts(applied) != _stable_receipts(replayed)
        or any(r["outcome"] != "REPLAY" for r in replayed["receipts"])
        or applied["numeric_observation_outcomes"]
        != replayed["numeric_observation_outcomes"]
        or sum(applied["numeric_observation_outcomes"].values())
        != applied["counts"]["numeric_observations"]
    ):
        raise ValueError(
            "Повтор не воспроизвёл весь набор принятых квитанций и наблюдений."
        )
    with closing(_read_only(before)) as old, closing(_read_only(after)) as new:
        tables = _tables(old)
        if tables != _tables(new):
            raise ValueError("Изменился набор таблиц каталога.")
        new.execute(
            "ATTACH DATABASE ? AS baseline", (before.resolve().as_uri() + "?mode=ro",)
        )
        if (
            new.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
            or new.execute("PRAGMA foreign_key_check").fetchone()
        ):
            raise ValueError("Нарушена целостность проверяемой БД.")
        for table in sorted(tables):
            identifier = '"' + table.replace('"', '""') + '"'
            missing = new.execute(
                f"SELECT * FROM baseline.{identifier} EXCEPT SELECT * FROM main.{identifier} LIMIT 1"
            ).fetchone()
            if missing is not None:
                raise ValueError(f"Исходные строки изменились в таблице {table}.")
        latest = old.execute("""
            SELECT v.id FROM food_recipe_versions v JOIN food_recipes r ON r.id=v.recipe_id
            WHERE r.is_active=1 AND NOT EXISTS (
                SELECT 1 FROM food_recipe_versions later
                WHERE later.recipe_id=v.recipe_id AND later.version_number>v.version_number
            ) ORDER BY v.id
        """).fetchall()
    engines = [
        create_sqlite_engine(DatabaseConfig(path=path)) for path in (before, after)
    ]
    try:
        old_service, new_service = [
            create_recipe_nutrition_v2_service(e) for e in engines
        ]
        for (id_text,) in latest:
            version = UUID(id_text)
            if old_service.neutral_consumption_projection(
                version
            ) != new_service.neutral_consumption_projection(version):
                raise ValueError(
                    f"Изменилась проекция исторической RecipeVersion {version}."
                )
    finally:
        for engine in engines:
            engine.dispose()
    return {
        "unchanged_tables": len(tables),
        "unchanged_recipe_projections": len(latest),
        "replayed_receipts": len(applied["receipts"]),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Сверка истории и повторной публикации в локальном неперсональном каталоге."
    )
    for name in ("before", "after", "report", "replay"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    result = check_history(
        args.before,
        args.after,
        json.loads(args.report.read_bytes()),
        json.loads(args.replay.read_bytes()),
    )
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
