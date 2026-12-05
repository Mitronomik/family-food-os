"""Public synthetic vocabulary through the exact two-source classification path."""

import json
from dataclasses import replace
from hashlib import sha256
from types import MappingProxyType
from zipfile import ZipFile

import pytest
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.tests.test_foodos_batch_identity import add_card, database  # noqa: F401
from app.tests.test_foodos_batch_operator import artifact, record  # noqa: F401
from app.tests.test_foodos_v7_publication import catalogue, seed  # noqa: F401

from scripts import foodos_batch_identity as identity
from scripts.foodos_batch_pairs import NdbPairResolver
from scripts.foodos_batch_science_sources import PrimaryTaxonomySubject
from scripts.foodos_v7_catalog import food_records
from scripts.foodos_v7_observations import _RELEASES
from scripts.publish_foodos_catalogue import process_catalogue
from scripts.verify_foodos_catalogue import check_history


@pytest.fixture
def pair_fixture(database, record, tmp_path, monkeypatch):  # noqa: F811
    original, _ = record
    path = tmp_path / "vocabulary.zip"
    head, ru, ndb = "testleaf", "Пробный овощ", "78007"
    with ZipFile(path, "w") as archive:
        archive.writestr("FoodOS_v7/classifier/heads.txt", f"{head}|{ru}\n")
        archive.writestr(
            "FoodOS_v7/classifier/qualifiers.txt",
            "frozen|замороженный\nunprepared|без приготовления\n",
        )
        archive.writestr(
            "FoodOS_v7/classifier/vegetables_names.tsv",
            f"900201\t{ru}, сырой\n900202\t{ru}, сырой\n900203\t{ru}, замороженный, без приготовления\n",
        )
    data = path.read_bytes()
    monkeypatch.setattr(
        identity,
        "FOODOS_V7",
        replace(
            identity.FOODOS_V7, zip_size=len(data), zip_sha256=sha256(data).hexdigest()
        ),
    )
    science = []
    prefix = "http://purl.obolibrary.org/obo/"
    for index, (release_id, release) in enumerate(_RELEASES.items(), start=1):
        fdc = 900200 + index
        fi = f"FI_PAIR_{index}"
        p = add_card(database, fi, fdc, ru + ", сырой", head + ", raw", ndb, group="11")
        p["data_type"] = release[0]
        database.execute(
            """UPDATE card SET data_type=?, release_id=?, family_method='source_head',family_key='lab-group',family_evidence_en=? WHERE fdc_id=?""",
            (release[0], release_id, head, fdc),
        )
        database.execute(
            "INSERT INTO v7_item_facet(item_id,axis,code) VALUES(?,'thermal','raw')",
            (fi,),
        )
        card = next(
            r
            for r in food_records(database)
            if r["kind"] == "food" and r["fdc_id"] == fdc
        )
        science.append(
            {
                **original,
                "card": card,
                "food": p,
                "ndb": ndb,
                # Independently supplied complete primary subtype membership,
                # including both source classes for this NDB group.
                "primary_ndb_members": {
                    ("Foundation", "900201"),
                    ("SR Legacy", "900202"),
                },
                "edition": release[2],
                "release_sha256": release[4],
                "source_data_type": release[1],
                "item_attributes": {
                    "FoodOn Ontology ID For FDC Item": {prefix + "FOODON_00000123"},
                    "FoodOn Ontology Name For FDC Item": {"testleaf head (raw)"},
                    "NCBI Taxon": {prefix + "NCBITaxon_43210"},
                    "NCBI Taxon Parent": {prefix + "NCBITaxon_35493"},
                    "Ontology Name For Source": {"plant food product"},
                }
                if release[1] == "Foundation"
                else {},
            }
        )

    primary = science[0]
    subject = PrimaryTaxonomySubject.from_record(
        primary["food"], primary["item_attributes"]
    )
    primary["primary_taxonomy"] = MappingProxyType(
        {str(primary["card"]["fdc_id"]): subject}
    )

    def resolve():
        ids = identity.CatalogueIdentities(database, path)
        return NdbPairResolver(database, ids)

    return science, resolve


