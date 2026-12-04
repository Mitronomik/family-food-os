"""Contract #352 exercised with a fabricated FoodOS archive and no runtime database."""

import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import asdict, replace
from threading import Barrier
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from scripts.import_foodos_v7 import ArchivePin, stage_archive

RELEASE_SHA = "b80817294b8850530aaedf2e515c02593b1824f763a0ff356e5c2081643e6fd0"
RELEASE_ID = "fdc_sr_b80817294b8850530aae"
RELEASE_NAME = "FoodData_Central_sr_legacy_food_csv_2018-04.zip"
MEMBER = "FoodOS_v7/FoodOS_DB_v7_runtime.sqlite"
RAW_ITEM = "FI_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
COOKED_ITEM = "FI_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"

# Views intentionally read plain tables with no ordering or uniqueness constraints.
# This lets a second file change physical order or present a contradictory source.
SCHEMA = """
CREATE TABLE card (
    item_id TEXT, fdc_id INTEGER, family_key TEXT, product_id TEXT, name_ru TEXT,
    category_ru TEXT, description_en TEXT, state_code TEXT, label_status TEXT,
    family_status TEXT, family_evidence_en TEXT, unresolved_terms_en TEXT,
    family_method TEXT, source_family_ru TEXT, yield_family_ru TEXT, ndb_code TEXT,
    data_type TEXT, publication_date TEXT, release_id TEXT, source_url TEXT,
    composition_basis TEXT
);
CREATE VIEW foodos_catalog_v7 AS SELECT * FROM card;
CREATE TABLE path (
    route_id TEXT, record_id TEXT, route_type TEXT, raw_fdc_id INTEGER, output_fdc_id INTEGER,
    retention_code TEXT, mass_basis TEXT, method TEXT, yield_factor REAL,
    source_id TEXT, source_url TEXT, assumptions TEXT
);
CREATE VIEW v7_paths AS SELECT * FROM path;
CREATE TABLE edge (
    item_id TEXT, route_id TEXT, record_id TEXT, route_type TEXT, role TEXT, mass_basis TEXT
);
CREATE VIEW v7_card_routes AS SELECT * FROM edge;
CREATE TABLE v7_item_facet (item_id TEXT, axis TEXT, code TEXT, label_ru TEXT, evidence_en TEXT);
CREATE TABLE v7_search_term (item_id TEXT, term TEXT, norm TEXT, kind TEXT);
CREATE TABLE fdc_import_releases (
    release_id TEXT, sha256 TEXT, filename TEXT, source_url TEXT, status TEXT
);
CREATE TABLE fdc_foods (fdc_id INTEGER, description_en TEXT, data_type TEXT, release_id TEXT);
CREATE TABLE fdc_archive_nutrient_dictionary (
    release_id TEXT, nutrient_id INTEGER, nutrient_code TEXT, unit TEXT, name TEXT
);
CREATE TABLE fdc_nutrient_values (
    fdc_id INTEGER, nutrient_code TEXT, unit TEXT, nutrient_name TEXT,
    amount_per_100g REAL, value_status TEXT, loq REAL, source_nutrient_id INTEGER, source_row_id TEXT
);
CREATE TABLE fdc_quality_issues (
    issue_id INTEGER, release_id TEXT, table_name TEXT, fdc_id INTEGER,
    source_row_id TEXT, issue_type TEXT, raw_value TEXT
);
"""


