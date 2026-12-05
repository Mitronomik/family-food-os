"""Recipe-line diagnostic, synthetic protocol through the real service/SQLite scopes."""

import sqlite3
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal as D
from uuid import UUID, uuid4

import pytest
from app.domain.food_composition import (
    FoodCompositionVersion,
    snapshot_digest,
)
from app.domain.food_recipes import (
    Recipe,
    RecipeIngredient,
    RecipeStep,
    RecipeVersion,
    RecipeVersionDetail,
)
from app.domain.recipe_nutrition_v2 import (
    COMPOSITION_CALCULATION_VERSION,
    NUTRIENT_CODES,
    NUTRIENT_SET_VERSION,
    RECIPE_CALCULATION_VERSION,
    REGISTRY_VERSION,
    RecipeIngredientCompositionBinding,
)
from app.persistence.sqlalchemy_core.food_composition_scope import (
    SqlAlchemyCompositionUnitOfWork,
)
from app.persistence.sqlalchemy_core.food_recipe_repositories import (
    SqlAlchemyRecipeRepository,
    SqlAlchemyRecipeVersionRepository,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2UnitOfWork,
    create_recipe_nutrition_v2_service,
)
from app.services import recipe_expected_hot_yield as hot
from app.tests import test_foodos_batch_transaction as batch
from app.tests import test_foodos_yield_composition as yield_source

published_yield_case = yield_source.case
make_yield_case = yield_source.make_yield_case

seed = batch.seed
artifact = batch.artifact
catalogue = batch.catalogue
make_bundle = batch.make_bundle
engine = batch.engine


def _source_material(path):
    from app.domain import usda_cooking_yields_release2 as release

    pair = release.current_extracts()
    return release.SourceMaterial(
        tuple((name, (path / name).read_bytes()) for name in release.FILES),
        (path / pair.study[0]).read_bytes(),
        (path / pair.assignment[0]).read_bytes(),
    )


def _add_recipe(engine, food, quantity, base, optional=False, second=False):
    stamp = datetime(2026, 1, 1, tzinfo=timezone.utc)
    recipe = Recipe(
        uuid4(),
        "TEST_HOT_LINE",
        "Рецепт проверки выхода",
        "рецепт проверки выхода",
        True,
        stamp,
        stamp,
    )
    version = RecipeVersion(
        id=uuid4(),
        recipe_id=recipe.id,
        version_number=1,
        base_servings=base,
        meal_type_code="main",
        prep_time_minutes=None,
        cook_time_minutes=None,
        total_time_minutes=None,
        difficulty_code=None,
        batch_friendly=None,
        freezable=None,
        storage_days_fridge=None,
        storage_days_freezer=None,
        verification_status="SOURCE_VERIFIED",
        verified_at=stamp,
        source_name="SYNTHETIC",
        source_recipe_id="TEST-CUT",
        source_url="https://example.test/fixture",
        source_version="test1",
        source_retrieved_at=stamp,
        source_document_sha256="8" * 64,
        source_original_servings=base,
        rights_review_status="REVIEWED",
        rights_basis="Synthetic test only",
        created_from_version_id=None,
        change_note="test only",
        created_at=stamp,
    )
    row = RecipeIngredient(
        uuid4(),
        version.id,
        food,
        1,
        quantity,
        "g",
        f"{quantity} g trimmed raw sample",
        "raw edible grams",
        None,
        optional,
        stamp,
    )
    step = RecipeStep(
        uuid4(),
        version.id,
        1,
        "Synthetic measured preparation and endpoint",
        None,
        stamp,
    )
    rows = (
        (row, replace(row, id=uuid4(), position=2, optional=True)) if second else (row,)
    )
    detail = RecipeVersionDetail(recipe, version, rows, (step,), ())
    with engine.begin() as conn:
        SqlAlchemyRecipeRepository(conn).add(recipe)
        SqlAlchemyRecipeVersionRepository(conn).add_detail(detail)
    return version, row, step


