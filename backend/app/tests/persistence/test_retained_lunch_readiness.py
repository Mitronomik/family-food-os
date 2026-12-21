"""Inactive publication must not change a real two-recipient lunch assessment."""

from collections import Counter
from dataclasses import replace

from app.db.config import DatabaseConfig
from app.domain.composite_lunch_selection import LunchSelectionStatus
from app.domain.meal_patterns import MealRole
from app.domain.planner import PlannerSuccess
from app.persistence.sqlalchemy_core.composite_lunch_read import (
    create_composite_lunch_service,
)
from app.persistence.sqlalchemy_core.reference_methodology_composition import (
    create_reference_methodology_service,
)
from app.seed.mr_prepared_minerals import publish_mr_prepared_minerals
from app.seed.mr_prepared_portions import publish_mr_prepared_portions
from app.seed.school2022_corpus_prepared import publish_corpus
from app.seed.school2022_prepared_portions import publish_school2022_prepared_portions
from app.services.meal_plans import MealEventDraft
from app.services.planner import (
    AuthoritativeGenerationRequest,
    GenerationMemberConstraints,
)
from app.tests.persistence import test_initial_week_generation as initial

from scripts.audit_dc4_corpus_readiness_rerun import _services
from scripts.core_integration_recovery import database_snapshot

seed = initial.seed


def _ordinary_week(engine, seed):
    # Reuse the two adults, DC4 and their stored preferences only. No test
    # authority, synthetic composition claims or offered portions are supplied.
    planner, plans, homes, _, _ = _services(engine)
    household = seed.household
    result, source = planner.generate_authoritative(
        AuthoritativeGenerationRequest(
            household,
            initial.WEEK,
            tuple(GenerationMemberConstraints(m) for m in seed.members),
        )
    )
    assert isinstance(result, PlannerSuccess) and source is not None
    # Keep every original event and Serving. Pin accepted reference methods so
    # missing personal targets cannot mask the actual qualification gaps.
    methods = create_reference_methodology_service(engine)
    return plans.create_plan_revision(
        household_id=household,
        week_start=initial.WEEK,
        member_selection_ids={
            p.member_id: p.selection_id for p in source.member_selections
        },
        reference_methodology_selection_ids={
            m: methods.get_current_selection(household, m).id for m in seed.members
        },
        expected_member_exclusions={
            m: homes.list_member_excluded_food_ids(household, m) for m in seed.members
        },
        events=[
            MealEventDraft(
                e.local_date,
                e.position,
                e.role,
                e.source_kind,
                {
                    s.member_id: s.portion_servings
                    for s in source.servings
                    if s.event_id == e.id
                },
                e.recipe_version_id,
                e.source_reference,
            )
            for e in source.events
        ],
        status=source.plan.status,
        config_version=source.plan.config_version,
    )


def test_inactive_school_publications_do_not_qualify_a_shared_lunch(seed, tmp_path):
    path = tmp_path / "lunch.sqlite"
    with initial._fresh_db(path, seed) as engine:
        week = _ordinary_week(engine, seed)
        lunch = next(
            e
            for e in week.events
            if e.local_date == initial.WEEK and e.role is MealRole.LUNCH
        )

        def assess():
            snapshot = database_snapshot(path)
            assessment = create_composite_lunch_service(engine).assess(
                seed.household, week.plan.id, lunch.id
            )
            assert database_snapshot(path) == snapshot
            return assessment

        before = assess()
        first, second = seed.members
        assert {
            a.member_id: a.persisted_excluded_food_ids for a in before.attendees
        } == {first: {seed.beef}, second: set()}
        assert all(
            not a.limitations
            and a.target_kcal is not None
            and a.target_kcal > 0
            and a.excluded_food_ids == a.persisted_excluded_food_ids
            for a in before.attendees
        )
        assert len({a.target_kcal for a in before.attendees}) == 2
        assert {
            c.source_recipe_id
            for c in before.candidates
            if not c.excluded_members and not c.unresolved_members
        } == {"303_VARIANT_III", "APPENDIX_5_CARD_1.16"}
        candidates = before.catalogue_baseline().candidates
        assert len({c.recipe_version_id for c in candidates}) == len(candidates) == 51
        assert Counter(
            (c.excluded_members, c.unresolved_members) for c in candidates
        ) == {((first,), ()): 14, ((), (first,)): 36, ((), ()): 1}
        assert [
            c.canonical_code
            for c in candidates
            if not c.excluded_members and not c.unresolved_members
        ] == ["BOILED_CHICKEN_MAIN_PRODUCT"]
        selection = before.selection
        assert selection.status is LunchSelectionStatus.MISSING_EVIDENCE
        assert {
            "NO_QUALIFIED_STRUCTURE",
            "COURSE_APPLICABILITY_UNKNOWN",
            "MEMBER_PORTION_UNKNOWN",
            "BATCH_SCALE_UNKNOWN",
            "COMBINATION_APPLICABILITY_UNKNOWN",
        } == set(selection.reasons)
        assert selection.proposal is None and not selection.standalone_servings
        assert selection.standalone_recipe_version_id is None

        publications = publish_corpus(DatabaseConfig(path=path))
        assert {r.recipe_code for r in publications} == {
            "SCHOOL2022_54_11G_MASHED_POTATO",
            "SCHOOL2022_54_13Z_BOILED_BEET_SALAD",
            "SCHOOL2022_54_22G_BOILED_BULGUR",
            "SCHOOL2022_54_8G_STEWED_CABBAGE",
        }
        assert [r.status for r in publications] == ["FRESH"] * 4
        assert (
            len({r.version_id for r in publications if r.version_id is not None}) == 4
        )
        engine.dispose()
        _, _, _, recipes, _ = _services(engine)
        for receipt in publications:
            recipe = recipes.get_by_code(receipt.recipe_code)
            assert not recipe.is_active
            assert (
                recipes.get_latest_verified(recipe.id).version.id == receipt.version_id
            )
        after = assess()
        assert {r.version_id for r in publications}.isdisjoint(
            c.recipe_version_id for c in after.candidates
        )
        assert after == before


