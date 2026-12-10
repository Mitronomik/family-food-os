"""Reproduce the installed roots and reject tampering with recipes or their B1 pins."""

import hashlib
import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from app.db.config import DatabaseConfig
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_recipe_repositories import (
    SqlAlchemyRecipeVersionRepository,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    SqlAlchemyRecipeNutritionV2ReadScope,
)
from app.services import recipe_raw_input_source_rows as source

from scripts.audit_pr6_ru_food_data import seed_baseline


@pytest.fixture(scope="module")
def seed_engine(tmp_path_factory):
    config = DatabaseConfig(
        path=tmp_path_factory.mktemp("raw-fns") / "catalogue.sqlite"
    )
    seed_baseline(config)
    engine = create_sqlite_engine(config)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def carrot(seed_engine):
    with SqlAlchemyRecipeNutritionV2ReadScope(seed_engine) as scope:
        recipe = scope.recipes.get_by_code("CACFP6_CORN_EDAMAME_BLEND")
        version = next(
            v
            for v in scope.versions.list_for_recipe(recipe.id)
            if v.version_number == 1
        )
        row = scope.versions.get_detail(version.id).ingredients[5]
        assert source.verified_raw_row(scope, version.id, row.id).mass_g == Decimal(
            "170.097139"
        )
        yield scope, version.id, row.id


def test_resealed_b1_files_cannot_replace_the_installed_root(carrot, monkeypatch):
    scope, version, row = carrot
    read = Path.read_bytes
    path = source._DATA / "seed/nutrition_measure_evidence"
    assessment_path, manifest_path = path / "assessments.json", path / "manifest.json"
    payload = json.loads(read(assessment_path))
    (reviewed,) = [
        a
        for a in payload["assessments"]
        if a["recipe_canonical_code"] == "CACFP6_CORN_EDAMAME_BLEND"
        and a["ingredient_position"] == 6
    ]
    reviewed["recipe_quantity"] = "1.000000"
    changed = json.dumps(payload).encode()
    manifest = json.loads(read(manifest_path))
    manifest["payload_sha256"]["assessments.json"] = hashlib.sha256(changed).hexdigest()
    replacements = {
        assessment_path: changed,
        manifest_path: json.dumps(manifest).encode(),
    }

    monkeypatch.setattr(
        Path, "read_bytes", lambda p: replacements[p] if p in replacements else read(p)
    )
    with pytest.raises(source.RawRowUnavailable, match="^RAW_SOURCE_PACKAGE_CHANGED$"):
        source.verified_raw_row(scope, version, row)


@pytest.mark.parametrize(
    "filename",
    [
        "seed/recipes/recipes.json",
        "seed/recipes/source-manifest.json",
        "curation/pr6-nutrient-vector-a/source-manifest.json",
    ],
)
def test_changed_package_is_detected_after_warm_read(carrot, monkeypatch, filename):
    scope, version, row = carrot
    read = Path.read_bytes
    altered_path = source._DATA / filename
    monkeypatch.setattr(
        Path, "read_bytes", lambda p: read(p) + b"\n" if p == altered_path else read(p)
    )
    with pytest.raises(source.RawRowUnavailable, match="^RAW_SOURCE_PACKAGE_CHANGED$"):
        source.verified_raw_row(scope, version, row)


def test_same_version_and_pdf_with_different_rights_is_ineligible(carrot, monkeypatch):
    scope, version, row = carrot
    read = SqlAlchemyRecipeVersionRepository.get_detail

    def change_rights(repository, version_id):
        detail = read(repository, version_id)
        return replace(
            detail, version=replace(detail.version, rights_basis="other notice")
        )

    monkeypatch.setattr(SqlAlchemyRecipeVersionRepository, "get_detail", change_rights)
    with pytest.raises(source.RawRowUnavailable, match="^RAW_RECIPE_VERSION_CHANGED$"):
        source.verified_raw_row(scope, version, row)


def test_withdrawn_row_preserves_independent_edition_witness(carrot, monkeypatch):
    scope, version, row = carrot
    recipe = scope.recipes.get_by_code("CACFP6_TABBOULEH")
    tabbouleh = next(
        v for v in scope.versions.list_for_recipe(recipe.id) if v.version_number == 1
    )
    pepper = scope.versions.get_detail(tabbouleh.id).ingredients[8]
    assert source.verified_raw_row(scope, tabbouleh.id, pepper.id).fdc_id == 2258590
    monkeypatch.delitem(
        source._REVIEWED_ROWS, (tabbouleh.source_document_sha256, pepper.position)
    )
    with pytest.raises(source.RawRowUnavailable, match="^RAW_ROW_OUTSIDE_REVIEW$"):
        source.verified_raw_row(scope, tabbouleh.id, pepper.id)
    assert source.verified_raw_row(scope, version, row).fdc_id == 2258586