def source_rows():
    rows = {
        "card": [],
        "fdc_foods": [],
        "v7_item_facet": [],
        "v7_search_term": [],
        "fdc_import_releases": [
            (
                RELEASE_ID,
                RELEASE_SHA,
                RELEASE_NAME,
                f"https://fdc.nal.usda.gov/fdc-datasets/{RELEASE_NAME}",
                "user_supplied_archive_imported",
            )
        ],
        "fdc_archive_nutrient_dictionary": [(RELEASE_ID, 1003, "203", "G", "Protein")],
        "fdc_nutrient_values": [
            (
                810001,
                "203",
                "G",
                "Protein",
                "0.12345678901234566",
                "official_archive_value",
                None,
                1003,
                "910001",
            ),
            (
                810002,
                "203",
                "G",
                "Protein",
                "0.0",
                "official_archive_value",
                None,
                1003,
                "910002",
            ),
        ],
        "path": [
            (
                "route-test",
                "yield-test",
                "recipe_path",
                810001,
                810002,
                None,
                "edible_input_to_hot_edible_output",
                "Baked",
                "0.825",
                "test",
                "https://example.invalid/yield",
                "Synthetic test basis",
            )
        ],
        "edge": [
            (
                RAW_ITEM,
                "route-test",
                "yield-test",
                "recipe_path",
                "input_composition",
                "edible_input_to_hot_edible_output",
            ),
            (
                COOKED_ITEM,
                "route-test",
                "yield-test",
                "recipe_path",
                "output_composition",
                "edible_input_to_hot_edible_output",
            ),
        ],
    }
    for fdc, item, state, food_name in (
        (810001, RAW_ITEM, "raw", "Синтетический сырой продукт"),
        (810002, COOKED_ITEM, "cooked", "Синтетический готовый продукт"),
    ):
        description = "Synthetic food, " + state
        rows["card"].append(
            (
                item,
                fdc,
                "RF_synthetic",
                "FP_synthetic",
                food_name,
                "Тест",
                description,
                state,
                "curated_full",
                "catalog_family",
                "Synthetic food",
                "",
                "source_head",
                "Тест",
                "Тест",
                str(fdc),
                "sr_legacy_food",
                "2019-04-01",
                RELEASE_ID,
                f"https://fdc.nal.usda.gov/food-details/{fdc}/nutrients",
                "reported_edible_food",
            )
        )
        rows["fdc_foods"].append((fdc, description, "sr_legacy_food", RELEASE_ID))
        rows["v7_item_facet"].append((item, "state", state, food_name, description))
        rows["v7_search_term"].extend(
            [
                (item, food_name, food_name.lower(), "name"),
                (item, description, description.lower(), "source"),
            ]
        )
    return rows


def make_archive(directory, *, reverse=False, extra_sql="", extra_member=None):
    directory.mkdir()
    db = directory / "synthetic.sqlite"
    with closing(sqlite3.connect(db)) as conn:
        conn.executescript(SCHEMA)
        for table, rows in source_rows().items():
            placeholders = ",".join("?" * len(rows[0]))
            conn.executemany(
                f"INSERT INTO {table} VALUES ({placeholders})",
                reversed(rows) if reverse else rows,
            )
        conn.executescript(extra_sql)
        conn.commit()
    archive = directory / "synthetic.zip"
    payload = db.read_bytes()
    inner_hash = hashlib.sha256(payload).hexdigest()
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as wrapper:
        wrapper.writestr(MEMBER, payload)
        wrapper.writestr(
            "FoodOS_v7/SHA256SUMS.txt", f"{inner_hash}  {MEMBER.rsplit('/', 1)[1]}\n"
        )
        if extra_member == MEMBER:
            with pytest.warns(UserWarning, match="Duplicate name"):
                wrapper.writestr(MEMBER, b"synthetic duplicate member")
        elif extra_member:
            wrapper.writestr(extra_member, b"synthetic extra member")
    return archive, ArchivePin(
        zip_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
        zip_size=archive.stat().st_size,
        member=MEMBER,
        sqlite_sha256=inner_hash,
        sqlite_size=len(payload),
    )


def unpack_output(output):
    return [
        json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()
    ]


def by_kind(records, kind):
    return [row for row in records if row["kind"] == kind]


