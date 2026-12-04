"""Supplier labels in these fixtures are composed for the test, not copied from FoodOS."""

import sqlite3
from dataclasses import replace
from hashlib import sha256
from zipfile import ZipFile

import pytest
from app.services.nutrition_publication import PublicationIngredientAction
from app.tests.test_foodos_v7_staging import RELEASE_ID, SCHEMA

from scripts import foodos_batch_identity as identity
from scripts.foodos_v7_catalog import food_records


@pytest.fixture
def database():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.executescript(SCHEMA)
    yield connection
    connection.close()


def add_card(
    db,
    item="FI_LAB",
    fdc=900001,
    name="Сырая черимойя",
    english="Cherimoya, raw",
    ndb="90901",
    state="raw",
    group="9",
    family="source_family",
    basis="reported_edible_food",
):
    db.execute(
        """INSERT INTO card(item_id,fdc_id,name_ru,description_en,ndb_code,state_code,
             family_status,unresolved_terms_en,composition_basis,source_url,data_type,release_id,publication_date)
           VALUES(?,?,?,?,?,?,?,'',?,?,?,?,?)""",
        (
            item,
            fdc,
            name,
            english,
            ndb,
            state,
            family,
            basis,
            f"https://fdc.nal.usda.gov/food-details/{fdc}/nutrients",
            "sr_legacy_food",
            RELEASE_ID,
            "2019-04-01",
        ),
    )
    return {
        "fdc_id": str(fdc),
        "description": english,
        "data_type": "sr_legacy_food",
        "food_category_id": group,
        "publication_date": "2019-04-01",
    }


def dictionary(tmp_path, monkeypatch, rows):
    path = tmp_path / "synthetic.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "FoodOS_v7/classifier/fruits_names.tsv",
            "\n".join(f"{fdc}\t{name}" for fdc, name in rows),
        )
    data = path.read_bytes()
    monkeypatch.setattr(
        identity,
        "FOODOS_V7",
        replace(
            identity.FOODOS_V7, zip_sha256=sha256(data).hexdigest(), zip_size=len(data)
        ),
    )
    return path


def science(db, food, *, ndb="90901"):
    card = next(
        r
        for r in food_records(db)
        if r["kind"] == "food" and str(r["fdc_id"]) == food["fdc_id"]
    )
    return {"food": food, "card": card, "ndb": ndb, "portions": []}


@pytest.mark.parametrize(
    ("common", "name", "group", "code", "category"),
    [
        ("Cherimoya", "Сырая черимойя", "9", "CHERIMOYA_RAW", "fruit"),
        ("Feijoa", "Сырое фейхоа", "9", "FEIJOA_RAW", "fruit"),
        ("Kohlrabi", "Сырая кольраби", "11", "KOHLRABI_RAW", "vegetables"),
    ],
)
def test_semantic_rule_creates_without_using_supplier_ids(
    database, tmp_path, monkeypatch, common, name, group, code, category
):
    primary = add_card(database, name=name, english=f"{common}, raw", group=group)
    add_card(
        database,
        "FI_OTHER",
        999001,
        "Технический приготовленный вариант",
        f"{common}, cooked, boiled, drained, without salt",
        "94101",
        "cooked",
        group,
    )
    path = dictionary(tmp_path, monkeypatch, [(900001, name)])
    index = identity.CatalogueIdentities(database, path)
    spec, key, reason = index.resolve(science(database, primary))
    assert reason is None and key and "/raw/" in key and "900001" not in key
    assert (
        spec.action,
        spec.canonical_code,
        spec.canonical_name,
        spec.category_code,
        spec.default_unit,
    ) == (PublicationIngredientAction.CREATE_REVIEWED, code, name, category, "g")
    assert (
        spec.density_g_per_ml
        is spec.edible_fraction
        is spec.storage_profile_code
        is None
    )
    assert not spec.allergens_reviewed and not spec.allergen_codes


