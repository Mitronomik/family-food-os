"""Contract #401. Use the actual catalogue and a frozen synthetic family week."""

import hashlib
import json
import os
import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import asdict, replace
from decimal import Decimal as D
from pathlib import Path
from zipfile import ZipFile

import pytest
from app.domain.meal_patterns import MealRole
from app.persistence.sqlalchemy_core.composite_lunch_read import (
    create_composite_lunch_service,
)
from app.persistence.sqlalchemy_core.isolated_lunch_preview import _LunchReadScope
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    create_recipe_nutrition_v2_service,
)
from app.seed.mr_prepared_minerals import publish_mr_prepared_minerals
from app.seed.mr_prepared_portions import publish_mr_prepared_portions
from app.seed.school2022_prepared_portions import publish_school2022_prepared_portions
from app.services import declared_macros as dm
from app.services import recipe_fic_inputs as fic
from app.services.mr_prepared_mineral_decisions import source_manifest
from app.services.recipe_fic_inputs import BUTTER, ONION, PreparedRecipeReader
from app.tests.test_composite_lunch_application import _on_soup_day
from app.tests.test_composite_lunch_application import technical_week as technical_week

from scripts import foodos_batch_declared_macros as batch
from scripts import foodos_batch_v8 as adapter
from scripts.core_integration_recovery import database_snapshot

GOULASH = "SCHOOL2022_54_2M_BEEF_GOULASH"


def test_current_catalogue_and_actual_lunch(technical_week, monkeypatch, tmp_path):
    cfg, engine, home, week, _ = technical_week
    lunch = create_composite_lunch_service(engine)
    ids = (home, week.plan.id, _on_soup_day(week, MealRole.LUNCH).id)
    nutrition = create_recipe_nutrition_v2_service(engine)
    reader = dm.DeclaredRecipeNutrition(lambda: _LunchReadScope(engine), nutrition)
    initial = lunch.assess(*ids)
    old = next(
        c.recipe_version_id for c in initial.candidates if c.canonical_code == GOULASH
    )
    assert reader.declared_portion(old) is None
    publish_mr_prepared_minerals(cfg)
    publish_mr_prepared_portions(cfg)
    publish_school2022_prepared_portions(cfg)
    before = database_snapshot(cfg.path)
    assessment = lunch.assess(*ids)
    candidates = assessment.candidates
    assert len(candidates) == 51
    assert sum(len(c.known_nutrient_codes) for c in candidates) == 491
    assert sum("FAT_TOTAL" in c.known_nutrient_codes for c in candidates) == 43
    absent = set(batch.CANONICAL) - {"ENERGY_KCAL", "FAT_TOTAL"}
    assert all(
        c.kcal_per_serving is not None and absent.isdisjoint(c.known_nutrient_codes)
        for c in candidates
    )
    assert reader.declared_portion(old) is None
    portions = {c.canonical_code: c.declared_portion for c in candidates}
    for c in candidates:
        assert c.declared_portion.recipe_version_id == c.recipe_version_id
        assert c.declared_portion == reader.declared_portion(c.recipe_version_id)
    assert Counter(
        sum(x.amount is not None for x in p.fields) for p in portions.values()
    ) == {4: 44, 3: 1, 0: 6}
    assert Counter(x.hold for p in portions.values() for x in p.fields if x.hold) == {
        "CARB_ZERO": 1,
        "UNLABELLED_TOTAL": 4,
        "BRANCH_UNRESOLVED": 20,
    }
    assert Counter(
        x.printed_minus_declared == 0
        for p in portions.values()
        for x in p.fields
        if x.printed_sum is not None
    ) == {True: 126, False: 22}
    g = portions[GOULASH]
    assert g.at(D(1)) == tuple(map(D, ("185.6", "13.5", "13.1", "3.2")))
    assert g.at(D("0.5")) == tuple(map(D, ("92.8", "6.75", "6.55", "1.6")))
    assert portions["MR2019_2_14_BOILED_CHICKEN_CATEGORY_1"].at(D(1))[-1] is None
    with pytest.raises(ValueError):
        g.at(D("NaN"))
    report = batch.audit(cfg.path)
    assert report == batch.audit(cfg.path) and report["foodos"] is None
    assert all(
        r["declared"]["recipe_version_id"] == portions[k].recipe_version_id
        for k, r in report["recipes"].items()
    )
    assert all(
        i["status"] == "NO_V8" for r in report["recipes"].values() for i in r["inputs"]
    )
    _check_inputs(candidates, report)
    _input_failures(engine, nutrition, candidates, monkeypatch)
    _mismatch_cases(engine, nutrition, g)
    _synthetic_v8(cfg.path, tmp_path, monkeypatch)
    if os.getenv("FOODOS_V8_ARCHIVE"):
        _real_archive(cfg.path, Path(os.environ["FOODOS_V8_ARCHIVE"]))
    (tmp_path / "bad.zip").write_bytes(b"bad")
    with pytest.raises(ValueError):
        batch.audit(cfg.path, tmp_path / "bad.zip")
    assert lunch.assess(*ids) == assessment
    monkeypatch.setattr(dm, "PACKAGE", tmp_path)
    assert reader.declared_portion(g.recipe_version_id) is None
    # Missing card pins invalidate only the dependent planning requirements.
    baseline = assessment.catalogue_baseline()
    missing = lunch.assess(*ids)
    assert any(c.canonical_inputs for c in candidates)
    assert not any(c.canonical_inputs for c in missing.candidates)
    assert missing == replace(
        baseline,
        candidates=tuple(
            replace(c, declared_portion=None, ingredient_inputs=())
            for c in baseline.candidates
        ),
    )
    assert database_snapshot(cfg.path) == before


