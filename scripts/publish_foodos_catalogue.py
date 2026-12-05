"""Inspect a pinned local FoodOS release or publish its eligible catalogue bundles."""

import argparse
import json
import shutil
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryFile

from app.db.config import DatabaseConfig
from app.domain.decimal_utils import ROUNDING_MODE
from app.domain.food_composition import CompositionKind
from app.domain.food_ingredients import NUTRIENT_QUANT
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_composition_scope import (
    SqlAlchemyCompositionReadScope,
)
from app.persistence.sqlalchemy_core.foodos_publication import (
    linked_foods,
    publish_foodos_bundle,
)
from app.services.food_composition import ApplicabilityAwareCompositionCalculator
from app.services.nutrition_publication import (
    NutritionPublicationConflictError,
    PublicationIngredientAction,
)

from scripts.foodos_batch_bundle import HeldProfile, build_batch_bundle
from scripts.foodos_batch_identity import CatalogueIdentities
from scripts.foodos_batch_pairs import NdbPairResolver
from scripts.foodos_batch_science import scan_science
from scripts.foodos_batch_sr_origin import ASCII_SHA256, ORIGIN_POLICY
from scripts.foodos_cooking_yields import assess_routes, load_release
from scripts.foodos_publication_bundle import PROFILE_FIELDS, REGISTRY_V2
from scripts.foodos_v7_catalog import catalog_records
from scripts.import_foodos_v7 import FOODOS_V7, _snapshot


def _check_receipt(reader, bundle, receipt):
    """Read the immutable references and vector from a different engine after COMMIT."""
    with SqlAlchemyCompositionReadScope(reader) as scope:
        version = scope.compositions.get(receipt.composition_version_id)
        vector = scope.nutrient_vectors.get(receipt.profile_id)
        amounts = {value.nutrient_code: value.amount for value in bundle.vector.values}
        if (
            version.kind != CompositionKind.ATOMIC
            or version.nodes
            or version.steps
            or version.profile_id != receipt.profile_id
            or version.food_ingredient_id != receipt.ingredient_id
            or version.provenance != bundle.atomic_composition.provenance
            or vector.profile.food_ingredient_id != receipt.ingredient_id
            or vector.profile.source_version != bundle.profile.source_version
            or vector.profile.source_id != bundle.profile.source_id
            or vector.profile.is_current
            or vector.observations_json != bundle.vector.observations_json
            or {v.definition.code: v.amount for v in vector.values} != amounts
        ):
            raise RuntimeError(
                "Закреплённая версия расходится с квитанцией публикации."
            )
        for field in (*PROFILE_FIELDS, "fiber_g"):
            value = getattr(bundle.profile, field)
            expected = (
                value.quantize(NUTRIENT_QUANT, rounding=ROUNDING_MODE)
                if value is not None
                else None
            )
            if getattr(vector.profile, field) != expected:
                raise RuntimeError(
                    "Историческая точность проекции профиля расходится с исходным значением."
                )
        calc = ApplicabilityAwareCompositionCalculator(
            scope.compositions, scope.nutrient_vectors, scope.nutrient_registry
        )
        requested = set(amounts) | {"FIBER_TOTAL_DIETARY", "VITAMIN_C"}
        result = calc.calculate(
            version.id,
            registry_version=REGISTRY_V2,
            nutrient_codes=tuple(sorted(requested)),
        )
        if (
            result.output_mass_state != bundle.atomic_composition.input_state
            or result.output_mass_g != Decimal(100)
        ):
            raise RuntimeError(
                "Состояние взвешенного продукта или масса изменились при расчёте."
            )
        for nutrient in result.nutrients:
            exact = amounts.get(nutrient.definition.code)
            expected = (
                None
                if exact is None
                else exact.quantize(NUTRIENT_QUANT, rounding=ROUNDING_MODE)
            )
            if nutrient.per_100_g != expected:
                raise RuntimeError(
                    "Расчёт ATOMIC расходится с концентрацией подтверждённого поля."
                )


