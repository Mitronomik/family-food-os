"""Synthetic owner editions for the CMP-02 exchange; no real recipe is attested."""

import json
from dataclasses import asdict, replace
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest
from app.domain.composite_lunch_selection import LunchSelectionStatus
from app.domain.initial_admission_projection import (
    assignment_rows,
    member_snapshot_digest,
)
from app.domain.initial_admission_receipt import (
    HistoricalMaterial,
    HistoricalPin,
    assignment_scope_digest,
    read_initial_receipt,
)
from app.domain.meal_compositions import MealCourseKind
from app.domain.meal_patterns import MealRole
from app.services.culinary_lunch import (
    PITTA_LUNCH,
    SelectedRole,
    culinary_decision,
    verify_archived_lunches,
)
from app.services.initial_composite_week import (
    InitialCompositeWeekService,
    InitialSlotUnavailable,
)
from app.services.initial_week_pool import verify_scored_pools
from app.services.initial_week_qualification import (
    CurrentAdmissionUnavailable,
    CurrentDecision,
    InitialWeekSlot,
    current_receipt,
)
from app.services.meal_plan_composition_revisions import materialize_composition
from app.tests.test_composite_lunch_selection import _joint_control
from app.tests.test_initial_admission_projection import _week
from app.tests.test_initial_admission_receipt import _pin, _receipt_inputs