@pytest.fixture
def case(engine, make_yield_case, monkeypatch, tmp_path):
    def create(
        *,
        quantity=D("250"),
        base=D("2"),
        optional=False,
        second=False,
        limits=("65.5", "80"),
        claimed_fi=True,
    ):
        run, assignment, initial, _, _, _ = make_yield_case(
            input_g="250.0",
            claimed_fi=claimed_fi,
            table_percent="73.00",
            workbook_percent="73.00",
            samples="20",
            limits=limits,
        )
        receipt = run()["routes"][0]["receipt"]
        with SqlAlchemyCompositionUnitOfWork(engine) as scope:
            root = scope.compositions.get(UUID(receipt["composition_version_id"]))
            atomic = scope.compositions.get(initial.composition_version_id)
            transformation = scope.compositions.transformation(
                root.steps[0].transformation_id
            )
            model = scope.compositions.yield_model(transformation.yield_model_id)
        version, row, step = _add_recipe(
            engine, initial.ingredient_id, quantity, base, optional, second
        )
        pins = hot.HotYieldPins(
            version.id,
            1,
            version.source_name,
            version.source_recipe_id,
            version.source_version,
            version.source_document_sha256,
            row.id,
            1,
            initial.ingredient_id,
            root.id,
            root.version,
            atomic.id,
            atomic.version,
            initial.profile_id,
            transformation.id,
            transformation.version,
            model.id,
            model.version,
            "TEST-101",
            101,
            "TEST-102",
            102,
            "TEST",
            "synthetic-assignment/v1",
            snapshot_digest(root.provenance),
        )
        process = hot.ReviewedRecipeProcess(
            pins,
            D("250"),
            row.source_amount_text,
            row.normalization_note,
            row.prep_note,
            "recipe p1 line1",
            "Synthetic cut, trimmed",
            "recipe p1 product",
            "Braised",
            ((1, step.instruction),),
            tuple(
                hot.ProcessFinding(k, v, "recipe p2 operation 1", (1,))
                for k, v in sorted(assignment["conditions"].items())
            ),
            "fixture-observation-period",
            base,
            "recipe p1 equal servings",
            tuple((k, "recipe p1") for k in sorted(hot._WHOLE)),
        )
        return process, root

    def approve(a):
        package = hot.ReviewedHotYieldPackage(
            "fixture/version-1", (a,), _source_material(tmp_path)
        )
        monkeypatch.setattr(
            hot,
            "_REVIEWED_PACKAGES",
            frozenset(((package.revision, package.manifest_digest()),)),
        )
        return package

    return create, approve, create_recipe_nutrition_v2_service(engine)


def test_hot_result_and_scope(case):
    create, approve, service = case
    a, _ = create()
    r = service.expected_hot_yield(a.pins, approve(a), k=D("1.5"))
    assert not r.issue, r.issue
    assert (r.expected_line_g, r.mean_portion.grams, r.individual_portion.grams) == (
        D("182.50"),
        D("91.25"),
        D("136.875"),
    )
    assert (
        r.whole_dish_g == r.expected_line_g
        and r.whole_individual_portion == r.individual_portion
    )
    assert len(r.composition.nutrients) == len(NUTRIENT_CODES)
    assert all(n.amount is None for n in r.composition.nutrients)
    assert r.composition.atomic_evidence[0].basis_grams == 100
    assert (
        r.source.samples == 20
        and r.source.percent == D("73")
        and r.source.observed_maximum_percent == 80
    )
    assert r.binding_pin == "ABSENT" and r.independent_prepared_authority is None


@pytest.mark.parametrize("k", ["2", "2.5", "0", "-1", "NaN", "Infinity"])
def test_split_bounds_keep_line_and_mean(case, k):
    create, approve, service = case
    a, _ = create()
    r = service.expected_hot_yield(a.pins, approve(a), k=D(k))
    assert r.expected_line_g == D("182.50") and r.mean_portion.grams == D("91.25")
    if k == "2":
        assert r.individual_portion.grams == r.expected_line_g
    else:
        assert (
            r.individual_portion is None
            and r.individual_issue == "INDIVIDUAL_SHARE_OUT_OF_RANGE"
        )


def test_whole_and_equal_division_are_independent(case):
    create, approve, service = case
    a, _ = create(second=True)
    a = replace(a, equal_division_locator=None)
    r = service.expected_hot_yield(a.pins, approve(a), k=D("1"))
    assert r.expected_line_g == D("182.5") and r.mean_issue == "EQUAL_DIVISION_UNPROVEN"
    assert (
        r.whole_dish_issue == "WHOLE_DISH_YIELD_UNPROVEN"
        and r.whole_base_portion is None
    )


def test_repeating_base_share_keeps_exact_ratio(case):
    create, approve, service = case
    a, _ = create(base=D("3"))
    r = service.expected_hot_yield(a.pins, approve(a), k=D("3"))
    assert (r.mean_portion.numerator_g, r.mean_portion.denominator) == (
        D("182.5"),
        D("3"),
    )
    assert r.individual_portion.grams == r.expected_line_g


def test_forged_and_ambiguous_evidence_is_not_authority(case, monkeypatch):
    create, approve, service = case
    a, _ = create()
    p = approve(a)
    for forged in [None, replace(p, revision="foreign")]:
        assert (
            service.expected_hot_yield(a.pins, forged).issue
            == "NO_REVIEWED_RECIPE_PROCESS_ASSIGNMENT"
        )
    assert (
        service.expected_hot_yield(
            a.pins, replace(p, assignments=(replace(a, method="other"),))
        ).issue
        == "REVIEWED_PACKAGE_DIGEST_CONFLICT"
    )
    twice = replace(p, assignments=(a, a))
    monkeypatch.setattr(
        hot,
        "_REVIEWED_PACKAGES",
        frozenset(((twice.revision, twice.manifest_digest()),)),
    )
    assert service.expected_hot_yield(a.pins, twice).issue == "ASSIGNMENT_PIN_CONFLICT"


