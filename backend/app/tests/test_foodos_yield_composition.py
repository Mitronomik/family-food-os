"""Normal Release 2 operator against real persistence and two independent test pins."""

import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from dataclasses import replace
from decimal import Decimal
from functools import partial
from threading import Barrier
from uuid import UUID

import pytest
from app.domain import usda_cooking_yields_release2 as release
from app.domain.food_composition import (
    CompositionKind,
    CompositionUnavailableError,
    MassState,
)
from app.domain.nutrient_vector import V2_REGISTRY_VERSION
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_composition_scope import (
    SqlAlchemyCompositionReadScope,
)
from app.services.food_composition import ApplicabilityAwareCompositionCalculator
from app.services.nutrition_publication import ReviewedIngredientSpec
from app.tests import test_foodos_batch_transaction as batch
from app.tests.test_foodos_cooking_yields import fixture_package, synthetic_route

from scripts import foodos_cooking_yields as yields
from scripts import foodos_yield_application as applications
from scripts import publish_foodos_catalogue as publisher

seed = batch.seed
artifact = batch.artifact
catalogue = batch.catalogue
make_bundle = batch.make_bundle


def _pin_extract(monkeypatch, **changed):
    pair = replace(release.current_extracts(), **changed)
    monkeypatch.setattr(
        release, "REVIEWED_EXTRACT_EDITIONS", (*release.REVIEWED_EXTRACT_EDITIONS, pair)
    )


def pinned_file(directory, name, record):
    raw = json.dumps(
        record if isinstance(record, list) else [record], sort_keys=True
    ).encode()
    (directory / name).write_bytes(raw)
    return name, len(raw), hashlib.sha256(raw).hexdigest()


