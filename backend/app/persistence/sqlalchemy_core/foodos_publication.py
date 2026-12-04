"""Catalogue-wide identity guard for a single verified FoodOS publication."""

import json
import re
import time
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import dataclass, replace
from datetime import date

from sqlalchemy import false, func, select, update
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError

from app.domain.food_composition import CompositionKind
from app.domain.food_ingredients import normalize_unicode_search_key
from app.persistence.sqlalchemy_core.food_composition_tables import versions
from app.persistence.sqlalchemy_core.food_ingredient_tables import (
    food_ingredient_aliases_table as aliases,
)
from app.persistence.sqlalchemy_core.food_ingredient_tables import (
    food_ingredients_table as foods,
)
from app.persistence.sqlalchemy_core.food_ingredient_tables import (
    food_nutrition_profiles_table as profiles,
)
from app.persistence.sqlalchemy_core.nutrient_vector_tables import vector_seals
from app.persistence.sqlalchemy_core.nutrition_publication import (
    SqlAlchemyNutritionPublicationUnitOfWork,
)
from app.persistence.sqlalchemy_core.sqlite_errors import is_sqlite_concurrency_conflict
from app.services.nutrition_publication import (
    NutritionPublicationConflictError,
    NutritionPublicationContractError,
    NutritionPublicationResult,
    PublicationIngredientAction,
    ReviewedNutritionBatchPublicationService,
    ReviewedNutritionPublicationBundle,
)


class FoodOSPublicationConflict(NutritionPublicationConflictError):
    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True)
class _Identity:
    item_id: str
    fdc_id: int
    semantic_key: str
    ndb: str | None
    edition: str


def _ndb(value: str | int | None) -> str | None:
    if value in (None, ""):
        return None
    if type(value) not in (str, int) or not re.fullmatch(r"[0-9]+", str(value)):
        raise NutritionPublicationContractError("Некорректный номер NDB.")
    result = str(value).lstrip("0")
    if not result:
        raise NutritionPublicationContractError("Некорректный номер NDB.")
    return result


def _bundle_identity(bundle: ReviewedNutritionPublicationBundle) -> _Identity:
    profile = bundle.profile
    records = json.loads(bundle.vector.observations_json)
    if not isinstance(records, list) or not records:
        raise NutritionPublicationContractError("Отсутствует происхождение FoodOS.")
    attrs = (
        "item_id",
        "fdc_id",
        "semantic_key",
        "ndb",
        "edition",
        "release_sha256",
        "identity_rule",
        "food_code",
        "source_data_type",
    )
    if any(
        not isinstance(row, dict) or not row.keys() >= set(attrs) for row in records
    ):
        raise NutritionPublicationContractError(
            "Неполная идентичность источника FoodOS."
        )
    first = records[0]
    if any(
        any(type(row[k]) is not type(first[k]) or row[k] != first[k] for k in attrs)
        for row in records[1:]
    ):
        raise NutritionPublicationContractError(
            "Наблюдения FoodOS описывают разные источники."
        )
    for key in (
        "item_id",
        "semantic_key",
        "identity_rule",
        "edition",
        "release_sha256",
    ):
        value = first[key]
        if not isinstance(value, str) or not value or value != value.strip():
            raise NutritionPublicationContractError(
                "Неверный ключ идентичности FoodOS."
            )
    edition = first["edition"]
    if profile.source_data_type == "Foundation" and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}", edition
    ):
        try:
            date.fromisoformat(edition)
        except ValueError as exc:
            raise NutritionPublicationContractError(
                "Неверная дата редакции источника."
            ) from exc
    elif profile.source_data_type != "SR Legacy" or edition != "2018-04":
        raise NutritionPublicationContractError("Неверная редакция научного источника.")
    if (
        profile.source_name != "USDA_FDC"
        or first["source_data_type"] != profile.source_data_type
        or type(first["fdc_id"]) is not int
        or first["fdc_id"] <= 0
        or str(first["fdc_id"]) != profile.source_id
        or first["food_code"] != bundle.ingredient.canonical_code
        or not re.fullmatch("[0-9a-f]{64}", first["release_sha256"])
        or profile.source_version != f"{edition}@sha256:{first['release_sha256']}"
    ):
        raise NutritionPublicationContractError(
            "Источник не соответствует профилю или версии ATOMIC."
        )
    return _Identity(
        first["item_id"],
        first["fdc_id"],
        first["semantic_key"],
        _ndb(first["ndb"]),
        edition,
    )


