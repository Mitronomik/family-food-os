"""Inactive publication must not change a real two-recipient lunch assessment."""

from collections import Counter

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
from app.seed.school2022_corpus_prepared import publish_corpus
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
        candidates = before.candidates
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
