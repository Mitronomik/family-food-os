"""Read the actual #328 week through the internal lunch-selection entry point."""

import json
import sqlite3
from dataclasses import asdict, replace
from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from app.db.config import DatabaseConfig
from app.domain.composite_lunch_selection import LunchSelectionStatus
from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import MemberMealPatternSourceKind
from app.domain.nutrient_vector import NutrientVectorUnavailableError
from app.domain.planner import PlannerSuccess
from app.persistence.sqlalchemy_core.composite_lunch_read import (
    create_composite_lunch_service,
)
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.household_composition import (
    create_household_service,
)
from app.persistence.sqlalchemy_core.nutrient_vector_repository import (
    SqlAlchemyNutrientRegistryRepository,
)
from app.persistence.sqlalchemy_core.recipe_nutrition_v2 import (
    create_recipe_nutrition_v2_service,
)
from app.persistence.sqlalchemy_core.reference_methodology_composition import (
    create_reference_methodology_service,
)
from app.services.composite_lunch_selection import CompositeLunchInputError
from app.services.meal_plans import MealEventDraft
from app.services.planner import AuthoritativeGenerationRequest
from app.services.reference_methodology import BASELINE_NUTRITION_CONFIG_VERSION
from sqlalchemy import event

from scripts import pr10_ff_one_soup_case as soup
from scripts import pr10_ff_pre_generation_inputs as inputs
from scripts.audit_dc4_corpus_readiness_rerun import (
    GATE1_ROLE_SHAPES,
    _accept_custom_pattern,
    _add_member,
    _fixture_exclusions,
    _services,
)
from scripts.core_integration_recovery import database_snapshot
from scripts.pr10_ff_two_process_proof import INPUT_DIR, checked_inputs


@pytest.fixture
def technical_week(tmp_path):
    pin, manifest, frozen = checked_inputs()
    provider = inputs.load_pinned_publication_manifest(
        INPUT_DIR / "publication-A-PROPOSED.json",
        expected_sha256=pin["raw_artifacts"]["publication_a"]["raw_sha256"],
        expected_source_commit=pin["source_commit"],
        expected_stage_membership=manifest["stages"],
        correction_path=inputs.dc4.CORRECTIONS_PATH,
        expected_correction_sha256=inputs.CORRECTION_SHA256,
        expected_correction_blob_sha1=inputs.CORRECTION_GIT_BLOB,
    )
    config = DatabaseConfig(path=tmp_path / "week.sqlite")
    inputs.dc4.seed_dc4_a3_russian_step_corrections(config, id_provider=provider)
    engine = create_sqlite_engine(config)
    try:
        planner, plans, _, _, _ = _services(engine)
        homes = inputs._household_service(
            engine,
            lambda: provider.id_for(
                "HOUSEHOLD", {"household_key": inputs.HOUSEHOLD_KEY}
            ),
        )
        home = homes.create_household(
            name="Синтетическая семья",
            timezone_name=frozen["timezone"],
            city=frozen["city"],
        )
        members = []
        for record, roles in zip(frozen["members"], GATE1_ROLE_SHAPES[2], strict=True):
            service = inputs._household_service(
                engine, lambda row=record: UUID(row["member_id"])
            )
            member = _add_member(service, home.id, record["ordinal"])
            _accept_custom_pattern(plans, home.id, member.id, roles)
            members.append(member)
        constraints = _fixture_exclusions(
            3, members, create_food_catalogue_service(engine)
        )
        result, week = planner.generate_authoritative(
            AuthoritativeGenerationRequest(home.id, inputs.WEEK_START, constraints)
        )
        assert isinstance(result, PlannerSuccess)
        assert week == plans.get_current_plan(home.id, inputs.WEEK_START)
        yield config, engine, home.id, week, frozen
    finally:
        engine.dispose()


def _on_soup_day(week, role):
    return next(
        event
        for event in week.events
        if event.local_date == date.fromisoformat(soup.DATE) and event.role is role
    )


