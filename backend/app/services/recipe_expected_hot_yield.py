"""Read-only, process-qualified expected hot mass of one exact recipe line."""

import json
import re
from dataclasses import dataclass, field, fields
from decimal import Decimal, InvalidOperation, localcontext
from uuid import UUID

from app.domain import usda_cooking_yields_release2 as release
from app.domain.food_composition import (
    CompositionKind,
    CompositionResult,
    CompositionUnavailableError,
    MassState,
    calculation_context,
    exact_product,
    snapshot_digest,
)
from app.domain.nutrient_vector import NutrientVectorUnavailableError
from app.domain.recipe_nutrition_v2 import (
    COMPOSITION_CALCULATION_VERSION,
    NUTRIENT_CODES,
    NUTRIENT_SET_VERSION,
    RECIPE_CALCULATION_VERSION,
    REGISTRY_VERSION,
    CanonicalPreparedRecipeVersionNutrition,
    PreparedRecipeNutritionAuthority,
    RecipeIngredientCompositionBinding,
)
from app.domain.units import UnitCode
from app.services.food_composition import ApplicabilityAwareCompositionCalculator

VERSION = "RECIPE_EXPECTED_HOT_LINE_V1"
_SOURCE = "USDA_COOKING_YIELDS_RELEASE_2"
_SOURCE_VERSION = release.POLICY
_WHOLE = frozenset(
    (
        "complete_composition",
        "recipe_scale",
        "final_hot_output",
        "no_other_mass_changes",
    )
)
# Accepted recipe-process extracts are pinned independently of the submitted
# package. No production recipe assignment has been accepted for Release 2.
_REVIEWED_PACKAGES: frozenset[tuple[str, str]] = frozenset()


@dataclass(frozen=True)
class HotYieldPins:
    recipe_version_id: UUID
    recipe_version: int
    source_name: str
    source_recipe_id: str
    source_version: str
    source_document_sha256: str
    row_id: UUID
    position: int
    food_id: UUID
    terminal_id: UUID
    terminal_version: int
    atomic_id: UUID
    atomic_version: int
    profile_id: UUID
    transformation_id: UUID
    transformation_version: int
    yield_model_id: UUID
    yield_model_version: int
    raw_fi: str
    raw_fdc: int
    hot_fi: str
    hot_fdc: int
    route_id: str
    application_reference: str
    provenance_sha256: str
    registry_version: str = REGISTRY_VERSION
    calculator_version: str = COMPOSITION_CALCULATION_VERSION
    nutrient_set_version: str = NUTRIENT_SET_VERSION


@dataclass(frozen=True)
class ProcessFinding:
    condition: str
    matched_value: str
    recipe_locator: str
    step_positions: tuple[int, ...]


@dataclass(frozen=True)
class ReviewedRecipeProcess:
    pins: HotYieldPins
    raw_edible_g: Decimal
    source_measure: str
    normalization_note: str | None
    prep_note: str | None
    raw_edible_locator: str
    product_description: str
    product_identity_locator: str
    method: str
    # Position and exact instruction bind the reviewed operations to this edition.
    steps: tuple[tuple[int, str], ...]
    findings: tuple[ProcessFinding, ...]
    season_reference: str | None
    base_servings: Decimal
    equal_division_locator: str | None
    whole_dish: tuple[tuple[str, str], ...] = ()
    # Separate reviewed basis may link an untransformed INPUT composition to
    # precisely this measured RAW input. No current-profile substitution.
    compatible_input_id: UUID | None = None
    compatible_input_locator: str | None = None


@dataclass(frozen=True)
class ReviewedHotYieldPackage:
    revision: str
    assignments: tuple[ReviewedRecipeProcess, ...]
    sources: release.SourceMaterial | None = field(
        default=None, repr=False, compare=False
    )

    def manifest_digest(self) -> str:
        # Source bytes have independent scientific pins; pin only the recipe assignment here.
        return snapshot_digest((self.revision, self.assignments))


@dataclass(frozen=True)
class HotYieldShare:
    numerator_g: Decimal
    denominator: Decimal
    grams: Decimal


