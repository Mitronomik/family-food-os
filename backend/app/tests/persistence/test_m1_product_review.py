"""Private source comparisons use synthetic documents and a disposable DC4 week."""

import json
from dataclasses import replace
from decimal import Decimal
from hashlib import sha256

import pytest
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.tests.persistence import test_retained_lunch_readiness as lunch

from scripts import m1_batch_review as batch
from scripts import m1_product_review as review
from scripts import m1_supplier_fragments as fragments
from scripts.foodos_batch_declared_macros import audit

seed = lunch.seed


def _examples(packet):
    return {
        r["code"]: review.SpecificationCopy(
            r["row_id"],
            r["food_id"],
            r["lead"],
            r["form_to_check"],
            "Synthetic manufacturer",
            "example-1",
            ("example constituent",),
            b"test-only:" + r["code"].encode(),
            "CURRENT",
        )
        for r in packet["products"]
    }


def _check_sources(assessment, detail, path, monkeypatch):
    # Only for the diagnostic join. Real supplier fragments stay outside Git.
    live = audit(path)
    samples = {key: key.encode() for key in fragments.PINS}
    before = fragments.diagnose(assessment, detail, live, samples, samples)
    assert set(before["fragment_status"].values()) == {"MISMATCH"}
    assert before["meira_raw_iodine_ug"] is None
    assert all(r["observation"] is None for r in before["rows"])
    with monkeypatch.context() as context:
        context.setattr(
            fragments,
            "PINS",
            {k: (len(b), sha256(b).hexdigest()) for k, b in samples.items()},
        )
        joined = fragments.diagnose(assessment, detail, live, samples, dict(samples))
        assert not joined["may_assign"] and not joined["may_publish"]
        assert joined["review_status"] == "MANUFACTURER_SPECIFICATIONS_NOT_BOUND"
        assert joined["meira_raw_iodine_ug"] == "10"
        assert [x["fdc"] for x in joined["rows"]] == [
            "2646170",
            None,
            "170416",
            None,
            "173647",
        ]
        assert [x["fic_input_only"] for x in joined["rows"]] == [
            None,
            "1186",
            None,
            None,
            None,
        ]
        assert [x["observation"] for x in joined["rows"]] == [
            "FROZEN_SKINLESS_BREAST_DECLARED",
            "NAME_AND_NUTRIENTS_ONLY",
            "PARSLEY_GREENS_DECLARED",
            "SALT_POTASSIUM_IODIDE_E535",
            "CONDITIONED_ARTESIAN_NOT_TAP",
        ]
        for key in ("MEIRA_FAQ", "MEIRA_6414201631033"):
            partial = fragments.diagnose(
                assessment,
                detail,
                live,
                samples,
                {k: v for k, v in samples.items() if k != key},
            )
            assert partial["fragment_status"][key] == "MISSING"
            assert partial["meira_raw_iodine_ug"] is None
            assert partial["rows"][3]["observation"] == (
                "SALT_POTASSIUM_IODIDE_E535" if key == "MEIRA_FAQ" else None
            )
        wrong = dict(samples, ROSHAL_ONION=samples["ROSHAL_GREENS"])
        assert fragments.compare(wrong, wrong)["ROSHAL_ONION"] == "MISMATCH"
        assert fragments.compare(wrong, {})["ROSHAL_ONION"] == "MISMATCH"
        with pytest.raises(ValueError, match="UNEXPECTED_FRAGMENT"):
            fragments.compare(samples, {**samples, "unrelated": b"x"})
        recipe = live["recipes"][review.reference.CHICKEN]
        with context.context() as sub:
            sub.setitem(recipe, "version", 1)
            with pytest.raises(ValueError, match="CATALOGUE_MISMATCH"):
                fragments.diagnose(assessment, detail, live, samples, samples)
        with context.context() as sub:
            sub.setitem(recipe["inputs"][-1]["current"], "source_id", "unverified")
            with pytest.raises(ValueError, match="PROFILE_MISMATCH"):
                fragments.diagnose(assessment, detail, live, samples, samples)
        with context.context() as sub:
            sub.setitem(recipe["ingredient_inputs"][0], "food", "ONION_YELLOW")
            with pytest.raises(ValueError, match="CATALOGUE_MISMATCH"):
                fragments.diagnose(assessment, detail, live, samples, samples)
        with context.context() as sub:
            sub.setitem(recipe["inputs"][2], "food", "PARSLEY_ROOT_RAW")
            with pytest.raises(ValueError, match="INPUT_MISMATCH"):
                fragments.diagnose(assessment, detail, live, samples, samples)