def test_real_lunch_preserves_the_frozen_week(technical_week):
    config, engine, home_id, week, frozen = technical_week
    service = create_composite_lunch_service(engine)
    before = database_snapshot(config.path)
    dinner = _on_soup_day(week, MealRole.DINNER)
    assert dinner.position == soup.POSITION
    assert str(dinner.recipe_version_id) == next(
        row["recipe_version_id"]
        for row in frozen["candidate_inputs"]
        if row["canonical_code"] == soup.RECIPE_CODE
    )
    portions = {
        s.member_id: s.portion_servings
        for s in week.servings
        if s.event_id == dinner.id
    }
    assert [portions[UUID(m["member_id"])] for m in frozen["members"]] == [
        Decimal("5.294174"),
        Decimal("6.155112"),
        Decimal("5.294174"),
    ]
    assert (
        service.assess(home_id, week.plan.id, dinner.id).selection.status
        is LunchSelectionStatus.UNSUPPORTED_ROLE
    )
    lunch = _on_soup_day(week, MealRole.LUNCH)
    assessment = service.assess(home_id, week.plan.id, lunch.id)
    assert assessment == service.assess(home_id, week.plan.id, lunch.id)
    assert assessment.selection.status is LunchSelectionStatus.MISSING_EVIDENCE
    assert assessment.selection.proposal is None
    assert "NO_QUALIFIED_STRUCTURE" in assessment.selection.reasons
    (attendee,) = assessment.attendees
    assert attendee.member_id == UUID(frozen["members"][0]["member_id"])
    assert attendee.target_kcal is None
    assert {c.recipe_version_id for c in assessment.candidates} == {
        UUID(row["recipe_version_id"]) for row in frozen["candidate_inputs"]
    }
    source = next(
        c for c in assessment.candidates if c.canonical_code == soup.RECIPE_CODE
    )
    assert source.source_document_sha256 == soup.SOURCE_DOCUMENT_SHA256
    assert source.source_output_g == Decimal(350)
    assert source.kcal_per_serving == Decimal(112)
    assert set(source.known_nutrient_codes) == {"ENERGY_KCAL"}
    assert "PROTEIN" in source.unknown_nutrient_codes
    nutrition = create_recipe_nutrition_v2_service(engine)
    anchor = next(
        c
        for c in assessment.candidates
        if c.recipe_version_id == lunch.recipe_version_id
    )
    for candidate in (source, anchor):
        profile = nutrition.prepared_canonical_nutrition(candidate.recipe_version_id)
        assert candidate.nutrients_per_serving == profile.per_base_serving
        assert candidate.nutrition_registry_version == profile.registry_version
        assert candidate.nutrient_set_version == profile.nutrient_set_version
        assert candidate.nutrition_method_version == profile.recipe_calculation_version
        assert candidate.composition_calculation_version is None
        units = dict(candidate.nutrient_units)
        amounts = {a.code: a.amount for a in candidate.nutrients_per_serving}
        assert set(units) == set(amounts)
        assert (amounts["ENERGY_KCAL"], units["ENERGY_KCAL"]) == (
            candidate.kcal_per_serving,
            "kcal",
        )
        assert (amounts["PROTEIN"], units["PROTEIN"]) == (None, "g")
        assert amounts["FIBER_TOTAL_DIETARY"] is None
        assert units["IRON"] == "mg"
    assert {
        "COURSE_APPLICABILITY_UNKNOWN",
        "MEMBER_PORTION_UNKNOWN",
        "BATCH_SCALE_UNKNOWN",
        "COMBINATION_APPLICABILITY_UNKNOWN",
    } <= set(source.limitations)
    for ids in ((uuid4(), week.plan.id, lunch.id), (home_id, week.plan.id, uuid4())):
        with pytest.raises(CompositeLunchInputError):
            service.assess(*ids)
    assert database_snapshot(config.path) == before
    # CI retains only the source facts and limitations from this synthetic lunch.
    (config.path.parent / "composite-lunch.json").write_text(
        json.dumps(
            {
                "historical_date": lunch.local_date.isoformat(),
                "role": lunch.role.value,
                "anchor_recipe_version_id": str(lunch.recipe_version_id),
                "recipient_count": len(assessment.attendees),
                "selection_status": assessment.selection.status.value,
                "reasons": assessment.selection.reasons,
                "candidates": [
                    asdict(candidate) for candidate in assessment.candidates
                ],
            },
            default=str,
            sort_keys=True,
        ),
        encoding="utf-8",
    )


