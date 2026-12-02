"""Semantic graph of an initial diagnostic MealPlan, independent of insert IDs."""

import json
from collections import defaultdict
from decimal import Decimal
from hashlib import sha256

from app.domain.meal_compositions import rule_snapshot_digest
from app.domain.meal_plans import (
    MealPlanDetail,
    MealPlanMemberReferenceMethodologyPin,
    MealPlanStatus,
    MealSourceKind,
)


def _portion(value: Decimal) -> str:
    if (
        not isinstance(value, Decimal)
        or not value.is_finite()
        or value <= 0
        or value.as_tuple().exponent < -6
    ):
        raise ValueError(
            "An exact positive portion of at most six decimal places is required."
        )
    return format(value, ".6f")


def _member_servings(servings) -> list[dict]:
    return [
        {"member_id": str(row.member_id), "portion": _portion(row.portion_servings)}
        for row in sorted(servings, key=lambda row: row.member_id)
    ]


def _member_snapshot_digest(pin: MealPlanMemberReferenceMethodologyPin) -> str:
    # Bind the existing persisted member snapshot without copying private values
    # to the projection. member_updated_at identifies source state, not insertion.
    snapshot = {
        "member_id": str(pin.member_id),
        "birth_date": pin.birth_date.isoformat()
        if pin.birth_date is not None
        else None,
        "sex": pin.sex,
        "height_cm": str(pin.height_cm) if pin.height_cm is not None else None,
        "weight_kg": str(pin.weight_kg) if pin.weight_kg is not None else None,
        "activity_level": pin.activity_level,
        "goal": pin.goal,
        "member_updated_at": pin.member_updated_at.isoformat(),
    }
    encoded = json.dumps(
        snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return sha256(encoded.encode("utf-8")).hexdigest()


def semantic_projection(detail: MealPlanDetail) -> dict:
    """Project the typed graph. Its owning service validates the pinned schedules."""
    if not isinstance(detail, MealPlanDetail):
        raise TypeError("A typed MealPlan graph is required.")
    plan = detail.plan
    if (
        plan.revision_number != 1
        or plan.status is not MealPlanStatus.DRAFT
        or plan.supersedes_plan_id is not None
        or not detail.compositions
        or {event.local_date for event in detail.events} != set(detail.horizon_dates)
    ):
        raise ValueError("An initial complete seven-day composed DRAFT is required.")

    # MealPlanDetail and PersistedMealEventComposition validate event/parent,
    # member, slot, course and allocation links at construction. DB PKs also
    # require distinct row identities across all the events in a proposed week.
    if len({pin.selection_id for pin in detail.member_selections}) != len(
        detail.member_selections
    ):
        raise ValueError("A member schedule selection cannot belong to two members.")
    method_ids = {
        pin.reference_methodology_selection_id
        for pin in detail.reference_methodology_pins
    }
    if len(method_ids) != len(detail.reference_methodology_pins):
        raise ValueError("A methodology selection cannot belong to two members.")
    if len({s.id for s in detail.servings}) != len(detail.servings):
        raise ValueError("Duplicate Serving identity in proposed week.")
    component_ids = [
        part.id for comp in detail.compositions for part in comp.components
    ]
    if len(set(component_ids)) != len(component_ids):
        raise ValueError("Duplicate component identity in proposed week.")

    ordinary_by_event = defaultdict(list)
    for serving in detail.servings:
        ordinary_by_event[serving.event_id].append(serving)
    composed = {comp.event_id: comp for comp in detail.compositions}
    events = []
    for event in sorted(
        detail.events, key=lambda item: (item.local_date, item.position)
    ):
        slot = {
            "day": event.local_date.isoformat(),
            "event_position": event.position,
            "role": event.role.value,
            "source_kind": event.source_kind.value,
            # A source reference may be user text. Null and a present reference
            # are different even when neither provides verified recipe authority.
            "source_reference_sha256": (
                sha256(event.source_reference.encode("utf-8")).hexdigest()
                if event.source_reference is not None
                else None
            ),
        }
        if event.source_kind is MealSourceKind.COOK_COMPOSITION:
            comp = composed[event.id]
            by_component = defaultdict(list)
            for serving in comp.servings:
                by_component[serving.component_id].append(serving)
            slot["admission_status"] = comp.admission_status
            slot["rule_snapshot_sha256"] = rule_snapshot_digest(comp.rule)
            slot["components"] = [
                {
                    "component_position": part.position,
                    "course": part.course.value,
                    "recipe_version_id": str(part.recipe_version_id),
                    "servings": _member_servings(by_component[part.id]),
                }
                for part in sorted(comp.components, key=lambda item: item.position)
            ]
        else:
            slot["servings"] = _member_servings(ordinary_by_event[event.id])
            if event.source_kind is MealSourceKind.COOK_RECIPE:
                slot["recipe_version_id"] = str(event.recipe_version_id)
            else:
                # These represented slots have no recipe-backed decision binding.
                slot["recipe_authority"] = "UNRESOLVED"
        events.append(slot)

    return {
        "household_id": str(plan.household_id),
        "week_start": plan.week_start.isoformat(),
        "revision_number": plan.revision_number,
        "status": plan.status.value,
        "config_version": plan.config_version,
        "member_selections": [
            {"member_id": str(pin.member_id), "selection_id": str(pin.selection_id)}
            for pin in sorted(detail.member_selections, key=lambda item: item.member_id)
        ],
        "methodology_pins": [
            {
                "member_id": str(pin.member_id),
                "reference_methodology_selection_id": str(
                    pin.reference_methodology_selection_id
                ),
                "member_snapshot_sha256": _member_snapshot_digest(pin),
            }
            for pin in sorted(
                detail.reference_methodology_pins, key=lambda item: item.member_id
            )
        ],
        "events": events,
    }


def assignment_rows(detail: MealPlanDetail) -> tuple[dict, ...]:
    """The actual recipe-backed decisions in semantic slot/component/member order."""
    rows = []
    for slot in semantic_projection(detail)["events"]:
        key = {field: slot[field] for field in ("source_kind", "day", "event_position")}
        if slot["source_kind"] == MealSourceKind.COOK_RECIPE.value:
            rows.extend(
                {**key, "recipe_version_id": slot["recipe_version_id"], **serving}
                for serving in slot["servings"]
            )
        elif slot["source_kind"] == MealSourceKind.COOK_COMPOSITION.value:
            for part in slot["components"]:
                rows.extend(
                    {
                        **key,
                        "component_position": part["component_position"],
                        "recipe_version_id": part["recipe_version_id"],
                        **serving,
                    }
                    for serving in part["servings"]
                )
    return tuple(rows)