@dataclass(frozen=True)
class HotYieldSource:
    policy_version: str
    dataset_doi: str
    csv_row: int
    xlsx_row: int
    study_id: str
    methodology_page: int
    evidence_scope: str
    samples: int
    percent: Decimal
    observed_minimum_percent: Decimal | None
    observed_maximum_percent: Decimal | None
    raw_ndb: str
    hot_ndb: str
    raw_edition: str
    hot_edition: str
    raw_release_sha256: str
    hot_release_sha256: str
    foodos_sqlite_sha256: str
    foodos_zip_sha256: str
    contract_sha256: str
    source_files: tuple[tuple[str, str], ...]
    study_package_sha256: str
    source_assignment_sha256: str


@dataclass(frozen=True)
class ExpectedHotYield:
    pins: HotYieldPins
    package_revision: str | None
    package_sha256: str | None
    binding_pin: str | None
    issue: str | None
    version: str = VERSION
    requested_share_pin: str | None = None
    recipe_source_verified: bool = False
    prepared_pin: str | None = None
    binding: RecipeIngredientCompositionBinding | None = None
    composition: CompositionResult | None = None
    source: HotYieldSource | None = None
    assignment: ReviewedRecipeProcess | None = None
    expected_line_g: Decimal | None = None
    mean_portion: HotYieldShare | None = None
    individual_portion: HotYieldShare | None = None
    whole_dish_g: Decimal | None = None
    whole_base_portion: HotYieldShare | None = None
    whole_individual_portion: HotYieldShare | None = None
    mean_issue: str | None = None
    individual_issue: str | None = None
    whole_dish_issue: str | None = None
    source_output_g: Decimal | None = None
    source_output_text: str | None = None
    independent_prepared_nutrition: CanonicalPreparedRecipeVersionNutrition | None = (
        None
    )
    independent_prepared_issue: str | None = None
    independent_prepared_authority: PreparedRecipeNutritionAuthority | None = None


class _Hold(ValueError):
    pass


def _require(ok, reason):
    if not ok:
        raise _Hold(reason)


def _locator(value):
    return (
        isinstance(value, str)
        and bool(value.strip())
        and value.strip().casefold() not in {"unknown", "n/a", "unspecified", "null"}
    )


def _share_pin(k: Decimal | None) -> str:
    if k is None:
        return "ABSENT"
    if not isinstance(k, Decimal):
        # The API accepts only Decimal or absence. An unsupported input cannot
        # replay a versioned numeric request, even with an identical rendering.
        return "UNSUPPORTED_TYPE"
    if not k.is_finite():
        return str(k)
    if k.is_zero():
        return "0"
    sign, digits, exponent = k.as_tuple()
    coefficient = "".join(str(digit) for digit in digits)
    significant = coefficient.rstrip("0")
    return f"{sign}:{significant}:{exponent + len(coefficient) - len(significant)}"


def prepared_authority_pin(authority: PreparedRecipeNutritionAuthority | None) -> str:
    if authority is None:
        return "ABSENT"
    # Includes the sealed value-set digest and its denominator and source pins.
    return snapshot_digest(
        tuple(
            (
                field.name,
                authority.created_at.isoformat()
                if field.name == "created_at"
                else getattr(authority, field.name),
            )
            for field in fields(authority)
        )
    )


def _observed_limit(value: str | None) -> Decimal | None:
    # USDA Release 2 uses "n/a" when an observed limit was not published.
    if value in (None, "", "n/a"):
        return None
    limit = Decimal(value)
    _require(limit.is_finite() and limit >= 0, "SOURCE_RANGE_INVALID")
    return limit


def _pin(binding):
    if binding is None:
        return "ABSENT"
    return snapshot_digest(
        (
            binding.recipe_ingredient_id,
            binding.composition_version_id,
            binding.registry_version,
            binding.nutrient_set_version,
            binding.composition_calculation_version,
            binding.recipe_calculation_version,
            binding.created_at.isoformat(),
        )
    )


def _verified_recipe(scope, pins: HotYieldPins):
    detail = scope.versions.get_detail(pins.recipe_version_id)
    _require(detail is not None, "RECIPE_VERSION_UNAVAILABLE")
    version = detail.version
    _require(
        version.verification_status.value == "SOURCE_VERIFIED"
        and version.rights_review_status.value == "REVIEWED",
        "RECIPE_SOURCE_UNQUALIFIED",
    )
    _require(
        (
            version.id,
            version.version_number,
            version.source_name,
            version.source_recipe_id,
            version.source_version,
            version.source_document_sha256,
        )
        == (
            pins.recipe_version_id,
            pins.recipe_version,
            pins.source_name,
            pins.source_recipe_id,
            pins.source_version,
            pins.source_document_sha256,
        ),
        "RECIPE_SOURCE_PIN_CONFLICT",
    )
    return detail