def test_new_pair_recovers_two_explicit_sources_from_frozen_ledger(pair_fixture):
    rows, make = pair_fixture
    resolver = make()
    for r in reversed(rows):
        assert resolver.capture(r)
    (unit,) = resolver.decisions()
    assert unit.reason is None and len(unit.bundles) == 2
    assert {b.ingredient.canonical_code for b in unit.bundles} == {"TESTLEAF_RAW"}
    assert [b.profile.source_data_type for b in unit.bundles] == [
        "Foundation",
        "SR Legacy",
    ]
    for b in unit.bundles:
        assert all(
            r["proven_pair"] == unit.proof
            for r in json.loads(b.vector.observations_json)
        )
        frozen = resolver.verified_pair(int(b.profile.source_id))
        assert frozen == unit.proof
        frozen["members"].clear()
        assert len(resolver.verified_pair(int(b.profile.source_id))["members"]) == 2
    key = unit.proof["semantic_key"]
    assert resolver.possible_name_match(key, "Соль и пробный овощ")
    # Canonical, complete expressions may authorize the form. Unknown alias on
    # the receiver is a conflict regardless of whether it contains its name.
    assert resolver.conflicting_name_on_owner(key, "Другой салат")
    assert resolver.conflicting_name_on_owner(key, "Пробный овощ после варки")
    assert not resolver.conflicting_name_on_owner(key, "Пробный овощ, сырой")


def test_held_vector_referenced_without_writing_or_borrowing_it(pair_fixture):
    rows, make = pair_fixture
    resolver = make()
    rows[1] = {**rows[1], "mass_state": None}
    result = process_catalogue(rows, resolver.identities, pair_resolver=resolver)
    assert result["counts"]["cards"] == 2
    assert result["counts"]["candidate_profiles"] == 1
    assert result["ndb_pair_outcomes"] == {"CANDIDATE": 1}
    assert result["profile_exceptions"] == {"UNPROVEN_ATOMIC_MASS_STATE": 1}
    proof = resolver.verified_pair(rows[0]["card"]["fdc_id"])
    assert [m["profile_status"] for m in proof["members"]] == [
        "ELIGIBLE",
        "UNPROVEN_ATOMIC_MASS_STATE",
    ]