def _check_exclusions(engine, service, ids, seed, a, detail, packet):
    first, second = seed.members
    # Exercise every unresolved use of each of the five direct identities.
    groups = {
        g.canonical_code: g for g in a.catalogue_baseline().shared_membership_review()
    }
    versions = set()
    direct_counts = {
        "CHICKEN_BREAST": 1,
        "ONION_BULB_FRESH": 18,
        "PARSLEY": 1,
        "SALT_IODIZED": 47,
        "WATER": 33,
    }
    for row, product in zip(detail.ingredients, packet["products"], strict=True):
        group = groups[product["code"]]
        affected = {version for version, _ in group.rows}
        assert len(affected) == product["queue_rows"]
        versions.update(affected)
        extra = service.assess(
            *ids,
            additional_exclusions_by_member={
                second: frozenset({row.food_ingredient_id})
            },
        )
        assert next(
            m for m in extra.attendees if m.member_id == first
        ).excluded_food_ids == {seed.beef}
        assert extra.selection.proposal is None
        direct = {
            c.recipe_version_id
            for c in a.candidates
            if any(
                i.food_ingredient_id == row.food_ingredient_id and not i.optional
                for i in c.ingredient_facts
            )
        }
        assert len(direct) == direct_counts[product["code"]]
        assert affected <= direct
        # The fixture has no additional nested matches for these identities.
        assert direct == {
            c.recipe_version_id
            for c in extra.candidates
            if second in c.excluded_members
        }
        assert direct.isdisjoint(
            c.recipe_version_id
            for c in extra.candidates
            if second in c.unresolved_members
        )
        assert affected.isdisjoint(
            v for g in extra.shared_membership_review() for v, _ in g.rows
        )
        with pytest.raises(ValueError, match="OUTSIDE_REVIEW_QUEUE"):
            review.report(extra, detail)

    assert len(versions) == 34
    # A plain-salt exclusion cannot resolve an unverified iodized mixture.
    plain = create_food_catalogue_service(engine).get_by_code("SALT").id
    iodized = groups["SALT_IODIZED"]
    assert plain != iodized.food_ingredient_id
    other = service.assess(
        *ids, additional_exclusions_by_member={second: frozenset({plain})}
    )
    assert other.selection.proposal is None
    assert next(
        m for m in other.attendees if m.member_id == second
    ).excluded_food_ids == {plain}
    # All selected canonical iodized forms contain the active plain salt.
    matches = {
        c.recipe_version_id for c in other.candidates if second in c.excluded_members
    }
    assert len(matches) == 47 and {v for v, _ in iodized.rows} <= matches
    assert {
        x.required_form
        for c in other.candidates
        for x in c.canonical_inputs
        if x.nested_food_ingredient_ids == {plain}
    } == {"SALT_AND_POTASSIUM_IODIDE_ONLY", "SALT_AND_POTASSIUM_IODATE_ONLY"}
    assert all(
        x.required_form
        == (
            "SALT_AND_POTASSIUM_IODIDE_ONLY"
            if c.source_recipe_id.startswith("ru-school2022:")
            else "SALT_AND_POTASSIUM_IODATE_ONLY"
        )
        for c in other.candidates
        for x in c.canonical_inputs
        if x.canonical_code == "SALT_IODIZED"
    )
    other = other.catalogue_baseline()
    assert iodized in other.shared_membership_review()
    held = {version for version, _ in iodized.rows}
    assert len(held) == 33 and detail.version.id in held
    assert held <= {
        c.recipe_version_id
        for c in other.candidates
        if not c.excluded_members and set(c.unresolved_members) == {first, second}
    }


def test_fragment_folder_is_bounded(tmp_path):
    k = "ROSHAL_ONION"
    n = fragments.PINS[k][0]
    f = tmp_path / (k + ".txt")
    f.write_bytes(b"x" * (n + 4))
    data = fragments.read_folder(tmp_path)
    assert len(data[k]) == n + 1
    assert fragments.compare(data, data)[k] == "MISMATCH"
    f.unlink()
    assert fragments.compare(fragments.read_folder(tmp_path), {})[k] == "MISSING"
    (tmp_path / "unexpected.txt").write_bytes(b"other")
    with pytest.raises(ValueError, match="UNEXPECTED_FRAGMENT"):
        fragments.read_folder(tmp_path)