@pytest.fixture
def case(monkeypatch):
    detail = _week()
    event = detail.events[0]
    comp = detail.compositions[0]
    main, side = comp.components
    members = tuple(p.member_id for p in detail.member_selections)
    _, technical_members, option = _joint_control(2)
    versions = (main.recipe_version_id, side.recipe_version_id, uuid4())
    courses = (MealCourseKind.MAIN, MealCourseKind.SIDE, MealCourseKind.SIDE)
    facts = tuple(
        replace(f, recipe_version_id=v, course=c, source_pin=str(i + 1) * 64)
        for i, (f, v, c) in enumerate(
            zip(option.components, versions, courses, strict=True)
        )
    )
    original = option.joint_portions
    choices = {
        v: original.choices_by_member[technical_members[0]][f.recipe_version_id]
        for v, f in zip(versions, option.components, strict=True)
    }
    joint = replace(
        original,
        choices_by_member={m: choices for m in members},
        mass_bounds_by_member={
            m: original.mass_bounds_by_member[technical_members[0]] for m in members
        },
    )
    option = replace(
        option,
        plan_id=detail.plan.id,
        event_id=event.id,
        rule=PITTA_LUNCH,
        components=facts,
        fixed_factors_by_member={m: {} for m in members},
        joint_portions=joint,
        member_course_maxima={m: {c: 1 for c in courses} for m in members},
    )
    profiles = {
        p.member_id: member_snapshot_digest(p)
        for p in detail.reference_methodology_pins
    }
    slot = InitialWeekSlot(
        detail.plan.id,
        event.id,
        event.local_date,
        1,
        1,
        MealRole.LUNCH,
        members,
        {m: Decimal(300) for m in members},
        {m: frozenset() for m in members},
        {m: SimpleNamespace(profile_digest=d) for m, d in profiles.items()},
    )
    bundle = {
        "members": {
            str(m): {"profile": p, "basis": _pin("population")}
            for m, p in profiles.items()
        },
        "versions": {
            str(f.recipe_version_id): {
                "recipe_source": f.source_pin,
                "basis": _pin("attestation-" + str(i)),
                "course": f.course.value,
                "form": "TOASTED_PITTA_WITH_READY_HOUMOUS"
                if f.course == MealCourseKind.MAIN
                else "FRESH_LETTUCE_TOMATO_CUCUMBER_RED_PEPPER_SALAD",
            }
            for i, f in enumerate(facts)
        },
    }
    for group in bundle.values():
        for subject, row in group.items():
            raw = json.dumps(
                [
                    PITTA_LUNCH.code,
                    1,
                    subject,
                    {k: v for k, v in row.items() if k != "basis"},
                ],
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
            row["basis"] = asdict(
                HistoricalMaterial("test-fact-" + subject, "1", raw).pin()
            )
    # Catalogue matching has independent SQLite integration coverage. Here the
    # artificial identities exercise qualification, finite ranking and receipt bytes.
    monkeypatch.setattr(
        "app.services.initial_composite_week.validate_initial_options",
        lambda *a, **k: None,
    )
    return detail, slot, option, bundle


def _evaluate(slot, option, bundle, *, edition="1", revoked=False):
    evidence = HistoricalMaterial(
        "test-culinary-evidence", edition, json.dumps(bundle, sort_keys=True).encode()
    )
    decision = culinary_decision(evidence)
    offered = replace(option, qualification_pin=decision.pin().reference())

    def attestation(slot, pin):
        for group in bundle.values():
            for subject, row in group.items():
                if row.get("basis") == asdict(pin):
                    facts = {k: v for k, v in row.items() if k != "basis"}
                    if revoked and (
                        subject == revoked
                        or isinstance(revoked, frozenset)
                        and subject in revoked
                        or revoked is True
                        and facts.get("course") == "SIDE"
                    ):
                        return None
                    raw = json.dumps(
                        [PITTA_LUNCH.code, 1, subject, facts],
                        sort_keys=True,
                        separators=(",", ":"),
                    ).encode()
                    return HistoricalMaterial(pin.id, pin.revision, raw)
        return None

    epoch = SimpleNamespace(
        current_culinary_attestation=attestation,
        options_for_slot=lambda slot: (offered,),
        current_culinary_evidence=lambda slot, option: evidence,
    )
    planner = InitialCompositeWeekService(None, None, None, None)
    selection, pool, expected = planner._select_slot(None, None, epoch, slot, {})
    return selection, pool, expected, decision, evidence


def test_two_salad_versions_share_one_class_with_independent_portions_and_exclusions(
    case,
):
    _, slot, option, bundle = case
    seen = []
    for omit in (1, 2):
        excluded = option.components[omit].present_food_ids
        selected, _, expected, decision, evidence = _evaluate(
            replace(slot, exclusions_by_member={m: excluded for m in slot.member_ids}),
            option,
            bundle,
        )
        recipes = {part.recipe_version_id for part in selected.proposal.components}
        assert recipes == {
            option.components[0].recipe_version_id,
            option.components[3 - omit].recipe_version_id,
        }
        assert expected.matches(decision.pin(), evidence.pin())
        seen.append(expected)
    assert seen[0] == seen[1]
    excluded = option.components[1]
    alternate, *_ = _evaluate(
        replace(
            slot,
            exclusions_by_member={
                m: excluded.present_food_ids for m in slot.member_ids
            },
        ),
        option,
        bundle,
        revoked=str(excluded.recipe_version_id),
    )
    assert {part.recipe_version_id for part in alternate.proposal.components} == {
        option.components[i].recipe_version_id for i in (0, 2)
    }


@pytest.mark.parametrize(
    "defect",
    [
        "form",
        "source",
        "course",
        "version",
        "attestation",
        "population",
        "missing_side",
        "revision",
        "coverage",
        "withdrawn",
    ],
)
def test_asserted_class_does_not_authorize_unproved_assignments(case, defect):
    _, slot, option, bundle = case
    # Make the questioned version the only permitted side for these participants.
    slot = replace(
        slot,
        exclusions_by_member={
            m: option.components[2].present_food_ids for m in slot.member_ids
        },
    )
    side = str(option.components[1].recipe_version_id)
    row = bundle["versions"][side]
    if defect == "form":
        row["form"] = "COOKED"
    elif defect == "source":
        row["recipe_source"] = "9" * 64
    elif defect == "course":
        row["course"] = "MAIN"
    elif defect == "version":
        del bundle["versions"][side]
    elif defect == "attestation":
        del row["basis"]
    elif defect == "population":
        del bundle["members"][str(slot.member_ids[0])]
    elif defect == "missing_side":
        slot = replace(
            slot,
            exclusions_by_member={
                m: option.components[1].present_food_ids
                | option.components[2].present_food_ids
                for m in slot.member_ids
            },
        )
    elif defect == "revision":
        option = replace(option, rule=replace(option.rule, version=2))
    elif defect == "coverage":
        option = replace(option, rule=replace(option.rule, coverage="EVENT"))
    with pytest.raises(InitialSlotUnavailable) as failure:
        _evaluate(slot, option, bundle, revoked=defect == "withdrawn")
    error = failure.value
    assert (error.day, error.position) == (slot.day, slot.position)
    if defect == "missing_side":
        assert error.status is LunchSelectionStatus.INFEASIBLE
        assert error.reasons == ("NO_ADMISSIBLE_FIXED_COMBINATION",)
        assert "Нет сочетания, подходящего всем участникам." in str(error)
    else:
        assert error.status is LunchSelectionStatus.MISSING_EVIDENCE
        assert error.reasons == ("CULINARY_EVIDENCE_UNAVAILABLE",)
        assert "Не удалось подтвердить применимость кулинарного правила." in str(error)
    assert error.status.value not in str(error)
    assert all(reason not in str(error) for reason in error.reasons)


@pytest.mark.parametrize(
    "damage", ["source", "rule", "coverage", "standalone", "members", "duplicate"]
)
def test_receipt_replay_and_original_archive_after_live_withdrawal(case, damage):
    detail, slot, option, bundle = case
    selected, pool, expected, decision, evidence = _evaluate(slot, option, bundle)
    composed = materialize_composition(
        selected.proposal,
        selected.rule,
        event_id=slot.event_id,
        created_at=detail.plan.created_at,
        id_factory=uuid4,
    )
    detail = replace(detail, compositions=(composed,))
    args = _receipt_inputs(detail)
    inputs = args["inputs"]
    legacy = HistoricalPin(**_pin("legacy"))
    role_refs = {
        (e.local_date.isoformat(), e.position): SelectedRole(legacy.reference())
        for e in detail.events
    }
    role_refs[(slot.day.isoformat(), 1)] = expected
    current_evidence = evidence.pin()

    def grants(row, **context):
        composed = row["source_kind"] == "COOK_COMPOSITION"
        axes = ["COMPOSITION", "PORTION", "TECHNOLOGY", "NUTRITION"]
        if composed:
            axes.append("STRUCTURE")
        return (
            *[CurrentDecision(a, HistoricalPin(**_pin(a)), legacy) for a in axes],
            CurrentDecision(
                "ROLE_COMPATIBILITY",
                decision.pin() if composed else legacy,
                current_evidence if composed else legacy,
            ),
        )

    epoch = SimpleNamespace(
        policy=HistoricalPin(**inputs["policy"]),
        candidates=HistoricalPin(**inputs["candidates"]),
        decisions_for=grants,
    )
    receipt = current_receipt(detail, inputs, epoch, role_refs)
    assert (
        read_initial_receipt(detail, receipt.payload_json, receipt.payload_sha256)
        == receipt
    )
    assert current_receipt(detail, inputs, epoch, role_refs) == receipt
    bases = json.loads(receipt.payload_json)["bases"]
    basis = next(b for b in bases if b["id"] == PITTA_LUNCH.code)
    rows = assignment_rows(detail)
    assert set(basis["scope"]) == {
        assignment_scope_digest(row)
        for row in rows
        if row["source_kind"] == "COOK_COMPOSITION"
    }
    assert basis["evidence"] == asdict(evidence.pin())
    current_evidence = legacy
    with pytest.raises(CurrentAdmissionUnavailable):
        current_receipt(detail, inputs, epoch, role_refs)
    with pytest.raises(CurrentAdmissionUnavailable):
        _evaluate(slot, option, bundle, revoked=True)
    recorded = HistoricalMaterial(
        "candidates", "1", json.dumps({"initial_slot_pools_v1": [pool]}).encode()
    )
    archived_grants = [
        (SimpleNamespace(decision=decision, evidence=evidence), basis["scope"])
    ]
    verify_archived_lunches(detail, rows, archived_grants, recorded)
    archived_option = pool["options"][0]
    if damage == "source":
        archived_option["components"][0]["source_pin"] = "0" * 64
    elif damage == "rule":
        archived_option["rule"]["version"] = 2
    elif damage == "coverage":
        archived_option["rule"]["coverage"] = "EVENT"
    elif damage == "standalone":
        archived_option["standalone"] = True
    elif damage == "members":
        pool["members"].pop()
    else:
        archived_option["components"].append(archived_option["components"][0])
    with pytest.raises(ValueError):
        verify_archived_lunches(
            detail,
            rows,
            archived_grants,
            replace(
                recorded, content=json.dumps({"initial_slot_pools_v1": [pool]}).encode()
            ),
        )


def test_conflicting_independent_facts_cannot_share_one_id_and_revision(case):
    _, slot, option, bundle = case
    first, second, *_ = bundle["versions"].values()
    second["basis"]["id"] = first["basis"]["id"]
    with pytest.raises(CurrentAdmissionUnavailable):
        _evaluate(slot, option, bundle)


def test_changed_winner_pins_the_filtered_offers_as_well_as_the_full_pool(case):
    _, slot, option, bundle = case
    original, _, *_ = _evaluate(slot, option, bundle)
    winner = next(
        c.recipe_version_id
        for c in original.proposal.components
        if c.course == MealCourseKind.SIDE
    )
    selected, projection, *_ = _evaluate(slot, option, bundle, revoked=str(winner))
    assert winner not in {
        part.recipe_version_id for part in selected.proposal.components
    }
    assert len(projection["options"][0]["components"]) == 3
    assert len(projection["culinary_scored_options"][0]["components"]) == 2


def test_already_selected_fallback_survives_withdrawal_of_third_side(case):
    _, slot, option, bundle = case
    template = option.components[-1]
    third = replace(template, recipe_version_id=uuid4(), source_pin="9" * 64)
    key = str(third.recipe_version_id)
    row = {
        "recipe_source": third.source_pin,
        "course": "SIDE",
        "form": "FRESH_LETTUCE_TOMATO_CUCUMBER_RED_PEPPER_SALAD",
    }
    raw = json.dumps(
        [PITTA_LUNCH.code, 1, key, row], sort_keys=True, separators=(",", ":")
    ).encode()
    bundle["versions"][key] = {
        **row,
        "basis": asdict(HistoricalMaterial("test-fact-" + key, "1", raw).pin()),
    }
    joint = option.joint_portions
    updated = {
        m: {
            v: (
                choices[
                    template.recipe_version_id if v == third.recipe_version_id else v
                ][-1],
            )
            for v in (*choices, third.recipe_version_id)
        }
        for m, choices in joint.choices_by_member.items()
    }
    option = replace(
        option,
        components=(*option.components, third),
        joint_portions=replace(joint, choices_by_member=updated),
    )

    def selected_side(selection):
        return next(
            str(c.recipe_version_id)
            for c in selection.proposal.components
            if c.course == MealCourseKind.SIDE
        )

    first, *_ = _evaluate(slot, option, bundle)
    first_id = selected_side(first)
    fallback, initial, *_ = _evaluate(slot, option, bundle, revoked=first_id)
    spare = next(
        str(c.recipe_version_id)
        for c in option.components
        if c.course == MealCourseKind.SIDE
        and str(c.recipe_version_id) not in {first_id, selected_side(fallback)}
    )
    later, current, *_ = _evaluate(
        slot, option, bundle, revoked=frozenset({first_id, spare})
    )
    assert fallback == later
    archive = json.dumps({"initial_slot_pools_v1": [initial]}).encode()
    verify_scored_pools(archive, [initial])
    with pytest.raises(CurrentAdmissionUnavailable):
        verify_scored_pools(archive, [current])
    verify_scored_pools(archive, [current], same_saved_receipt=True)
    narrower_archive = json.dumps({"initial_slot_pools_v1": [current]}).encode()
    with pytest.raises(CurrentAdmissionUnavailable):
        verify_scored_pools(narrower_archive, [initial], same_saved_receipt=True)
    current["options"][0]["components"][0]["source_pin"] = "0" * 64
    with pytest.raises(CurrentAdmissionUnavailable):
        verify_scored_pools(archive, [current], same_saved_receipt=True)