def test_ingestion_keeps_layers_quantities_and_direction_separate(tmp_path):
    archive, pin = make_archive(tmp_path / "input")
    output = tmp_path / "report.jsonl"
    counts = stage_archive(archive, output, pin=pin)
    rows = unpack_output(output)
    assert rows[0]["kind"] == "source"
    assert rows[0]["input"] == asdict(pin)
    assert rows[0]["attestation"] == "UNATTESTED_INPUT"
    assert rows[-1]["kind"] == "summary"
    assert rows[-1]["counts"] == counts
    assert {(row["item_id"], row["fdc_id"]) for row in by_kind(rows, "food")} == {
        (RAW_ITEM, 810001),
        (COOKED_ITEM, 810002),
    }
    assert {
        k: counts[k]
        for k in ("food", "route", "card_route", "facet", "search_term", "observation")
    } == {
        "food": 2,
        "route": 1,
        "card_route": 2,
        "facet": 2,
        "search_term": 4,
        "observation": 2,
    }
    (route,) = by_kind(rows, "route")
    assert route["retention_code"] is None
    assert route["yield_factor"] == "0.825"
    assert {(r["item_id"], r["role"]) for r in by_kind(rows, "card_route")} == {
        (RAW_ITEM, "input_composition"),
        (COOKED_ITEM, "output_composition"),
    }
    observations = {row["fdc_id"]: row for row in by_kind(rows, "observation")}
    assert observations[810001]["amount_per_100g"] == "0.12345678901234566"
    assert observations[810001]["primary_lexeme"] is None
    assert observations[810002]["value_state"] == "REPORTED_ZERO_UNRESOLVED"
    assert all(r["normalized"] is None for r in observations.values())
    original = output.read_bytes()
    assert stage_archive(archive, output, pin=pin) == counts
    assert output.read_bytes() == original


def test_reordered_sql_rows_produce_same_application_records(tmp_path):
    original, first = make_archive(tmp_path / "first")
    reversed_archive, second = make_archive(tmp_path / "second", reverse=True)
    assert first.sqlite_sha256 != second.sqlite_sha256
    reports = []
    for i, (path, pin) in enumerate(((original, first), (reversed_archive, second))):
        out = tmp_path / f"report-{i}.jsonl"
        stage_archive(path, out, pin=pin)
        reports.append(unpack_output(out))
    assert reports[0][1:] == reports[1][1:]


@pytest.mark.parametrize(
    "field", ["zip_sha256", "zip_size", "sqlite_sha256", "sqlite_size"]
)
def test_changed_outer_or_inner_pin_preserves_prior_report(tmp_path, field):
    archive, pin = make_archive(tmp_path / "input")
    out = tmp_path / "report.jsonl"
    stage_archive(archive, out, pin=pin)
    original = out.read_bytes()
    wrong = replace(
        pin,
        **{field: "0" * 64 if field.endswith("sha256") else getattr(pin, field) + 1},
    )
    with pytest.raises(ValueError):
        stage_archive(archive, out, pin=wrong)
    assert out.read_bytes() == original


@pytest.mark.parametrize("member", ["../escaped.sqlite", MEMBER])
def test_hostile_member_rejected_even_when_outer_hash_is_pinned(tmp_path, member):
    archive, pin = make_archive(tmp_path / "input", extra_member=member)
    out = tmp_path / "report.jsonl"
    with pytest.raises(ValueError):
        stage_archive(archive, out, pin=pin)
    assert not out.exists()
    assert not (tmp_path / "escaped.sqlite").exists()


def test_different_snapshot_cannot_overwrite_existing_output(tmp_path):
    archive, pin = make_archive(tmp_path / "first")
    out = tmp_path / "report.jsonl"
    stage_archive(archive, out, pin=pin)
    prior = out.read_bytes()
    other, other_pin = make_archive(
        tmp_path / "second", extra_sql="UPDATE path SET yield_factor=0.5"
    )
    with pytest.raises(ValueError):
        stage_archive(other, out, pin=other_pin)
    assert out.read_bytes() == prior


def test_concurrent_replay_preserves_one_complete_file(tmp_path):
    archive, pin = make_archive(tmp_path / "input")
    out = tmp_path / "shared.jsonl"
    start = Barrier(2)

    def publish():
        start.wait(timeout=10)
        return stage_archive(archive, out, pin=pin)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(publish) for _ in range(2)]
        counts = [future.result(timeout=15) for future in futures]
    reference = tmp_path / "reference.jsonl"
    assert counts[0] == counts[1] == stage_archive(archive, reference, pin=pin)
    assert reference.read_bytes() == out.read_bytes()