def test_shared_lunch_membership_review_after_portion_publications(seed, tmp_path):
    path = tmp_path / "membership.sqlite"
    with initial._fresh_db(path, seed) as engine:
        for publish in (
            publish_mr_prepared_minerals,
            publish_mr_prepared_portions,
            publish_school2022_prepared_portions,
        ):
            publish(DatabaseConfig(path=path))
        week = _ordinary_week(engine, seed)
        lunch = next(
            e
            for e in week.events
            if e.local_date == initial.WEEK and e.role is MealRole.LUNCH
        )
        service = create_composite_lunch_service(engine)
        ids = seed.household, week.plan.id, lunch.id
        before = database_snapshot(path)
        actual = service.assess(*ids)
        first, second = seed.members
        a = actual.catalogue_baseline()
        _verify_canonical_batch(actual, a, first)

        assert len(a.candidates) == 51
        assert sum(len(c.ingredient_facts) for c in a.candidates) == 312
        assert sum(first in c.excluded_members for c in a.candidates) == 14
        waiting = {
            c.recipe_version_id: c
            for c in a.candidates
            if c.unresolved_members == (first,) and not c.excluded_members
        }
        assert len(waiting) == 36
        groups = a.shared_membership_review()
        assert (
            groups
            == replace(a, candidates=a.candidates[::-1]).shared_membership_review()
        )
        assert len(groups) == 49
        assert [(g.canonical_code, g.version_count) for g in groups[:3]] == [
            ("SALT_IODIZED", 33),
            ("BUTTER_PEASANT_72_5_UNSALTED", 24),
            ("WATER", 24),
        ]
        expected = {
            (vid, row.recipe_ingredient_id, row.food_ingredient_id, row.canonical_code)
            for vid, candidate in waiting.items()
            for row in candidate.ingredient_facts
        }
        assert len(expected) == sum(len(g.rows) for g in groups) == 219
        assert expected == {
            (vid, rid, g.food_ingredient_id, g.canonical_code)
            for g in groups
            for vid, rid in g.rows
        }
        assert all(g.food_ingredient_id != seed.beef for g in groups)
        assert a.selection.proposal is None
        assert (
            service.assess(*ids, additional_exclusions_by_member={first: frozenset()})
            == actual
        )
        salt = groups[0]
        extra = service.assess(
            *ids,
            additional_exclusions_by_member={
                second: frozenset({salt.food_ingredient_id})
            },
        )
        assert all(
            second in c.excluded_members
            for c in extra.candidates
            if c.recipe_version_id in {v for v, _ in salt.rows}
        )
        extra = extra.catalogue_baseline()
        assert {
            c.recipe_version_id
            for c in extra.candidates
            if second in c.excluded_members and first in c.unresolved_members
        } == {v for v, _ in salt.rows}
        assert {
            v for group in extra.shared_membership_review() for v, _ in group.rows
        } == set(waiting) - {v for v, _ in salt.rows}
        assert extra.selection.proposal is None
        assert database_snapshot(path) == before

        # A partial root, two uses in one recipe, and a shared nested id must
        # not be counted as three independently affected versions.
        candidate = next(c for c in waiting.values() if len(c.ingredient_facts) >= 3)
        row, other, *rest = candidate.ingredient_facts
        incomplete = replace(
            row, nested_food_ingredient_ids=frozenset({other.food_ingredient_id})
        )
        repeated = replace(incomplete, recipe_ingredient_id=other.recipe_ingredient_id)

        def review(*rows):
            return replace(
                a, candidates=(replace(candidate, ingredient_facts=rows),)
            ).shared_membership_review()

        (group,) = review(
            incomplete, repeated, replace(rest[0], membership_complete=True)
        )
        assert group.version_count == 1 and len(group.rows) == 2
        assert group.food_ingredient_id == row.food_ingredient_id
        assert not review(incomplete, replace(other, optional=True))
        assert not review()


