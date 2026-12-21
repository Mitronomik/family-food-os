"""Stage E. Assess a distinct synthetic week through the internal selection service."""

import json
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from app.db.config import DatabaseConfig
from app.domain.composite_lunch_selection import LunchSelectionStatus
from app.domain.meal_patterns import MealRole
from app.domain.planner import PlannerSuccess
from app.persistence.sqlalchemy_core.composite_lunch_read import (
    create_composite_lunch_service,
)
from app.persistence.sqlalchemy_core.engine import create_sqlite_engine
from app.persistence.sqlalchemy_core.food_ingredient_composition import (
    create_food_catalogue_service,
)
from app.persistence.sqlalchemy_core.reference_methodology_composition import (
    create_reference_methodology_service,
)
from app.services.meal_plans import MealEventDraft
from app.services.planner import (
    AuthoritativeGenerationRequest,
    GenerationMemberConstraints,
)
from app.services.reference_methodology import BASELINE_NUTRITION_CONFIG_VERSION

from scripts import pr10_ff_one_soup_case as soup
from scripts import pr10_ff_pre_generation_inputs as inputs
from scripts.audit_dc4_corpus_readiness_rerun import (
    GATE1_ROLE_SHAPES,
    _accept_custom_pattern,
    _add_member,
    _services,
)
from scripts.core_integration_recovery import database_snapshot
from scripts.pr10_ff_two_process_proof import (
    INPUT_DIR,
    canonical_persisted,
    checked_inputs,
)

WEEK_START = date(2026, 11, 9)


def _seed_catalogue(config):
    # Reuse the frozen catalogue identities only. The Household, preferences,
    # selection/method pins, week and all of its Servings originate in this DB.
    pin, manifest, _ = checked_inputs()
    provider = inputs.load_pinned_publication_manifest(
        INPUT_DIR / "publication-A-PROPOSED.json",
        expected_sha256=pin["raw_artifacts"]["publication_a"]["raw_sha256"],
        expected_source_commit=pin["source_commit"],
        expected_stage_membership=manifest["stages"],
        correction_path=inputs.dc4.CORRECTIONS_PATH,
        expected_correction_sha256=inputs.CORRECTION_SHA256,
        expected_correction_blob_sha1=inputs.CORRECTION_GIT_BLOB,
    )
    inputs.dc4.seed_dc4_a3_russian_step_corrections(config, id_provider=provider)