def test_partial_stage_failure_does_not_publish_a_prefix(tmp_path):
    archive, pin = make_archive(
        tmp_path / "input",
        extra_sql="""
        DROP VIEW v7_card_routes;
        CREATE VIEW v7_card_routes AS
          SELECT item_id,route_id,record_id,route_type,role,
                 abs(-9223372036854775808) AS mass_basis FROM edge
    """,
    )
    out = tmp_path / "report.jsonl"
    with pytest.raises(ValueError):
        stage_archive(archive, out, pin=pin)
    assert not out.exists()
    assert set(tmp_path.iterdir()) == {archive.parent}


def test_inconsistent_edge_and_wrong_nutrient_unit_are_isolated(tmp_path):
    archive, pin = make_archive(
        tmp_path / "input",
        extra_sql=f"""
        DELETE FROM edge WHERE item_id='{RAW_ITEM}';
        INSERT INTO edge SELECT '{COOKED_ITEM}',route_id,record_id,route_type,
          'input_composition',mass_basis FROM path;
        UPDATE fdc_nutrient_values SET unit='MG' WHERE fdc_id=810002;
    """,
    )
    out = tmp_path / "report.jsonl"
    stage_archive(archive, out, pin=pin)
    rows = unpack_output(out)
    assert [(r["item_id"], r["role"]) for r in by_kind(rows, "card_route")] == [
        (COOKED_ITEM, "output_composition")
    ]
    assert [r["fdc_id"] for r in by_kind(rows, "observation")] == [810001]
    exceptions = by_kind(rows, "exception")
    assert any(
        r.get("source_object") == "v7_card_routes" and r.get("item_id") == COOKED_ITEM
        for r in exceptions
    )
    assert any(
        r.get("reason") == "NUTRIENT_DICTIONARY_MISMATCH" and r.get("fdc_id") == 810002
        for r in exceptions
    )


def test_conflicting_card_identity_quarantines_only_affected_relations(tmp_path):
    archive, pin = make_archive(
        tmp_path / "input",
        extra_sql=f"""
            INSERT INTO card SELECT * FROM card WHERE item_id='{RAW_ITEM}';
            UPDATE card SET description_en='Another source identity'
            WHERE rowid=last_insert_rowid();
        """,
    )
    out = tmp_path / "report.jsonl"
    stage_archive(archive, out, pin=pin)
    rows = unpack_output(out)
    assert [r["item_id"] for r in by_kind(rows, "food")] == [COOKED_ITEM]
    assert [r["item_id"] for r in by_kind(rows, "card_route")] == [COOKED_ITEM]
    assert [r["item_id"] for r in by_kind(rows, "facet")] == [COOKED_ITEM]
    assert {r["item_id"] for r in by_kind(rows, "search_term")} == {COOKED_ITEM}
    assert [r["route_id"] for r in by_kind(rows, "route")] == ["route-test"]
    assert {r["fdc_id"] for r in by_kind(rows, "observation")} == {810001, 810002}
    assert any(
        r.get("reason") == "CONFLICTING_SOURCE_KEY" and r.get("item_id") == RAW_ITEM
        for r in by_kind(rows, "exception")
    )


def test_replacing_required_view_with_table_rejects_archive(tmp_path):
    archive, pin = make_archive(
        tmp_path / "input",
        extra_sql="""
            DROP VIEW foodos_catalog_v7;
            CREATE TABLE foodos_catalog_v7 AS SELECT * FROM card;
        """,
    )
    out = tmp_path / "report.jsonl"
    with pytest.raises(ValueError):
        stage_archive(archive, out, pin=pin)
    assert not out.exists()