@pytest.mark.parametrize(
    ("english", "name", "group", "family", "basis", "reason"),
    [
        (
            "Cherimoya, raw, sweetened",
            "Сырая черимойя",
            "9",
            "source_family",
            "reported_edible_food",
            "UNRESOLVED_PLANT_FORM",
        ),
        (
            "Cherimoya, raw",
            "Черимойя варёная",
            "9",
            "source_family",
            "reported_edible_food",
            "UNCONFIRMED_RUSSIAN_FORM",
        ),
        (
            "Cherimoya, raw",
            "Сырая черимойя с семенами",
            "9",
            "source_family",
            "reported_edible_food",
            "UNCONFIRMED_RUSSIAN_FORM",
        ),
        (
            "Cherimoya, raw",
            "Сырая черимойя",
            "11",
            "source_family",
            "reported_edible_food",
            "UNRESOLVED_PLANT_FORM",
        ),
        (
            "Cherimoya, raw",
            "Сырая черимойя",
            "9",
            "ambiguous_existing",
            "reported_edible_food",
            "UNCONFIRMED_RUSSIAN_FORM",
        ),
        (
            "Cherimoya, raw",
            "Сырая черимойя",
            "9",
            "source_family",
            "absolute_dry_matter",
            "UNSUPPORTED_IDENTITY_BASIS",
        ),
    ],
)
def test_unresolved_forms_remain_discoverable(
    database, tmp_path, monkeypatch, english, name, group, family, basis, reason
):
    primary = add_card(
        database, english=english, name=name, group=group, family=family, basis=basis
    )
    index = identity.CatalogueIdentities(
        database, dictionary(tmp_path, monkeypatch, [(900001, name)])
    )
    spec, _, held = index.resolve(science(database, primary))
    assert spec is None and held == reason
    assert index.search("900001")[0]["form"] == "raw"


@pytest.mark.parametrize(
    "collision",
    [
        "synonym",
        "unparsed_variant",
        "same_ndb",
        "translated_homonym",
        "known_form_as_search_term",
    ],
)
def test_full_catalogue_blocks_competing_semantics(
    database, tmp_path, monkeypatch, collision
):
    primary = add_card(database)
    english = {
        "synonym": "Annona cherimola, raw",
        "unparsed_variant": "Cherimoya, fresh, varietal test",
    }.get(collision, "Synthetic fruit")
    other_name = (
        "Сырая черимойя" if collision == "translated_homonym" else "Иное тестовое имя"
    )
    add_card(
        database,
        "FI_OTHER",
        900002,
        other_name,
        english,
        "90901" if collision == "same_ndb" else "90902",
    )
    if collision == "known_form_as_search_term":
        database.execute(
            "INSERT INTO v7_search_term VALUES('FI_OTHER','Сырая черимойя','синтетический', 'test')"
        )
    index = identity.CatalogueIdentities(
        database, dictionary(tmp_path, monkeypatch, [(900001, "Сырая черимойя")])
    )
    spec, key, reason = index.resolve(science(database, primary))
    assert spec is None and key and reason == "POSSIBLE_EXISTING_IDENTITY"


@pytest.mark.parametrize(
    "rows",
    [
        [],
        [(900001, "Сырая черимойя"), (900001, "Альтернативная подпись")],
        [(900002, "Сырая черимойя")],
    ],
)
def test_supplier_dictionary_must_directly_bind_one_label(
    database, tmp_path, monkeypatch, rows
):
    primary = add_card(database)
    index = identity.CatalogueIdentities(
        database, dictionary(tmp_path, monkeypatch, rows)
    )
    assert index.resolve(science(database, primary))[2] == "UNCONFIRMED_RUSSIAN_FORM"