def _observe_week(config, engine):
    planner, plans, homes, recipes, _ = _services(engine)
    home = homes.create_household(
        name="Диагностическая неделя", timezone_name="Europe/Moscow", city="Москва"
    )
    ordinals = {}
    patterns = {}
    references = {}
    methodology = create_reference_methodology_service(engine)
    beef = create_food_catalogue_service(engine).get_by_code("BEEF_CATEGORY_1_RAW")
    for ordinal, roles in enumerate(GATE1_ROLE_SHAPES[2], 1):
        member = _add_member(homes, home.id, ordinal)
        ordinals[member.id] = ordinal
        patterns[member.id] = _accept_custom_pattern(plans, home.id, member.id, roles)
        if MealRole.LUNCH in roles:
            assert homes.replace_member_excluded_food_ids(
                home.id, member.id, expected=frozenset(), selected=frozenset({beef.id})
            )
        references[member.id] = methodology.accept_member_selection(
            household_id=home.id,
            member_id=member.id,
            acceptance_request_id=uuid4(),
            expected_current_selection_id=None,
            nutrition_config_version=BASELINE_NUTRITION_CONFIG_VERSION,
            group_reference_methodology_version=None,
        ).id
    exclusions = {m: homes.list_member_excluded_food_ids(home.id, m) for m in ordinals}
    result, source = planner.generate_authoritative(
        AuthoritativeGenerationRequest(
            home.id, WEEK_START, tuple(GenerationMemberConstraints(m) for m in ordinals)
        )
    )
    assert isinstance(result, PlannerSuccess) and source is not None
    original = canonical_persisted(source, recipes, ordinals)
    # Ordinary generation does not bind reference methodology selections. Add
    # only those pins to a normal predecessor in this isolated Household.
    week = plans.create_plan_revision(
        household_id=home.id,
        week_start=WEEK_START,
        member_selection_ids={m: p.selection.id for m, p in patterns.items()},
        reference_methodology_selection_ids=references,
        expected_member_exclusions=exclusions,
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
    assert week.plan.supersedes_plan_id == source.plan.id
    assert week == plans.get_current_plan(home.id, WEEK_START)
    assert original == canonical_persisted(week, recipes, ordinals)
    assert {
        p.member_id: p.reference_methodology_selection_id
        for p in week.reference_methodology_pins
    } == references
    assert {p.member_id: p.selection_id for p in week.member_selections} == {
        m: p.selection.id for m, p in patterns.items()
    }
    for m in ordinals:
        assert (
            plans.get_current_member_pattern(home.id, m).selection
            == patterns[m].selection
        )
        assert methodology.get_current_selection(home.id, m).id == references[m]
    by_slot = {(e.local_date.isoformat(), e.position): e for e in week.events}
    days = [WEEK_START + timedelta(days=i) for i in range(7)]
    assert {e.local_date for e in week.events} == set(days)
    for m, pattern in patterns.items():
        attended = {s.event_id for s in week.servings if s.member_id == m}
        for day in days:
            events = sorted(
                (e for e in week.events if e.local_date == day and e.id in attended),
                key=lambda e: e.position,
            )
            assert [e.role for e in events] == [
                o.role for o in pattern.opportunities_for_weekday(day.isoweekday())
            ]

    before = database_snapshot(config.path)
    service = create_composite_lunch_service(engine)
    slots = []
    for legacy in original:
        event = by_slot[legacy["date"], legacy["position"]]
        assessment = service.assess(home.id, week.plan.id, event.id)
        assert (assessment.household_id, assessment.plan_id, assessment.event_id) == (
            home.id,
            week.plan.id,
            event.id,
        )
        selection = assessment.selection
        assert (
            selection.proposal is None
            and not selection.standalone_servings
            and selection.standalone_recipe_version_id is None
        )
        slot = {
            "predecessor": {
                **legacy,
                "recipe_version_id": str(event.recipe_version_id),
            },
            "assessment": selection.status.value,
            "reasons": list(selection.reasons),
        }
        if event.role is MealRole.LUNCH:
            assert selection.status is LunchSelectionStatus.MISSING_EVIDENCE
            assert {a.member_id for a in assessment.attendees} == {
                s.member_id for s in week.servings if s.event_id == event.id
            }
            (attendee,) = assessment.attendees
            m = attendee.member_id
            assert attendee.selection_id == patterns[m].selection.id
            assert attendee.reference_methodology_selection_id == references[m]
            assert (
                attendee.persisted_excluded_food_ids
                == attendee.excluded_food_ids
                == exclusions[m]
                == {beef.id}
            )
            assert (
                attendee.target_kcal is not None
                and attendee.target_kcal > 0
                and not attendee.limitations
            )
            # Preserve the frozen pre-rule report and check the new planning delta.
            assert {
                c.source_recipe_id
                for c in assessment.candidates
                if not c.excluded_members and not c.unresolved_members
            } == {"303_VARIANT_III", "APPENDIX_5_CARD_1.16"}
            candidates = assessment.catalogue_baseline().candidates
            assert len({c.recipe_version_id for c in candidates}) == len(candidates)
            anchor = next(
                c for c in candidates if c.recipe_version_id == event.recipe_version_id
            )
            assert anchor.source_recipe_id == legacy["recipe"]["source_recipe_id"]
            assert (
                anchor.source_document_sha256
                == legacy["recipe"]["source_document_sha256"]
            )
            denied = sorted(
                c.canonical_code for c in candidates if m in c.excluded_members
            )
            unresolved = sorted(
                c.canonical_code for c in candidates if m in c.unresolved_members
            )
            assert not set(denied).intersection(unresolved)
            assert m in anchor.unresolved_members and m not in anchor.excluded_members
            remaining = [
                {
                    "code": c.canonical_code,
                    "recipe_version_id": str(c.recipe_version_id),
                }
                for c in candidates
                if m not in c.excluded_members and m not in c.unresolved_members
            ]
            # On this frozen catalogue only the #325 chicken card proves
            # disjointness for the lunch recipient's stored beef exclusion.
            assert (len(candidates), len(denied), len(unresolved)) == (51, 14, 36)
            assert remaining == [
                {
                    "code": "BOILED_CHICKEN_MAIN_PRODUCT",
                    "recipe_version_id": "95cfafed-e4c4-457e-bf2a-e8e8850aba1b",
                }
            ]
            assert {
                "COURSE_APPLICABILITY_UNKNOWN",
                "MEMBER_PORTION_UNKNOWN",
                "BATCH_SCALE_UNKNOWN",
                "COMBINATION_APPLICABILITY_UNKNOWN",
            } <= set(selection.reasons)
            slot["lunch"] = {
                "member": ordinals[m],
                "opportunity_share": str(attendee.energy_share),
                "target_kcal": str(attendee.target_kcal),
                "reference_method": attendee.nutrition_config_version,
                "persisted_exclusions": [beef.canonical_code],
                "catalogue_versions_examined": len(candidates),
                "excluded_candidates": denied,
                "membership_unresolved_candidates": unresolved,
                "remaining_after_membership_check": remaining,
                "anchor_known_nutrients": list(anchor.known_nutrient_codes),
                "anchor_unknown_nutrients": list(anchor.unknown_nutrient_codes),
                "anchor_output_g": None
                if anchor.source_output_g is None
                else str(anchor.source_output_g),
                "anchor_energy_kcal_per_base_serving": None
                if anchor.kcal_per_serving is None
                else str(anchor.kcal_per_serving),
                "anchor_nutrition_method": anchor.nutrition_method_version,
            }
        else:
            assert selection.status is LunchSelectionStatus.UNSUPPORTED_ROLE
            assert not assessment.attendees and not assessment.candidates
        slots.append(slot)
    assert database_snapshot(config.path) == before
    assert not week.compositions
    return {
        "week_start": WEEK_START.isoformat(),
        "week_end": days[-1].isoformat(),
        "reference_method_pins": len(references),
        "predecessor_recipe_versions": len({e.recipe_version_id for e in week.events}),
        "predecessor_shared_events": sum(
            len(slot["servings"]) > 1 for slot in original
        ),
        "predecessor_servings": len(week.servings),
        "assessment_counts": dict(Counter(s["assessment"] for s in slots)),
        "slots": slots,
        "decision": "NO_GO",
        "read_only_snapshot_unchanged": True,
        "proposed_event_count": sum(
            s["assessment"] == LunchSelectionStatus.PROPOSED.value for s in slots
        ),
        "composed_week": "NOT_PROVEN",
        "composed_energy_distribution": "NOT_PROVEN",
        "composed_nutrient_totals": "NOT_PROVEN",
        "composed_portion_mass": "NOT_PROVEN",
        "composed_variety_and_preparation": "NOT_PROVEN",
        "shopping_v2_for_composed_week": "NOT_RUN",
        "pantry_adjusted_demand": "NOT_PROVEN",
    }


def _soup_counterexample(slots):
    # This candidate occurs naturally in the new week at lunch, within the
    # supported role. The old 3 November dinner is a separate frozen control.
    (slot,) = [
        s
        for s in slots
        if s["predecessor"]["date"] == "2026-11-10"
        and s["predecessor"]["role"] == MealRole.LUNCH.value
    ]
    predecessor = slot["predecessor"]
    assert predecessor["recipe"]["code"] == soup.RECIPE_CODE
    assert (
        predecessor["recipe"]["source_document_sha256"] == soup.SOURCE_DOCUMENT_SHA256
    )
    (serving,) = predecessor["servings"]
    factor = Decimal(serving["portion_servings"])
    output_g = Decimal(slot["lunch"]["anchor_output_g"])
    assert (factor, output_g) == (Decimal("7.411844"), Decimal(350))
    sensitivity_g = factor * output_g
    assert sensitivity_g == Decimal("2594.1454")
    assert slot["assessment"] == LunchSelectionStatus.MISSING_EVIDENCE.value
    assert {"MEMBER_PORTION_UNKNOWN", "BATCH_SCALE_UNKNOWN"} <= set(slot["reasons"])
    return {
        "date": predecessor["date"],
        "position": predecessor["position"],
        "role": predecessor["role"],
        "recipe_version_id": predecessor["recipe_version_id"],
        "predecessor_factor": str(factor),
        "conditional_mass_if_linear_g": format(sensitivity_g, "f"),
        "physical_applicability": "NOT_PROVEN",
        "assessment": slot["assessment"],
    }


def test_composite_week(tmp_path):
    reports = []
    for filename in ("first.sqlite", "replay.sqlite"):
        config = DatabaseConfig(path=tmp_path / filename)
        _seed_catalogue(config)
        engine = create_sqlite_engine(config)
        try:
            reports.append(_observe_week(config, engine))
        finally:
            engine.dispose()
    first, replay = reports
    assert first == replay
    assert first["assessment_counts"] == {"MISSING_EVIDENCE": 7, "UNSUPPORTED_ROLE": 14}
    assert first["predecessor_servings"] == 42
    first["soup_counterexample"] = _soup_counterexample(first["slots"])
    (tmp_path / "composite-week.json").write_text(
        json.dumps(
            {**first, "matching_independent_runs": len(reports)},
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