def linked_foods(engine: Engine, fdc_ids: tuple[int, ...]) -> dict[int, list[dict]]:
    if any(type(fdc) is not int or fdc <= 0 for fdc in fdc_ids):
        raise ValueError("Некорректный FDC ID.")
    ids = sorted(set(fdc_ids))
    result = {}
    with engine.connect() as conn:
        for start in range(0, len(ids), 500):
            external_ids = [str(fdc) for fdc in ids[start : start + 500]]
            query = (
                select(
                    func.ltrim(func.trim(profiles.c.source_id), "0").label("fdc_id"),
                    foods.c.id,
                    foods.c.canonical_code,
                    foods.c.is_active,
                )
                .select_from(profiles.join(foods))
                .where(
                    profiles.c.source_name == "USDA_FDC",
                    func.ltrim(func.trim(profiles.c.source_id), "0").in_(external_ids),
                )
                .distinct()
                .order_by(foods.c.canonical_code)
            )
            for fdc, uuid, code, active in conn.execute(query):
                result.setdefault(int(fdc), []).append(
                    {
                        "food_ingredient_id": str(uuid),
                        "canonical_code": code,
                        "is_active": active,
                    }
                )
    return result


def _check_owners(scope, bundle, key, possible_name_match):
    spec = bundle.ingredient
    wanted = scope.ingredients.get_by_code(spec.canonical_code)
    if wanted is not None and not wanted.is_active:
        raise FoodOSPublicationConflict("INACTIVE_CANONICAL_FOOD")
    name = normalize_unicode_search_key(spec.canonical_name)
    named = scope.ingredients.get_by_name_key(name)
    alias = scope.aliases.get_by_key(name)
    if (named is not None and (wanted is None or named.id != wanted.id)) or (
        alias is not None and (wanted is None or alias.food_ingredient_id != wanted.id)
    ):
        raise FoodOSPublicationConflict("NAME_OR_ALIAS_CONFLICT")

    # Both #354 and the batch writer repeat one source-card identity in every
    # observation. Read the common fields once per seal, including non-current
    # profiles and inactive owners. V1 vectors have no FoodOS card metadata.
    observations = vector_seals.c.observations_json
    source_identity = [
        func.json_extract(observations, f"$[0].{k}")
        for k in ("item_id", "semantic_key", "ndb")
    ]
    query = (
        select(
            foods.c.canonical_code,
            profiles.c.source_id,
            profiles.c.source_version,
            profiles.c.source_data_type,
            *source_identity,
        )
        .select_from(
            profiles.join(foods).outerjoin(
                vector_seals, profiles.c.id == vector_seals.c.profile_id
            )
        )
        .where(profiles.c.source_name == "USDA_FDC")
        .order_by(
            foods.c.canonical_code, profiles.c.source_id, profiles.c.source_version
        )
    )
    has_source = False
    for (
        code,
        fdc,
        version,
        data_type,
        item,
        semantic,
        ndb,
    ) in scope.adapter_connection.execute(query):
        same_fdc = fdc.strip().lstrip("0") == str(key.fdc_id)
        same_owner = code == spec.canonical_code
        if same_owner or same_fdc:
            if (
                not (same_owner and same_fdc)
                or data_type != bundle.profile.source_data_type
            ):
                raise FoodOSPublicationConflict("FDC_OWNER_CONFLICT")
            has_source = True
            # The accepted historical edition was stored as a bare date. Only
            # an exact technical key may enter the writer's full replay check.
            historical_edition = version.split("@", 1)[0]
            if (data_type == "SR Legacy" and historical_edition != "2018-04") or (
                data_type == "Foundation"
                and not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", historical_edition)
            ):
                raise FoodOSPublicationConflict("UNRESOLVED_SOURCE_EDITION")
            if historical_edition == key.edition and (
                version != bundle.profile.source_version
                or fdc != bundle.profile.source_id
            ):
                raise FoodOSPublicationConflict("SEALED_SOURCE_EDITION")
        source_keys = (
            (item, key.item_id),
            (semantic, key.semantic_key),
            (_ndb(ndb), key.ndb),
        )
        for historical, incoming in source_keys:
            if (
                historical is not None
                and incoming is not None
                and (historical == incoming) != same_owner
            ):
                raise FoodOSPublicationConflict("FOOD_IDENTITY_CONFLICT")
    if spec.action == PublicationIngredientAction.REUSE_EXISTING and not has_source:
        raise FoodOSPublicationConflict("MISSING_VERIFIED_FDC_OWNER")
    if spec.action == PublicationIngredientAction.CREATE_REVIEWED:
        if not callable(possible_name_match):
            raise FoodOSPublicationConflict("MISSING_FORM_NAME_RULE")
        names = select(foods.c.canonical_name)
        other_names = select(aliases.c.alias)
        if wanted is not None:
            names = names.where(foods.c.id != wanted.id)
            other_names = other_names.where(aliases.c.food_ingredient_id != wanted.id)
        for name in scope.adapter_connection.execute(
            names.union_all(other_names)
        ).scalars():
            if possible_name_match(key.semantic_key, name):
                raise FoodOSPublicationConflict("POSSIBLE_EXISTING_FORM_NAME")
    return wanted