def _prepare_yield_case(
    catalogue,
    make_bundle,
    tmp_path,
    monkeypatch,
    request,
    *,
    input_g="80.0",
    claimed_fi=True,
    **source_values,
):
    fixture_package(tmp_path, monkeypatch, **source_values)
    route, links, source = synthetic_route()
    if "table_percent" in source_values:
        route["yield_factor"] = str(Decimal(source_values["table_percent"]).scaleb(-2))
    for s in source:
        s["edition"] = "2026-10-29"
    engine = create_sqlite_engine(catalogue)
    request.addfinalizer(engine.dispose)
    bundle = make_bundle(
        fdc=101,
        item="TEST-101",
        ndb="21234",
        release_sha256="b" * 64,
        ingredient=ReviewedIngredientSpec(
            "CREATE_REVIEWED",
            "TEST_TRIMMED",
            "Тестовый отруб без кости",
            "meat",
            "g",
        ),
        key="synthetic/raw-cut/trimmed",
    )
    base = batch._publish(engine, bundle)
    (row,) = yields.load_release(tmp_path)["01234"]
    study = {
        "csv_row": row["csv_row"],
        "study_id": "synthetic-study-1/table-1/row-2",
        "primary": {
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
        },
        "source_sha256": {k: v[1] for k, v in yields.FILES.items()},
        "methodology_page": 2,
        "season_scope": "EXACT_SOURCE_PERIOD",
        "season_reference": "fixture-observation-period",
        "conditions": {
            "sample_size": "20 mm trimmed boneless slice",
            "pretreatment": "unmarinated",
            "heat_medium": "water",
            "equipment": "synthetic covered vessel",
            "endpoint": "synthetic measured endpoint A",
            "weighing_interval": "5 minutes",
            "liquid_disposition": "drain all cooking liquid",
            "Wcr_basis": "RAW_EDIBLE_AFTER_TRIM",
            "Wch_basis": "HOT_EDIBLE_SEPARATED",
        },
    }
    assignment = {
        "route_id": "TEST",
        "csv_row": 2,
        "study_id": "synthetic-study-1/table-1/row-2",
        "raw_fdc_id": 101,
        "hot_fdc_id": 102,
        "raw_edition": "2026-10-29",
        "hot_edition": "2026-10-29",
        "raw_release_sha256": "b" * 64,
        "hot_release_sha256": "b" * 64,
        "description": "Synthetic cut, trimmed",
        "method": "Braised",
        "season_scope": "EXACT_SOURCE_PERIOD",
        "season_reference": "fixture-observation-period",
        "application_reference": "synthetic-assignment/v1",
        "input_mass_g": input_g,
        "input_mass_reference": "synthetic line 1 weighed raw EP",
        "food_id": str(base.ingredient_id),
        "profile_id": str(base.profile_id),
        "atomic_id": str(base.composition_version_id),
        "conditions": {
            "sample_size": "20 mm trimmed boneless slice",
            "pretreatment": "unmarinated",
            "heat_medium": "water",
            "equipment": "synthetic covered vessel",
            "endpoint": "synthetic measured endpoint A",
            "weighing_interval": "5 minutes",
            "liquid_disposition": "drain all cooking liquid",
            "Wcr_basis": "RAW_EDIBLE_AFTER_TRIM",
            "Wch_basis": "HOT_EDIBLE_SEPARATED",
        },
    }
    if claimed_fi:
        assignment.update(raw_fi="TEST-101", hot_fi="TEST-102")
    _pin_extract(monkeypatch, study=pinned_file(tmp_path, "study.fixture", study))
    _pin_extract(
        monkeypatch, assignment=pinned_file(tmp_path, "assignment.fixture", assignment)
    )
    monkeypatch.setattr(publisher, "_snapshot", lambda *_: nullcontext(None))
    monkeypatch.setattr(publisher, "catalog_records", lambda _: [route, *links])
    monkeypatch.setattr(publisher, "scan_science", lambda *_, **kw: iter(source))
    for name in ("source.fixture", "foundation.fixture", "legacy.fixture"):
        (tmp_path / name).touch()

    def run(*, apply=True):
        return publisher.run(
            archive=tmp_path / "source.fixture",
            foundation=tmp_path / "foundation.fixture",
            sr_legacy=tmp_path / "legacy.fixture",
            database=catalogue.path,
            cooking_yields=tmp_path,
            yield_details=True,
            apply=apply,
        )

    return run, assignment, base, bundle, engine, catalogue


@pytest.fixture
def make_yield_case(catalogue, make_bundle, tmp_path, monkeypatch, request):
    return partial(
        _prepare_yield_case, catalogue, make_bundle, tmp_path, monkeypatch, request
    )


@pytest.fixture
def case(make_yield_case):
    return make_yield_case()


