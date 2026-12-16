"""Read-only ATOMIC verification against the retained PR6 forms. No serving grants."""

import json
from dataclasses import replace
from decimal import MAX_EMAX, Decimal, localcontext
from types import SimpleNamespace
from uuid import uuid4

import pytest
from app.db.config import DatabaseConfig
from app.db.migrations import apply_migrations
from app.domain.food_composition import CompositionStep, MassState
from app.persistence.sqlalchemy_core.composite_lunch_read import _LunchReadScope
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.ru_food_data import SqlAlchemyRuFoodUnitOfWork
from app.seed.dc4_a3_russian_step_corrections import (
    seed_dc4_a3_russian_step_corrections,
)
from app.seed.ru_food_data import PACKAGE, load_ru_food_entries
from app.services.ready_product_nutrition import ReadyFoodUnavailable, ready_food_facts
from app.services.ru_food_data import reconcile_ru_food_data
from app.tests.test_initial_admission_receipt_migration import _data_rows
from app.tests.test_transactional_nutrition_publication import (
    bundle,
    publication_service,
)

FIELDS = {
    "ENERGY_KCAL": "kcal",
    "PROTEIN": "g",
    "FAT_TOTAL": "g",
    "CARBOHYDRATE_BY_DIFFERENCE": "g",
    "FIBER_TOTAL_DIETARY": "g",
}


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    config = DatabaseConfig(path=tmp_path_factory.mktemp("atomic-read") / "dc4.sqlite")
    seed_dc4_a3_russian_step_corrections(config)
    engine = create_sqlite_engine(config)
    try:
        retained = {
            e["row"]["food_code"]: e
            for e in load_ru_food_entries()
            if e["row"]["decision"] == "RETAIN"
        }
        counts = reconcile_ru_food_data(
            lambda: SqlAlchemyRuFoodUnitOfWork(engine), tuple(retained.values())
        )
        assert (
            sum(counts.values()) == counts["atomic_compositions"] == len(retained) == 58
        )
        engine.dispose()
        yield engine, config.path, retained
    finally:
        engine.dispose()


def test_dc4_exact_forms_and_five_fields_never_imply_admission(catalogue):
    engine, path, retained = catalogue
    # load_ru_food_entries checks this protected input's SHA before reconciliation.
    data = json.loads(
        (PACKAGE.parent / "pr6-nutrient-vector-a/source-manifest.json").read_bytes()
    )
    sources = {row["id"]: row for row in data["sources"]}
    forms = {}
    for extract in data["fdc_selected_extracts"]:
        source = sources[extract["source_manifest_ref"]]
        assert source["release_or_version"] == extract["source_release"]
        assert source["content_sha256"] and "CC0" in source["license_usage_note"]
        for food in extract["food_rows"]:
            key = extract["source_data_type"], extract["source_release"], food["fdc_id"]
            assert key not in forms
            forms[key] = food["description"]

    before = _data_rows(path)
    complete = set()
    with _LunchReadScope(engine) as scope:
        foods = scope.food_ingredients.list_active(limit=1000)
        assert len(foods) == 227
        assert (
            sum(scope.nutrition_profiles.get_current(f.id) is not None for f in foods)
            == 183
        )
        for food in foods:
            code = food.canonical_code
            if code not in retained:
                with pytest.raises(ReadyFoodUnavailable):
                    ready_food_facts(scope, food.id, 1)
                continue
            entry = retained[code]
            row = entry["row"]
            composition = scope.compositions.find_version(food.id, 1)
            assert composition.input_state is MassState.INPUT
            profile = scope.nutrition_profiles.get_current(food.id)
            assert (
                profile.id == composition.profile_id
                and profile.source_name == "USDA_FDC"
            )
            assert (
                forms[
                    profile.source_data_type, profile.source_version, profile.source_id
                ]
                == row["food_form"]
                == row["nutrition_profile_source"]["source_description"]
            )
            amounts = {v["nutrient_code"]: v["amount"] for v in entry["values"]}
            if not FIELDS.keys() <= amounts.keys():
                with pytest.raises(ReadyFoodUnavailable):
                    ready_food_facts(scope, food.id, 1)
                continue
            facts = ready_food_facts(scope, food.id, 1)
            assert (facts.code, facts.composition_id, facts.profile_id) == (
                code,
                composition.id,
                profile.id,
            )
            assert facts.portion(Decimal(100)) == tuple(
                (k, u, amounts[k]) for k, u in FIELDS.items()
            )
            assert row["default_pool_eligible"] is False
            complete.add(code)
    assert len(complete) == 36
    assert {
        "ALMONDS_RAW",
        "WALNUTS_RAW",
        "BANANA",
        "CARROT",
        "RADISH",
        "BELL_PEPPER_GREEN",
        "BELL_PEPPER_RED",
        "PINEAPPLE",
        "RAISINS_GOLDEN",
    } <= complete
    assert _data_rows(path) == before