def _versioned_bundle(scope, bundle, ingredient):
    version = 1
    if ingredient is not None:
        profile = scope.nutrition_profiles.get_by_provenance(
            ingredient.id,
            bundle.profile.source_name,
            bundle.profile.source_id,
            bundle.profile.source_version,
        )
        owned = versions.c.food_ingredient_id == ingredient.id
        if profile is not None:
            owned = owned | (versions.c.profile_id == profile.id)
        exact = []
        for snapshot_id in scope.adapter_connection.execute(
            select(versions.c.id).where(owned)
        ).scalars():
            snapshot = scope.compositions.get(snapshot_id)
            if snapshot.food_ingredient_id != ingredient.id:
                raise FoodOSPublicationConflict("ATOMIC_PROFILE_OWNER_CONFLICT")
            version = max(version, snapshot.version + 1)
            if snapshot.kind != CompositionKind.ATOMIC:
                continue
            if profile is not None and snapshot.profile_id == profile.id:
                exact.append(snapshot.version)
            elif (snapshot.provenance.source, snapshot.provenance.source_version) == (
                bundle.profile.source_name,
                bundle.profile.source_version,
            ):
                raise FoodOSPublicationConflict("ATOMIC_SOURCE_PROFILE_CONFLICT")
        if profile is not None:
            if len(exact) != 1:
                raise FoodOSPublicationConflict("MISSING_OR_AMBIGUOUS_ATOMIC_VERSION")
            version = exact[0]
    return replace(
        bundle, atomic_composition=replace(bundle.atomic_composition, version=version)
    )


def publish_foodos_bundle(
    engine: Engine,
    bundle: ReviewedNutritionPublicationBundle,
    *,
    possible_name_match: Callable[[str, str], bool] | None = None,
) -> NutritionPublicationResult:
    key = _bundle_identity(bundle)

    delays = (0.05, 0.15)
    for attempt in range(len(delays) + 1):
        try:
            with SqlAlchemyNutritionPublicationUnitOfWork(engine) as scope:
                # This zero-row UPDATE acquires the SQLite write reservation. Both
                # identity resolution and version allocation precede publication on
                # the same physical transaction. The batch writer owns the commit.
                scope.adapter_connection.execute(
                    update(foods).where(false()).values(is_active=foods.c.is_active)
                )
                owner = _check_owners(scope, bundle, key, possible_name_match)
                resolved = _versioned_bundle(scope, bundle, owner)
                writer = ReviewedNutritionBatchPublicationService(
                    lambda: nullcontext(scope)
                )
                return writer.publish_batch((resolved,)).results[0]
        except FoodOSPublicationConflict:
            raise
        except NutritionPublicationConflictError as exc:
            raise FoodOSPublicationConflict("WRITER_CONFLICT") from exc
        except OperationalError as exc:
            if not is_sqlite_concurrency_conflict(exc):
                raise
            if attempt == len(delays):
                raise FoodOSPublicationConflict("CATALOGUE_BUSY") from exc
            time.sleep(delays[attempt])