def test_fresh_race_replay_cold_and_source_history(case):
    run, assignment, base, bundle, engine, db = case
    assert Decimal(
        run(apply=False)["routes"][0]["expected_hot_mass_factor"]
    ) * 100 == Decimal("72.50")
    assert run(apply=False)["publication_outcomes"] == {
        "AWAITING_DATABASE_VERIFICATION": 1
    }
    barrier = Barrier(2)

    def contender(_):
        barrier.wait()
        return run()

    with ThreadPoolExecutor(max_workers=2) as pool:
        reports = list(pool.map(contender, range(2)))
    assert sorted(r["published_transformations"] for r in reports) == [0, 1]
    receipts = [r["routes"][0]["receipt"] for r in reports]
    assert {r["outcome"] for r in receipts} == {"CREATED", "REPLAY"}
    old, new = receipts
    assert old == {**new, "outcome": old["outcome"]}
    replay = run()["routes"][0]["receipt"]
    assert replay["outcome"] == "REPLAY" and Decimal(
        replay["expected_hot_mass_g"]
    ) == Decimal("58.00")
    assert (
        batch._publish(engine, bundle).composition_version_id
        == base.composition_version_id
    )
    cold = create_sqlite_engine(db)
    try:
        with SqlAlchemyCompositionReadScope(cold) as read:
            output = read.compositions.get(UUID(replay["composition_version_id"]))
            assert (
                output.kind == CompositionKind.COMPOSITE
                and output.profile_id is None
                and output.food_ingredient_id == base.ingredient_id
            )
            (node,) = output.nodes
            assert (
                node.child_version_id == base.composition_version_id
                and node.mass_state == MassState.RAW
                and node.input_mass_g == 80
            )
            (step,) = output.steps
            assert (
                read.compositions.applicability(
                    step.transformation_id
                ).food_ingredient_id
                == base.ingredient_id
            )
            calc = ApplicabilityAwareCompositionCalculator(
                read.compositions, read.nutrient_vectors, read.nutrient_registry
            )
            args = {
                "registry_version": V2_REGISTRY_VERSION,
                "nutrient_codes": ("PROTEIN",),
            }
            with pytest.raises(CompositionUnavailableError) as err:
                calc.calculate(
                    output.id, season_reference="different-fixture-period", **args
                )
            assert err.value.issue_code == "TRANSFORMATION_SEASON_MISMATCH"
            result = calc.calculate(
                output.id, season_reference=assignment["season_reference"], **args
            )
            assert (
                result.output_mass_state == MassState.COOKED
                and result.output_mass_g == Decimal("58.00")
            )
            assert (
                result.nutrients[0].availability == "UNKNOWN"
                and not result.retention_profiles
            )
            assert "RETENTION_UNAVAILABLE" in {i.code for i in result.issues}
    finally:
        cold.dispose()


@pytest.mark.parametrize(
    "field", ["endpoint", "weighing_interval", "liquid_disposition", "Wcr_basis"]
)
def test_mismatched_application_and_changed_evidence(
    case, field, tmp_path, monkeypatch
):
    run, a, *_ = case
    first = run()["routes"][0]["receipt"]
    wrong = {**a, "conditions": {**a["conditions"], field: "other"}}
    _pin_extract(
        monkeypatch, assignment=pinned_file(tmp_path, "assignment.fixture", wrong)
    )
    assert run()["application_holds"] == {"APPLICATION_PROTOCOL_UNPROVEN": 1}
    changed = {**a, "input_mass_g": "96.0"}
    _pin_extract(
        monkeypatch, assignment=pinned_file(tmp_path, "assignment.fixture", changed)
    )
    assert run()["application_holds"] == {"YIELD_VERSION_CONFLICT": 1}
    _pin_extract(monkeypatch, assignment=pinned_file(tmp_path, "assignment.fixture", a))
    assert run()["routes"][0]["receipt"] == {**first, "outcome": "REPLAY"}


@pytest.mark.parametrize(
    "table",
    [
        "food_yield_models",
        "food_transformations",
        "food_transformation_applicability",
        "food_composition_versions",
    ],
)
def test_database_injected_rollback(case, table):
    run, _, _, _, _, config = case
    with sqlite3.connect(config.path) as db:
        db.execute(
            f"CREATE TRIGGER injection AFTER INSERT ON {table} BEGIN SELECT RAISE(ABORT, 'fixture failure'); END"
        )
        db.commit()
        baseline = tuple(db.iterdump())
    result = run()
    assert result["application_holds"] == {"YIELD_VERSION_CONFLICT": 1}
    with sqlite3.connect(config.path) as db:
        assert baseline == tuple(db.iterdump())
        db.execute("DROP TRIGGER injection")
    assert run()["published_transformations"] == 1


