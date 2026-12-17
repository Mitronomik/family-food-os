"""Explicit publication of two FIC input profiles on a disposable DC4 test copy."""

import hashlib
import json
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from app.db.config import DEFAULT_DATABASE_PATH, DatabaseConfig, get_database_config
from app.domain.food_composition import CompositionProvenance, MassState
from app.domain.nutrient_method_adapters import REGISTRY_V2
from app.domain.nutrient_vector_backfill_v1 import value_set_digest
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.fic_milk_beef import (
    checked_scope,
    temporary_snapshot,
)
from app.seed import ru_nut_db_step4 as step4
from app.services import fic_milk_beef as source
from app.services.declared_macros import load_portions
from app.services.nutrition_publication import (
    NutritionBatchPublicationResult,
    PublicationIngredientAction,
    ReviewedAtomicCompositionSpec,
    ReviewedIngredientSpec,
    ReviewedNutrientValueSpec,
    ReviewedNutrientVectorSpec,
    ReviewedNutritionBatchPublicationService,
    ReviewedNutritionProfileSpec,
    ReviewedNutritionPublicationBundle,
)
from app.services.recipe_raw_input_science import registry_definitions

_RECORDS = (
    (
        source.MILK,
        548,
        "928",
        "Молоко 2,5% жира",
        "1.12",
        "a6b70afd8590e7a114e330c42b4357470c861fb76856c7a80c5630dd69466000",
    ),
    (
        source.BEEF,
        36,
        "18",
        "Говядина 1 кат",
        "3.1",
        "a36eb2a2ec501e48ee56910a7dbdf09ba361b22a473487a4077017b1c7bf0124",
    ),
)


def _bundle(spec, mappings, definitions):
    food, index, code, name, category, digest = spec
    raw = (source.PACKAGE / f"{index}.json").read_bytes()
    if not raw.endswith(b"\n") or hashlib.sha256(raw[:-1]).hexdigest() != digest:
        raise ValueError("Повреждена запись ФИЦ.")
    data = json.loads(raw, parse_int=str, parse_float=str)
    if (data["code"], data["prod"], data["Еврокод_2"]) != (code, name, category):
        raise ValueError("Не совпадает идентичность продукта ФИЦ.")
    record = {"source": {"source_code": code, "json_pointer": f"/DB/{index}"}}
    nutrients = {m["source_field"]: data[m["source_field"]] for m in mappings}
    profile = ReviewedNutritionProfileSpec(
        basis_grams=Decimal(100),
        kcal=Decimal(data["kcal"]),
        protein_g=Decimal(data["prot"]),
        fat_g=Decimal(data["fat"]),
        carbohydrates_g=None,
        fiber_g=Decimal(data["diet_fibre"]),
        source_name=step4.SOURCE_NAME,
        source_id=code,
        source_version=step4.SOURCE_VERSION,
        source_data_type=step4.SOURCE_DATA_TYPE,
        verified_at=datetime.fromisoformat("2026-12-17T12:38:00+00:00"),
        estimated=None,
        observations=step4._profile_observations(record, nutrients),
    )
    values = []
    for m in mappings:
        if m["decision"] != "APPROVED_PUBLISHED_VALUE":
            continue
        target, field = m["canonical_code"], m["source_field"]
        if not (
            m["basis_g"] == "100"
            and m["source_unit"] == m["canonical_unit"] == definitions[target].unit
        ):
            raise ValueError("Единица или база ФИЦ отличается от реестра.")
        literal = nutrients[field]
        evidence = json.loads(step4._evidence(record, m, profile, literal))
        evidence["observation"]["audit_identity"] = (
            f"fic-milk-beef:{step4.SOURCE_VERSION}:{code}:{field}"
        )
        values.append(
            ReviewedNutrientValueSpec(
                target,
                step4._decimal(literal, field=field),
                step4._canonical_json(evidence),
            )
        )
    if len(nutrients) != 26 or len(values) != 18:
        raise ValueError("Неполная выписка ФИЦ.")
    return ReviewedNutritionPublicationBundle(
        ingredient=ReviewedIngredientSpec(
            PublicationIngredientAction.REUSE_EXISTING,
            food,
            *source.PRODUCTS[food],
            "g",
        ),
        profile=profile,
        vector=ReviewedNutrientVectorSpec(
            registry_version=REGISTRY_V2,
            values=tuple(values),
            observations_json=step4._source_observations(record, mappings, nutrients),
            value_count=len(values),
            value_sha256=value_set_digest([asdict(v) for v in values]),
        ),
        atomic_composition=ReviewedAtomicCompositionSpec(
            version=1,
            input_state=MassState.INPUT,
            provenance=CompositionProvenance(
                step4.SOURCE_NAME,
                step4.SOURCE_VERSION,
                f"data/curation/fic-milk-beef/{index}.json",
                source.REVIEW,
            ),
        ),
    )


def _load_bundles(definitions):
    source.approved_rows()
    mappings = step4._checked_json(step4.MAPPING_PATH, step4.MAPPING_SHA256)
    registry = {d.code: d for d in definitions}
    return tuple(_bundle(spec, mappings, registry) for spec in _RECORDS)


def _exclude_application_database(path: Path):
    if not path.is_file() or any(
        p.exists() and path.samefile(p)
        for p in (DEFAULT_DATABASE_PATH, get_database_config().path)
    ):
        raise ValueError("Путь к базе приложения запрещён для проверки DC4.")


@contextmanager
def disposable_dc4_copy(config: DatabaseConfig):
    """Yield the disposable database and its bound, replayable publication operation."""
    original = config.path.resolve(strict=True)
    _exclude_application_database(original)
    definitions = registry_definitions()
    bundles = _load_bundles(definitions)
    pins = load_portions()
    if not pins:
        raise ValueError("Недоступна проверенная выписка порций DC4.")
    with temporary_snapshot(original) as path:
        copy = DatabaseConfig(path)
        identity = path.stat()

        def verify_target():
            _exclude_application_database(path)
            current = path.lstat()
            if (
                (current.st_dev, current.st_ino) != (identity.st_dev, identity.st_ino)
                or current.st_nlink != 1
                or path.samefile(original)
            ):
                raise ValueError("Подменена проверочная копия DC4.")

        def publish() -> NutritionBatchPublicationResult:
            verify_target()
            engine = create_sqlite_engine(copy)
            try:
                service = ReviewedNutritionBatchPublicationService(
                    lambda: checked_scope(
                        engine, bundles, definitions, pins, verify_target
                    )
                )
                return service.publish_batch(bundles)
            finally:
                engine.dispose()

        yield copy, publish