@pytest.mark.parametrize(
    "violation,reason",
    [
        ("source", "NDB_PAIR_SOURCE_OR_FORM_UNPROVEN"),
        ("secondary spelling", "NDB_PAIR_FORM_CONFLICT"),
        ("broad taxon", "NDB_PAIR_ITEM_UNPROVEN"),
        ("competing item", "NDB_PAIR_ITEM_UNPROVEN"),
        ("unparsed qualifier", "NDB_PAIR_CLASS_UNSUPPORTED"),
        ("third source", "NDB_PAIR_MULTIPLE_OR_MISSING_SOURCE"),
        ("missing membership", "NDB_PAIR_MULTIPLE_OR_MISSING_SOURCE"),
        ("one missing membership", "NDB_PAIR_MULTIPLE_OR_MISSING_SOURCE"),
        ("empty membership", "NDB_PAIR_MULTIPLE_OR_MISSING_SOURCE"),
        ("only own primary source", "NDB_PAIR_MULTIPLE_OR_MISSING_SOURCE"),
        ("hidden primary", "NDB_PAIR_MULTIPLE_OR_MISSING_SOURCE"),
        ("alias", "NDB_PAIR_ALIAS_UNPROVEN"),
        ("foreign alias", "NDB_PAIR_POSSIBLE_THIRD_OWNER"),
    ],
)
def test_bad_proof_holds_only_this_pair(pair_fixture, database, violation, reason):  # noqa: F811
    rows, make = pair_fixture
    if violation == "source":
        rows[0]["source_issue"] = "PRIMARY_FOOD_IDENTITY_CONFLICT"
    elif violation == "secondary spelling":
        rows[1]["food"]["food_category_id"] = "9"
    elif violation == "broad taxon":
        rows[0]["item_attributes"]["NCBI Taxon"] = rows[0]["item_attributes"][
            "NCBI Taxon Parent"
        ]
    elif violation == "competing item":
        rows[0]["item_attributes"]["FoodOn Ontology ID For FDC Item"].add(
            "http://purl.obolibrary.org/obo/FOODON_00000321"
        )
    elif violation == "unparsed qualifier":
        for r in rows:
            r["food"]["description"] = r["card"]["description_en"] = (
                "testleaf, canned, raw"
            )
    elif violation == "missing membership":
        for row in rows:
            del row["primary_ndb_members"]
    elif violation == "one missing membership":
        del rows[1]["primary_ndb_members"]
    elif violation == "empty membership":
        for row in rows:
            row["primary_ndb_members"] = set()
    elif violation == "only own primary source":
        for row in rows:
            row["primary_ndb_members"] = {
                (row["source_data_type"], str(row["card"]["fdc_id"]))
            }
    elif violation == "hidden primary":
        rows[0]["primary_ndb_members"] = {
            ("Foundation", str(rows[0]["card"]["fdc_id"])),
            ("SR Legacy", str(rows[1]["card"]["fdc_id"])),
            ("SR Legacy", "910101"),
        }
    elif violation == "third source":
        add_card(
            database, "new-third", 900204, "Тестовый лист", "test, raw", rows[0]["ndb"]
        )
    elif violation == "alias":
        database.execute(
            "INSERT INTO v7_search_term(item_id,kind,term) VALUES('FI_PAIR_2','alias_ru','Пробный овощ варёный')"
        )
    else:
        add_card(database, "new-third", 900204, "Тестовый лист", "test, raw", "79123")
        database.execute(
            "INSERT INTO v7_search_term(item_id,kind,term) VALUES('new-third','alias_ru','Пробный овощ')"
        )
    resolver = make()
    for row in rows:
        resolver.capture(row)
    (result,) = resolver.decisions()
    assert result.reason == reason and not result.bundles
    assert resolver.verified_pair(rows[0]["card"]["fdc_id"]) is None


def test_two_fresh_receipts_for_one_new_owner_verify_and_replay(
    pair_fixture,
    catalogue,  # noqa: F811
    seed,  # noqa: F811
):
    rows, make = pair_fixture

    def run(data):
        resolver = make()
        writer = create_sqlite_engine(catalogue)
        reader = create_sqlite_engine(catalogue)
        try:
            return process_catalogue(
                data,
                resolver.identities,
                writer=writer,
                reader=reader,
                pair_resolver=resolver,
            )
        finally:
            writer.dispose()
            reader.dispose()

    first = run(rows)
    assert first["ndb_pair_outcomes"] == {"ACCEPTED": 1}
    assert first["counts"]["new_ingredients"] == 1
    assert first["counts"]["new_profiles"] == 2
    second = run(reversed(rows))
    checked = check_history(seed, catalogue.path, first, second)
    assert checked["replayed_receipts"] == 2
    assert {r["ingredient_id"] for r in first["receipts"]} == {
        second["receipts"][0]["ingredient_id"]
    }


@pytest.mark.parametrize(
    "qualifier,expect",
    [("frozen", None), ("frozen not confirmed", "NDB_PAIR_POSSIBLE_THIRD_OWNER")],
)
def test_raw_peer_requires_affirmative_complete_processed_form(
    pair_fixture,
    database,  # noqa: F811
    qualifier,
    expect,
):
    rows, make = pair_fixture
    fdc = 900203
    p = add_card(
        database,
        "FI_FROZEN",
        fdc,
        "Пробный овощ, замороженный, без приготовления",
        f"testleaf, {qualifier}, unprepared",
        "89103",
        state="unprepared",
        group="11",
    )
    database.execute("update card set family_key='lab-group' where fdc_id=?", (fdc,))
    database.executemany(
        "insert into v7_item_facet(item_id,axis,code) values('FI_FROZEN',?,?)",
        [("preservation", "frozen"), ("preparation", "unprepared")],
    )
    card = next(
        r for r in food_records(database) if r["kind"] == "food" and r["fdc_id"] == fdc
    )
    other = {**rows[1], "item_attributes": {}, "ndb": "89103", "card": card, "food": p}
    del other["primary_ndb_members"]  # This distinct NDB has only one source.
    resolver = make()
    for r in (*rows, other):
        resolver.capture(r)
    (unit,) = resolver.decisions()
    assert unit.reason == expect