def test_unpinned_local_assertions_and_wrong_profile_cannot_authorize(
    case, tmp_path, monkeypatch
):
    run, assignment, *_ = case
    with monkeypatch.context() as m:
        _pin_extract(m, study=None)
        _pin_extract(m, assignment=None)
        held = run()
        assert held["published_transformations"] == 0 and set(
            held["application_holds"]
        ) == {"STUDY_PROTOCOL_LINK_UNPROVEN", "APPLICATION_PROTOCOL_UNPROVEN"}
    wrong = {**assignment, "profile_id": "00000000-0000-0000-0000-000000000001"}
    _pin_extract(
        monkeypatch, assignment=pinned_file(tmp_path, "assignment.fixture", wrong)
    )
    assert run()["application_holds"] == {"APPLICATION_SUBJECT_UNPROVEN": 1}
    (tmp_path / "assignment.fixture").write_text("[]")
    with pytest.raises(ValueError, match="повреждена"):
        run()


def test_sibling_assignments_keep_independent_receipts(case, tmp_path, monkeypatch):
    run, first, *_ = case
    second = {
        **first,
        "application_reference": "synthetic-extra-assignment/v1",
        "input_mass_g": "120.0",
        "input_mass_reference": "synthetic extra line weighed raw EP",
    }

    def select(assignments):
        _pin_extract(
            monkeypatch,
            assignment=pinned_file(tmp_path, "assignment.fixture", assignments),
        )

    original = run()["routes"][0]["receipt"]
    select([second, first])
    report = run()
    assert report["publication_outcomes"] == {"REPLAY": 1, "CREATED": 1}
    assignments = report["routes"][0]["assignments"]
    by_ref = {r["application_reference"]: r["receipt"] for r in assignments}
    assert by_ref[first["application_reference"]] == {**original, "outcome": "REPLAY"}
    sibling = by_ref[second["application_reference"]]
    assert sibling["composition_version_id"] != original["composition_version_id"]
    assert Decimal(sibling["expected_hot_mass_g"]) == Decimal("87.00")
    different = {**first, "input_mass_g": "120.0"}
    for rows, reason in [
        ([different, second], "YIELD_VERSION_CONFLICT"),
        ([different, first, second], "AMBIGUOUS_APPLICATION_VERSION"),
    ]:
        select(rows)
        report = run()
        assert report["publication_outcomes"] == {"REPLAY": 1} and report[
            "application_holds"
        ] == {reason: 1}
        item = next(
            r
            for r in report["routes"][0]["assignments"]
            if r["application_reference"] == second["application_reference"]
        )
        assert item["receipt"] == {**sibling, "outcome": "REPLAY"}
    select([second, first])
    assert run()["publication_outcomes"] == {"REPLAY": 2}


def test_explicit_all_seasons_has_its_own_study_and_application_evidence(
    case, tmp_path, monkeypatch
):
    run, assignment, _, _, engine, _ = case
    (study,) = json.loads((tmp_path / "study.fixture").read_text())
    study.update(
        season_scope="ALL_SEASONS",
        season_reference=None,
        season_evidence_reference="fixture/verified-studies/all-periods",
    )
    assignment = {**assignment, "season_scope": "ALL_SEASONS", "season_reference": None}
    _pin_extract(monkeypatch, study=pinned_file(tmp_path, "study.fixture", study))

    def select(a):
        _pin_extract(
            monkeypatch, assignment=pinned_file(tmp_path, "assignment.fixture", a)
        )

    select(assignment)
    assert run()["application_holds"] == {"SEASON_APPLICABILITY_UNPROVEN": 1}
    select(
        {**assignment, "season_evidence_reference": study["season_evidence_reference"]}
    )
    assert run()["application_holds"] == {"SEASON_APPLICABILITY_UNPROVEN": 1}
    select(
        {
            **assignment,
            "season_evidence_reference": "fixture/application/season-independent-match",
        }
    )
    result = run()
    assert result["published_transformations"] == 1
    with SqlAlchemyCompositionReadScope(engine) as read:
        version = read.compositions.get(
            UUID(result["routes"][0]["receipt"]["composition_version_id"])
        )
        (step,) = version.steps
        app = read.compositions.applicability(step.transformation_id)
        assert app.season_scope.value == "ALL_SEASONS" and app.season_reference is None
        calc = ApplicabilityAwareCompositionCalculator(
            read.compositions, read.nutrient_vectors, read.nutrient_registry
        )
        for period in (None, "another-period"):
            output = calc.calculate(
                version.id,
                registry_version=V2_REGISTRY_VERSION,
                nutrient_codes=("PROTEIN",),
                season_reference=period,
            )
            assert output.output_mass_g == 58