@pytest.mark.parametrize(
    ("damage", "issue"),
    [
        ("row", "RECIPE_ROW_PIN_CONFLICT"),
        ("recipe", "RECIPE_SOURCE_PIN_CONFLICT"),
        ("q", "RAW_EDIBLE_RECIPE_MASS_UNPROVEN"),
        ("measure", "RAW_EDIBLE_RECIPE_MASS_UNPROVEN"),
        ("steps", "RECIPE_STEPS_UNPROVEN"),
        ("cook", "SOURCE_PROCESS_CONFLICT"),
        ("raw_fi", "SOURCE_APPLICATION_PIN_CONFLICT"),
        ("hot_fdc", "SOURCE_APPLICATION_PIN_CONFLICT"),
        ("protocol", "RECIPE_PROCESS_MATCH_UNPROVEN"),
        ("basis", "RECIPE_PROCESS_MATCH_UNPROVEN"),
        ("authority", "SOURCE_PROVENANCE_CONFLICT"),
        ("scaling", "RECIPE_SCALE_CONFLICT"),
        ("child_version", "RAW_ATOMIC_PIN_CONFLICT"),
        ("registry", "CALCULATION_VERSION_CONFLICT"),
    ],
)
def test_local_conflicts(case, damage, issue):
    create, approve, service = case
    a, _ = create()
    p = a.pins
    changes = {
        "row": {"pins": replace(p, position=2)},
        "recipe": {"pins": replace(p, source_document_sha256="f" * 64)},
        "q": {"raw_edible_g": D("80")},
        "measure": {"source_measure": "one pack"},
        "steps": {"steps": ((1, "Other process"),)},
        "cook": {"method": "roasted"},
        "raw_fi": {"pins": replace(p, raw_fi="FI_HOT_TEST")},
        "hot_fdc": {"pins": replace(p, hot_fdc=101)},
        "protocol": {"findings": a.findings[:-1]},
        "basis": {
            "findings": tuple(
                replace(f, matched_value="UNKNOWN") if f.condition == "Wcr_basis" else f
                for f in a.findings
            )
        },
        "authority": {"pins": replace(p, provenance_sha256="1" * 64)},
        "scaling": {"base_servings": D("5")},
        "child_version": {"pins": replace(p, atomic_version=4)},
        "registry": {"pins": replace(p, registry_version="unqualified")},
    }
    a = replace(a, **changes[damage])
    r = service.expected_hot_yield(a.pins, approve(a))
    assert r.issue == issue and r.expected_line_g is None


@pytest.mark.parametrize("agrees", (True, False))
def test_concurrent_first_binding_preserves_old_read_then_stales_receipt(
    case, engine, catalogue, monkeypatch, agrees
):
    create, approve, service = case
    a, root = create()
    cid = uuid4()
    compatible = FoodCompositionVersion(
        cid,
        a.pins.food_id,
        3,
        "COMPOSITE",
        "INPUT",
        root.provenance,
        nodes=(replace(root.nodes[0], id=uuid4()),),
    )
    with SqlAlchemyCompositionUnitOfWork(engine) as uow:
        uow.compositions.add_versions_for_registry((compatible,), REGISTRY_VERSION)
        uow.commit()
    with sqlite3.connect(catalogue.path, autocommit=True) as db:
        db.execute("PRAGMA journal_mode=WAL")
    a = replace(
        a,
        compatible_input_id=cid if agrees else None,
        compatible_input_locator="reviewed same RAW sample and 250 g basis",
    )
    package = approve(a)
    with monkeypatch.context() as m:
        original = hot._recipe

        def interleaved(*args):
            facts = original(*args)
            with SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow:
                uow.bindings.add(
                    RecipeIngredientCompositionBinding(
                        a.pins.row_id,
                        cid,
                        REGISTRY_VERSION,
                        NUTRIENT_SET_VERSION,
                        COMPOSITION_CALCULATION_VERSION,
                        RECIPE_CALCULATION_VERSION,
                        datetime.now(timezone.utc),
                    )
                )
                uow.commit()
            return facts

        m.setattr(hot, "_recipe", interleaved)
        first = service.expected_hot_yield(a.pins, package)
    assert first.binding_pin == "ABSENT" and first.expected_line_g == D("182.5")
    assert (
        service.expected_hot_yield(a.pins, package, prior=first).issue
        == "STALE_BINDING"
    )
    again = service.expected_hot_yield(a.pins, package)
    assert again.binding_pin != first.binding_pin
    if agrees:
        assert again.expected_line_g == first.expected_line_g
    else:
        assert (
            again.issue == "EXISTING_BINDING_CONFLICT" and again.expected_line_g is None
        )
    engine.dispose()
    assert (
        create_recipe_nutrition_v2_service(engine).expected_hot_yield(
            a.pins, package, prior=again
        )
        == again
    )


def _logical_snapshot(path):
    with sqlite3.connect(path) as con:
        return tuple(con.iterdump())