def test_split_lunch_binds_targets_to_each_events_actual_recipient(technical_week):
    config, engine, home_id, previous, frozen = technical_week
    reference = create_reference_methodology_service(engine)
    method_pins = {}
    pattern_pins = {}
    for pattern in previous.member_selections:
        accepted = reference.accept_member_selection(
            household_id=home_id,
            member_id=pattern.member_id,
            acceptance_request_id=uuid4(),
            expected_current_selection_id=None,
            nutrition_config_version=BASELINE_NUTRITION_CONFIG_VERSION,
            group_reference_methodology_version=None,
        )
        method_pins[pattern.member_id] = accepted.id
        pattern_pins[pattern.member_id] = pattern.selection_id

    _, plans, _, _, _ = _services(engine)
    # Give a second member a lunch on this day in a distinct event.
    # Both attend their own pinned opportunity at different Household positions.
    sibling = UUID(frozen["members"][1]["member_id"])
    day = date.fromisoformat(soup.DATE)
    roles = {i: (MealRole.BREAKFAST, MealRole.DINNER) for i in range(1, 8)}
    shares = {i: (Decimal("0.3"), Decimal("0.25")) for i in roles}
    roles[day.isoweekday()] = (MealRole.BREAKFAST, MealRole.LUNCH, MealRole.DINNER)
    shares[day.isoweekday()] = (Decimal("0.3"), Decimal("0.2"), Decimal("0.25"))
    sibling_pattern = plans.accept_member_pattern(
        household_id=home_id,
        member_id=sibling,
        source_kind=MemberMealPatternSourceKind.CUSTOM,
        schedule=roles,
        energy_shares=shares,
    )
    pattern_pins[sibling] = sibling_pattern.selection.id
    original_lunch = _on_soup_day(previous, MealRole.LUNCH)
    events = [
        MealEventDraft(
            e.local_date,
            e.position + (e.local_date == day and e.position > original_lunch.position),
            e.role,
            e.source_kind,
            {
                s.member_id: s.portion_servings
                for s in previous.servings
                if s.event_id == e.id
            },
            e.recipe_version_id,
            e.source_reference,
        )
        for e in previous.events
    ]
    events.append(
        MealEventDraft(
            day,
            original_lunch.position + 1,
            MealRole.LUNCH,
            original_lunch.source_kind,
            {sibling: Decimal(1)},
            original_lunch.recipe_version_id,
            None,
        )
    )
    revision = plans.create_plan_revision(
        household_id=home_id,
        week_start=previous.plan.week_start,
        member_selection_ids=pattern_pins,
        reference_methodology_selection_ids=method_pins,
        events=events,
    )
    before = database_snapshot(config.path)
    service = create_composite_lunch_service(engine)
    lunch = _on_soup_day(revision, MealRole.LUNCH)
    assessment = service.assess(home_id, revision.plan.id, lunch.id)
    assert assessment.selection.status is LunchSelectionStatus.MISSING_EVIDENCE
    assert assessment.selection.proposal is None
    (attendee,) = assessment.attendees
    actual_member = frozen["members"][0]
    assert attendee.member_id == UUID(actual_member["member_id"])
    share = next(
        o["energy_share"]
        for o in actual_member["opportunities"]
        if o["weekday"] == lunch.local_date.isoweekday()
        and o["role"] == lunch.role.value
    )
    assert attendee.target_kcal == Decimal(
        actual_member["reference_energy_kcal"]
    ) * Decimal(share)
    assert (
        attendee.reference_methodology_selection_id == method_pins[attendee.member_id]
    )
    sibling_lunch = next(
        e
        for e in revision.events
        if e.local_date == day and e.position == original_lunch.position + 1
    )
    (other,) = service.assess(home_id, revision.plan.id, sibling_lunch.id).attendees
    assert other.member_id == sibling
    assert other.target_kcal == Decimal(
        frozen["members"][1]["reference_energy_kcal"]
    ) * Decimal("0.2")
    with pytest.raises(CompositeLunchInputError, match="STALE_PLAN"):
        service.assess(
            home_id, previous.plan.id, _on_soup_day(previous, MealRole.LUNCH).id
        )
    assert database_snapshot(config.path) == before