def _mismatch_cases(engine, nutrition, g):
    pins = dm.load_portions()
    with _LunchReadScope(engine) as scope:
        d = scope.versions.get_detail(g.recipe_version_id)
        v = d.version
        p = nutrition.prepared_canonical_nutrition_in_scope(scope, v.id)
        assert dm.project_current(scope, d, p, pins) == g
        for changes in (
            dict(version_number=99),
            dict(source_recipe_id="another"),
            dict(source_document_sha256="b" * 64),
            dict(source_output_g=v.source_output_g + 1),
            dict(rights_basis="Иное основание"),
        ):
            other = replace(d, version=replace(v, **changes))
            assert dm.project_current(scope, other, p, pins) is None
        first, *rest = d.ingredients
        for changes in (
            dict(quantity=first.quantity + 1),
            dict(unit="ml"),
            dict(food_ingredient_id=rest[0].food_ingredient_id),
        ):
            other = replace(d, ingredients=(replace(first, **changes), *rest))
            assert dm.project_current(scope, other, p, pins) is None
        step, *tail = d.steps
        for changes in (dict(instruction="Другой порядок"), dict(stage_code="prep")):
            other = replace(d, steps=(replace(step, **changes), *tail))
            assert dm.project_current(scope, other, p, pins) is None
        inactive = replace(d, recipe=replace(d.recipe, is_active=False))
        assert dm.project_current(scope, inactive, p, pins) is None


def _real_archive(path, archive):
    first = batch.audit(path, archive)
    assert first == batch.audit(path, archive)
    v = first["foodos"]
    assert v["active_routes"] == 340 and v["retention_codes"] == []
    assert [
        v["control"]["values"][k]["contribution"] for k in ("208", "203", "204", "205")
    ] == list(map(D, ("62", "5.032", "4.244", "0.448")))
    rows = [i for r in first["recipes"].values() for i in r["inputs"]]
    assert len(rows) == 312 and len({i["food"] for i in rows}) == 54
    assert Counter(i["status"] for i in rows) == {
        "INPUT_LOOKUP_ONLY": 104,
        "CANDIDATE_ONLY": 200,
        "NO_CANDIDATE": 8,
    }
    assert not any(i["raw_routes"] or i["processed"] for i in rows)
    assert (
        sum(
            sum(
                x["contribution"] is not None
                for k, x in i["observations"].items()
                if k != "291"
            )
            == 4
            for i in rows
        )
        == 49
    )
    assert all(
        c["delta"] is None
        for r in first["recipes"].values()
        for c in r["comparison"].values()
    )


