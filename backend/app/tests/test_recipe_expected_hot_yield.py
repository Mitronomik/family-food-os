"""Recipe-line diagnostic, synthetic protocol through the real service/SQLite scopes."""

import json
import sqlite3
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal as D
from uuid import uuid4

import pytest
from app.domain.food_composition import (
    CompositionNode,
    CompositionProvenance,
    CompositionStep,
    FoodCompositionVersion,
    FoodTransformation,
    TransformationApplicability,
    YieldModel,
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

seed = batch.seed
artifact = batch.artifact
catalogue = batch.catalogue
make_bundle = batch.make_bundle
engine = batch.engine


@pytest.fixture
def case(catalogue, engine, make_bundle, monkeypatch):
    stamp = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def create(
        *,
        quantity=D("250"),
        base=D("2"),
        optional=False,
        second=False,
        limits=("65.5", "80"),
    ):
        result = batch._publish(
            engine,
            make_bundle(
                fdc=101, item="FI_RAW_TEST", ndb="01234", release_sha256="b" * 64
            ),
        )
        food = result.ingredient_id
        aid = result.composition_version_id
        pid = result.profile_id
        root_id = uuid4()
        model_id = uuid4()
        tid = uuid4()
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
            "250 g trimmed raw sample",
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
            (row, replace(row, id=uuid4(), position=2, optional=True))
            if second
            else (row,)
        )
        detail = RecipeVersionDetail(recipe, version, rows, (step,), ())
        with engine.begin() as conn:
            SqlAlchemyRecipeRepository(conn).add(recipe)
            SqlAlchemyRecipeVersionRepository(conn).add_detail(detail)
        cond = {name: f"fixture {name}" for name in hot._PROTOCOL}
        cond.update(Wcr_basis="RAW_EDIBLE_AFTER_TRIM", Wch_basis="HOT_EDIBLE_SEPARATED")
        primary = dict(
            csv_row=2,
            xlsx_row=8,
            ndb="01234",
            description="fictional trimmed boneless cut, test grade",
            method="Braised",
            samples="20",
            percent="73.00",
            year="2014",
        )
        assign = dict(
            route_id="synthetic-hot-route",
            application_reference="synthetic-use/v1",
            study_id="study-1",
            csv_row=2,
            raw_fdc_id=101,
            hot_fdc_id=102,
            raw_edition="2026-10-29",
            raw_release_sha256="b" * 64,
            hot_edition="2018-04",
            hot_release_sha256="f" * 64,
            food_id=str(food),
            atomic_id=str(aid),
            profile_id=str(pid),
            method=primary["method"],
            description=primary["description"],
            input_mass_g="250.0",
            input_mass_reference="fixture:raw/g",
            season_scope="ALL_SEASONS",
            season_evidence_reference="fixture:assignment/season",
            season_reference=None,
            conditions=cond,
        )
        verified = dict(
            raw_fi="FI_RAW_TEST",
            hot_fi="FI_HOT_TEST",
            raw_ndb="01234",
            hot_ndb="01235",
            foodos_sqlite_sha256="3" * 64,
            foodos_zip_sha256="4" * 64,
            study=dict(
                primary=primary,
                season_scope="ALL_SEASONS",
                season_reference=None,
                season_evidence_reference="fixture:study/season",
                study_id="study-1",
                methodology_page=2,
                source_sha256={
                    file: "a" * 64
                    for file in (
                        "synthetic.csv",
                        "synthetic.xlsx",
                        "synthetic.pdf",
                        "synthetic.dd.csv",
                    )
                },
                conditions=cond,
            ),
            assignment=assign,
        )
        prov = CompositionProvenance(
            hot._SOURCE,
            hot._SOURCE_VERSION,
            json.dumps(
                dict(
                    route=assign["route_id"],
                    source_doi="10.15482/USDA.ADC/1409031",
                    contract_sha256="2f47e3847dbcecab1fb3cf859276ffff17a95106310041e15cd45bf5feba2094",
                    verified_inputs=verified,
                    release_row=dict(primary, minimum=limits[0], maximum=limits[1]),
                )
            ),
            json.dumps(
                dict(
                    contract="docs/family-food/foodos-usda-cooking-yields-release-2.md",
                    study_sha256="1" * 64,
                    assignment_sha256="2" * 64,
                )
            ),
        )
        node = CompositionNode(uuid4(), 0, aid, D("250"), "RAW")
        root = FoodCompositionVersion(
            root_id,
            food,
            2,
            "COMPOSITE",
            "RAW",
            prov,
            nodes=(node,),
            steps=(CompositionStep(uuid4(), 0, tid),),
        )
        with SqlAlchemyCompositionUnitOfWork(engine) as uow:
            repo = uow.compositions
            repo.add_yield_model(
                YieldModel(model_id, 1, D("0.73"), "RAW", "COOKED", prov)
            )
            repo.add_transformation(
                FoodTransformation(
                    tid, 1, "USDA_HOT_MASS", "RAW", "COOKED", prov, model_id
                )
            )
            repo.add_applicability(
                TransformationApplicability(
                    tid,
                    food,
                    None,
                    "ALL_SEASONS",
                    None,
                    "USDA_COOKING_YIELDS_RELEASE_2/row/2",
                    prov,
                )
            )
            repo.add_versions_for_registry((root,), REGISTRY_VERSION)
            uow.commit()
        p = hot.HotYieldPins(
            version.id,
            1,
            version.source_name,
            version.source_recipe_id,
            version.source_version,
            version.source_document_sha256,
            row.id,
            1,
            food,
            root_id,
            2,
            aid,
            1,
            pid,
            tid,
            1,
            model_id,
            1,
            "FI_RAW_TEST",
            101,
            "FI_HOT_TEST",
            102,
            assign["route_id"],
            assign["application_reference"],
            snapshot_digest(prov),
        )
        a = hot.ReviewedRecipeProcess(
            p,
            D("250"),
            row.source_amount_text,
            row.normalization_note,
            row.prep_note,
            "recipe p1 line1",
            primary["description"],
            "recipe p1 ingredients",
            primary["method"],
            ((1, step.instruction),),
            tuple(
                hot.ProcessFinding(k, v, "recipe p1 step1", (1,))
                for k, v in sorted(cond.items())
            ),
            None,
            base,
            "recipe p1 two equal portions",
            tuple((k, "recipe p1") for k in sorted(hot._WHOLE)),
        )
        return a, root

    def approve(a):
        package = hot.ReviewedHotYieldPackage("fixture/version-1", (a,))
        monkeypatch.setattr(
            hot,
            "_REVIEWED_PACKAGES",
            frozenset(((package.revision, snapshot_digest(package)),)),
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
        frozenset(((twice.revision, snapshot_digest(twice)),)),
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


def test_independent_prepared_authority_keeps_its_own_denominator_and_value(
    case, engine, catalogue
):
    from app.domain.nutrient_vector_backfill_v1 import value_set_digest
    from app.domain.recipe_nutrition_v2 import (
        PREPARED_RECIPE_CALCULATION_VERSION,
        PreparedRecipeNutrientValue,
        PreparedRecipeNutritionAuthority,
    )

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


def test_source_replay_preserves_the_original_atomic_receipt_after_terminal(
    case, engine, make_bundle
):
    create, approve, svc = case
    process, _ = create()
    pkg = approve(process)
    before = svc.expected_hot_yield(process.pins, pkg)
    receipt = batch._publish(
        engine,
        make_bundle(fdc=101, item="FI_RAW_TEST", ndb="01234", release_sha256="b" * 64),
    )
    assert (
        not receipt.bundle_created
        and receipt.composition_version_id == process.pins.atomic_id
    )
    engine.dispose()
    assert (
        create_recipe_nutrition_v2_service(engine).expected_hot_yield(
            process.pins, pkg, prior=before
        )
        == before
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
        == "ASSIGNMENT_PIN_CONFLICT"
    )