def test_lunch_rechecks_saved_and_extra_foods_for_the_actual_recipient(technical_week):
    config, engine, home_id, week, frozen = technical_week
    lunch = _on_soup_day(week, MealRole.LUNCH)
    member, sibling, _ = [UUID(m["member_id"]) for m in frozen["members"]]
    catalogue = create_food_catalogue_service(engine)
    beef = catalogue.get_by_code("BEEF_CATEGORY_1_RAW").id
    potato = catalogue.get_by_code("POTATO").id
    homes = create_household_service(engine)
    assert homes.replace_member_excluded_food_ids(
        home_id, member, expected=frozenset(), selected=frozenset({beef})
    )
    before = database_snapshot(config.path)
    service = create_composite_lunch_service(engine)
    for extra in (frozenset(), frozenset({potato})):
        assessment = service.assess(
            home_id,
            week.plan.id,
            lunch.id,
            additional_exclusions_by_member={member: extra},
        )
        (attendee,) = assessment.attendees
        assert attendee.persisted_excluded_food_ids == frozenset({beef})
        assert attendee.excluded_food_ids == {beef} | extra
        anchor = next(
            c
            for c in assessment.candidates
            if c.recipe_version_id == lunch.recipe_version_id
        )
        assert anchor.excluded_members == (member,)
        soup_candidate = next(
            c for c in assessment.candidates if c.canonical_code == soup.RECIPE_CODE
        )
        if potato in extra:
            assert soup_candidate.excluded_members == (member,)
        else:
            assert soup_candidate.unresolved_members == (member,)
        assert assessment.selection.proposal is None
    for extra in ({sibling: frozenset({beef})}, {member: frozenset({uuid4()})}):
        with pytest.raises(CompositeLunchInputError):
            service.assess(
                home_id, week.plan.id, lunch.id, additional_exclusions_by_member=extra
            )
    assert database_snapshot(config.path) == before


def test_concurrent_preference_change_is_seen_on_the_next_assessment(technical_week):
    config, engine, home_id, week, frozen = technical_week
    lunch = _on_soup_day(week, MealRole.LUNCH)
    member = UUID(frozen["members"][0]["member_id"])
    beef = create_food_catalogue_service(engine).get_by_code("BEEF_CATEGORY_1_RAW").id
    engine.dispose()
    with sqlite3.connect(config.path, isolation_level=None) as admin:
        assert admin.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"

    writer = create_sqlite_engine(config)
    committed = []

    def after_first_read(connection, cursor, statement, parameters, context, many):
        if not committed and statement.lstrip().upper().startswith("SELECT"):
            home = create_household_service(writer)
            committed.append(
                home.replace_member_excluded_food_ids(
                    home_id, member, expected=frozenset(), selected=frozenset({beef})
                )
            )

    service = create_composite_lunch_service(engine)
    event.listen(engine, "after_cursor_execute", after_first_read)
    try:
        snapshot = service.assess(home_id, week.plan.id, lunch.id)
    finally:
        event.remove(engine, "after_cursor_execute", after_first_read)
        writer.dispose()
    assert committed == [True]
    assert snapshot.attendees[0].persisted_excluded_food_ids == frozenset()
    fresh = service.assess(home_id, week.plan.id, lunch.id)
    assert fresh.attendees[0].persisted_excluded_food_ids == frozenset({beef})
    anchor = next(
        c for c in fresh.candidates if c.recipe_version_id == lunch.recipe_version_id
    )
    assert anchor.excluded_members == (member,)


def test_unresolved_units_withhold_kcal_for_the_real_lunch(technical_week, monkeypatch):
    config, engine, home_id, week, _ = technical_week
    lunch = _on_soup_day(week, MealRole.LUNCH)
    get = SqlAlchemyNutrientRegistryRepository.get

    def damaged_definition(self, version, code):
        if code == "PROTEIN":
            raise NutrientVectorUnavailableError("missing test definition")
        definition = get(self, version, code)
        return replace(definition, unit="g") if code == "ENERGY_KCAL" else definition

    before = database_snapshot(config.path)
    monkeypatch.setattr(SqlAlchemyNutrientRegistryRepository, "get", damaged_definition)
    assessed = create_composite_lunch_service(engine).assess(
        home_id, week.plan.id, lunch.id
    )
    anchor = next(
        c for c in assessed.candidates if c.recipe_version_id == lunch.recipe_version_id
    )
    assert anchor.kcal_per_serving is None
    assert "PROTEIN" not in dict(anchor.nutrient_units)
    assert {"KCAL_UNIT_UNCONFIRMED", "NUTRIENT_UNIT_UNAVAILABLE"} <= set(
        anchor.limitations
    )
    assert assessed.selection.status is LunchSelectionStatus.MISSING_EVIDENCE
    assert database_snapshot(config.path) == before
