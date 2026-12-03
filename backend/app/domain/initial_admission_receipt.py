"""Canonical v1 receipt for an internal initial DRAFT. Authority is resolved separately."""

import hashlib
import json
import re
from dataclasses import dataclass
from uuid import UUID

from app.domain.initial_admission_projection import assignment_rows, semantic_projection
from app.domain.meal_plans import MealPlanDetail, MealPlanStatus


@dataclass(frozen=True)
class HistoricalPin:
    id: str
    revision: str
    sha256: str

    def reference(self) -> str:
        return json.dumps(
            [self.id, self.revision, self.sha256],
            ensure_ascii=False,
            separators=(",", ":"),
        )


@dataclass(frozen=True)
class HistoricalMaterial:
    id: str
    revision: str
    content: bytes

    def pin(self) -> HistoricalPin:
        return HistoricalPin(
            self.id, self.revision, hashlib.sha256(self.content).hexdigest()
        )

    def matches(self, pin: HistoricalPin) -> bool:
        return (
            self.id == pin.id
            and self.revision == pin.revision
            and isinstance(self.content, bytes)
            and bool(self.content)
            and hashlib.sha256(self.content).hexdigest() == pin.sha256
        )


class InitialAdmissionReceiptError(ValueError):
    """The stored receipt is malformed, ambiguous or does not bind this plan."""


@dataclass(frozen=True)
class InitialAdmissionReceipt:
    payload_json: str
    payload_sha256: str
    input_digest: str
    result_digest: str


_CODE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*", re.ASCII)
_SHA256 = re.compile(r"[0-9a-f]{64}", re.ASCII)
_AMOUNT = re.compile(r"(?:0|[1-9][0-9]*)\.[0-9]{6}", re.ASCII)
# CompositeLunchSelectionService multiplies a six-place EER by a six-place energy share.
_MEAL_ENERGY_AMOUNT = re.compile(r"(?:0|[1-9][0-9]*)\.[0-9]{12}", re.ASCII)
_AXES = frozenset(
    {"COMPOSITION", "ROLE_COMPATIBILITY", "TECHNOLOGY", "PORTION", "NUTRITION"}
)
_COMPOSED_AXES = _AXES | {"STRUCTURE"}
_LOCATION = {"source_kind", "day", "event_position", "member_id"}


def _require(condition, reason):
    if not condition:
        raise InitialAdmissionReceiptError(reason)