@pytest.mark.parametrize(
    ("field", "bad"),
    [
        ("season_reference", ["bad"]),
        ("input_mass_reference", "  "),
        ("application_reference", True),
        ("application_reference", " bad-v1 "),
        ("food_id", []),
        ("hot_fi", "TEST-101"),
        ("raw_fi", "TEST-102"),
        ("hot_fi", None),
        ("raw_fdc_id", 102),
        ("hot_fdc_id", 101),
    ],
)
def test_bad_proof_reference_keeps_valid_neighbor(
    case, tmp_path, monkeypatch, field, bad
):
    run, first, *_ = case
    invalid = {**first, "application_reference": "invalid-v1", field: bad}
    _pin_extract(
        monkeypatch,
        assignment=pinned_file(tmp_path, "assignment.fixture", [invalid, first]),
    )
    report = run()
    assert report["publication_outcomes"] == {"CREATED": 1}
    assert sum(report["application_holds"].values()) == 1


def test_source_and_application_unchanged_under_small_decimal_context(
    case, monkeypatch, tmp_path
):
    from decimal import localcontext

    run, *_ = case
    with localcontext() as ctx:
        ctx.prec = 2
        report = run()
        assert report["published_transformations"] == 1
        decision = report["routes"][0]
        assert Decimal(decision["expected_hot_mass_factor"]) == Decimal("0.725")
        assert Decimal(decision["receipt"]["expected_hot_mass_g"]) == 58
        route, links, source = synthetic_route()
        route["yield_factor"] = "0.72"
        wrong = yields.assess_routes(
            [route, *links],
            source,
            yields.load_release(tmp_path),
            evidence_directory=tmp_path,
        )
        assert wrong["route_outcomes"] == {"CUT_METHOD_OR_FACTOR_CONFLICT": 1}


@pytest.mark.parametrize("bad", [["mock-study"], {}, True, " UNKNOWN ", " "])
def test_study_id_must_be_a_normalized_primary_reference(
    case, tmp_path, monkeypatch, bad
):
    run, assignment, *_ = case
    (study,) = json.loads((tmp_path / "study.fixture").read_text())
    study["study_id"] = bad
    assignment = {**assignment, "study_id": bad}
    _pin_extract(monkeypatch, study=pinned_file(tmp_path, "study.fixture", study))
    _pin_extract(
        monkeypatch, assignment=pinned_file(tmp_path, "assignment.fixture", assignment)
    )
    assert run()["application_holds"] == {"STUDY_PROTOCOL_LINK_UNPROVEN": 1}


@pytest.mark.parametrize(
    ("page", "valid"), [(0, False), (1, True), (30, True), (31, False), (10000, False)]
)
def test_pdf_page_is_a_physical_locator(case, tmp_path, monkeypatch, page, valid):
    run, *_ = case
    (study,) = json.loads((tmp_path / "study.fixture").read_text())
    study["methodology_page"] = page
    _pin_extract(monkeypatch, study=pinned_file(tmp_path, "study.fixture", study))
    report = run()
    assert report["published_transformations"] == int(valid)
    if not valid:
        assert report["application_holds"] == {"STUDY_PROTOCOL_LINK_UNPROVEN": 1}