def test_private_product_review_on_published_versions(seed, tmp_path, monkeypatch):
    path = tmp_path / "products.sqlite"
    with lunch.initial._fresh_db(path, seed) as engine:
        for publish in (
            lunch.publish_mr_prepared_minerals,
            lunch.publish_mr_prepared_portions,
            lunch.publish_school2022_prepared_portions,
        ):
            publish(lunch.DatabaseConfig(path=path))
        week = lunch._ordinary_week(engine, seed)
        event = next(
            e
            for e in week.events
            if e.local_date == lunch.initial.WEEK and e.role == lunch.MealRole.LUNCH
        )
        service = lunch.create_composite_lunch_service(engine)
        ids = seed.household, week.plan.id, event.id
        before = lunch.database_snapshot(path)
        a = service.assess(*ids)
        _, _, _, recipes, _ = lunch._services(engine)
        detail = recipes.get_latest_verified(
            recipes.get_by_code(review.reference.CHICKEN).id
        )
        _verify_form_limits(service, a, detail)
        raw = json.dumps(_batch_sample()).encode()
        assert batch.on_snapshot(a, detail, raw) == _inspect(_batch_sample())
        with pytest.raises(ValueError, match="PROCESS"):
            batch.on_snapshot(a, replace(detail, steps=detail.steps[:-1]), raw)
        _check_sources(a, detail, path, monkeypatch)
        packet = review.report(a, detail)
        assert not packet["may_assign"] and not packet["may_publish"]
        assert packet["related_versions_including_target"] == 34
        assert packet["related_rows_including_target"] == 70
        assert packet["other_queued_rows"] == 149
        assert [x["queue_rows"] for x in packet["products"]] == [1, 11, 1, 33, 24]
        assert [x["net_g"] for x in packet["products"]] == [
            "115.2",
            "3.2",
            "3.2",
            "0.4",
            "288",
        ]
        assert (
            review.report(replace(a, candidates=a.candidates[::-1]), detail) == packet
        )
        assert a.selection.proposal is None
        _check_exclusions(engine, service, ids, seed, a, detail, packet)

        copies = _examples(packet)

        def compare(new, previous=packet):
            return review.compare_copies(a, detail, previous, copies, new)

        assert compare(_examples(packet)) == {
            k: sha256(x.document).hexdigest() for k, x in copies.items()
        }
        with pytest.raises(ValueError, match="REPEAT_REVIEW"):
            compare(copies, dict(packet, process_sha256="changed"))
        with pytest.raises(ValueError, match="INCOMPLETE_SET"):
            compare({k: v for k, v in copies.items() if k != "WATER"})
        for change, reason in [
            ({"status": "REVOKED"}, "SOURCE_NOT_CURRENT"),
            ({"status": "CONFLICT"}, "SOURCE_NOT_CURRENT"),
            ({"status": "UNKNOWN"}, "SOURCE_NOT_CURRENT"),
            ({"document": b""}, "MISSING_EVIDENCE"),
            ({"declared_inputs": ()}, "MISSING_EVIDENCE"),
            ({"revision": "other"}, "SOURCE_CONFLICT"),
            ({"manufacturer": "other"}, "SOURCE_CONFLICT"),
            ({"document": b"changed"}, "SOURCE_CONFLICT"),
            ({"declared_inputs": ("new additive",)}, "SOURCE_CONFLICT"),
            ({"row_id": copies["WATER"].row_id}, "WRONG_PRODUCT"),
            ({"form": "IODATE"}, "WRONG_PRODUCT"),
        ]:
            with pytest.raises(ValueError, match=reason):
                compare(
                    {
                        **copies,
                        "SALT_IODIZED": replace(copies["SALT_IODIZED"], **change),
                    }
                )

        with pytest.raises(ValueError, match="PROCESS"):
            review.report(a, replace(detail, steps=detail.steps[:-1]))
        ing, *rest = detail.ingredients
        for row in (
            replace(ing, quantity=Decimal("115.3")),
            replace(ing, optional=True),
            replace(ing, food_ingredient_id=rest[0].food_ingredient_id),
        ):
            with pytest.raises(ValueError, match="INPUT_OR_BINDING"):
                review.report(a, replace(detail, ingredients=(row, *rest)))
        for v in (
            replace(detail.version, version_number=1),
            replace(detail.version, source_document_sha256="c" * 64),
        ):
            with pytest.raises(ValueError, match="VERSION_OR_SOURCE"):
                review.report(a, replace(detail, version=v))
        assert service.assess(*ids) == a
        assert lunch.database_snapshot(path) == before


