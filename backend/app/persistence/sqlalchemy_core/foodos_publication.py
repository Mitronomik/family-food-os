"""Catalogue-wide identity guard for a single verified FoodOS publication."""

import json
import re
import time
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import dataclass, replace
from datetime import date, datetime, timezone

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
from app.services.food_ingredient_contracts import FoodCataloguePersistenceConflictError
from app.services.nutrition_publication import (
    NutritionPublicationConflictError,
    NutritionPublicationContractError,
    NutritionPublicationResult,
    PublicationIngredientAction,
    ReviewedNutritionBatchPublicationService,
    ReviewedNutritionPublicationBundle,
    ReviewedNutritionPublicationService,
)
from app.services.nutrition_publication_contracts import (
    NutritionPublicationPersistenceConflictError,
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


def _bundle_identity(
    bundle: ReviewedNutritionPublicationBundle, *, pair=False
) -> _Identity:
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
    if not pair and any("proven_pair" in row for row in records):
        raise FoodOSPublicationConflict("PAIR_PUBLICATION_REQUIRED")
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
                result.setdefault(int(fdc), {})[uuid] = {
                    "food_ingredient_id": str(uuid),
                    "canonical_code": code,
                    "is_active": active,
                }
        # A held pin can share an FDC and owner with a historical profile.
        # Its status belongs to the exact release recorded in the sibling's seal.
        if ids:
            pair = func.json_extract(
                vector_seals.c.observations_json, "$[0].proven_pair"
            )
            query = (
                select(foods.c.id, foods.c.canonical_code, foods.c.is_active, pair)
                .select_from(
                    profiles.join(foods).join(
                        vector_seals, profiles.c.id == vector_seals.c.profile_id
                    )
                )
                .where(profiles.c.source_name == "USDA_FDC", pair.is_not(None))
                .distinct()
                .order_by(foods.c.canonical_code)
            )
            requested = set(ids)
            for uuid, code, active, raw in conn.execute(query):
                evidence = json.loads(raw)
                for fdc, member in _pair_members(evidence).items():
                    if (
                        fdc not in requested
                        or member["profile_status"] in _PAIR_BUNDLE_STATUSES
                    ):
                        continue
                    owner = result.setdefault(fdc, {}).setdefault(
                        uuid,
                        {
                            "food_ingredient_id": str(uuid),
                            "canonical_code": code,
                            "is_active": active,
                        },
                    )
                    owner["pair_profile_status"] = member["profile_status"]
                    owner["pair_profile_pin"] = {
                        "source_name": "USDA_FDC",
                        "source_data_type": member["source_data_type"],
                        "source_id": str(fdc),
                        "source_version": f"{member['edition']}@sha256:{member['release_sha256']}",
                    }
    return {fdc: list(owners.values()) for fdc, owners in result.items()}


def _source_owners():
    # Both #354 and the batch writer repeat one source-card identity in every
    # observation. Read the common fields once per seal, including non-current
    # profiles and inactive owners. V1 vectors have no FoodOS card metadata.
    observations = vector_seals.c.observations_json
    source_identity = [
        func.json_extract(observations, f"$[0].{k}")
        for k in ("item_id", "semantic_key", "ndb")
    ]
    return (
        select(
            foods.c.canonical_code,
            profiles.c.source_id,
            profiles.c.source_version,
            profiles.c.source_data_type,
            *source_identity,
            func.json_extract(observations, "$[0].proven_pair"),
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

    has_source = False
    for (
        code,
        fdc,
        version,
        data_type,
        item,
        semantic,
        ndb,
        stored_pair,
    ) in scope.adapter_connection.execute(_source_owners()):
        if stored_pair:
            pair = json.loads(stored_pair)
            if _overlaps_pair(pair, key):
                raise FoodOSPublicationConflict("PAIR_PUBLICATION_REQUIRED")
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

    def publish(scope):
        owner = _check_owners(scope, bundle, key, possible_name_match)
        resolved = _versioned_bundle(scope, bundle, owner)
        writer = ReviewedNutritionBatchPublicationService(lambda: nullcontext(scope))
        return writer.publish_batch((resolved,)).results[0]

    return _reserved_write(engine, publish, "WRITER_CONFLICT")


def _reserved_write(engine, operation, conflict_reason):
    delays = (0.05, 0.15)
    for attempt in range(len(delays) + 1):
        try:
            with SqlAlchemyNutritionPublicationUnitOfWork(engine) as scope:
                # Reserve the SQLite write transaction before reading any owner or pin.
                scope.adapter_connection.execute(
                    update(foods).where(false()).values(is_active=foods.c.is_active)
                )
                return operation(scope)
        except FoodOSPublicationConflict:
            raise
        except (
            NutritionPublicationConflictError,
            FoodCataloguePersistenceConflictError,
            NutritionPublicationPersistenceConflictError,
        ) as exc:
            raise FoodOSPublicationConflict(conflict_reason) from exc
        except OperationalError as exc:
            if not is_sqlite_concurrency_conflict(exc):
                raise
            if attempt == len(delays):
                raise FoodOSPublicationConflict("CATALOGUE_BUSY") from exc
            time.sleep(delays[attempt])


def _overlaps_pair(proof, key):
    return (
        _ndb(proof["ndb"]) == key.ndb
        or proof["semantic_key"] == key.semantic_key
        or any(
            member["fdc_id"] == key.fdc_id or member["item_id"] == key.item_id
            for member in proof["members"]
        )
    )


_PAIR_BUNDLE_STATUSES = {"ELIGIBLE", "HISTORICAL_INDIVIDUAL"}


def _pair_members(proof):
    if not isinstance(proof, dict) or proof.get("rule") != "FOODOS_USDA_NDB_PAIR_V1":
        raise FoodOSPublicationConflict("UNVERIFIED_NDB_PAIR")
    members = proof.get("members")
    if (
        not isinstance(members, list)
        or len(members) != 2
        or not all(isinstance(m, dict) for m in members)
        or [m.get("source_data_type") for m in members] != ["Foundation", "SR Legacy"]
        or not all(
            isinstance(proof.get(k), str) and proof[k].strip()
            for k in (
                "food_code",
                "semantic_key",
                "name_ru",
                "category_code",
                "description",
                "food_category_id",
            )
        )
        or not isinstance(proof.get("ndb"), str)
        or not _ndb(proof["ndb"])
    ):
        raise FoodOSPublicationConflict("INVALID_NDB_PAIR")
    for member in members:
        if (
            type(member.get("fdc_id")) is not int
            or member["fdc_id"] <= 0
            or not isinstance(member.get("item_id"), str)
            or not member["item_id"]
            or member.get("ndb") != proof["ndb"]
            or not isinstance(member.get("profile_status"), str)
            or not member["profile_status"]
            or not isinstance(member.get("release_id"), str)
            or not member["release_id"].strip()
            or not isinstance(member.get("edition"), str)
            or not member["edition"].strip()
            or not re.fullmatch(r"[0-9a-f]{64}", member.get("release_sha256") or "")
        ):
            raise FoodOSPublicationConflict("INVALID_NDB_PAIR")
    if (
        members[0]["fdc_id"] == members[1]["fdc_id"]
        or members[0]["item_id"] == members[1]["item_id"]
    ):
        raise FoodOSPublicationConflict("INVALID_NDB_PAIR")
    return {m["fdc_id"]: m for m in members}


def _validate_pair_bundles(proof, members, bundles):
    eligible = {
        f for f, m in members.items() if m["profile_status"] in _PAIR_BUNDLE_STATUSES
    }
    if (
        not any(m["profile_status"] == "ELIGIBLE" for m in members.values())
        or not bundles
    ):
        raise FoodOSPublicationConflict("MISSING_PAIR_EVIDENCE")
    ordered = {}
    for bundle in bundles:
        key = _bundle_identity(bundle, pair=True)
        m = members.get(key.fdc_id)
        if not m or key.fdc_id in ordered or key.fdc_id not in eligible:
            raise FoodOSPublicationConflict("PAIR_MEMBER_SET_CONFLICT")
        individual = m["profile_status"] == "HISTORICAL_INDIVIDUAL"
        if (
            bundle.ingredient != bundles[0].ingredient
            or bundle.ingredient.canonical_code != proof["food_code"]
            or bundle.ingredient.category_code != proof["category_code"]
            or (
                bundle.ingredient.action == PublicationIngredientAction.CREATE_REVIEWED
                and bundle.ingredient.canonical_name != proof["name_ru"]
            )
            or key.semantic_key
            != (m.get("prior_semantic_key") if individual else proof["semantic_key"])
            or key.ndb != _ndb(proof["ndb"])
            or key.item_id != m["item_id"]
            or bundle.profile.source_data_type != m["source_data_type"]
            or bundle.profile.source_version
            != f"{m['edition']}@sha256:{m['release_sha256']}"
            or any(
                row.get("proven_pair") != (None if individual else proof)
                or row.get("release_id") != m["release_id"]
                for row in json.loads(bundle.vector.observations_json)
            )
        ):
            raise FoodOSPublicationConflict("PAIR_BUNDLE_EVIDENCE_CONFLICT")
        ordered[key.fdc_id] = bundle
    if set(ordered) != eligible:
        raise FoodOSPublicationConflict("PAIR_MEMBER_SET_CONFLICT")
    return ordered


def _check_pair_owners(
    scope, spec, proof, members, possible_name_match, conflicting_name_on_owner
):
    owner = scope.ingredients.get_by_code(spec.canonical_code)
    if owner is not None and not owner.is_active:
        raise FoodOSPublicationConflict("INACTIVE_CANONICAL_FOOD")
    # Include inactive UUIDs, names without a source, and every language alias.
    names = select(foods.c.id, foods.c.canonical_name).union_all(
        select(aliases.c.food_ingredient_id, aliases.c.alias)
    )
    keys = {
        normalize_unicode_search_key(n) for n in (proof["name_ru"], spec.canonical_name)
    }
    for owner_id, name in scope.adapter_connection.execute(names):
        if owner and owner.id == owner_id:
            if conflicting_name_on_owner(proof["semantic_key"], name):
                raise FoodOSPublicationConflict("CONFLICTING_OWNER_FORM")
        elif normalize_unicode_search_key(name) in keys or possible_name_match(
            proof["semantic_key"], name
        ):
            raise FoodOSPublicationConflict("POSSIBLE_EXISTING_FORM_NAME")
    source_owners = set()
    bare_seals = set()
    present_pins = set()
    has_pair_seal = False
    historical_keys = {proof["semantic_key"]} | {
        m["prior_semantic_key"] for m in members.values() if m.get("prior_semantic_key")
    }
    items = {m["item_id"] for m in members.values()}
    for (
        code,
        fdc,
        version,
        kind,
        item,
        semantic,
        ndb,
        stored,
    ) in scope.adapter_connection.execute(_source_owners()):
        normalized = fdc.strip().lstrip("0")
        member = next((m for f, m in members.items() if normalized == str(f)), None)
        same_owner = code == spec.canonical_code
        if stored:
            previous = json.loads(stored)
            overlap = (
                previous["semantic_key"] in historical_keys
                or _ndb(previous["ndb"]) == _ndb(proof["ndb"])
                or any(
                    m["fdc_id"] in members or m["item_id"] in items
                    for m in previous["members"]
                )
            )
            if (same_owner or overlap) and (not same_owner or previous != proof):
                raise FoodOSPublicationConflict("HISTORICAL_PAIR_CONFLICT")
            if same_owner:
                has_pair_seal = True
        if not same_owner:
            if (
                member
                or item in items
                or semantic in historical_keys
                or (ndb and _ndb(ndb) == _ndb(proof["ndb"]))
            ):
                raise FoodOSPublicationConflict("PAIR_OWNER_CONFLICT")
            continue
        if (
            not member
            or str(member["fdc_id"]) != fdc
            or kind != member["source_data_type"]
            or (item is not None and item != member["item_id"])
            or (
                semantic is not None
                and semantic
                not in {proof["semantic_key"], member.get("prior_semantic_key")}
            )
            or (ndb is not None and _ndb(ndb) != _ndb(proof["ndb"]))
        ):
            raise FoodOSPublicationConflict("PAIR_OWNER_CONFLICT")
        edition = version.split("@", 1)[0]
        if (kind == "SR Legacy" and edition != "2018-04") or (
            kind == "Foundation"
            and not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", edition)
        ):
            raise FoodOSPublicationConflict("UNRESOLVED_SOURCE_EDITION")
        if version == f"{member['edition']}@sha256:{member['release_sha256']}":
            if member["profile_status"] not in _PAIR_BUNDLE_STATUSES:
                raise FoodOSPublicationConflict("PAIR_PIN_STATUS_CONFLICT")
            present_pins.add(member["fdc_id"])
        elif edition == member["edition"]:
            if (
                version != edition
                or member["profile_status"] != "SEALED_SOURCE_EDITION"
            ):
                raise FoodOSPublicationConflict("SEALED_SOURCE_EDITION")
            bare_seals.add(member["fdc_id"])
        source_owners.add(member["fdc_id"])
    if bare_seals != {
        f for f, m in members.items() if m["profile_status"] == "SEALED_SOURCE_EDITION"
    }:
        raise FoodOSPublicationConflict("SOURCE_EDITION_EVIDENCE_CONFLICT")
    if has_pair_seal:
        required = {
            f
            for f, m in members.items()
            if m["profile_status"] in _PAIR_BUNDLE_STATUSES
        }
        if present_pins != required:
            raise FoodOSPublicationConflict("INCOMPLETE_PERSISTED_PAIR")
    if owner is not None and not source_owners:
        raise FoodOSPublicationConflict("MISSING_VERIFIED_FDC_OWNER")
    if spec.action == PublicationIngredientAction.REUSE_EXISTING and not owner:
        raise FoodOSPublicationConflict("MISSING_VERIFIED_FDC_OWNER")
    return owner


def publish_foodos_pair(
    engine: Engine,
    proof: dict,
    bundles: tuple[ReviewedNutritionPublicationBundle, ...],
    *,
    verified_pair,
    possible_name_match,
    conflicting_name_on_owner,
) -> tuple[NutritionPublicationResult, ...]:
    """Publish all eligible pins for one source-verified form in one physical transaction."""
    proof = json.loads(json.dumps(proof, allow_nan=False))
    members = _pair_members(proof)
    ordered = _validate_pair_bundles(proof, members, bundles)

    def publish(scope):
        if not all(verified_pair(fdc) == proof for fdc in members):
            raise FoodOSPublicationConflict("UNVERIFIED_NDB_PAIR")
        spec = bundles[0].ingredient
        owner = _check_pair_owners(
            scope,
            spec,
            proof,
            members,
            possible_name_match,
            conflicting_name_on_owner,
        )
        results = {}
        writer = ReviewedNutritionPublicationService(lambda: nullcontext(scope))
        now = datetime.now(timezone.utc)
        for fdc in members:
            if fdc not in ordered:
                continue
            bundle = _versioned_bundle(scope, ordered[fdc], owner)
            results[fdc] = writer.apply_in_transaction(scope, bundle, now=now)
            if owner is None:
                owner = scope.ingredients.get_by_code(spec.canonical_code)
        if any(r.bundle_created for r in results.values()):
            scope.commit()
        return tuple(results[int(b.profile.source_id)] for b in bundles)

    return _reserved_write(engine, publish, "PAIR_WRITER_CONFLICT")