def test_invalid_study_page_is_local_to_its_primary_row(case, tmp_path, monkeypatch):
    run, assignment, *_ = case
    (first,) = json.loads((tmp_path / "study.fixture").read_text())
    route, links, source = synthetic_route()
    hot = source[1]
    new_hot = {
        **hot,
        "ndb": "01235",
        "card": {
            **hot["card"],
            "fdc_id": 103,
            "ndb_code": "01235",
            "item_id": "TEST-103",
        },
    }
    science = [{**entry, "edition": "2026-10-29"} for entry in [*source, new_hot]]
    second_route = {
        **route,
        "route_id": "NEXT",
        "record_id": "second-test-row",
        "output_fdc_id": 103,
    }
    records = [
        route,
        *links,
        second_route,
        {**links[0], "route_id": "NEXT"},
        {**links[1], "route_id": "NEXT", "item_id": "TEST-103"},
    ]
    monkeypatch.setattr(publisher, "catalog_records", lambda _: records)
    monkeypatch.setattr(publisher, "scan_science", lambda *_, **kw: iter(science))
    valid_study = {
        **first,
        "csv_row": 3,
        "study_id": "fixture-independent-study",
        "primary": {**first["primary"], "ndb": "01235", "csv_row": 3, "xlsx_row": 9},
    }
    valid_assignment = {
        **assignment,
        "csv_row": 3,
        "study_id": "fixture-independent-study",
        "application_reference": "fixture-separate-application",
        "route_id": "NEXT",
        "hot_fdc_id": 103,
        "hot_fi": new_hot["card"]["item_id"],
    }
    bad_study = {**first, "methodology_page": 10000}
    _pin_extract(
        monkeypatch,
        study=pinned_file(tmp_path, "study.fixture", [bad_study, valid_study]),
    )
    _pin_extract(
        monkeypatch,
        assignment=pinned_file(
            tmp_path, "assignment.fixture", [assignment, valid_assignment]
        ),
    )
    report = run()
    assert report["application_holds"] == {"STUDY_PROTOCOL_LINK_UNPROVEN": 1}
    assert report["publication_outcomes"] == {"CREATED": 1}
    assert run()["publication_outcomes"] == {"REPLAY": 1}


@pytest.mark.parametrize("locator", ["csv_row", "xlsx_row", "unknown_pdf_digest"])
def test_other_locators_follow_the_verified_source(
    case, tmp_path, monkeypatch, locator
):
    run, *_ = case
    if locator == "unknown_pdf_digest":
        monkeypatch.delitem(
            applications.PDF_PAGE_COUNTS, yields.FILES[yields.METHODOLOGY][1]
        )
    else:
        (study,) = json.loads((tmp_path / "study.fixture").read_text())
        study["primary"][locator] = 10000
        _pin_extract(monkeypatch, study=pinned_file(tmp_path, "study.fixture", study))
    report = run()
    assert report["published_transformations"] == 0 and report["application_holds"] == {
        "STUDY_PROTOCOL_LINK_UNPROVEN": 1
    }


def test_historical_assignment_without_fi_keeps_its_source_receipt(make_yield_case):
    run, old, _, _, engine, _ = make_yield_case(claimed_fi=False)
    assert "raw_fi" not in old and "hot_fi" not in old
    first = run()["routes"][0]["receipt"]
    engine.dispose()
    again = run()["routes"][0]["receipt"]
    assert first == {**again, "outcome": "CREATED"} and again["outcome"] == "REPLAY"


def test_partial_or_reversed_fi_assertion_is_local_to_the_new_use(
    case, tmp_path, monkeypatch
):
    run, valid, *_ = case
    partial = dict(valid, application_reference="partial")
    del partial["raw_fi"]
    reverse = dict(
        valid,
        application_reference="wrong-direction",
        hot_fi=valid["raw_fi"],
        raw_fi=valid["hot_fi"],
    )
    _pin_extract(
        monkeypatch,
        assignment=pinned_file(
            tmp_path, "assignment.fixture", [valid, partial, reverse]
        ),
    )
    result = run()
    assert result["application_holds"] == {"APPLICATION_ENDPOINT_ROLE_CONFLICT": 2}
    assert result["published_transformations"] == 1