def _json(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def _digest(domain, value):
    body = _json(value).encode("utf-8")
    return hashlib.sha256(
        f"ffos/initial-admission/{domain}/v1".encode("ascii") + b"\0" + body
    ).hexdigest()


def assignment_scope_digest(row: dict) -> str:
    """Identify a concrete application, including exact recipe version and quantity."""
    return _digest("result", {"assignment": row})


def _object(value, keys):
    _require(
        type(value) is dict and value.keys() == set(keys), "Unexpected receipt fields."
    )


def _array(value):
    _require(type(value) is list, "Expected a receipt array.")
    return value


def _code(value):
    _require(
        type(value) is str and _CODE.fullmatch(value), "Invalid machine identifier."
    )
    return value


def _hash(value):
    _require(type(value) is str and _SHA256.fullmatch(value), "Invalid SHA-256.")
    return value


def _uuid(value):
    try:
        decoded = UUID(value) if type(value) is str else None
    except ValueError:
        decoded = None
    _require(
        decoded is not None and decoded.version == 4 and str(decoded) == value,
        "Invalid canonical UUID.",
    )
    return value


def _identity(value):
    _code(value["id"])
    return value["id"], _code(value["revision"])


def _reference(value):
    _object(value, {"id", "revision", "sha256"})
    _identity(value)
    _hash(value["sha256"])
    return value


def _sorted_set(values):
    _require(len(values) == len(set(values)), "Duplicate entry in a receipt set.")
    return sorted(values)


def _targets(value, member, occupied_slots):
    ordered = {}
    for row in _array(value):
        _require(type(row) is dict, "Invalid target.")
        fields = {"code", "unit", "period", "value"}
        meal_target = row.get("period") == "MEAL"
        if meal_target:
            fields.update({"day", "event_position"})
        _object(row, fields)
        code = _code(row["code"])
        unit, period, amount = row["unit"], row["period"], row["value"]
        if unit is not None:
            _code(unit)
        _require(period in (None, "DAY", "MEAL", "WEEK"), "Invalid target period.")
        if amount is not None:
            amount_format = (
                _MEAL_ENERGY_AMOUNT
                if meal_target and code == "ENERGY_KCAL" and unit == "kcal"
                else _AMOUNT
            )
            _require(
                unit is not None
                and period is not None
                and type(amount) is str
                and amount_format.fullmatch(amount),
                "Known targets need an exact amount, unit and period.",
            )
        day, position = row.get("day", ""), row.get("event_position", 0)
        if meal_target:
            _require(
                type(day) is str
                and type(position) is int
                and (member, day, position) in occupied_slots,
                "Meal target does not belong to an assigned slot.",
            )
        key = (code, unit or "", period or "", day, position)
        _require(key not in ordered, "Duplicate target.")
        ordered[key] = row
    _require(ordered, "Missing target facts.")
    return [ordered[key] for key in sorted(ordered)]


def _inputs(detail, value, projection):
    _object(
        value,
        {
            "planner_version",
            "config_version",
            "canonical_version",
            "household_id",
            "week_start",
            "members",
            "candidates",
            "policy",
        },
    )
    _code(value["planner_version"])
    _code(value["config_version"])
    _require(
        type(value["canonical_version"]) is int
        and value["canonical_version"] == 1
        and value["household_id"] == str(detail.plan.household_id)
        and value["week_start"] == detail.plan.week_start.isoformat()
        and value["config_version"] == detail.plan.config_version,
        "Input identity or version differs from the plan.",
    )
    _reference(value["candidates"])
    _reference(value["policy"])
    selections = {
        str(r.member_id): str(r.selection_id) for r in detail.member_selections
    }
    methods = {
        str(r.member_id): str(r.reference_methodology_selection_id)
        for r in detail.reference_methodology_pins
    }
    occupied_slots = {
        (serving["member_id"], event["day"], event["event_position"])
        for event in projection["events"]
        for component in event.get("components", [event])
        for serving in component["servings"]
    }
    members = {}
    for row in _array(value["members"]):
        _object(
            row,
            {
                "member_id",
                "selection_id",
                "methodology_id",
                "stored",
                "additional",
                "targets",
            },
        )
        member = _uuid(row["member_id"])
        _require(
            member not in members
            and member in selections
            and member in methods
            and row["selection_id"] == selections[member]
            and row["methodology_id"] == methods[member],
            "Member or immutable pins differ from the plan.",
        )
        members[member] = {
            **row,
            "targets": _targets(row["targets"], member, occupied_slots),
            **{
                name: _sorted_set([_uuid(v) for v in _array(row[name])])
                for name in ("stored", "additional")
            },
        }
    _require(
        members and members.keys() == selections.keys() == methods.keys(),
        "Incomplete member pins.",
    )
    return {**value, "members": [members[key] for key in sorted(members)]}


def _bases(value):
    result = {}
    sources = {}
    for row in _array(value):
        _object(row, {"id", "revision", "axis", "sha256", "evidence", "scope"})
        identity = _identity(row)
        _require(identity not in result, "Duplicate decision edition.")
        axis = _code(row["axis"])
        _require(axis in _COMPOSED_AXES, "Unknown decision axis.")
        _hash(row["sha256"])
        evidence = _reference(row["evidence"])
        source = _identity(evidence)
        _require(
            sources.setdefault(source, evidence["sha256"]) == evidence["sha256"],
            "Conflicting evidence for one edition.",
        )
        scope = _sorted_set([_hash(item) for item in _array(row["scope"])])
        _require(scope, "Empty application scope.")
        result[identity] = {**row, "scope": scope}
    return result


def _location(row):
    fields = _LOCATION | (
        {"component_position"} if row["source_kind"] == "COOK_COMPOSITION" else set()
    )
    return {name: row[name] for name in fields}


def _bindings(value, bases, rows):
    # The projection already enforces semantic ordering of slots, courses and recipients.
    expected = {_json(_location(row)): row for row in rows}
    applied = {identity: set() for identity in bases}
    by_assignment = {}
    for binding in _array(value):
        _require(type(binding) is dict, "Invalid assignment binding.")
        fields = _LOCATION | (
            {"component_position"}
            if binding.get("source_kind") == "COOK_COMPOSITION"
            else set()
        )
        _object(binding, fields | {"bases"})
        _require(
            binding["source_kind"] in ("COOK_RECIPE", "COOK_COMPOSITION")
            and type(binding["day"]) is str
            and type(binding["event_position"]) is int
            and (
                "component_position" not in fields
                or type(binding["component_position"]) is int
            ),
            "Invalid assignment location.",
        )
        _uuid(binding["member_id"])
        location = _location(binding)
        key = _json(location)
        _require(
            key in expected and key not in by_assignment,
            "Missing or duplicate assignment identity.",
        )
        scope_hash = assignment_scope_digest(expected[key])
        axes = set()
        refs = {}
        for ref in _array(binding["bases"]):
            _object(ref, {"id", "revision"})
            identity = _identity(ref)
            basis = bases.get(identity)
            _require(
                basis is not None
                and identity not in refs
                and scope_hash in basis["scope"],
                "Decision does not cover this assignment.",
            )
            axes.add(basis["axis"])
            applied[identity].add(scope_hash)
            refs[identity] = ref
        required = (
            _COMPOSED_AXES if binding["source_kind"] == "COOK_COMPOSITION" else _AXES
        )
        _require(axes == required, "Required decision axes differ from the assignment.")
        by_assignment[key] = {**location, "bases": [refs[i] for i in sorted(refs)]}
    _require(by_assignment.keys() == expected.keys(), "Incomplete assignment bindings.")
    _require(
        all(used == set(bases[i]["scope"]) for i, used in applied.items()),
        "Unused decision or application.",
    )
    return [by_assignment[key] for key in expected]


def make_initial_receipt(
    detail: MealPlanDetail, *, inputs, bases, bindings
) -> InitialAdmissionReceipt:
    """Bind normalized inputs and applications to an already constructed semantic graph."""
    _require(
        isinstance(detail, MealPlanDetail)
        and detail.plan.status is MealPlanStatus.DRAFT
        and detail.plan.revision_number == 1
        and detail.plan.supersedes_plan_id is None
        and detail.compositions,
        "Initial admission requires a first composed DRAFT.",
    )
    try:
        projection = semantic_projection(detail)
        rows = assignment_rows(detail)
    except ValueError as exc:
        raise InitialAdmissionReceiptError(
            "Invalid initial MealPlan projection."
        ) from exc
    normalized_inputs = _inputs(detail, inputs, projection)
    decisions = _bases(bases)
    bound = _bindings(bindings, decisions, rows)
    result_digest = _digest("result", projection)
    payload = {
        "version": 1,
        "inputs": normalized_inputs,
        "bases": [decisions[i] for i in sorted(decisions)],
        "bindings": bound,
        "result_digest": result_digest,
    }
    return InitialAdmissionReceipt(
        _json(payload),
        _digest("payload", payload),
        _digest("input", normalized_inputs),
        result_digest,
    )


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "Duplicate JSON object key.")
        result[key] = value
    return result


def read_initial_receipt(
    detail: MealPlanDetail, payload_json: str, payload_sha256: str
) -> InitialAdmissionReceipt:
    """Replay the exact stored bytes; never repair or upgrade malformed history."""
    _hash(payload_sha256)
    _require(type(payload_json) is str, "Invalid receipt payload.")
    try:
        payload = json.loads(payload_json, object_pairs_hook=_unique_pairs)
        _object(payload, {"version", "inputs", "bases", "bindings", "result_digest"})
        _require(
            type(payload["version"]) is int and payload["version"] == 1,
            "Unknown receipt format.",
        )
        restored = make_initial_receipt(
            detail,
            inputs=payload["inputs"],
            bases=payload["bases"],
            bindings=payload["bindings"],
        )
        _require(
            restored.payload_json == payload_json
            and restored.payload_sha256 == payload_sha256,
            "Receipt bytes, graph or digest do not match.",
        )
        return restored
    except InitialAdmissionReceiptError:
        raise
    except (ValueError, RecursionError, UnicodeError) as exc:
        raise InitialAdmissionReceiptError("Invalid receipt encoding.") from exc
