"""Initial-admission graph equivalence and exact decision-assignment coverage."""

import json
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from uuid import UUID, uuid4

import pytest
from app.domain.initial_admission_projection import assignment_rows, semantic_projection
from app.domain.meal_compositions import (
    CourseCardinality,
    DraftMealStructureRule,
    MealCourseKind,
    PersistedMealComponent,
    PersistedMealEventComposition,
    PersistedMemberComponentServing,
    RequiredCourseCoverage,
)
from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import (
    HouseholdMealEvent,
    MealPlan,
    MealPlanDetail,
    MealPlanMemberReferenceMethodologyPin,
    MealPlanMemberSelection,
    MealPlanStatus,
    MealSourceKind,
    Serving,
)

START = date(2026, 11, 30)
RECORDED = datetime(2026, 11, 29, tzinfo=UTC)


def _pin(number):
    return UUID(int=number, version=4)


def _week(*, created_at=RECORDED):
    plan = MealPlan(
        uuid4(), _pin(1), START, 1, MealPlanStatus.DRAFT, "v1", None, created_at
    )
    members = (_pin(2), _pin(3))
    selections = tuple(
        MealPlanMemberSelection(plan.id, member, _pin(10 + i))
        for i, member in enumerate(members)
    )
    methods = tuple(
        MealPlanMemberReferenceMethodologyPin(
            plan.id,
            member,
            _pin(20 + i),
            date(1991, 2, 1),
            None,
            None,
            Decimal("71.5"),
            "moderate",
            "test-target",
            RECORDED,
        )
        for i, member in enumerate(members)
    )
    events = []
    ordinary = []
    for day_index in range(7):
        kind = {
            0: MealSourceKind.COOK_COMPOSITION,
            2: MealSourceKind.EAT_OUT,
        }.get(day_index, MealSourceKind.COOK_RECIPE)
        event = HouseholdMealEvent(
            uuid4(),
            plan.id,
            START + timedelta(days=day_index),
            1,
            MealRole.LUNCH,
            kind,
            _pin(30) if kind is MealSourceKind.COOK_RECIPE else None,
            "outside-reference" if kind is MealSourceKind.EAT_OUT else None,
            created_at,
        )
        events.append(event)
        if kind is not MealSourceKind.COOK_COMPOSITION:
            ordinary.extend(
                Serving(uuid4(), event.id, member, Decimal("1.2"), created_at)
                for member in members
            )
    target = events[0]
    rule = DraftMealStructureRule(
        "test-rule",
        1,
        target.role,
        (
            CourseCardinality(MealCourseKind.MAIN, 1, 1),
            CourseCardinality(MealCourseKind.SIDE, 0, 1),
        ),
        RequiredCourseCoverage.PER_PARTICIPANT,
    )
    main = PersistedMealComponent(
        uuid4(), target.id, 1, MealCourseKind.MAIN, _pin(31), created_at
    )
    side = PersistedMealComponent(
        uuid4(), target.id, 2, MealCourseKind.SIDE, _pin(32), created_at
    )
    composed = PersistedMealEventComposition(
        target.id,
        rule,
        (main, side),
        (
            PersistedMemberComponentServing(
                main.id, members[0], Decimal(1), created_at
            ),
            PersistedMemberComponentServing(
                main.id, members[1], Decimal("0.987654"), created_at
            ),
            PersistedMemberComponentServing(
                side.id, members[1], Decimal("0.4"), created_at
            ),
        ),
        created_at,
    )
    return MealPlanDetail(
        plan, selections, tuple(events), tuple(ordinary), methods, (composed,)
    )