@pytest.mark.parametrize(
    "damage,reason",
    (
        ("second_node", "TERMINAL_COMPOSITION_CONFLICT"),
        ("zero_steps", "TERMINAL_COMPOSITION_CONFLICT"),
        ("replacement_child", "ASSIGNED_GRAPH_CONFLICT"),
        ("different_mass", "ASSIGNED_GRAPH_CONFLICT"),
        ("duplicate_atomic", "RAW_ATOMIC_PIN_CONFLICT"),
        ("missing_version", "COMPOSITION_DEPENDENCY_MISSING"),
    ),
)
def test_exact_graph_and_prior_atomic_replay(case, engine, damage, reason):
    create, approve, svc = case
    a, old = create()
    with SqlAlchemyCompositionUnitOfWork(engine) as uow:
        reader = uow.compositions
        prior_atom = reader.get(a.pins.atomic_id)
        atoms = reader.atomic_ids_for_profile(a.pins.profile_id)
        assert atoms == (prior_atom.id,) and not prior_atom.steps
        pins = a.pins
        if damage == "missing_version":
            pins = replace(pins, terminal_id=uuid4())
        elif damage == "duplicate_atomic":
            reader.add_versions_for_registry(
                (replace(prior_atom, id=uuid4(), version=3),), REGISTRY_VERSION
            )
        else:
            node = replace(old.nodes[0], id=uuid4())
            nodes = (node,)
            steps = (replace(old.steps[0], id=uuid4()),)
            if damage == "second_node":
                nodes += (replace(node, id=uuid4(), position=1),)
            elif damage == "zero_steps":
                steps = ()
            elif damage == "replacement_child":
                # A nested composition with the correct 250 g basis cannot replace its exact RAW ATOMIC.
                other = replace(
                    old,
                    id=uuid4(),
                    version=3,
                    nodes=(replace(node, id=uuid4()),),
                    steps=(),
                )
                reader.add_versions_for_registry((other,), REGISTRY_VERSION)
                nodes = (replace(node, child_version_id=other.id),)
            elif damage == "different_mass":
                nodes = (replace(node, input_mass_g=D("80")),)
            new = replace(old, id=uuid4(), version=4, nodes=nodes, steps=steps)
            reader.add_versions_for_registry((new,), REGISTRY_VERSION)
            pins = replace(pins, terminal_id=new.id, terminal_version=new.version)
        uow.commit()
    a = replace(a, pins=pins)
    r = svc.expected_hot_yield(pins, approve(a))
    assert r.issue == reason and r.expected_line_g is None
    with SqlAlchemyCompositionUnitOfWork(engine) as uow:
        assert uow.compositions.get(prior_atom.id) == prior_atom


@pytest.mark.parametrize("point", ("recipe", "route", "calculate"))
def test_failure_releases_read_snapshot_without_changing_a_row(
    case, catalogue, monkeypatch, point
):
    create, approve, svc = case
    a, _ = create()
    package = approve(a)
    before = _logical_snapshot(catalogue.path)
    target = (
        hot if point != "calculate" else hot.ApplicabilityAwareCompositionCalculator
    )
    attr = {"recipe": "_recipe", "route": "_route", "calculate": "calculate"}[point]
    with monkeypatch.context() as m:
        original = getattr(target, attr)

        def fail(*args, **kwargs):
            original(*args, **kwargs)
            raise RuntimeError("injected after " + point)

        m.setattr(target, attr, fail)
        with pytest.raises(RuntimeError, match=point):
            svc.expected_hot_yield(a.pins, package)
    assert svc.expected_hot_yield(a.pins, package).expected_line_g == D("182.5")
    assert _logical_snapshot(catalogue.path) == before


def test_optional_line_cannot_be_substituted_for_required_line(case):
    create, approve, svc = case
    a, _ = create(optional=True)
    assert (
        svc.expected_hot_yield(a.pins, approve(a)).issue
        == "RAW_EDIBLE_RECIPE_MASS_UNPROVEN"
    )


@pytest.mark.parametrize(
    "field,bad",
    (
        ("season_reference", "winter"),
        ("product_description", "another grade or trim"),
        ("equal_division_locator", ""),
        ("whole_dish", ()),
    ),
)
def test_independent_scopes_and_explicit_match(case, field, bad):
    create, approve, svc = case
    a, _ = create()
    a = replace(a, **{field: bad})
    result = svc.expected_hot_yield(a.pins, approve(a))
    if field in {"season_reference", "product_description"}:
        assert result.issue == "SOURCE_PROCESS_CONFLICT"
    elif field == "equal_division_locator":
        assert (
            result.expected_line_g == D("182.5")
            and result.mean_portion is None
            and result.whole_dish_g == D("182.5")
        )
    else:
        assert result.mean_portion.grams == D("91.25") and result.whole_dish_g is None


def test_stale_reviewed_package_under_the_same_revision(case):
    create, approve, svc = case
    a, _ = create()
    old = svc.expected_hot_yield(a.pins, approve(a))
    a = replace(a, raw_edible_locator="independently reviewed new location")
    assert (
        svc.expected_hot_yield(a.pins, approve(a), prior=old).issue
        == "REPLAY_PIN_CONFLICT"
    )