def test_reused_broth_not_added_twice_and_split_independent_of_meat():
    # Artificial arithmetic control. Not a real yield or an adult serving.
    measurements = {
        name: Decimal(0)
        for step in review.STAGES.values()
        for side in step
        for name in side
    }
    measurements.update(
        net_inputs=Decimal(40),
        portioned_meat=Decimal(15),
        broth=Decimal(24),
        first_removed=Decimal(1),
        broth_reused=Decimal(12),
        broth_set_aside=Decimal(12),
        cooked_meat=Decimal(14),
        final_broth=Decimal(13),
        meat_1=Decimal(5),
        meat_2=Decimal(8),
        meat_left=Decimal(1),
        broth_1=Decimal(2),
        broth_2=Decimal(3),
        broth_left=Decimal(8),
    )
    assert review.balance_g(measurements) == dict.fromkeys(review.STAGES, 0)
    measurements.pop("broth_reused")
    measurements["meat_2"] = Decimal("8.5")
    measurements["broth_left"] = None
    assert review.balance_g(measurements) == {
        "first_cook": 0,
        "broth_transfer": None,
        "second_cook": None,
        "meat_split": Decimal("-0.5"),
        "broth_split": None,
    }
    assert set(review.balance_g({}).values()) == {None}
    for bad in (-1, True, 1.2, Decimal(-1), Decimal("Infinity"), Decimal("NaN")):
        with pytest.raises(ValueError, match="GRAMS"):
            review.balance_g({"meat_left": bad})
    with pytest.raises(ValueError, match="UNKNOWN_MEASUREMENT"):
        review.balance_g({"meat_left_kg": Decimal(0)})


def _batch_sample():
    # Synthetic arithmetic only. No human data or reference portion assumptions.
    return {
        "schema": "M1_BATCH_1",
        "source": "ru-school2022:recipe:54-21м",
        "version": 2,
        "edition": batch.EDITION,
        "process": batch.PROCESS,
        "unit": "g",
        "inputs": {
            code: {"gross": "9", "net": "8", "removed": "1"} for code in review.LEADS
        },
        "stages": {
            "net_inputs": "40",
            "portioned_meat": "15",
            "broth": "24",
            "first_removed": "1",
            "broth_reused": "12",
            "broth_set_aside": "12",
            "cooked_meat": "14",
            "final_broth": "13",
            "second_removed": "0",
            "meat_1": "5",
            "meat_2": "7",
            "meat_left": "1",
            "meat_removed": "1",
            "broth_1": "2",
            "broth_2": "3",
            "broth_left": "8",
            "broth_removed": "0",
        },
        "targets": {"meat_1": "5", "meat_2": "7"},
        "extra_inputs": "NO",
        "may_assign": False,
    }


def _inspect(data):
    return batch.inspect_batch(json.dumps(data).encode())


def test_independent_portions_and_batch_deltas():
    data = _batch_sample()
    report = _inspect(data)
    assert report["preparation_delta"] == dict.fromkeys(review.LEADS, "0")
    assert report["total_net"] == "40" and report["charge_delta"] == "0"
    assert report["stage_delta"] == dict.fromkeys(review.STAGES, "0")
    assert report["meat_given_minus_target"] == {"meat_1": "0", "meat_2": "0"}
    assert report["meat_after_removals_minus_targets"] == "1"
    assert report["zero_required"] == []
    assert not report["may_assign"] and not report["may_publish"]
    data["targets"].update(meat_1="7", meat_2="5")
    swapped = _inspect(data)
    assert swapped["meat_given_minus_target"] == {"meat_1": "-2", "meat_2": "2"}
    assert swapped["meat_after_removals_minus_targets"] == "1"
    data["extra_inputs"] = "YES"
    data["inputs"]["PARSLEY"]["net"] = "8.000001"
    data["stages"].update(broth_reused=None, meat_removed="3")
    result = _inspect(data)
    assert result["preparation_delta"]["PARSLEY"] == "-0.000001"
    assert result["charge_delta"] == "0.000001"
    assert result["meat_after_removals_minus_targets"] == "-1"
    assert result["stage_delta"] == {
        "first_cook": "0",
        "broth_transfer": None,
        "second_cook": None,
        "meat_split": "-2",
        "broth_split": "0",
    }
    assert result["extra_inputs"] == "YES" and result["composition_review_required"]
    assert not result["may_assign"] and not result["may_publish"]
    data["targets"].update(meat_1=None, meat_2="0")
    data["inputs"]["WATER"]["net"] = None
    result = _inspect(data)
    assert result["zero_required"] == ["target_meat_2"]
    assert result["meat_given_minus_target"] == {"meat_1": None, "meat_2": "7"}
    assert (
        result["total_net"]
        is result["charge_delta"]
        is result["meat_after_removals_minus_targets"]
        is None
    )
    assert result["stage_delta"]["first_cook"] == "0"