def _recipe(detail, pins: HotYieldPins, process: ReviewedRecipeProcess):
    version = detail.version
    rows = [row for row in detail.ingredients if row.id == pins.row_id]
    _require(
        len(rows) == 1
        and rows[0].position == pins.position
        and rows[0].food_ingredient_id == pins.food_id,
        "RECIPE_ROW_PIN_CONFLICT",
    )
    row = rows[0]
    _require(
        not row.optional
        and row.unit is UnitCode.GRAM
        and row.quantity == process.raw_edible_g
        and process.raw_edible_g.is_finite()
        and process.raw_edible_g > 0
        and _locator(process.raw_edible_locator)
        and (row.source_amount_text, row.normalization_note, row.prep_note)
        == (process.source_measure, process.normalization_note, process.prep_note),
        "RAW_EDIBLE_RECIPE_MASS_UNPROVEN",
    )
    actual = {step.position: step.instruction for step in detail.steps}
    _require(
        process.steps
        and len(dict(process.steps)) == len(process.steps)
        and all(
            actual.get(position) == instruction
            for position, instruction in process.steps
        ),
        "RECIPE_STEPS_UNPROVEN",
    )
    _require(version.base_servings == process.base_servings, "RECIPE_SCALE_CONFLICT")
    return row


def _verify_published_inputs(sources, edition, row, study, assignment, pins):
    _require(sources is not None, "SOURCE_EVIDENCE_BYTES_UNAVAILABLE")
    try:
        if len(sources.primary) != len(release.FILES):
            raise ValueError("Unexpected primary file set.")
        primary_rows = release.release_rows(dict(sources.primary))
        studies, _ = release.extract_rows(sources.study, edition.study, "csv_row")
        assignments, _ = release.extract_rows(
            sources.assignments, edition.assignment, "route_id"
        )
    except (AttributeError, TypeError, KeyError, ValueError) as exc:
        raise _Hold("SOURCE_EVIDENCE_BYTES_CONFLICT") from exc
    selected_rows = [
        actual
        for actual in primary_rows.get(row["ndb"], ())
        if actual["csv_row"] == row["csv_row"]
    ]
    _require(selected_rows == [row], "SOURCE_PRIMARY_ROW_CONFLICT")
    _require(studies.get(row["csv_row"]) == [study], "SOURCE_STUDY_ENTRY_CONFLICT")
    # Identical duplicate references are coalesced by the source publisher.
    entries = [
        entry
        for group in assignments.values()
        for entry in group
        if entry.get("application_reference") == pins.application_reference
    ]
    _require(
        entries
        and all(entry == assignment for entry in entries)
        and assignment["route_id"] == pins.route_id,
        "SOURCE_ASSIGNMENT_ENTRY_CONFLICT",
    )