@pytest.mark.parametrize(
    ("description", "amount", "card_change", "expected_reason"),
    [
        ("Carrots, mature, raw", "0.94125", "", None),
        (
            "Carrots, mature, raw",
            "0.94125",
            "UPDATE card SET source_url='' WHERE fdc_id=2258586;",
            "UNRESOLVED_CARD_IDENTITY",
        ),
        (
            "Carrots, mature, raw",
            "0.94125",
            "INSERT INTO card SELECT * FROM card WHERE fdc_id=2258586;",
            None,
        ),
        (
            "Carrots, mature, raw",
            "0.94125",
            "UPDATE card SET composition_basis='absolute_dry_matter' WHERE fdc_id=2258586;",
            "INCOMPATIBLE_COMPOSITION_BASIS",
        ),
        (
            "Carrots, mature, raw",
            "0.94125",
            (
                "INSERT INTO card SELECT * FROM card WHERE fdc_id=2258586; "
                "UPDATE card SET item_id='another-fi' WHERE rowid=last_insert_rowid();"
            ),
            "UNRESOLVED_CARD_IDENTITY",
        ),
        ("Carrots, cooked", "0.94125", "", "FOOD_FORM_MISMATCH"),
        ("Carrots, mature, raw", "0.91", "", "PRIMARY_AMOUNT_MISMATCH"),
    ],
)
def test_one_reviewed_public_field_requires_its_exact_form_and_value(
    tmp_path, description, amount, card_change, expected_reason
):
    # Reuse a single public source-observation key already in the repository's
    # nutrient-vector audit. The wrapper and all FoodOS application data are synthetic.
    archive, pin = make_archive(
        tmp_path / "input",
        extra_sql=f"""
            INSERT INTO card SELECT * FROM card WHERE item_id='{RAW_ITEM}';
            UPDATE card SET
                item_id='FI_cccccccccccccccccccccccccccccccc', fdc_id=2258586,
                data_type='foundation_food', description_en='{description}',
                release_id='fdc_foundation_c3158a5d1b758f56ef20',
                source_url='https://fdc.nal.usda.gov/food-details/2258586/nutrients'
            WHERE rowid=last_insert_rowid();
            {card_change}
            INSERT INTO fdc_import_releases VALUES (
                'fdc_foundation_c3158a5d1b758f56ef20',
                'c3158a5d1b758f56ef20ec76d93603d2bf872e739d51f5f3079e3ef46181351a',
                'FoodData_Central_foundation_food_csv_2026-10-29.zip',
                'https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_foundation_food_csv_2026-10-29.zip',
                'user_supplied_archive_imported'
            );
            INSERT INTO fdc_foods VALUES (
                2258586, '{description}', 'foundation_food', 'fdc_foundation_c3158a5d1b758f56ef20'
            );
            INSERT INTO fdc_archive_nutrient_dictionary VALUES (
                'fdc_foundation_c3158a5d1b758f56ef20', 1003, '203', 'G', 'Protein'
            );
            INSERT INTO fdc_nutrient_values VALUES (
                2258586,'203','G','Protein',{amount},'official_archive_value',NULL,1003,'27791507'
            );
        """,
    )
    out = tmp_path / "report.jsonl"
    stage_archive(archive, out, pin=pin)
    rows = unpack_output(out)
    assert rows[0]["attestation"] == "UNATTESTED_INPUT"
    (record,) = (r for r in rows if r.get("source_row_id") == "27791507")
    assert record["reason"] == expected_reason
    if card_change:
        assert record["kind"] == "observation"
        assert record["amount_per_100g"] == "0.94125"
    if expected_reason:
        assert record["normalized"] is None
    else:
        normalized = record["normalized"]
        assert (normalized["food_code"], normalized["field"], normalized["amount"]) == (
            "CARROT",
            "protein_g",
            "0.94125",
        )
        assert record["derivation_id"] == "49"
        assert record["basis_grams"] == "100"
        if card_change:
            (card,) = (r for r in by_kind(rows, "food") if r["fdc_id"] == 2258586)
            assert card["identical_repeats"] == 1
            assert len([r for r in rows if r.get("normalized")]) == 1
    assert any(r.get("fdc_id") == 810001 for r in by_kind(rows, "observation"))


