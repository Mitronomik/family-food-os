"""Persist and replay a single qualified Release 2 application under a catalogue write lock."""

import json
from decimal import Decimal, localcontext
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.domain.food_composition import (
    CompositionKind,
    CompositionNode,
    CompositionProvenance,
    CompositionStep,
    CompositionUnavailableError,
    FoodCompositionVersion,
    FoodTransformation,
    MassState,
    SeasonScope,
    TransformationApplicability,
    YieldModel,
    calculation_context,
    exact_product,
)
from app.domain.nutrient_vector import V2_REGISTRY_VERSION
from app.domain.nutrient_vector_backfill_v1 import canonical_json
from app.persistence.sqlalchemy_core.food_composition_scope import (
    SqlAlchemyCompositionReadScope,
)
from app.persistence.sqlalchemy_core.food_composition_tables import versions
from app.persistence.sqlalchemy_core.foodos_publication import (
    FoodOSPublicationConflict,
    _reserved_write,
    linked_foods,
)
from app.services.food_composition import ApplicabilityAwareCompositionCalculator


def _output(scope, version_id, season):
    calculator = ApplicabilityAwareCompositionCalculator(
        scope.compositions, scope.nutrient_vectors, scope.nutrient_registry
    )
    return calculator.calculate(
        version_id,
        registry_version=V2_REGISTRY_VERSION,
        nutrient_codes=("PROTEIN",),
        season_reference=season,
    )