def process_catalogue(
    science_rows,
    identities,
    *,
    writer=None,
    reader=None,
    observation_trace=None,
    pair_resolver=None,
):
    """Classify every card. Publish first-cohort members before the wider eligible set."""
    if (writer is None) != (reader is None):
        raise ValueError("Для записи требуются рабочий каталог и независимое чтение.")
    counts = Counter()
    identities_by_reason = Counter()
    source_issues = Counter()
    fields_by_reason = Counter()
    numeric_outcomes = Counter()
    held_profiles = Counter()
    cohort_outcomes = Counter()
    accepted_codes = Counter()
    published_codes = Counter()
    origin_fields = Counter()
    vector_holds = Counter()
    receipts = []
    remaining = []
    classifications = {}

    def publish(bundle, cohort, result=None):
        row = classifications.get(bundle.profile.source_id)
        if writer is None:
            if row is not None:
                row["profile"] = "CANDIDATE"
            counts["candidate_profiles"] += 1
            if cohort:
                cohort_outcomes["CANDIDATE"] += 1
            return
        if result is None:
            try:
                result = publish_foodos_bundle(
                    writer, bundle, possible_name_match=identities.possible_name_match
                )
            except NutritionPublicationConflictError as exc:
                reason = getattr(exc, "reason", "WRITER_CONFLICT")
                if row is not None:
                    row["profile"] = reason
                held_profiles[reason] += 1
                if cohort:
                    cohort_outcomes[reason] += 1
                return
        _check_receipt(reader, bundle, result)
        outcome = "CREATED" if result.bundle_created else "REPLAY"
        if row is not None:
            row["profile"] = outcome
        counts["new_profiles" if result.bundle_created else "replayed_profiles"] += 1
        counts["new_ingredients"] += int(result.ingredient_created)
        counts["reused_ingredients"] += int(not result.ingredient_created)
        if result.bundle_created:
            published_codes.update(
                value.nutrient_code for value in bundle.vector.values
            )
        if cohort:
            cohort_outcomes[outcome] += 1
        receipts.append(
            {
                "fdc_id": bundle.profile.source_id,
                "canonical_code": bundle.ingredient.canonical_code,
                "ingredient_id": str(result.ingredient_id),
                "profile_id": str(result.profile_id),
                "composition_version_id": str(result.composition_version_id),
                "nutrient_values": result.nutrient_value_count,
                "outcome": outcome,
            }
        )

    def single(science, ingredient, semantic_key, reason, audit):
        cohort = science["cohort_minerals"]
        if reason:
            audit["profile"] = "NO_ADMITTED_IDENTITY"
            identities_by_reason[reason] += 1
            held_profiles["NO_ADMITTED_IDENTITY"] += 1
            if cohort:
                cohort_outcomes[reason] += 1
            return
        action = PublicationIngredientAction(ingredient.action)
        counts[action.value] += 1
        try:
            bundle = build_batch_bundle(science, ingredient, semantic_key)
        except HeldProfile as exc:
            audit["profile"] = str(exc)
            held_profiles[str(exc)] += 1
            if cohort:
                cohort_outcomes[str(exc)] += 1
            return
        if cohort:
            publish(bundle, True)
        else:
            remaining.append(bundle)

    for science in science_rows:
        counts["cards"] += 1
        counts["numeric_observations"] += science["numeric_observations"]
        numeric_outcomes.update(science["numeric_outcomes"])
        accepted_codes.update(science["fields"].keys())
        recovered = [
            code
            for code, field in science["fields"].items()
            if field.get("method_evidence", {}).get("policy") == ORIGIN_POLICY
        ]
        if recovered:
            counts["cards_with_sr_origin"] += 1
            origin_fields.update(recovered)
        for field in science["fields"].values():
            if conversion := field.get("unit_conversion"):
                vector_holds[conversion["publication_hold"]] += 1
        fields_by_reason.update(science["field_exceptions"])
        if science["source_issue"]:
            source_issues[science["source_issue"]] += 1
        cohort = science["cohort_minerals"]
        if cohort:
            counts["cohort_cards"] += 1
            counts["cohort_minerals"] += cohort
        ingredient, semantic_key, reason = identities.resolve(science)
        audit = {}
        if observation_trace is not None:
            rows = science["observation_decisions"]
            outcomes = Counter()
            for item in rows:
                outcomes[item["reason"]] += item["multiplicity"]
            if (
                outcomes != science["numeric_outcomes"]
                or outcomes.total() != science["numeric_observations"]
            ):
                raise RuntimeError(
                    "Построчные решения расходятся с итогами по числовым наблюдениям карточки."
                )
            if classifications:
                observation_trace.write(",")
            json.dump(str(science["card"]["fdc_id"]), observation_trace)
            observation_trace.write(":")
            json.dump(
                rows, observation_trace, ensure_ascii=False, separators=(",", ":")
            )
            classifications[str(science["card"]["fdc_id"])] = audit
            audit.update(
                {
                    "item_id": science["card"]["item_id"],
                    "source_issue": science["source_issue"],
                    "accepted_fields": sorted(science["fields"]),
                    "field_exceptions": science["field_exceptions"],
                    "identity": reason
                    if reason
                    else PublicationIngredientAction(ingredient.action).value,
                    "semantic_key": semantic_key,
                    "mass_state": science["mass_state"],
                    "cohort_minerals": cohort,
                }
            )
        if pair_resolver is not None and pair_resolver.capture(science):
            continue
        single(science, ingredient, semantic_key, reason, audit)

    pair_outcomes = Counter()
    if pair_resolver is not None:
        for unit in pair_resolver.decisions():
            if unit.reason:
                pair_outcomes[unit.reason] += 1
                for science in unit.rows:
                    audit = classifications.get(str(science["card"]["fdc_id"]), {})
                    single(science, *identities.resolve(science), audit)
                continue
            cohorts = {
                str(r["card"]["fdc_id"]): bool(r["cohort_minerals"]) for r in unit.rows
            }
            results = [None] * len(unit.bundles)
            refusal = None
            if writer is not None:
                from app.persistence.sqlalchemy_core.foodos_publication import (
                    publish_foodos_pair,
                )

                try:
                    results = publish_foodos_pair(
                        writer,
                        unit.proof,
                        unit.bundles,
                        verified_pair=pair_resolver.verified_pair,
                        possible_name_match=pair_resolver.possible_name_match,
                        conflicting_name_on_owner=pair_resolver.conflicting_name_on_owner,
                    )
                except NutritionPublicationConflictError as exc:
                    refusal = getattr(exc, "reason", "WRITER_CONFLICT")
            pair_outcomes[
                refusal or ("CANDIDATE" if writer is None else "ACCEPTED")
            ] += 1
            by_source = {
                b.profile.source_id: (b, r)
                for b, r in zip(unit.bundles, results, strict=True)
            }
            for member in unit.proof["members"]:
                source_id = str(member["fdc_id"])
                cohort = cohorts[source_id]
                audit = classifications.get(source_id, {})
                audit["semantic_key"] = unit.proof["semantic_key"]
                audit["pair_status"] = member["profile_status"]
                if refusal or source_id not in by_source:
                    reason = refusal or member["profile_status"]
                    audit["profile"] = reason
                    held_profiles[reason] += 1
                    if cohort:
                        cohort_outcomes[reason] += 1
                    continue
                bundle, receipt = by_source[source_id]
                action = PublicationIngredientAction(bundle.ingredient.action).value
                audit["identity"] = action
                counts[action] += 1
                publish(bundle, cohort, receipt)
    for bundle in remaining:
        publish(bundle, False)
    return {
        "mode": "APPLY" if writer is not None else "PREVIEW",
        "science_policy": "FOODOS_V7_BATCH_SCIENCE_2",
        "accepted_sr_origin_by_nutrient": origin_fields,
        "scientific_fields_held_from_v2": vector_holds,
        "foodos_zip_sha256": FOODOS_V7.zip_sha256,
        "counts": counts,
        "accepted_science_by_nutrient": accepted_codes,
        "new_values_by_nutrient": published_codes,
        "source_exceptions": source_issues,
        "field_exceptions": fields_by_reason,
        "numeric_observation_outcomes": numeric_outcomes,
        "identity_exceptions": identities_by_reason,
        "profile_exceptions": held_profiles,
        "cohort_outcomes": cohort_outcomes,
        "ndb_pair_outcomes": pair_outcomes,
        **(
            {
                "cards_by_usda_group": dict(pair_resolver.card_coverage),
                "ndb_pairs_by_usda_group": dict(pair_resolver.group_coverage),
            }
            if pair_resolver is not None
            else {}
        ),
        "receipts": receipts,
        **(
            {"classifications": classifications}
            if observation_trace is not None
            else {}
        ),
    }


