"""Private source comparisons use synthetic documents and a disposable DC4 week."""

from dataclasses import replace
from decimal import Decimal
from hashlib import sha256

import pytest
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.tests.persistence import test_retained_lunch_readiness as lunch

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
    groups = {g.canonical_code: g for g in a.shared_membership_review()}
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