def test_graph_and_assignments_ignore_insert_ids_times_and_row_order():
    first = _week()
    second = _week(created_at=RECORDED + timedelta(days=3))
    assert first.plan.id != second.plan.id
    assert first.events[0].id != second.events[0].id
    assert (
        first.compositions[0].components[0].id
        != second.compositions[0].components[0].id
    )
    comp = second.compositions[0]
    second = replace(
        second,
        events=tuple(reversed(second.events)),
        servings=tuple(reversed(second.servings)),
        member_selections=tuple(reversed(second.member_selections)),
        reference_methodology_pins=tuple(reversed(second.reference_methodology_pins)),
        compositions=(replace(comp, servings=tuple(reversed(comp.servings))),),
    )
    projection = semantic_projection(first)
    assert projection == semantic_projection(second)
    canonical = json.dumps(
        projection, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    assert sha256(b"ffos/initial-admission/result/v1\0" + canonical).hexdigest() == (
        "d80d35d0968a2c8fac17dfbcb273ac13837ea8aab939feec4911dbde5355957a"
    )
    rows = assignment_rows(first)
    assert rows == assignment_rows(second)
    assert len(rows) == 3 + 5 * 2
    shared_key = {
        "day": START.isoformat(),
        "event_position": 1,
        "source_kind": "COOK_COMPOSITION",
    }
    assert rows[:3] == tuple(
        {
            **shared_key,
            "component_position": position,
            "member_id": str(_pin(member)),
            "recipe_version_id": str(_pin(recipe)),
            "portion": portion,
        }
        for position, member, recipe, portion in (
            (1, 2, 31, "1.000000"),
            (1, 3, 31, "0.987654"),
            (2, 3, 32, "0.400000"),
        )
    )
    assert rows[3] == {
        "day": (START + timedelta(days=1)).isoformat(),
        "event_position": 1,
        "source_kind": "COOK_RECIPE",
        "member_id": str(_pin(2)),
        "recipe_version_id": str(_pin(30)),
        "portion": "1.200000",
    }
    external = projection["events"][2]
    assert external["source_kind"] == "EAT_OUT"
    assert external["recipe_authority"] == "UNRESOLVED"
    assert len(external["servings"]) == 2
    assert "recipe_version_id" not in external and "components" not in external
    assert all(row["day"] != external["day"] for row in rows)
    encoded = json.dumps(projection)
    for value in ("1991-02-01", "test-target", "outside-reference", str(first.plan.id)):
        assert value not in encoded


def test_graph_binds_existing_semantic_facts_with_independent_member_assignments():
    detail = _week()
    expected = semantic_projection(detail)
    comp = detail.compositions[0]
    changed = replace(comp.servings[0], portion_servings=Decimal("1.000001"))
    amended = replace(
        detail, compositions=(replace(comp, servings=(changed, *comp.servings[1:])),)
    )
    assert semantic_projection(amended) != expected
    assert assignment_rows(amended)[0]["portion"] == "1.000001"
    assert assignment_rows(amended)[1:] == assignment_rows(detail)[1:]

    outside = detail.events[2]
    source_changed = tuple(
        replace(e, source_reference="different-note") if e == outside else e
        for e in detail.events
    )
    for variant in (
        replace(detail, plan=replace(detail.plan, config_version="v2")),
        replace(detail, events=source_changed),
        replace(
            detail,
            member_selections=(
                replace(detail.member_selections[0], selection_id=_pin(88)),
                detail.member_selections[1],
            ),
        ),
        replace(
            detail,
            reference_methodology_pins=(
                replace(detail.reference_methodology_pins[0], weight_kg=None),
                detail.reference_methodology_pins[1],
            ),
        ),
        replace(
            detail, compositions=(replace(comp, rule=replace(comp.rule, version=2)),)
        ),
    ):
        assert semantic_projection(variant) != expected
        assert assignment_rows(variant) == assignment_rows(detail)


def test_projection_requires_initial_draft_complete_dates_and_unique_insert_identity():
    detail = _week()
    for plan in (
        replace(detail.plan, status=MealPlanStatus.CONFIRMED),
        replace(detail.plan, revision_number=2),
        replace(detail.plan, supersedes_plan_id=uuid4()),
    ):
        with pytest.raises(ValueError):
            semantic_projection(replace(detail, plan=plan))
    with pytest.raises(ValueError):
        semantic_projection(
            replace(
                detail,
                events=detail.events[:-1],
                servings=tuple(
                    s for s in detail.servings if s.event_id != detail.events[-1].id
                ),
            )
        )
    with pytest.raises(ValueError):
        assignment_rows(
            replace(
                detail,
                servings=(
                    replace(detail.servings[0], id=detail.servings[1].id),
                    *detail.servings[1:],
                ),
            )
        )


def test_rejects_reuse_of_another_members_immutable_selection():
    detail = _week()
    first, second = detail.member_selections
    with pytest.raises(ValueError, match="schedule selection"):
        semantic_projection(
            replace(
                detail,
                member_selections=(
                    first,
                    replace(second, selection_id=first.selection_id),
                ),
            )
        )
    first_method, second_method = detail.reference_methodology_pins
    with pytest.raises(ValueError, match="methodology selection"):
        semantic_projection(
            replace(
                detail,
                reference_methodology_pins=(
                    first_method,
                    replace(
                        second_method,
                        reference_methodology_selection_id=first_method.reference_methodology_selection_id,
                    ),
                ),
            )
        )