def apply_qualified(
    engine, row, route, evidence, policy, contract_digest, verified_evidence
):
    assignment = evidence["assignment"]
    food_id = UUID(assignment["food_id"])
    atom_id = UUID(assignment["atomic_id"])
    profile_id = UUID(assignment["profile_id"])
    assigned_grams = Decimal(assignment["input_mass_g"])
    raw_fdc = route["raw_fdc_id"]
    factor = exact_product(Decimal(row["percent"]), Decimal("0.01"))
    season = assignment["season_reference"]

    def write(scope):
        if verified_evidence() != evidence:
            raise FoodOSPublicationConflict("APPLICATION_EVIDENCE_CHANGED")
        repo = scope.compositions
        owners = linked_foods(engine, (raw_fdc,)).get(raw_fdc, ())
        if (
            len(owners) != 1
            or owners[0]["food_ingredient_id"] != str(food_id)
            or not owners[0]["is_active"]
        ):
            raise FoodOSPublicationConflict("CANONICAL_OWNER_UNPROVEN")
        base = repo.get(atom_id)
        if base.profile_id != profile_id:
            raise FoodOSPublicationConflict("APPLICATION_SUBJECT_UNPROVEN")
        vector = scope.nutrient_vectors.get(profile_id)
        edition = (
            f"{assignment['raw_edition']}@sha256:{assignment['raw_release_sha256']}"
        )
        if (
            base.food_ingredient_id != food_id
            or base.kind != CompositionKind.ATOMIC
            or base.input_state != MassState.RAW
            or base.steps
            or base.nodes
            or vector.registry_version != V2_REGISTRY_VERSION
            or vector.profile.food_ingredient_id != food_id
            or vector.profile.source_name != "USDA_FDC"
            or vector.profile.source_id != str(raw_fdc)
            or vector.profile.source_version != edition
        ):
            raise FoodOSPublicationConflict("APPLICATION_SUBJECT_UNPROVEN")
        fields = json.loads(vector.observations_json)
        if not fields or any(
            f.get("fdc_id") != raw_fdc
            or f.get("item_id") != evidence["raw_fi"]
            or f.get("release_sha256") != assignment["raw_release_sha256"]
            or f.get("mass_state") != "RAW"
            or f.get("ndb") != evidence["raw_ndb"]
            for f in fields
        ):
            raise FoodOSPublicationConflict("APPLICATION_SUBJECT_UNPROVEN")
        # Each versioned assignment has its own output on this route and RAW pin.
        # Allocate the integer revision under the same catalogue write lock.
        namespace = uuid5(
            NAMESPACE_URL,
            canonical_json(
                [
                    "familyfoodos/usda-release2",
                    str(atom_id),
                    route["route_id"],
                    assignment["application_reference"],
                ]
            ),
        )
        output_id = uuid5(namespace, "composition")
        try:
            existing = repo.get(output_id)
        except CompositionUnavailableError as exc:
            if exc.issue_code != "COMPOSITION_DEPENDENCY_MISSING":
                raise
            existing = None
        target = (
            existing.version
            if existing
            else scope.adapter_connection.execute(
                select(func.max(versions.c.version)).where(
                    versions.c.food_ingredient_id == food_id
                )
            ).scalar_one()
            + 1
        )
        # Exact rows and semantic source pins are immutable. If another
        # assignment is added to a later reviewed extract, the existing seal
        # retains the original package hashes for historical verification.
        package_pins = {k: evidence[k] for k in ("study_sha256", "assignment_sha256")}
        origin = canonical_json(
            {
                "contract": "docs/family-food/foodos-usda-cooking-yields-release-2.md",
                **package_pins,
            }
        )
        if existing:
            origin = existing.provenance.review_reference
        provenance = CompositionProvenance(
            "USDA_COOKING_YIELDS_RELEASE_2",
            policy,
            canonical_json(
                {
                    "verified_inputs": {
                        k: v for k, v in evidence.items() if k not in package_pins
                    },
                    "route": route["route_id"],
                    "contract_sha256": contract_digest,
                    "release_row": row,
                    "source_doi": "10.15482/USDA.ADC/1409031",
                }
            ),
            origin,
        )
        model = YieldModel(
            uuid5(namespace, "yield"),
            1,
            factor,
            MassState.RAW,
            MassState.COOKED,
            provenance,
        )
        transform = FoodTransformation(
            uuid5(
                NAMESPACE_URL,
                canonical_json(
                    [
                        "familyfoodos/usda-release2/assignment",
                        assignment["application_reference"],
                    ]
                ),
            ),
            1,
            "USDA_HOT_MASS",
            MassState.RAW,
            MassState.COOKED,
            provenance,
            model.id,
        )
        app = TransformationApplicability(
            transform.id,
            food_id,
            None,
            SeasonScope(assignment["season_scope"]),
            season,
            f"USDA_COOKING_YIELDS_RELEASE_2/row/{row['csv_row']}",
            provenance,
        )
        output = FoodCompositionVersion(
            output_id,
            food_id,
            target,
            CompositionKind.COMPOSITE,
            MassState.RAW,
            provenance,
            nodes=(
                CompositionNode(
                    uuid5(namespace, "raw-node"),
                    0,
                    atom_id,
                    assigned_grams,
                    MassState.RAW,
                ),
            ),
            steps=(CompositionStep(uuid5(namespace, "step"), 0, transform.id),),
        )
        if existing is None:
            try:
                repo.transformation(transform.id)
            except CompositionUnavailableError as exc:
                if exc.issue_code != "COMPOSITION_DEPENDENCY_MISSING":
                    raise
            else:
                raise FoodOSPublicationConflict("YIELD_VERSION_CONFLICT")
            repo.add_yield_model(model)
            repo.add_transformation(transform)
            repo.add_applicability(app)
            repo.add_versions_for_registry((output,), V2_REGISTRY_VERSION)
        elif (
            existing != output
            or repo.yield_model(model.id) != model
            or repo.transformation(transform.id) != transform
            or repo.applicability(transform.id) != app
        ):
            raise FoodOSPublicationConflict("YIELD_VERSION_CONFLICT")
        result = _output(scope, output.id, season)
        if (
            result.output_mass_state != MassState.COOKED
            or result.input_mass_g != assigned_grams
            or result.output_mass_g != exact_product(assigned_grams, factor)
            or result.retention_profiles
            or result.nutrients[0].amount is not None
        ):
            raise FoodOSPublicationConflict("YIELD_CALCULATION_CONFLICT")
        scope.commit()
        return existing is None, output.id, result

    try:
        # Legacy profile hydration quantizes its projection in the active
        # context. Use the same deterministic context as the V2 calculator.
        with localcontext(calculation_context()):
            created, output_id, calculation = _reserved_write(
                engine, write, "YIELD_VERSION_CONFLICT"
            )
    except CompositionUnavailableError as exc:
        raise FoodOSPublicationConflict(exc.issue_code) from exc
    except IntegrityError as exc:
        raise FoodOSPublicationConflict("YIELD_VERSION_CONFLICT") from exc
    with SqlAlchemyCompositionReadScope(engine) as read:
        if _output(read, output_id, season) != calculation:
            raise RuntimeError("Холодный расчёт расходится с записанной версией.")
    return {
        "outcome": "CREATED" if created else "REPLAY",
        "composition_version_id": str(output_id),
        "model_id": str(calculation.yield_models[0].id),
        "expected_hot_mass_g": str(calculation.output_mass_g),
    }