def test_receipt_independent_of_ambient_precision_and_rounding(case):
    from decimal import ROUND_FLOOR, localcontext

    create, approve, svc = case
    a, _ = create()
    package = approve(a)
    k = D("1.234567890123456789")
    reference = svc.expected_hot_yield(a.pins, package, k=k)
    with localcontext() as ambient:
        ambient.prec = 2
        ambient.rounding = ROUND_FLOOR
        repeated = svc.expected_hot_yield(a.pins, package, k=k, prior=reference)
    assert repeated == reference
    assert repeated.individual_portion.grams == D("112.65431997376543199625")


def _publish_prepared(engine, pins):
    from app.domain.nutrient_vector_backfill_v1 import value_set_digest
    from app.domain.recipe_nutrition_v2 import (
        PREPARED_RECIPE_CALCULATION_VERSION,
        PreparedRecipeNutrientValue,
        PreparedRecipeNutritionAuthority,
    )

    value = PreparedRecipeNutrientValue(
        pins.recipe_version_id,
        REGISTRY_VERSION,
        "ENERGY_KCAL",
        D("123"),
        '{"fixture":true}',
    )
    digest = value_set_digest(
        [
            {
                "nutrient_code": value.nutrient_code,
                "amount": value.amount,
                "provenance_json": value.provenance_json,
            }
        ]
    )
    prepared = PreparedRecipeNutritionAuthority(
        pins.recipe_version_id,
        REGISTRY_VERSION,
        NUTRIENT_SET_VERSION,
        PREPARED_RECIPE_CALCULATION_VERSION,
        D("199"),
        "TEST",
        "SEPARATE",
        "TEST/2",
        "fixture:1",
        "a" * 64,
        "SYNTHETIC",
        "REVIEWED",
        "test only",
        "test only",
        1,
        digest,
        datetime.now(timezone.utc),
    )
    with SqlAlchemyRecipeNutritionV2UnitOfWork(engine) as uow:
        uow.prepared.add_values((value,))
        uow.prepared.add_authority(prepared)
        uow.commit()


def test_independent_prepared_authority_keeps_its_own_denominator_and_value(
    case, engine, catalogue
):
    create, approve, svc = case
    process, _ = create()
    pins = process.pins
    package = approve(process)
    # Verify a legacy ordinary read before and after the diagnostic.
    legacy = svc.neutral_consumption_projection(pins.recipe_version_id)
    before = _logical_snapshot(catalogue.path)
    assert svc.expected_hot_yield(pins, package).independent_prepared_nutrition is None
    engine.dispose()
    assert svc.neutral_consumption_projection(pins.recipe_version_id) == legacy
    assert _logical_snapshot(catalogue.path) == before
    _publish_prepared(engine, pins)
    before = _logical_snapshot(catalogue.path)
    ordinary = svc.neutral_consumption_projection(pins.recipe_version_id)
    r = svc.expected_hot_yield(pins, package)
    assert r.independent_prepared_authority.output_mass_g == D(
        "199"
    ) and r.expected_line_g == D("182.5")
    assert r.independent_prepared_nutrition.total_amount("ENERGY_KCAL") == D("123")
    assert all(n.amount is None for n in r.composition.nutrients)
    engine.dispose()
    fresh = create_recipe_nutrition_v2_service(engine)
    assert fresh.neutral_consumption_projection(pins.recipe_version_id) == ordinary
    from decimal import localcontext

    with localcontext() as ambient:
        ambient.prec = 2
        assert fresh.expected_hot_yield(pins, package, prior=r) == r
    assert _logical_snapshot(catalogue.path) == before


def test_missing_observed_limits_are_not_zero_or_a_failed_yield(case):
    create, approve, svc = case
    process, _ = create(limits=("n/a", "n/a"))
    result = svc.expected_hot_yield(process.pins, approve(process))
    assert result.expected_line_g == D("182.5")
    assert (
        result.source.observed_minimum_percent
        is result.source.observed_maximum_percent
        is None
    )


def test_newer_recipe_version_does_not_redirect_a_pinned_recipe_or_row(case, engine):
    create, approve, svc = case
    process, _ = create()
    pins = process.pins
    package = approve(process)
    before = svc.expected_hot_yield(pins, package)
    with engine.begin() as conn:
        versions = SqlAlchemyRecipeVersionRepository(conn)
        old = versions.get_detail(pins.recipe_version_id)
        new = replace(
            old.version,
            id=uuid4(),
            version_number=2,
            source_document_sha256="7" * 64,
            created_from_version_id=old.version.id,
        )
        versions.add_detail(
            replace(
                old,
                version=new,
                ingredients=tuple(
                    replace(i, id=uuid4(), recipe_version_id=new.id)
                    for i in old.ingredients
                ),
                steps=tuple(
                    replace(s, id=uuid4(), recipe_version_id=new.id) for s in old.steps
                ),
            )
        )
    engine.dispose()
    assert svc.expected_hot_yield(pins, package, prior=before) == before
    assert (
        svc.expected_hot_yield(replace(pins, recipe_version_id=new.id), package).issue
        == "RECIPE_SOURCE_PIN_CONFLICT"
    )