def test_reject_foreign_scope_invalid_mass_and_duplicate_keys():
    data = _batch_sample()
    for change in (
        {"source": "other"},
        {"version": 1},
        {"version": 2.0},
        {"unit": "kg"},
        {"edition": "other"},
        {"process": "other"},
        {"extra_inputs": "maybe"},
        {"may_assign": True},
        {"may_assign": 0},
        {"notes": "private"},
        {"stages": {}},
        {"targets": {"meat_1": "5"}},
    ):
        with pytest.raises(ValueError):
            _inspect({**data, **change})
    for value in (
        True,
        1,
        1.5,
        "-1",
        "1.0000001",
        "NaN",
        "1e10",
        "1,0",
        " 1",
        "1000000000",
        "",
    ):
        with pytest.raises(ValueError, match="GRAMS"):
            _inspect({**data, "targets": {"meat_1": value, "meat_2": None}})
    data["inputs"]["SALT"] = data["inputs"].pop("SALT_IODIZED")
    with pytest.raises(ValueError, match="BATCH_FIELDS"):
        _inspect(data)
    with pytest.raises(ValueError, match="DUPLICATE_FIELD"):
        batch.inspect_batch(b'{"inputs":{"net":"1","net":"2"}}')
    for raw in (b"{}", b"[" * 2000, b"0" * (batch.MAX_BYTES + 1), b"\xff"):
        with pytest.raises(ValueError):
            batch.inspect_batch(raw)


def _verify_form_limits(service, assessment, detail):
    from types import SimpleNamespace
    from uuid import uuid4

    from app.services.canonical_lunch_inputs import requirements, reviewed_salt
    from app.services.recipe_fic_inputs import PreparedRecipeReader

    c = next(
        c for c in assessment.candidates if c.recipe_version_id == detail.version.id
    )
    assert not c.excluded_members and not c.unresolved_members
    assert len(c.canonical_inputs) == 5
    assert all(not x.membership_complete for x in c.ingredient_facts)
    assert not c.open_membership_rows
    with service._read() as scope:
        foods = scope.food_ingredients
        plain = foods.get_by_code("SALT")
        active = foods.list_active(limit=228)
        assert reviewed_salt(foods) == plain.id
        for items, lookup in (
            (active, None),
            (active, replace(plain, is_active=False)),
            (
                active
                + [replace(plain, id=uuid4(), canonical_code="POTASSIUM_IODIDE")],
                plain,
            ),
            ([item for item in active if item != plain], plain),
        ):
            altered = SimpleNamespace(
                list_active=lambda *, limit, items=items: items,
                get_by_code=lambda code, lookup=lookup: lookup,
            )
            assert reviewed_salt(altered) is None
        portion = c.declared_portion
        facts = c.ingredient_facts

        def check(proof=portion, rows=facts, salt=plain.id, source=scope):
            return requirements(source, detail, proof, rows, lambda: salt)

        assert check() == c.canonical_inputs
        assert {x.canonical_code for x in check(salt=None)} == {
            "CHICKEN_BREAST",
            "ONION_BULB_FRESH",
            "PARSLEY",
            "WATER",
        }
        for pin in (
            None,
            replace(portion, package_sha="changed"),
            replace(portion, edition="changed"),
            replace(portion, version_number=1),
            replace(portion, recipe_version_id=uuid4()),
        ):
            assert not check(pin)
        first, *rest = facts
        for bad in (
            replace(first, recipe_ingredient_id=uuid4()),
            replace(first, food_ingredient_id=uuid4()),
            replace(first, optional=True),
            replace(first, quantity=Decimal("115.3")),
            replace(first, unit="ml"),
            replace(first, is_active=False),
        ):
            assert not check(rows=(bad, *rest))
        assert not check(rows=facts[::-1])
        assert (
            len(
                check(
                    rows=(
                        replace(
                            first, nested_food_ingredient_ids=frozenset({plain.id})
                        ),
                        *rest,
                    )
                )
            )
            == 4
        )
        bound = SimpleNamespace(
            food_ingredients=foods, bindings=SimpleNamespace(get=lambda key: object())
        )
        assert not check(source=bound)
        reader = PreparedRecipeReader(service._nutrition)
        assert reader.in_scope(scope, detail).declared == portion
        for changed in (
            replace(detail, steps=detail.steps[:-1]),
            replace(
                detail,
                ingredients=(
                    replace(detail.ingredients[0], quantity=Decimal("115.3")),
                    *detail.ingredients[1:],
                ),
            ),
        ):
            assert reader.in_scope(scope, changed).declared is None