def test_reuse_requires_the_accepted_food_and_candidate_search_keeps_ties(
    database, tmp_path, monkeypatch
):
    # Existing public USDA SR Legacy record already tied to the accepted platform seed.
    primary = add_card(
        database,
        "FI_PRIOR",
        167710,
        "Учебное название индейки",
        "Turkey, drumstick, smoked, cooked, with skin, bone removed",
        "test-poultry",
        "cooked",
        "5",
    )
    add_card(database)
    database.executemany(
        "INSERT INTO v7_search_term VALUES(?,?,?,?)",
        [
            (item, "Контрольная метка", "контрольная метка", "fixture")
            for item in ("FI_PRIOR", "FI_LAB")
        ],
    )
    index = identity.CatalogueIdentities(
        database, dictionary(tmp_path, monkeypatch, [])
    )
    source = science(database, primary, ndb="test-poultry")
    spec, key, reason = index.resolve(source)
    assert (
        reason is None
        and key
        and spec.action == PublicationIngredientAction.REUSE_EXISTING
    )
    expected = [
        {
            "item_id": "FI_PRIOR",
            "fdc_id": 167710,
            "name_ru": "Учебное название индейки",
            "form": "cooked",
            "food_code_candidates": [spec.canonical_code],
        }
    ]
    assert index.search("Fi_PrIoR") == index.search("167710") == expected
    assert [r["item_id"] for r in index.search(" КОНТРОЛЬНАЯ метка ")] == [
        "FI_LAB",
        "FI_PRIOR",
    ]
    assert index.search("") == []
    assert (
        index.resolve({**source, "food": {**primary, "food_category_id": "11"}})[2]
        == "PREVIOUS_FOOD_CONFLICT"
    )
    assert (
        index.resolve({**source, "ndb": "different"})[2] == "SOURCE_IDENTITY_MISMATCH"
    )
    assert (
        index.resolve({**source, "card": {**source["card"], "state_code": "raw"}})[2]
        == "CARD_IDENTITY_CONFLICT"
    )


def test_tampered_supplier_dictionary_fails_before_indexing(
    database, tmp_path, monkeypatch
):
    path = dictionary(tmp_path, monkeypatch, [(900001, "Сырая черимойя")])
    with path.open("r+b") as output:
        output.write(b"BAD")
    with pytest.raises(ValueError, match="SHA-256"):
        identity.CatalogueIdentities(database, path)


@pytest.mark.parametrize(
    ("name", "collision"),
    [
        ("Мякоть черимойи, сырая", True),
        ("Черимойя", True),
        ("Неизвестный сорт черимойи", True),
        ("Аннона, форма не указана", True),
        ("Annona cherimola, alternate packaging", True),
        ("Отварная черимойя", False),
        ("Черимойя, отварная без соли", False),
        ("Черимойя отварная или сырая", True),
        ("Сырая груша", False),
    ],
)
def test_name_guard_sees_unlinked_and_unspecific_names_in_either_word_order(
    name, collision
):
    assert (
        identity.CatalogueIdentities.possible_name_match(
            "plant-v1/fruit/cherimoya/fruit/raw/unpreserved/single/edible", name
        )
        is collision
    )


def test_reissue_or_conflicting_published_species_does_not_create(
    database, tmp_path, monkeypatch
):
    name = "Сырая черимойя"
    item = add_card(database, name=name)
    other = add_card(
        database,
        "FI_OTHER",
        900002,
        "Тестовая аннона",
        "Sugar-apples, (sweetsop), raw",
        "90002",
    )
    path = dictionary(tmp_path, monkeypatch, [(900001, name)])
    idx = identity.CatalogueIdentities(database, path)
    source = science(database, item)
    assert idx.resolve(source)[0].canonical_code == "CHERIMOYA_RAW"
    for field in ("source_data_type", "edition", "release_sha256"):
        assert (
            idx.resolve({**source, field: "unknown"})[2] == "SOURCE_IDENTITY_MISMATCH"
        )
    database.execute(
        "UPDATE card SET name_ru='Синтетическая мякоть черимойи' WHERE fdc_id=?",
        (int(other["fdc_id"]),),
    )
    assert (
        identity.CatalogueIdentities(database, path).resolve(science(database, item))[2]
        == "POSSIBLE_EXISTING_IDENTITY"
    )


@pytest.mark.parametrize(
    ("state", "label"),
    [
        ("cooked", "Мякоть черимойи, сырая"),
        ("raw", "Отварная черимойя"),
        ("unspecified", "Отварная черимойя"),
        ("cooked", "Мякоть черимойи без тепловой обработки"),
    ],
)
def test_cooked_neighbor_must_have_consistent_state_and_russian_qualifiers(
    database,
    tmp_path,
    monkeypatch,
    state,
    label,
):
    primary = add_card(database)
    add_card(
        database,
        "FI_THERMAL_CONFLICT",
        900002,
        label,
        "Cherimoya, cooked, boiled, drained, without salt",
        "90902",
        state,
    )
    idx = identity.CatalogueIdentities(
        database, dictionary(tmp_path, monkeypatch, [(900001, "Сырая черимойя")])
    )
    assert idx.resolve(science(database, primary))[2] == "POSSIBLE_EXISTING_IDENTITY"