def test_real_source_writer_and_cold_recipe_operator_share_the_same_contract(
    published_yield_case, monkeypatch, tmp_path
):
    run, assignment, initial, bundle, engine, database = published_yield_case
    report = run()
    assert report["published_transformations"] == 1
    receipt = report["routes"][0]["receipt"]
    engine.dispose()
    with SqlAlchemyCompositionUnitOfWork(engine) as scope:
        root = scope.compositions.get(UUID(receipt["composition_version_id"]))
        atomic = scope.compositions.get(initial.composition_version_id)
        transformation = scope.compositions.transformation(
            root.steps[0].transformation_id
        )
        model = scope.compositions.yield_model(transformation.yield_model_id)
    version, row, step = _add_recipe(engine, initial.ingredient_id, D("80"), D("2"))
    pins = hot.HotYieldPins(
        version.id,
        1,
        version.source_name,
        version.source_recipe_id,
        version.source_version,
        version.source_document_sha256,
        row.id,
        1,
        initial.ingredient_id,
        root.id,
        root.version,
        atomic.id,
        atomic.version,
        initial.profile_id,
        transformation.id,
        transformation.version,
        model.id,
        model.version,
        "TEST-101",
        101,
        "TEST-102",
        102,
        "TEST",
        "synthetic-assignment/v1",
        snapshot_digest(root.provenance),
    )
    conditions = {
        "sample_size": "20 mm trimmed boneless slice",
        "pretreatment": "unmarinated",
        "heat_medium": "water",
        "equipment": "synthetic covered vessel",
        "endpoint": "synthetic measured endpoint A",
        "weighing_interval": "5 minutes",
        "liquid_disposition": "drain all cooking liquid",
        "Wcr_basis": "RAW_EDIBLE_AFTER_TRIM",
        "Wch_basis": "HOT_EDIBLE_SEPARATED",
    }
    process = hot.ReviewedRecipeProcess(
        pins,
        D("80"),
        row.source_amount_text,
        row.normalization_note,
        row.prep_note,
        "synthetic recipe p1 line1",
        "Synthetic cut, trimmed",
        "synthetic recipe p1 products",
        "Braised",
        ((1, step.instruction),),
        tuple(
            hot.ProcessFinding(k, val, "synthetic recipe p2 operation 1", (1,))
            for k, val in sorted(conditions.items())
        ),
        "fixture-observation-period",
        D("2"),
        "synthetic recipe p1 equal servings",
    )
    package = hot.ReviewedHotYieldPackage(
        "synthetic-recipe-process-1", (process,), _source_material(tmp_path)
    )
    monkeypatch.setattr(
        hot,
        "_REVIEWED_PACKAGES",
        frozenset(((package.revision, package.manifest_digest()),)),
    )
    svc = create_recipe_nutrition_v2_service(engine)
    before = _logical_snapshot(database.path)
    result = svc.expected_hot_yield(pins, package, k=D("1.5"))
    assert not result.issue, result.issue
    assert (
        result.expected_line_g,
        result.mean_portion.grams,
        result.individual_portion.grams,
    ) == (D("58"), D("29"), D("43.5"))
    assert result.whole_dish_g is None and all(
        n.amount is None for n in result.composition.nutrients
    )
    assert run()["routes"][0]["receipt"]["outcome"] == "REPLAY"
    assert (
        batch._publish(engine, bundle).composition_version_id
        == initial.composition_version_id
    )
    engine.dispose()
    assert (
        create_recipe_nutrition_v2_service(engine).expected_hot_yield(
            pins, package, k=D("1.5"), prior=result
        )
        == result
    )
    assert _logical_snapshot(database.path) == before