def run(
    *,
    archive,
    database=None,
    foundation=None,
    sr_legacy=None,
    sr_ascii=None,
    search=None,
    apply=False,
    observation_trace=None,
    cooking_yields=None,
    yield_details=False,
):
    if cooking_yields is not None and (
        search is not None or observation_trace is not None
    ):
        raise ValueError(
            "Для маршрутов выхода USDA доступна отдельная проверка первичных данных."
        )
    if search is None and (foundation is None or sr_legacy is None):
        raise ValueError(
            "Для сверки выпуска укажите оба локальных первичных архива USDA."
        )
    if apply and (database is None or search is not None):
        raise ValueError("Для применения укажите каталог и режим пакетной обработки.")
    writer = reader = None
    try:
        if database is not None:
            database = database.resolve(strict=True)
            if not database.is_file() or any(
                database.samefile(path)
                for path in (archive, foundation, sr_legacy, sr_ascii)
                if path is not None
            ):
                raise ValueError(
                    "Выберите отдельный инициализированный каталог FamilyFoodOS."
                )
            reader = create_sqlite_engine(DatabaseConfig(path=database))
            if apply:
                writer = create_sqlite_engine(DatabaseConfig(path=database))
        with _snapshot(archive, FOODOS_V7) as connection:
            if cooking_yields is not None:
                release_rows = load_release(cooking_yields)
                report = assess_routes(
                    catalog_records(connection),
                    scan_science(connection, foundation, sr_legacy, sr_ascii=sr_ascii),
                    release_rows,
                    (lambda ids: linked_foods(reader, ids))
                    if reader is not None
                    else None,
                    details=yield_details,
                    evidence_directory=cooking_yields,
                    writer=writer,
                )
                return {**report, "operation": "APPLY" if apply else "SCREEN"}
            identities = CatalogueIdentities(connection, archive)
            if search is not None:
                rows = identities.search(search)
                links = (
                    linked_foods(reader, tuple(row["fdc_id"] for row in rows))
                    if reader is not None
                    else {}
                )
                return {
                    "matches": [
                        {
                            **row,
                            "persisted_links": links.get(row["fdc_id"], [])
                            if reader is not None
                            else None,
                        }
                        for row in rows
                    ]
                }
            rows = scan_science(
                connection,
                foundation,
                sr_legacy,
                details=observation_trace is not None,
                sr_ascii=sr_ascii,
                direct_names=identities.direct_names,
                grain_heads=identities.heads,
            )
            report = process_catalogue(
                rows,
                identities,
                writer=writer,
                reader=reader if apply else None,
                pair_resolver=NdbPairResolver(connection, identities),
                observation_trace=observation_trace,
            )
            if sr_ascii is not None:
                report["sr_ascii_sha256"] = ASCII_SHA256
            return report
    finally:
        if writer is not None:
            writer.dispose()
        if reader is not None:
            reader.dispose()