def _route(
    scope,
    pins: HotYieldPins,
    process: ReviewedRecipeProcess,
    sources: release.SourceMaterial | None,
):
    root = scope.compositions.get(pins.terminal_id)
    atom = scope.compositions.get(pins.atomic_id)
    _require(
        (
            root.id,
            root.version,
            root.food_ingredient_id,
            root.kind,
            root.input_state,
            root.profile_id,
        )
        == (
            pins.terminal_id,
            pins.terminal_version,
            pins.food_id,
            CompositionKind.COMPOSITE,
            MassState.RAW,
            None,
        )
        and len(root.nodes) == len(root.steps) == 1,
        "TERMINAL_COMPOSITION_CONFLICT",
    )
    node = root.nodes[0]
    step = root.steps[0]
    _require(
        (node.position, node.child_version_id, node.mass_state, node.input_mass_g)
        == (0, pins.atomic_id, MassState.RAW, process.raw_edible_g)
        and (step.position, step.transformation_id) == (0, pins.transformation_id),
        "ASSIGNED_GRAPH_CONFLICT",
    )
    _require(
        (
            atom.id,
            atom.version,
            atom.food_ingredient_id,
            atom.kind,
            atom.input_state,
            atom.profile_id,
        )
        == (
            pins.atomic_id,
            pins.atomic_version,
            pins.food_id,
            CompositionKind.ATOMIC,
            MassState.RAW,
            pins.profile_id,
        )
        and not atom.nodes
        and not atom.steps
        and scope.compositions.atomic_ids_for_profile(pins.profile_id) == (atom.id,),
        "RAW_ATOMIC_PIN_CONFLICT",
    )
    transformation = scope.compositions.transformation(pins.transformation_id)
    app = scope.compositions.applicability(pins.transformation_id)
    model = scope.compositions.yield_model(pins.yield_model_id)
    _require(
        (
            transformation.id,
            transformation.version,
            transformation.transformation_type,
            transformation.input_state,
            transformation.output_state,
            transformation.yield_model_id,
            transformation.retention_profile_id,
        )
        == (
            pins.transformation_id,
            pins.transformation_version,
            "USDA_HOT_MASS",
            MassState.RAW,
            MassState.COOKED,
            pins.yield_model_id,
            None,
        )
        and (model.id, model.version, model.input_state, model.output_state)
        == (
            pins.yield_model_id,
            pins.yield_model_version,
            MassState.RAW,
            MassState.COOKED,
        )
        and (
            app.transformation_id,
            app.food_ingredient_id,
            app.retention_registry_version,
        )
        == (transformation.id, pins.food_id, None),
        "YIELD_TRANSFORMATION_PIN_CONFLICT",
    )
    provenance = root.provenance
    _require(
        app.provenance == model.provenance == transformation.provenance == provenance
        and provenance.source == _SOURCE
        and provenance.source_version == _SOURCE_VERSION
        and snapshot_digest(provenance) == pins.provenance_sha256,
        "SOURCE_PROVENANCE_CONFLICT",
    )
    evidence = json.loads(provenance.evidence_reference)
    verified = evidence["verified_inputs"]
    assignment = verified["assignment"]
    study = verified["study"]
    row = evidence["release_row"]
    _require(
        evidence["source_doi"] == "10.15482/USDA.ADC/1409031"
        and evidence["route"] == assignment["route_id"] == pins.route_id
        and assignment["application_reference"] == pins.application_reference
        and (
            verified["raw_fi"],
            verified["hot_fi"],
            assignment["raw_fdc_id"],
            assignment["hot_fdc_id"],
        )
        == (pins.raw_fi, pins.hot_fi, pins.raw_fdc, pins.hot_fdc)
        and pins.raw_fdc != pins.hot_fdc
        and pins.raw_fi != pins.hot_fi
        and (assignment["food_id"], assignment["atomic_id"], assignment["profile_id"])
        == (str(pins.food_id), str(pins.atomic_id), str(pins.profile_id))
        and Decimal(assignment["input_mass_g"]) == process.raw_edible_g,
        "SOURCE_APPLICATION_PIN_CONFLICT",
    )
    _require(
        row["description"] == assignment["description"] == process.product_description
        and _locator(process.product_identity_locator)
        and row["method"] == assignment["method"] == process.method
        and int(row["samples"]) > 1
        and exact_product(Decimal(row["percent"]), Decimal("0.01")) == model.factor
        and app.evidence_scope_id
        == f"USDA_COOKING_YIELDS_RELEASE_2/row/{row['csv_row']}"
        and app.season_scope.value
        == assignment["season_scope"]
        == study["season_scope"]
        and app.season_reference
        == process.season_reference
        == assignment["season_reference"],
        "SOURCE_PROCESS_CONFLICT",
    )
    if app.season_scope.value == "ALL_SEASONS":
        _require(
            study.get("season_reference") is None
            and _locator(study.get("season_evidence_reference"))
            and _locator(assignment.get("season_evidence_reference"))
            and study["season_evidence_reference"]
            != assignment["season_evidence_reference"],
            "SOURCE_SEASON_UNPROVEN",
        )
    else:
        _require(
            _locator(study.get("season_reference"))
            and study["season_reference"] == process.season_reference,
            "SOURCE_SEASON_UNPROVEN",
        )
    positions = dict(process.steps).keys()
    findings = {
        finding.condition: finding.matched_value
        for finding in process.findings
        if _locator(finding.recipe_locator)
        and _locator(finding.matched_value)
        and finding.step_positions
        and set(finding.step_positions) <= positions
    }
    _require(
        len(process.findings) == len(release.PROCESS_CONDITIONS)
        and set(findings) == release.PROCESS_CONDITIONS
        and findings == study["conditions"] == assignment["conditions"]
        and findings["Wcr_basis"] == "RAW_EDIBLE_AFTER_TRIM"
        and findings["Wch_basis"] == "HOT_EDIBLE_SEPARATED",
        "RECIPE_PROCESS_MATCH_UNPROVEN",
    )
    vector = scope.nutrient_vectors.get(pins.profile_id)
    _require(
        (
            vector.profile.food_ingredient_id,
            vector.profile.source_name,
            vector.profile.source_id,
            vector.profile.source_version,
        )
        == (
            pins.food_id,
            "USDA_FDC",
            str(pins.raw_fdc),
            f"{assignment['raw_edition']}@sha256:{assignment['raw_release_sha256']}",
        )
        and vector.registry_version == pins.registry_version,
        "RAW_PROFILE_PIN_CONFLICT",
    )
    observations = json.loads(vector.observations_json)
    _require(
        observations
        and all(
            x.get("fdc_id") == pins.raw_fdc
            and x.get("item_id") == pins.raw_fi
            and x.get("ndb") == verified["raw_ndb"]
            and x.get("foodos_zip_sha256") == verified["foodos_zip_sha256"]
            and x.get("foodos_sqlite_sha256") == verified["foodos_sqlite_sha256"]
            and x.get("release_sha256") == assignment["raw_release_sha256"]
            and x.get("mass_state") == "RAW"
            for x in observations
        ),
        "RAW_PROFILE_BASIS_CONFLICT",
    )
    _require(vector.profile.basis_grams == Decimal("100"), "RAW_PROFILE_BASIS_CONFLICT")
    review = json.loads(provenance.review_reference)
    _require(
        review["contract"] == "docs/family-food/foodos-usda-cooking-yields-release-2.md"
        and review["study_sha256"] != review["assignment_sha256"]
        and assignment["csv_row"] == row["csv_row"]
        and evidence["contract_sha256"] == release.CONTRACT_SHA256
        and study["study_id"] == assignment["study_id"]
        and study["primary"]
        == {
            k: row[k]
            for k in (
                "csv_row",
                "xlsx_row",
                "ndb",
                "description",
                "method",
                "samples",
                "percent",
                "year",
            )
        }
        and type(study["methodology_page"]) is int
        and study["source_sha256"]
        == {name: pin[1] for name, pin in release.FILES.items()}
        and 1
        <= study["methodology_page"]
        <= release.PDF_PAGE_COUNTS.get(release.FILES[release.METHODOLOGY][1], 0)
        and re.fullmatch(r"[0-9]{1,5}", verified["hot_ndb"].strip())
        and verified["hot_ndb"].strip().zfill(5) == row["ndb"],
        "SOURCE_EXTRACT_CONFLICT",
    )
    editions = [
        pair
        for pair in release.REVIEWED_EXTRACT_EDITIONS
        if pair.matches(review["study_sha256"], review["assignment_sha256"])
    ]
    _require(bool(editions), "SOURCE_EVIDENCE_EDITION_UNAVAILABLE")
    _verify_published_inputs(sources, editions[0], row, study, assignment, pins)
    _require(
        release.assignment_matches_route(
            assignment,
            pins.route_id,
            pins.raw_fi,
            pins.raw_fdc,
            pins.hot_fi,
            pins.hot_fdc,
        ),
        "RECIPE_ROUTE_ENDPOINTS_UNPROVEN",
    )
    ids = release.published_ids(atom.id, pins.route_id, pins.application_reference)
    _require(
        (root.id, model.id, transformation.id, node.id, step.id)
        == (ids.composition, ids.model, ids.transformation, ids.node, ids.step),
        "SOURCE_GRAPH_IDENTITY_CONFLICT",
    )
    hashes = (
        assignment["raw_release_sha256"],
        assignment["hot_release_sha256"],
        verified["foodos_sqlite_sha256"],
        verified["foodos_zip_sha256"],
        review["study_sha256"],
        review["assignment_sha256"],
        *study["source_sha256"].values(),
    )
    _require(
        len(study["source_sha256"]) == 4
        and all(
            isinstance(digest_value, str)
            and re.fullmatch(r"[a-f0-9]{64}", digest_value)
            for digest_value in hashes
        )
        and all(
            _locator(x)
            for x in (
                assignment["input_mass_reference"],
                assignment["raw_edition"],
                assignment["hot_edition"],
                verified["raw_ndb"],
                verified["hot_ndb"],
            )
        ),
        "SOURCE_EXTRACT_CONFLICT",
    )
    source = HotYieldSource(
        provenance.source_version,
        evidence["source_doi"],
        row["csv_row"],
        row["xlsx_row"],
        study["study_id"],
        study["methodology_page"],
        app.evidence_scope_id,
        int(row["samples"]),
        Decimal(row["percent"]),
        _observed_limit(row.get("minimum")),
        _observed_limit(row.get("maximum")),
        verified["raw_ndb"],
        verified["hot_ndb"],
        assignment["raw_edition"],
        assignment["hot_edition"],
        assignment["raw_release_sha256"],
        assignment["hot_release_sha256"],
        verified["foodos_sqlite_sha256"],
        verified["foodos_zip_sha256"],
        evidence["contract_sha256"],
        tuple(sorted(study["source_sha256"].items())),
        review["study_sha256"],
        review["assignment_sha256"],
    )
    return root, source