def test_package_column_order_and_mr_source_pins(monkeypatch, tmp_path):
    pins = dm.load_portions()
    cards = source_manifest()["cards"]
    assert len(cards) == 11
    for card, decision in cards.items():
        pin = pins[decision["recipe_code"]]
        assert pin.card_sha == decision["source_card_sha256"]
        assert pin.locator == "APPENDIX_5 " + card + " " + decision["variant"]
    original = (dm.PACKAGE / "portions.json").read_bytes()
    monkeypatch.setattr(dm, "PACKAGE", tmp_path)
    path = tmp_path / "portions.json"
    assert not dm.load_portions()
    path.write_bytes(original.replace(b'["185,6", "13,5"', b'["13,5", "185,6"'))
    assert not dm.load_portions()
    raw = b'{"a":1,"a":2}'
    path.write_bytes(raw)
    with pytest.raises(ValueError):
        dm.pinned_json(path, hashlib.sha256(raw).hexdigest(), 1)


def test_incompatible_basis_and_observations():
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
        CREATE TABLE foodos_catalog_v7(item_id,release_id,data_type,state_code,composition_basis,fdc_id);
        INSERT INTO foodos_catalog_v7 VALUES('a','s','foundation_food','raw','reported_edible_food',1);
        CREATE TABLE fdc_nutrient_values(nutrient_code,amount_per_100g,unit,source_nutrient_id,source_row_id,loq,fdc_id,value_status);
        INSERT INTO fdc_nutrient_values VALUES ('203','1.25','G',1003,'a',NULL,1,'official_archive_value');
        INSERT INTO fdc_nutrient_values VALUES ('205','0','G',1005,'b',NULL,1,'official_archive_value');
        """)
        item = adapter._item(db, 1)
        values = batch._scale(item, D(40))
        assert values["203"]["contribution"] == D("0.50")
        assert values["205"]["status"] == "ZERO_REVIEW"
        assert values["205"]["contribution"] is None
        with pytest.raises(ValueError):
            batch._scale(dict(item, basis="SOURCE_U"), D(40))
        report = batch._coverage([{"x": values}, {"x": {}}], "x")
        assert report["203"]["partial_sum"] == D("0.5")
        assert report["203"]["total"] is None and report["205"]["partial_sum"] is None
        db.execute("UPDATE fdc_nutrient_values SET unit='MG'")
        with pytest.raises(ValueError):
            adapter._item(db, 1)
        db.execute("UPDATE fdc_nutrient_values SET unit='G'")
        db.execute("INSERT INTO fdc_nutrient_values SELECT * FROM fdc_nutrient_values")
        with pytest.raises(ValueError):
            adapter._item(db, 1)


def test_archive_read_only_and_member_pins(tmp_path, monkeypatch):
    path = tmp_path / "test.zip"
    payload = b"SQLite format 3\x00"

    def pin(raw):
        return len(raw), hashlib.sha256(raw).hexdigest()

    def write(names):
        with ZipFile(path, "w") as archive:
            for name in names:
                archive.writestr(name, payload)
        monkeypatch.setattr(adapter, "ARCHIVE", pin(path.read_bytes()))

    monkeypatch.setattr(adapter, "DATABASE", pin(payload))
    write([adapter.MEMBER])
    with adapter.open_archive(path) as db:
        assert db.execute("pragma query_only").fetchone() == (1,)
        with pytest.raises(sqlite3.DatabaseError):
            db.execute("create table t(a)")
    monkeypatch.setattr(adapter, "DATABASE", pin(b"x" * len(payload)))
    with pytest.raises(ValueError), adapter.open_archive(path):
        pytest.fail()
    monkeypatch.setattr(adapter, "DATABASE", pin(payload))
    with pytest.warns(UserWarning):
        write([adapter.MEMBER, adapter.MEMBER])
    with pytest.raises(ValueError), adapter.open_archive(path):
        pytest.fail()
    write([adapter.MEMBER, "extra.sqlite"])
    with pytest.raises(ValueError), adapter.open_archive(path):
        pytest.fail()


def _synthetic_v8(database, tmp_path, monkeypatch):
    """Run the full archive-to-snapshot path in public CI without a supplier asset."""
    lookup = dm.pinned_json(dm.PACKAGE / "foodos.json", batch.LOOKUP_SHA, 54)
    kinds = {n: "test" for x in lookup.values() for n in x["ids"]}
    kinds[173424] = "test"
    for x in lookup.values():
        if "type" in x:
            kinds[x["ids"][0]] = batch.KINDS[x["type"]]
    db_path = tmp_path / "synthetic.sqlite"
    with closing(sqlite3.connect(db_path)) as db:
        db.executescript("""
        CREATE TABLE foodos_catalog_v7(item_id,release_id,data_type,state_code,composition_basis,fdc_id);
        CREATE TABLE fdc_nutrient_values(nutrient_code,amount_per_100g,unit,source_nutrient_id,source_row_id,loq,fdc_id,value_status);
        CREATE TABLE v8_technologies(technology_id,method,raw_fdc_id,output_fdc_id,input_basis,output_basis,yield_factor,retention_code,status);
        CREATE TABLE nutrient_retention_active(nutrient_code);
        INSERT INTO v8_technologies VALUES('PATH_FY00476','варка',NULL,173424,'SOURCE_U','COOKED','0.9',NULL,'active');
        INSERT INTO v8_technologies VALUES('FAKE','варка',748967,173424,'NET','COOKED','0.7',NULL,'inactive');
        """)
        for number, kind in kinds.items():
            db.execute(
                "INSERT INTO foodos_catalog_v7 VALUES(?, 'test', ?, 'test', 'reported_edible_food', ?)",
                (number, kind, number),
            )
            db.execute(
                "INSERT INTO fdc_nutrient_values VALUES('203', '10', 'G', 1003, ?, NULL, ?, 'official_archive_value')",
                (number, number),
            )
        db.commit()
    archive = tmp_path / "synthetic.zip"
    with ZipFile(archive, "w") as bundle:
        bundle.write(db_path, adapter.MEMBER)

    def pin(path):
        return path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest()

    with monkeypatch.context() as patch:
        patch.setattr(adapter, "DATABASE", pin(db_path))
        patch.setattr(adapter, "ARCHIVE", pin(archive))
        patch.setattr(batch, "DATABASE", pin(db_path))
        patch.setattr(batch, "ARCHIVE", pin(archive))
        report = batch.audit(database, archive)
    rows = [i for r in report["recipes"].values() for i in r["inputs"]]
    assert len(rows) == 312
    assert Counter(i["status"] for i in rows) == {
        "INPUT_LOOKUP_ONLY": 104,
        "CANDIDATE_ONLY": 200,
        "NO_CANDIDATE": 8,
    }
    assert not any(i["raw_routes"] or i["processed"] for i in rows)
    assert all(
        not i["observations"] for i in rows if i["status"] != "INPUT_LOOKUP_ONLY"
    )
    egg = report["recipes"]["HARD_BOILED_EGG"]
    assert egg["input_diagnostics"]["203"]["total"] == D(4)
    assert egg["processed"]["203"]["total"] is None
    assert egg["comparison"]["protein"]["reason"] == "SHELL_INPUT_NOT_NET"
    assert report["foodos"]["control"]["values"]["203"]["contribution"] == D(4)
    assert report["foodos"]["active_routes"] == 1
    control = report["foodos"]["control"]
    with pytest.raises(ValueError):
        batch._control({"routes": [dict(control["route"], input_basis="NET")]})


def _check_inputs(candidates, report):
    rows = []
    batch_amounts = []
    batch_rows = []
    pins = dm.load_portions()
    purposes = Counter()
    for c in candidates:
        audited = report["recipes"][c.canonical_code]
        assert audited["ingredient_inputs"] == [asdict(r) for r in c.ingredient_inputs]
        for r in c.ingredient_inputs:
            assert r.version_id == c.recipe_version_id
            assert len(r.amounts) == 54
            fields = {code: value for code, unit, value in r.amounts}
            assert len(fields) == 54
            assert (
                fields["CARBOHYDRATE_AVAILABLE"]
                is fields["CARBOHYDRATE_BY_DIFFERENCE"]
                is None
            )
            known = sum(v is not None for v in fields.values())
            if r.food in ("SUGAR", "RICE_GROATS", "WATER"):
                assert r.purpose == "INPUT_ONLY" and known == 18
                assert (
                    r.source_id
                    == {"SUGAR": "1150", "RICE_GROATS": "66", "WATER": "3000"}[r.food]
                )
                if r.food == "WATER":
                    assert c.canonical_code.startswith("MR2019_")
                    assert fields["ENERGY_KCAL"] == 0
                    assert fields["CALCIUM"] == r.mass_g * D(".045")
                pin = pins[c.canonical_code]
                batch_rows.append(
                    [
                        c.canonical_code,
                        pin.version,
                        pin.seed,
                        r.position,
                        r.food,
                        format(r.mass_g.normalize(), "f"),
                    ]
                )
                batch_amounts.append(
                    [
                        c.canonical_code,
                        r.position,
                        {
                            k: None if v is None else format(v.normalize(), "f")
                            for k, v in fields.items()
                        },
                    ]
                )
                continue
            if r.food == BUTTER:
                assert r.source_id == "1417" and known == 17 and fields["WATER"] is None
                assert fields["FAT_TOTAL"] == r.mass_g * D("0.725")
            else:
                assert r.food == ONION and r.source_id == "1186" and known == 18
                assert fields["ENERGY_KCAL"] == r.mass_g * D("0.402")
                assert fields["VITAMIN_A_RE"] == 0
            if r.purpose == "GREASE_ONLY":
                assert r.mass_g == 2 and fields["ENERGY_KCAL"] == D("13.218")
            purposes[r.purpose] += 1
            rows.append(
                [
                    c.canonical_code,
                    r.position,
                    r.food,
                    format(r.mass_g.normalize(), "f"),
                    r.purpose,
                    {
                        k: None if v is None else format(v.normalize(), "f")
                        for k, v in fields.items()
                    },
                ]
            )

    # Independently calculated from the source snapshot and printed ingredient rows.
    def fingerprint(items):
        return hashlib.sha256(
            json.dumps(
                sorted(items), ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode()
        ).hexdigest()

    assert Counter(row[4] for row in batch_rows) == {
        "SUGAR": 15,
        "RICE_GROATS": 5,
        "WATER": 8,
    }
    assert (
        fingerprint(batch_rows)
        == "8cd66aa11ce32ae0f66fd77e16197719448348b032e786bc88f2b4bebf171ce3"
    )
    assert (
        fingerprint(batch_amounts)
        == "2cfed667642097d86e68a881aea2a41dcff6bf97f0fbe98373b215c3d41883b1"
    )
    assert len({r[0] for r in rows + batch_rows}) == 47
    assert len({r[0] for r in rows}) == 46
    assert Counter(r[2] for r in rows) == {BUTTER: 37, ONION: 18}
    assert purposes == {
        "INPUT_ONLY": 48,
        "VEGETABLES": 4,
        "GREASE_ONLY": 1,
        "MIX": 1,
        "AFTER_DRAIN": 1,
    }
    # Independent pre-integration projection of all 55 rows, including unknowns.
    digest = hashlib.sha256(
        json.dumps(sorted(rows), sort_keys=True).encode()
    ).hexdigest()
    assert digest == "5e5d461fbefc401e7216d2a9dbabbfa0f2fa2b0451898d63de96ba096629bccc"


def _input_failures(engine, nutrition, candidates, monkeypatch):
    soup = next(
        c for c in candidates if c.canonical_code == "MR2019_1_16_POTATO_SPLIT_PEA_SOUP"
    )
    onion, butter, water = soup.ingredient_inputs
    reader = PreparedRecipeReader(nutrition)

    def missing_registry():
        raise FileNotFoundError

    with monkeypatch.context() as patch:
        patch.setattr(fic, "registry_definitions", missing_registry)
        unavailable = PreparedRecipeReader(nutrition)
    with _LunchReadScope(engine) as scope:
        d = scope.versions.get_detail(soup.recipe_version_id)
        with monkeypatch.context() as patch:
            patch.setattr(
                fic,
                "registry_definitions",
                lambda: pytest.fail("Registry read inside snapshot"),
            )
            baseline = reader.in_scope(scope, d)
            assert unavailable.in_scope(scope, d) == replace(
                baseline, ingredient_inputs=()
            )
        assert baseline.ingredient_inputs == (onion, butter, water)
        assert baseline.prepared.per_base_serving == soup.nutrients_per_serving
        without_butter = replace(baseline, ingredient_inputs=(onion, water))
        profiles = type(scope.nutrition_profiles)
        vectors = type(scope.nutrient_vectors)
        get_vector = vectors.get
        get_obs = profiles.list_observations
        get_current = profiles.get_current
        butter_id = d.ingredients[butter.position - 1].food_ingredient_id

        def corrupt_vector(repo, profile_id):
            vector = get_vector(repo, profile_id)
            if profile_id == butter.profile_id:
                return replace(vector, observations_json="[]")
            return vector

        for cls, attr, fn in [
            (
                profiles,
                "get_current",
                lambda repo, food_id: (
                    object() if food_id == butter_id else get_current(repo, food_id)
                ),
            ),
            (
                profiles,
                "list_observations",
                lambda repo, key: (
                    () if key == butter.profile_id else get_obs(repo, key)
                ),
            ),
            (vectors, "get", corrupt_vector),
        ]:
            with monkeypatch.context() as patch:
                patch.setattr(cls, attr, fn)
                with _LunchReadScope(engine) as altered:
                    assert reader.in_scope(altered, d) == without_butter
        with monkeypatch.context() as patch:
            patch.setattr(type(scope.versions), "get_current_verified", lambda *_: None)
            assert reader.in_scope(scope, d) == replace(
                baseline, declared=None, ingredient_inputs=()
            )
        assert reader.in_scope(scope, d) == baseline
        # FIC v2 can coexist only with the pinned USDA identity. Never fall
        # back to the current source, v1 or the other FIC inputs on failure.
        without_water = replace(baseline, ingredient_inputs=(onion, butter))
        water_id = d.ingredients[water.position - 1].food_ingredient_id
        compositions = type(scope.compositions)
        find = compositions.find_version

        def wrong_current(repo, key):
            current = get_current(repo, key)
            return replace(current, source_id="746784") if key == water_id else current

        def wrong_node(repo, key, version):
            node = find(repo, key, version)
            return replace(node, version=1) if key == water_id else node

        def wrong_vector(repo, key):
            vec = get_vector(repo, key)
            return (
                replace(vec, observations_json="[]") if key == water.profile_id else vec
            )

        for cls, attr, fn in [
            (profiles, "get_current", wrong_current),
            (
                profiles,
                "get_current",
                lambda repo, key: None if key == water_id else get_current(repo, key),
            ),
            (compositions, "find_version", wrong_node),
            (vectors, "get", wrong_vector),
        ]:
            with monkeypatch.context() as patch:
                patch.setattr(cls, attr, fn)
                with _LunchReadScope(engine) as altered:
                    assert reader.in_scope(altered, d) == without_water
        with monkeypatch.context() as patch:
            patch.setattr(fic, "_BATCH_SHA", "f" * 64)
            assert PreparedRecipeReader(nutrition).in_scope(scope, d) == without_water
        assert reader.in_scope(scope, d) == baseline


def test_fic_publication_fingerprints():
    from app.seed.ru_nut_db_r1a import load_ru_nut_db_r1a_bundles
    from app.seed.ru_nut_db_step4 import load_ru_nut_db_step4_bundles
    from app.seed.ru_nut_db_step8_butter import load_ru_nut_db_step8_butter_bundle
    from app.services.recipe_fic_inputs import _PUBLICATIONS, _signature

    onion = next(
        b for b in load_ru_nut_db_r1a_bundles() if b.ingredient.canonical_code == ONION
    )
    added = [
        b
        for b in (*load_ru_nut_db_step4_bundles(), *load_ru_nut_db_r1a_bundles())
        if b.ingredient.canonical_code in ("RICE_GROATS", "WATER", "SUGAR")
    ]
    assert len(added) == 3
    for bundle in (onion, load_ru_nut_db_step8_butter_bundle(), *added):
        assert (
            _signature(
                bundle.profile,
                bundle.profile.observations,
                bundle.vector.observations_json,
                bundle.vector.value_sha256,
                bundle.atomic_composition.provenance,
            )
            == _PUBLICATIONS[bundle.ingredient.canonical_code]
        )