def test_v2_publication_does_not_make_its_profile_current(tmp_path):
    config = DatabaseConfig(path=tmp_path / "v2.sqlite")
    apply_migrations(config)
    engine = create_sqlite_engine(config)
    try:
        published = publication_service(engine).publish(bundle())
        with _LunchReadScope(engine) as scope:
            profile = scope.nutrition_profiles.get_nutrition_profile_by_id(
                published.profile_id
            )
            assert not profile.is_current
            assert (
                scope.compositions.find_version(
                    profile.food_ingredient_id, 1
                ).profile_id
                == profile.id
            )
            with pytest.raises(ReadyFoodUnavailable):
                ready_food_facts(scope, profile.food_ingredient_id, 1)
    finally:
        engine.dispose()


def test_exact_portion_and_invalid_mass(catalogue):
    engine, _, _ = catalogue
    with _LunchReadScope(engine) as scope:
        food = scope.food_ingredients.get_by_code("ALMONDS_RAW")
        facts = ready_food_facts(scope, food.id, 1)
    grams = Decimal("0." + "123456789" * 11)
    with localcontext() as ctx:
        ctx.prec = 3
        kcal = facts.portion(grams)[0][2]
        ctx.prec = 140
        assert kcal == Decimal("583.597022") * grams / 100
    for invalid in (
        False,
        1.0,
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal(0),
        Decimal(-1),
        Decimal(f"1e{MAX_EMAX}"),
    ):
        with pytest.raises(ReadyFoodUnavailable):
            facts.portion(invalid)


def test_substituted_profile_step_or_unit_rejected_and_observations_pinned(
    catalogue, monkeypatch
):
    engine, _, _ = catalogue
    with _LunchReadScope(engine) as read:
        # Keep individual repository instances for fault injection without DB writes.
        scope = SimpleNamespace(
            food_ingredients=read.food_ingredients,
            nutrition_profiles=read.nutrition_profiles,
            compositions=read.compositions,
            nutrient_vectors=read.nutrient_vectors,
        )
        food = scope.food_ingredients.get_by_code("CARROT")
        original = ready_food_facts(scope, food.id, 1)
        atom = scope.compositions.get(original.composition_id)
        vector = scope.nutrient_vectors.get(original.profile_id)
        step = CompositionStep(uuid4(), 1, uuid4())
        for repository, method, changed in (
            (scope.food_ingredients, "get", replace(food, is_active=False)),
            (
                scope.nutrition_profiles,
                "get_current",
                replace(vector.profile, id=uuid4()),
            ),
            (scope.compositions, "find_version", replace(atom, steps=(step,))),
            (
                scope.compositions,
                "find_version",
                replace(atom, input_state=MassState.GROSS_PURCHASE),
            ),
        ):
            with monkeypatch.context() as fault:
                fault.setattr(repository, method, lambda *args, row=changed: row)
                with pytest.raises(ReadyFoodUnavailable):
                    ready_food_facts(scope, food.id, 1)

        # Even matching local definitions in both readers cannot turn mg into g.
        definition = scope.compositions.nutrient_definition
        wrong = replace(definition("PROTEIN"), unit="mg")
        values = tuple(
            replace(v, definition=wrong) if v.definition.code == "PROTEIN" else v
            for v in vector.values
        )
        with monkeypatch.context() as fault:
            fault.setattr(
                scope.compositions,
                "nutrient_definition",
                lambda c: wrong if c == "PROTEIN" else definition(c),
            )
            fault.setattr(
                scope.nutrient_vectors, "get", lambda _: replace(vector, values=values)
            )
            with pytest.raises(ReadyFoodUnavailable):
                ready_food_facts(scope, food.id, 1)
        monkeypatch.setattr(
            scope.nutrient_vectors,
            "get",
            lambda _: replace(vector, observations_json="[]"),
        )
        assert ready_food_facts(scope, food.id, 1).fingerprint != original.fingerprint