def _binding_ok(scope, binding, pins, process):
    if binding is None:
        return
    _require(
        (
            binding.recipe_ingredient_id,
            binding.registry_version,
            binding.nutrient_set_version,
            binding.composition_calculation_version,
            binding.recipe_calculation_version,
        )
        == (
            pins.row_id,
            pins.registry_version,
            pins.nutrient_set_version,
            pins.calculator_version,
            RECIPE_CALCULATION_VERSION,
        ),
        "EXISTING_BINDING_CONFLICT",
    )
    _require(
        binding.composition_version_id == process.compatible_input_id
        and _locator(process.compatible_input_locator),
        "EXISTING_BINDING_CONFLICT",
    )
    version = scope.compositions.get(binding.composition_version_id)
    _require(
        version.food_ingredient_id == pins.food_id
        and version.input_state == MassState.INPUT
        and version.kind == CompositionKind.COMPOSITE
        and not version.steps
        and len(version.nodes) == 1
        and version.nodes[0].child_version_id == pins.atomic_id
        and version.nodes[0].input_mass_g == process.raw_edible_g
        and version.nodes[0].mass_state == MassState.RAW,
        "EXISTING_BINDING_CONFLICT",
    )


def _share(numerator_g: Decimal, servings: Decimal) -> HotYieldShare:
    return HotYieldShare(numerator_g, servings, numerator_g / servings)