@pytest.mark.parametrize(
    "damage",
    (
        "hot_ndb",
        "four_other_files",
        "unreviewed_hash",
        "PDF_page",
        "other_study",
        "other_assignment",
        "foreign_foodos",
        "fake_study_contents",
        "fake_assignment_contents",
        "fake_limit",
        "different_graph_ids",
    ),
)
def test_reviewed_recipe_cannot_vouch_for_an_unapproved_source(case, engine, damage):
    import json

    create, approve, svc = case
    process, original = create()
    with SqlAlchemyCompositionUnitOfWork(engine) as scope:
        repo = scope.compositions
        transform = repo.transformation(process.pins.transformation_id)
        model = repo.yield_model(process.pins.yield_model_id)
        app = repo.applicability(transform.id)
        proof = json.loads(original.provenance.evidence_reference)
        verified = proof["verified_inputs"]
        study = verified["study"]
        if damage == "fake_study_contents":
            study["methodology_page"] = 1
        elif damage == "fake_assignment_contents":
            verified["assignment"]["input_mass_reference"] = "a different measured line"
        elif damage == "fake_limit":
            proof["release_row"]["minimum"] = "60"
        elif damage == "foreign_foodos":
            verified["foodos_zip_sha256"] = "6" * 64
        elif damage == "hot_ndb":
            verified["hot_ndb"] = "99999"
        elif damage == "four_other_files":
            study["source_sha256"] = {f"invented-{i}": "1" * 64 for i in range(4)}
        elif damage == "unreviewed_hash":
            study["source_sha256"][next(iter(study["source_sha256"]))] = "0" * 64
        elif damage == "PDF_page":
            study["methodology_page"] = 31
        prov = replace(original.provenance, evidence_reference=json.dumps(proof))
        if damage in {"other_study", "other_assignment"}:
            review = json.loads(prov.review_reference)
            review[damage.removeprefix("other_") + "_sha256"] = "9" * 64
            prov = replace(prov, review_reference=json.dumps(review))
        model = replace(model, id=uuid4(), provenance=prov)
        transform = replace(
            transform, id=uuid4(), provenance=prov, yield_model_id=model.id
        )
        app = replace(app, transformation_id=transform.id, provenance=prov)
        root = replace(
            original,
            id=uuid4(),
            version=4,
            provenance=prov,
            nodes=(replace(original.nodes[0], id=uuid4()),),
            steps=(
                replace(original.steps[0], id=uuid4(), transformation_id=transform.id),
            ),
        )
        repo.add_yield_model(model)
        repo.add_transformation(transform)
        repo.add_applicability(app)
        repo.add_versions_for_registry((root,), REGISTRY_VERSION)
        scope.commit()
    pins = replace(
        process.pins,
        terminal_id=root.id,
        terminal_version=root.version,
        yield_model_id=model.id,
        transformation_id=transform.id,
        provenance_sha256=snapshot_digest(prov),
    )
    result = svc.expected_hot_yield(pins, approve(replace(process, pins=pins)))
    reasons = {
        "other_study": "SOURCE_EVIDENCE_EDITION_UNAVAILABLE",
        "other_assignment": "SOURCE_EVIDENCE_EDITION_UNAVAILABLE",
        "foreign_foodos": "RAW_PROFILE_BASIS_CONFLICT",
        "fake_study_contents": "SOURCE_STUDY_ENTRY_CONFLICT",
        "fake_assignment_contents": "SOURCE_ASSIGNMENT_ENTRY_CONFLICT",
        "fake_limit": "SOURCE_PRIMARY_ROW_CONFLICT",
        "different_graph_ids": "SOURCE_GRAPH_IDENTITY_CONFLICT",
    }
    assert (
        result.issue == reasons.get(damage, "SOURCE_EXTRACT_CONFLICT")
        and result.expected_line_g is None
    )


def test_overlapping_package_revisions_do_not_block_other_reviewed_editions(
    case, monkeypatch
):
    create, approve, svc = case
    process, _ = create()
    first = approve(process)
    fork = replace(first, assignments=(replace(process, equal_division_locator=None),))
    neighbor = replace(first, revision="another-edition")
    monkeypatch.setattr(
        hot,
        "_REVIEWED_PACKAGES",
        frozenset((p.revision, p.manifest_digest()) for p in (first, fork, neighbor)),
    )
    assert svc.expected_hot_yield(process.pins, neighbor).expected_line_g == D("182.5")
    for p in (first, fork):
        assert (
            svc.expected_hot_yield(process.pins, p).issue
            == "REVIEWED_PACKAGE_DIGEST_CONFLICT"
        )


@pytest.mark.parametrize(
    "old_k,new_k", [(D("2"), D("1")), (None, D("1")), (D("NaN"), D("1")), ("1", D("1"))]
)
def test_replay_does_not_change_requested_share(case, old_k, new_k):
    create, approve, svc = case
    process, _ = create()
    package = approve(process)
    prior = svc.expected_hot_yield(process.pins, package, k=old_k)
    stale = svc.expected_hot_yield(process.pins, package, k=new_k, prior=prior)
    assert stale.issue == "REPLAY_SHARE_CONFLICT"
    assert (
        svc.expected_hot_yield(process.pins, package, k=new_k, prior=stale).issue
        == "REPLAY_SHARE_CONFLICT"
    )
    assert svc.expected_hot_yield(
        process.pins, package, k=new_k
    ).individual_portion.grams == D("91.25")


def test_prepared_first_publication_keeps_old_receipt_and_fresh_reads_coherent(
    case, catalogue, engine, monkeypatch
):
    create, approve, svc = case
    process, _ = create()
    package = approve(process)
    pins = process.pins
    with sqlite3.connect(catalogue.path, autocommit=True) as db:
        db.execute("PRAGMA journal_mode=WAL")
    with monkeypatch.context() as m:
        read_recipe = hot._recipe

        def interleaved(*args):
            row = read_recipe(*args)
            _publish_prepared(engine, pins)
            return row

        m.setattr(hot, "_recipe", interleaved)
        prior = svc.expected_hot_yield(pins, package)
    assert prior.independent_prepared_authority is None
    again = svc.expected_hot_yield(pins, package, prior=prior)
    assert again.expected_line_g == prior.expected_line_g == D("182.5")
    assert (
        again.independent_prepared_issue == "STALE_PREPARED_AUTHORITY"
        and again.independent_prepared_nutrition is None
    )
    assert svc.expected_hot_yield(
        pins, package
    ).independent_prepared_nutrition.total_amount("ENERGY_KCAL") == D("123")
    mismatch = replace(process, method="other process")
    held = svc.expected_hot_yield(pins, approve(mismatch))
    assert (
        held.issue == "SOURCE_PROCESS_CONFLICT"
        and held.independent_prepared_authority.output_mass_g == D("199")
    )
    assert held.independent_prepared_nutrition.total_amount("ENERGY_KCAL") == D("123")


