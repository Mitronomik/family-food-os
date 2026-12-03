"""Bind the candidates actually scored by the internal writer to their archived edition."""

import json
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from decimal import Decimal
from enum import Enum
from uuid import UUID

from app.domain.composite_lunch_selection import QualifiedLunchStructure
from app.services.culinary_lunch import PITTA_LUNCH
from app.services.initial_week_qualification import CurrentAdmissionUnavailable


def _canonical(value):
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("Non-finite candidate quantity.")
        number = format(value, "f")
        if "." in number:
            number = number.rstrip("0").rstrip(".")
        return "0" if value.is_zero() else number
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return {
            field.name: _canonical(getattr(value, field.name))
            for field in fields(value)
        }
    if isinstance(value, Mapping):
        result = {}
        for key, item in value.items():
            name = _canonical(key)
            if type(name) is not str or name in result:
                raise ValueError("Invalid candidate option key.")
            result[name] = _canonical(item)
        return result
    if isinstance(value, frozenset):
        return sorted(_canonical(item) for item in value)
    if isinstance(value, tuple):
        return [_canonical(item) for item in value]
    if value is None or type(value) in (str, bool, int):
        return value
    raise ValueError("Unsupported candidate option field.")


def slot_pool_projection(slot, options):
    """Preserve the complete ordered offers; generated plan and event IDs are not source identity."""
    if not isinstance(options, tuple) or not all(
        isinstance(option, QualifiedLunchStructure)
        and (option.plan_id, option.event_id) == (slot.plan_id, slot.event_id)
        for option in options
    ):
        raise CurrentAdmissionUnavailable("Варианты относятся к другому приёму пищи.")
    try:
        offered = [
            {
                field.name: _canonical(getattr(option, field.name))
                for field in fields(option)
                if field.name not in ("plan_id", "event_id")
            }
            for option in options
        ]
    except (TypeError, ValueError, RecursionError) as exc:
        raise CurrentAdmissionUnavailable(
            "Невозможно восстановить область вариантов."
        ) from exc
    return {
        "day": slot.day.isoformat(),
        "position": slot.position,
        "role": slot.role.value,
        "occurrence": slot.occurrence,
        "members": sorted(map(str, slot.member_ids)),
        "options": offered,
    }


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate candidate snapshot key.")
        result[key] = value
    return result


def _same_or_narrower_offer(old, current):
    if old["rule"]["code"] != PITTA_LUNCH.code:
        return json.dumps(old, sort_keys=True) == json.dumps(current, sort_keys=True)
    remaining = {c["recipe_version_id"] for c in current["components"]}

    def restrict(offers):
        return {
            member: {v: value for v, value in choices.items() if v in remaining}
            for member, choices in offers.items()
        }

    projected = {
        **old,
        "components": [
            c for c in old["components"] if c["recipe_version_id"] in remaining
        ],
        "fixed_factors_by_member": restrict(old["fixed_factors_by_member"]),
    }
    joint = old["joint_portions"]
    if joint is not None:
        projected["joint_portions"] = {
            **joint,
            "choices_by_member": restrict(joint["choices_by_member"]),
        }
    return json.dumps(projected, sort_keys=True) == json.dumps(current, sort_keys=True)


def _check_saved_filters(old, current):
    field = "culinary_scored_options"
    if field not in old and field not in current:
        return
    if not any(o["rule"]["code"] == PITTA_LUNCH.code for o in old["options"]):
        raise ValueError("Unexpected filter for a legacy pool")
    before = iter(old.get(field, old["options"]))
    for offer in current.get(field, current["options"]):
        if not any(_same_or_narrower_offer(item, offer) for item in before):
            raise ValueError("Rechecked offers broaden or reorder the saved domain")


def verify_scored_pools(candidate_bytes, scored_slots, *, same_saved_receipt=False):
    """The source owner's immutable original must independently contain the complete finite pools."""
    try:
        original = json.loads(
            candidate_bytes.decode("utf-8"), object_pairs_hook=_unique_pairs
        )
        declared = original["initial_slot_pools_v1"]
        # Both full offer lists must still match. Only after independently
        # reconstructing the *same* saved receipt and its original qualifications
        # may unrelated withdrawals narrow a fallback pool without invalidating use.
        if same_saved_receipt:
            for old, current in zip(declared, scored_slots, strict=True):
                _check_saved_filters(old, current)
            declared = [
                {k: v for k, v in slot.items() if k != "culinary_scored_options"}
                for slot in declared
            ]
            scored_slots = [
                {k: v for k, v in slot.items() if k != "culinary_scored_options"}
                for slot in scored_slots
            ]
        # JSON encoding distinguishes true from 1, which Python container equality does not.
        expected = json.dumps(
            declared, sort_keys=True, separators=(",", ":"), allow_nan=False
        )
        actual = json.dumps(
            scored_slots, sort_keys=True, separators=(",", ":"), allow_nan=False
        )
    except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as exc:
        raise CurrentAdmissionUnavailable(
            "В закреплённом снимке нет восстановимого набора вариантов."
        ) from exc
    if expected != actual:
        raise CurrentAdmissionUnavailable(
            "Варианты подбора расходятся с исходной редакцией кандидатов."
        )