def test_null_vendor_value_and_unbound_source_issue_remain_distinct(tmp_path):
    archive, pin = make_archive(
        tmp_path / "input",
        extra_sql=f"""
            UPDATE fdc_nutrient_values SET amount_per_100g=NULL WHERE source_row_id='910002';
            INSERT INTO fdc_quality_issues VALUES
                (1, '{RELEASE_ID}', 'food_nutrient.csv', 810002, '910002', 'negative_amount', '-0.1250'),
                (2, '{RELEASE_ID}', 'food_nutrient.csv', 810002, '910003', 'undefined_nutrient', '23.70');
        """,
    )
    out = tmp_path / "report.jsonl"
    stage_archive(archive, out, pin=pin)
    rows = unpack_output(out)
    assert [r["fdc_id"] for r in by_kind(rows, "observation")] == [810001]
    issues = {
        r["source_row_id"]: r for r in by_kind(rows, "exception") if r.get("issue_id")
    }
    negative, undefined = issues["910002"], issues["910003"]
    assert negative["reason"] == "NEGATIVE_AMOUNT"
    assert negative["amount_per_100g"] is None
    assert negative["primary_lexeme"] == "-0.1250"
    assert negative["normalized"] is None
    assert undefined["reason"] == "UNDEFINED_NUTRIENT"
    assert undefined["source_nutrient_id"] is None
    assert undefined["primary_lexeme"] == "23.70"
    assert undefined["normalized"] is None


def test_mixed_type_food_identifier_only_rejects_that_source_food(tmp_path):
    archive, pin = make_archive(
        tmp_path / "input",
        extra_sql=f"""
            INSERT INTO fdc_foods VALUES ('broken', 'Synthetic bad key', 'sr_legacy_food', '{RELEASE_ID}');
        """,
    )
    out = tmp_path / "report.jsonl"
    stage_archive(archive, out, pin=pin)
    rows = unpack_output(out)
    assert {r["fdc_id"] for r in by_kind(rows, "observation")} == {810001, 810002}
    (rejected,) = by_kind(rows, "exception")
    assert rejected["reason"] == "INVALID_SOURCE_KEY"
    assert rejected["source_object"] == "fdc_foods"
    assert rejected["fdc_id"] == "broken"
    assert rows[-1]["counts"]["exception"] == 1


@pytest.mark.parametrize("issue_type", ["NULL", "X'0182FF'"], ids=["missing", "blob"])
@pytest.mark.parametrize("row_id", ["910002", "910009"], ids=["matching", "orphan"])
def test_malformed_quality_issue_does_not_abort_or_bless_its_observation(
    tmp_path, issue_type, row_id
):
    archive, pin = make_archive(
        tmp_path / "input",
        extra_sql=f"""
            INSERT INTO fdc_quality_issues VALUES
                (12, '{RELEASE_ID}', 'food_nutrient.csv', 810002, '{row_id}', {issue_type}, '0.125');
        """,
    )
    out = tmp_path / "report.jsonl"
    stage_archive(archive, out, pin=pin)
    rows = unpack_output(out)
    observations = {r["source_row_id"] for r in by_kind(rows, "observation")}
    assert observations == ({"910001"} if row_id == "910002" else {"910001", "910002"})
    (rejected,) = by_kind(rows, "exception")
    assert rejected["source_row_id"] == row_id
    assert rejected["fdc_id"] == 810002
    assert rejected["issue_id"] == 12
    assert rejected["reason"] == "INVALID_SOURCE_ISSUE"
    assert rejected.get("normalized") is None


def test_binary_nutrient_unit_is_an_isolated_diagnostic(tmp_path):
    archive, pin = make_archive(
        tmp_path / "input",
        extra_sql="UPDATE fdc_nutrient_values SET unit=X'0182FF' WHERE source_row_id='910002';",
    )
    out = tmp_path / "report.jsonl"
    stage_archive(archive, out, pin=pin)
    rows = unpack_output(out)
    assert [r["fdc_id"] for r in by_kind(rows, "observation")] == [810001]
    (rejected,) = by_kind(rows, "exception")
    assert rejected["source_row_id"] == "910002"
    assert rejected["reason"] == "NUTRIENT_DICTIONARY_MISMATCH"
    assert rejected["unit"] is None
    assert rejected["normalized"] is None