def main():
    parser = argparse.ArgumentParser(
        description="Пакетный просмотр, поиск или публикация FoodOS в локальном каталоге."
    )
    parser.add_argument("--foodos-zip", dest="archive", type=Path, required=True)
    parser.add_argument("--foundation", type=Path)
    parser.add_argument("--sr-legacy", type=Path)
    parser.add_argument(
        "--sr-ascii",
        type=Path,
        help="Закреплённый оригинальный архив SR Legacy ASCII для восстановления класса происхождения.",
    )
    parser.add_argument(
        "--database",
        type=Path,
        help="Существующий инициализированный неперсональный каталог.",
    )
    parser.add_argument(
        "--details",
        action="store_true",
        help="Добавить решения и причины удержания по каждой карточке.",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--cooking-yields",
        type=Path,
        help="Каталог четырёх закреплённых файлов USDA Cooking Yields Release 2 для проверки маршрутов.",
    )
    mode.add_argument("--search", help="FI, FDC или русский поисковый термин.")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Записать допущенные профили. По умолчанию только просмотр.",
    )
    args = vars(parser.parse_args())
    details = args.pop("details")
    try:
        if args["cooking_yields"] is not None:
            args["yield_details"] = details
        elif details and args["search"] is None:
            # The full source trace is private and can exceed memory. Spool one
            # card at a time, then emit the complete JSON after a successful run.
            with TemporaryFile(mode="w+t", encoding="utf-8") as trace:
                report = run(**args, observation_trace=trace)
                prefix = json.dumps(report, ensure_ascii=False, sort_keys=True)
                sys.stdout.write(prefix[:-1] + ',"observation_decisions_by_fdc":{')
                trace.seek(0)
                shutil.copyfileobj(trace, sys.stdout)
                sys.stdout.write("}}\n")
            return
        report = run(**args)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Операция не выполнена. {exc}\n")
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