@pytest.mark.parametrize(
    "replacement", ["NCBITaxon_8023", "NCBITaxon_178616", "NCBITaxon_987654321"]
)
def test_taxon_substitution_against_the_fdc_pin(pair_fixture, replacement):
    rows, make = pair_fixture
    rows[0]["item_attributes"]["NCBI Taxon"] = {
        "http://purl.obolibrary.org/obo/" + replacement
    }
    resolver = make()
    for r in rows:
        resolver.capture(r)
    (decision,) = resolver.decisions()
    assert decision.reason == "NDB_PAIR_TAXON_UNPROVEN" and not decision.bundles


@pytest.mark.parametrize(
    "conflict",
    [
        "missing index",
        "wrong fdc",
        "other parent",
        "other group",
        "fish role",
        "name",
        "foodon role",
        "unstaged item owner",
        "parent taxon",
        "mixed taxa",
    ],
)
def test_contradiction_in_full_primary_index_holds_even_for_unstaged_peer(
    pair_fixture, conflict
):
    rows, make = pair_fixture
    candidate = rows[0]
    fdc = candidate["food"]["fdc_id"]
    subject = candidate["primary_taxonomy"][fdc]
    distinct = replace(
        subject,
        description="Another crop, raw",
        item_ids=frozenset({"different item"}),
        item_names=frozenset({"another crop (raw)"}),
    )
    other = {"http://purl.obolibrary.org/obo/NCBITaxon_8023"}
    if conflict == "missing index":
        del candidate["primary_taxonomy"]
    elif conflict == "wrong fdc":
        candidate["primary_taxonomy"] = MappingProxyType({"900222": subject})
    else:
        peer = {
            "other parent": replace(distinct, parents=frozenset(other)),
            "other group": replace(distinct, category="9"),
            "fish role": replace(
                distinct, source_classes=frozenset({"fish food product"})
            ),
            "name": replace(
                distinct, description=subject.description.upper(), taxa=frozenset(other)
            ),
            "foodon role": replace(
                distinct, item_names=subject.item_names, taxa=frozenset(other)
            ),
            "unstaged item owner": replace(distinct, item_ids=subject.item_ids),
            "parent taxon": replace(
                distinct, parents=subject.taxa, taxa=frozenset(other)
            ),
            "mixed taxa": replace(distinct, taxa=subject.taxa.union(other)),
        }[conflict]
        # The peer need not have been staged or captured as a FoodOS row.
        candidate["primary_taxonomy"] = MappingProxyType({fdc: subject, "900222": peer})
    resolver = make()
    for r in rows:
        resolver.capture(r)
    (decision,) = resolver.decisions()
    assert decision.reason == "NDB_PAIR_TAXON_UNPROVEN" and not decision.bundles


def test_related_distinct_primary_items_can_share_species(pair_fixture):
    rows, make = pair_fixture
    primary = rows[0]
    fdc = primary["food"]["fdc_id"]
    subject = primary["primary_taxonomy"][fdc]
    peer = replace(
        subject,
        description="Another edible part, raw",
        item_ids=frozenset({"http://purl.obolibrary.org/obo/FOODON_00000456"}),
        item_names=frozenset({"another plant part (raw)"}),
    )
    primary["primary_taxonomy"] = MappingProxyType({fdc: subject, "900222": peer})
    resolver = make()
    for row in rows:
        resolver.capture(row)
    (unit,) = resolver.decisions()
    assert unit.reason is None and len(unit.bundles) == 2