def _verify_canonical_batch(actual, baseline, first):
    assert actual.selection == baseline.selection
    assert actual.selection.status is LunchSelectionStatus.MISSING_EVIDENCE
    assert actual.selection.proposal is None
    assert Counter(
        (c.excluded_members, c.unresolved_members) for c in actual.candidates
    ) == {((first,), ()): 14, ((), (first,)): 16, ((), ()): 21}
    assert sum(len(c.canonical_inputs) for c in actual.candidates) == 256
    assert [c.recipe_version_id for c in actual.candidates if c.excluded_members] == [
        c.recipe_version_id for c in baseline.candidates if c.excluded_members
    ]
    newly_closed = set()
    for current, original in zip(actual.candidates, baseline.candidates, strict=True):
        assert current.ingredient_facts == original.ingredient_facts
        if original.unresolved_members and not current.unresolved_members:
            assert not current.open_membership_rows and not current.excluded_members
            newly_closed.add(current.source_recipe_id)
        if current.source_recipe_id == "303_VARIANT_III":
            assert current == original and not current.canonical_inputs
    assert newly_closed == {
        *("APPENDIX_5_CARD_" + code for code in ("4_1", "1.16", "2.14", "2.15")),
        *(
            "ru-school2022:recipe:54-" + code
            for code in (
                "13к",
                "15р",
                "16к",
                "1к",
                "1о",
                "20к",
                "21м",
                "23к",
                "24к",
                "25.1к",
                "2к",
                "3о",
                "6к",
                "6р",
                "7р",
                "9к",
            )
        ),
    }
    original = {
        (vid, rid, g.food_ingredient_id, g.canonical_code)
        for g in baseline.shared_membership_review()
        for vid, rid in g.rows
    }
    left = {
        (vid, rid, g.food_ingredient_id, g.canonical_code)
        for g in actual.shared_membership_review()
        for vid, rid in g.rows
    }
    witnesses = {
        (
            x.recipe_version_id,
            x.recipe_ingredient_id,
            x.food_ingredient_id,
            x.canonical_code,
        )
        for c in actual.candidates
        if not c.excluded_members
        for x in c.canonical_inputs
    }
    assert len(witnesses) == 193 and len({w[-1] for w in witnesses}) == 33
    assert witnesses.isdisjoint(left) and witnesses | left == original
    assert len(left) == 26 and len(actual.shared_membership_review()) == 16
    assert {
        (g.canonical_code, g.version_count) for g in actual.shared_membership_review()
    } == {
        ("WHEAT_BREAD_PLAIN", 4),
        ("TOMATO_PUREE_PASTE", 3),
        ("BREADCRUMBS", 2),
        ("PASTA_DRY", 2),
        ("SOUR_CREAM_15", 2),
        ("SOUR_CREAM_20", 2),
        ("TVOROG_5", 2),
        ("BUTTER_PEASANT_72", 1),
        ("CHEESE_DUTCH_HARD", 1),
        ("CHEESE_HARD_UNSPECIFIED", 1),
        ("CHEESE_SEMI_HARD_UNSPECIFIED", 1),
        ("CHEESE_UNSPECIFIED", 1),
        ("CUCUMBER_PICKLED_CANNED", 1),
        ("GREEN_PEAS_CANNED", 1),
        ("VANILLIN", 1),
        ("VEGETABLE_OIL_REFINED_UNSPECIFIED", 1),
    }