def test_source_extract_rotation_preserves_only_the_original_pair(case, monkeypatch):
    from app.domain import usda_cooking_yields_release2 as release

    create, approve, svc = case
    process, _ = create()
    package = approve(process)
    before = svc.expected_hot_yield(process.pins, package)
    original = release.current_extracts()
    other = release.EvidenceEdition(
        ("other.study", 1, "1" * 64), ("other.assignment", 1, "2" * 64)
    )
    monkeypatch.setattr(release, "REVIEWED_EXTRACT_EDITIONS", (original, other))
    assert svc.expected_hot_yield(process.pins, package, prior=before) == before
    # Both hashes are still present separately in known editions but this pair is not.
    monkeypatch.setattr(
        release,
        "REVIEWED_EXTRACT_EDITIONS",
        (
            release.EvidenceEdition(original.study, other.assignment),
            release.EvidenceEdition(other.study, original.assignment),
        ),
    )
    unavailable = svc.expected_hot_yield(process.pins, package, prior=before)
    assert (
        unavailable.issue == "SOURCE_EVIDENCE_EDITION_UNAVAILABLE"
        and unavailable.expected_line_g is None
    )


@pytest.mark.parametrize(
    "damage,reason",
    (
        ("percent", "SOURCE_PRIMARY_ROW_CONFLICT"),
        ("hot_fi", "RECIPE_ROUTE_ENDPOINTS_UNPROVEN"),
    ),
)
def test_receipt_shaped_graph_with_correct_ids_cannot_invent_primary_or_route_facts(
    case, monkeypatch, damage, reason
):
    # A legitimate percent, all four source file pins and both extract pins exist.
    # An independently reviewed recipe package cannot authorize a different percent.
    import json

    from app.persistence.sqlalchemy_core.food_composition_repository import (
        SqlAlchemyFoodCompositionRepository as Repo,
    )

    create, approve, svc = case
    process, original = create()
    evidence = json.loads(original.provenance.evidence_reference)
    if damage == "percent":
        evidence["release_row"]["percent"] = "94"
        evidence["verified_inputs"]["study"]["primary"]["percent"] = "94"
    else:
        evidence["verified_inputs"]["hot_fi"] = "UNRELATED_FI"
    fake = replace(original.provenance, evidence_reference=json.dumps(evidence))
    original_read = Repo.get

    def read_version(self, key):
        row = original_read(self, key)
        return replace(row, provenance=fake) if key == original.id else row

    monkeypatch.setattr(Repo, "get", read_version)

    def replace_facts(method, **other):
        read = getattr(Repo, method)

        def changed(self, key):
            return replace(read(self, key), provenance=fake, **other)

        monkeypatch.setattr(Repo, method, changed)

    replace_facts(
        "yield_model", **({"factor": D("0.94")} if damage == "percent" else {})
    )
    replace_facts("transformation")
    replace_facts("applicability")
    forged = replace(
        process,
        pins=replace(
            process.pins,
            provenance_sha256=snapshot_digest(fake),
            hot_fi=evidence["verified_inputs"]["hot_fi"],
        ),
    )
    result = svc.expected_hot_yield(forged.pins, approve(forged))
    assert result.issue == reason and result.expected_line_g is None


@pytest.mark.parametrize(
    "damage,reason",
    (
        ("absent", "SOURCE_EVIDENCE_BYTES_UNAVAILABLE"),
        ("primary", "SOURCE_EVIDENCE_BYTES_CONFLICT"),
        ("study", "SOURCE_EVIDENCE_BYTES_CONFLICT"),
        ("assignment", "SOURCE_EVIDENCE_BYTES_CONFLICT"),
    ),
)
def test_historical_material_must_exist_and_match_its_independent_edition(
    case, damage, reason
):
    create, approve, svc = case
    process, _ = create()
    package = approve(process)
    material = package.sources
    if damage == "absent":
        material = None
    elif damage == "primary":
        name, contents = material.primary[0]
        material = replace(
            material, primary=((name, contents + b" "), *material.primary[1:])
        )
    elif damage == "study":
        material = replace(material, study=material.study + b" ")
    else:
        material = replace(material, assignments=material.assignments + b" ")
    result = svc.expected_hot_yield(process.pins, replace(package, sources=material))
    assert result.issue == reason and result.expected_line_g is None


def test_legacy_source_without_the_fi_pair_does_not_authorize_recipe_mass(case):
    create, approve, svc = case
    process, _ = create(claimed_fi=False)
    out = svc.expected_hot_yield(process.pins, approve(process))
    assert (
        out.issue == "RECIPE_ROUTE_ENDPOINTS_UNPROVEN" and out.expected_line_g is None
    )