def calculate_expected_hot_yield(
    scope,
    pins: HotYieldPins,
    package: ReviewedHotYieldPackage | None,
    k: Decimal | None,
    prior: ExpectedHotYield | None,
) -> ExpectedHotYield:
    """Resolve all dependent facts on one DB snapshot. No latest lookup or mutation."""
    binding = None
    binding_pin = None
    share_pin = _share_pin(k)
    verified_recipe = False
    revision = package.revision if package else None
    digest = package.manifest_digest() if package else None
    try:
        detail = _verified_recipe(scope, pins)
        verified_recipe = True
        accepted = {
            trusted_digest
            for trusted_revision, trusted_digest in _REVIEWED_PACKAGES
            if trusted_revision == revision
        }
        _require(
            package is not None and accepted, "NO_REVIEWED_RECIPE_PROCESS_ASSIGNMENT"
        )
        _require(accepted == {digest}, "REVIEWED_PACKAGE_DIGEST_CONFLICT")
        matches = [process for process in package.assignments if process.pins == pins]
        _require(len(matches) == 1, "ASSIGNMENT_PIN_CONFLICT")
        process = matches[0]
        _require(
            (pins.registry_version, pins.calculator_version, pins.nutrient_set_version)
            == (
                REGISTRY_VERSION,
                COMPOSITION_CALCULATION_VERSION,
                NUTRIENT_SET_VERSION,
            ),
            "CALCULATION_VERSION_CONFLICT",
        )
        with localcontext(calculation_context()):
            row = _recipe(detail, pins, process)
            binding = scope.bindings.get(row.id)
            binding_pin = _pin(binding)
            if prior is not None:
                # A conflict receipt records an attempt to switch pins. Only a
                # new request may select a different binding, share, or package.
                if prior.issue in {
                    "STALE_BINDING",
                    "REPLAY_SHARE_CONFLICT",
                    "REPLAY_PIN_CONFLICT",
                }:
                    raise _Hold(prior.issue)
                _require(
                    (
                        prior.version,
                        prior.pins,
                        prior.package_revision,
                        prior.package_sha256,
                    )
                    == (VERSION, pins, revision, digest),
                    "REPLAY_PIN_CONFLICT",
                )
                _require(
                    share_pin != "UNSUPPORTED_TYPE"
                    and prior.requested_share_pin == share_pin,
                    "REPLAY_SHARE_CONFLICT",
                )
                _require(prior.binding_pin == binding_pin, "STALE_BINDING")
            _binding_ok(scope, binding, pins, process)
            try:
                root, source = _route(scope, pins, process, package.sources)
            except (_Hold, CompositionUnavailableError, NutrientVectorUnavailableError):
                raise
            except (
                KeyError,
                TypeError,
                AttributeError,
                InvalidOperation,
                ValueError,
            ) as exc:
                raise _Hold("SOURCE_EVIDENCE_INVALID") from exc
            result = ApplicabilityAwareCompositionCalculator(
                scope.compositions, scope.nutrient_vectors, scope.nutrient_registry
            ).calculate(
                root.id,
                registry_version=pins.registry_version,
                nutrient_codes=NUTRIENT_CODES,
                season_reference=process.season_reference,
            )
            output_g = result.output_mass_g
            _require(
                result.root_version_id == root.id
                and result.calculation_version == pins.calculator_version
                and result.requested_nutrient_codes == tuple(sorted(NUTRIENT_CODES))
                and result.input_mass_g == process.raw_edible_g
                and result.output_mass_state == MassState.COOKED
                and isinstance(output_g, Decimal)
                and output_g.is_finite()
                and output_g > 0
                and result.stages[-1].transformation_id == pins.transformation_id
                and not result.retention_profiles
                and all(
                    nutrient.amount is None and nutrient.per_100_g is None
                    for nutrient in result.nutrients
                )
                and {
                    issue.nutrient_code
                    for issue in result.issues
                    if issue.code == "RETENTION_UNAVAILABLE"
                }
                == set(NUTRIENT_CODES),
                "CALCULATED_RESULT_CONFLICT",
            )
            split = (
                _locator(process.equal_division_locator)
                and process.base_servings.is_finite()
                and process.base_servings > 0
            )
            valid_k = (
                isinstance(k, Decimal)
                and k.is_finite()
                and 0 < k <= process.base_servings
            )
            whole = (
                len(detail.ingredients) == 1
                and len(process.steps) == len(detail.steps)
                and len(process.whole_dish) == len(_WHOLE)
                and {key for key, loc in process.whole_dish if _locator(loc)} == _WHOLE
            )
            mean = _share(output_g, process.base_servings) if split else None
            personal = (
                _share(exact_product(output_g, k), process.base_servings)
                if split and valid_k
                else None
            )
            return ExpectedHotYield(
                pins,
                revision,
                digest,
                binding_pin,
                None,
                requested_share_pin=share_pin,
                recipe_source_verified=verified_recipe,
                composition=result,
                source=source,
                assignment=process,
                expected_line_g=output_g,
                mean_portion=mean,
                individual_portion=personal,
                whole_base_portion=mean if whole else None,
                whole_individual_portion=personal if whole else None,
                whole_dish_g=output_g if whole else None,
                mean_issue=None if split else "EQUAL_DIVISION_UNPROVEN",
                individual_issue=None
                if split and valid_k
                else (
                    "EQUAL_DIVISION_UNPROVEN"
                    if not split
                    else "INDIVIDUAL_SHARE_OUT_OF_RANGE"
                ),
                whole_dish_issue=None if whole else "WHOLE_DISH_YIELD_UNPROVEN",
                source_output_g=detail.version.source_output_g,
                source_output_text=detail.version.source_output_text,
                binding=binding,
            )
    except _Hold as exc:
        reason = str(exc)
    except CompositionUnavailableError as exc:
        reason = exc.issue_code
    except NutrientVectorUnavailableError:
        reason = "RAW_PROFILE_UNAVAILABLE"
    return ExpectedHotYield(
        pins,
        revision,
        digest,
        binding_pin,
        reason,
        requested_share_pin=share_pin,
        recipe_source_verified=verified_recipe,
        binding=binding,
    )
