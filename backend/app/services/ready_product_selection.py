"""One independently cleared edible component, never a recipe or a complete meal."""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, DecimalException, localcontext
from hashlib import sha256
from uuid import UUID

from app.domain.composite_lunch_selection import LunchSelectionStatus
from app.domain.food_composition import calculation_context
from app.domain.initial_admission_receipt import HistoricalMaterial, HistoricalPin
from app.domain.meal_compositions import MealCourseKind
from app.services.initial_week_pool import _unique_pairs
from app.services.ready_product_nutrition import ready_food_facts
from app.services.reference_methodology import _age_years
from app.services.single_lunch_preview import (
    LunchPreviewUnavailable,
    PreviewFailure,
    _id,
    _json_bytes,
    _read_slot,
    _scope_document,
    _verified_json,
)


@dataclass(frozen=True)
class ReadyPortion:
    member_id: UUID
    food_id: UUID
    code: str
    composition_id: UUID
    version: int
    profile_id: UUID
    course: MealCourseKind
    grams: Decimal
    nutrients: tuple[tuple[str, str, Decimal], ...]
    decision: HistoricalPin
    evidence: HistoricalPin


@dataclass(frozen=True)
class ReadySelection:
    release: HistoricalPin
    portions: tuple[ReadyPortion, ...]
    held: tuple[tuple[str, str], ...]

    @property
    def status(self) -> LunchSelectionStatus:
        if self.portions:
            return LunchSelectionStatus.PROPOSED
        if self.held and all(reason == "EXCLUDED" for _, reason in self.held):
            return LunchSelectionStatus.INFEASIBLE
        return LunchSelectionStatus.MISSING_EVIDENCE


def _now():
    return datetime.now(UTC)


def _require(condition):
    if not condition:
        raise ValueError("Invalid ready-product release")


def _pin(row):
    pin = HistoricalPin(**row)
    _require(
        all(type(x) is str and x.strip() for x in (pin.id, pin.revision, pin.sha256))
    )
    _require(re.fullmatch("[0-9a-f]{64}", pin.sha256))
    return pin


def _index(release, materials):
    seen = set()
    result = {}
    for material in (release, *materials):
        _require(
            type(material) is HistoricalMaterial
            and type(material.content) is bytes
            and material.content
        )
        key = material.id, material.revision
        _require(key not in seen and all(type(x) is str and x.strip() for x in key))
        seen.add(key)
        result[material.pin()] = material
    return result


_AXES = ("ready", "safe_use", "rights", "role", "portion", "nutrition")
_FIELDS = {
    "scope_sha256",
    "reviewer",
    "evidence",
    "food",
    "composition_version",
    "fingerprint",
    "member",
    "edible_g",
    "composition",
    "form",
    *_AXES,
}


def _subject(slot, scope_hash, row, subjects):
    # Register a recognizable key before any row-local hold. Otherwise a
    # contradictory denial could disappear because its evidence is incomplete.
    if not isinstance(row, dict) or row.get("scope_sha256") != scope_hash:
        return None, "SUBJECT"
    if not {"member", "food", "composition_version", "edible_g"} <= row.keys():
        return None, "IDENTITY"
    if type(row["member"]) is not str or type(row["food"]) is not str:
        return None, "IDENTITY"
    member, food = UUID(row["member"]), UUID(row["food"])
    version, text = row["composition_version"], row["edible_g"]
    if (
        not _id(food)
        or member not in slot.member_ids
        or type(version) not in (int, str, Decimal)
    ):
        return None, "IDENTITY"
    if type(text) not in (int, str, Decimal):
        return None, "MASS"
    # Recognize numerically identical denials even when the encoding itself
    # cannot authorize a serving. Never pass a coerced version to a repository.
    number, grams = Decimal(version), Decimal(text)
    if not number.is_finite() or number < 1:
        return None, "IDENTITY"
    if not grams.is_finite() or grams <= 0:
        return None, "MASS"
    identity = member, food, number, grams
    if identity in subjects:
        raise LunchPreviewUnavailable(PreviewFailure.EDITION, stage="duplicate")
    subjects.add(identity)
    if (
        type(version) is not int
        or str(food) != row["food"]
        or str(member) != row["member"]
    ):
        return None, "IDENTITY"
    if type(text) is not str or not re.fullmatch(
        r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", text
    ):
        return None, "MASS"
    subject = member, food, version, grams
    return subject, None


def _portion(scope, slot, course, subject, pin, row, editions, available, cache):
    member, food, version, grams = subject
    if row.keys() != _FIELDS:
        return None, "SUBJECT"
    evidence = _pin(row["evidence"])
    if editions.setdefault((evidence.id, evidence.revision), evidence) != evidence:
        raise LunchPreviewUnavailable(PreviewFailure.EDITION, stage="collision")
    if (
        evidence not in available
        or type(row["reviewer"]) is not str
        or not row["reviewer"].strip()
    ):
        return None, "EVIDENCE"
    if food in slot.exclusions_by_member[member]:
        return None, "EXCLUDED"
    if row["composition"] != [str(food)] or row["form"] != "UNCHANGED_EDIBLE":
        return None, "FORM"
    for axis in _AXES:
        if row[axis] != "APPROVED":
            return None, axis.upper()
    key = food, version
    if key not in cache:
        cache[key] = ready_food_facts(scope, food, version)
    facts = cache[key]
    if facts.fingerprint != row["fingerprint"]:
        return None, "PROFILE"
    return ReadyPortion(
        member,
        food,
        facts.code,
        facts.composition_id,
        version,
        facts.profile_id,
        course,
        grams,
        facts.portion(grams),
        pin,
        evidence,
    ), None


def _choose(scope, slot, course, context, release, doc, materials):
    _require(type(doc["decisions"]) is list)
    pins = tuple(_pin(p) for p in doc["decisions"])
    _require(len({(p.id, p.revision) for p in (*pins, release)}) == len(pins) + 1)
    _require(all(p in materials for p in pins))
    protected = frozenset((*pins, release))
    available = materials.keys() - protected
    context_hash = sha256(_json_bytes(context)).hexdigest()
    pools = {m: {} for m in sorted(slot.member_ids)}
    held = []
    editions = {(p.id, p.revision): p for p in materials}
    cache = {}
    chosen_versions = {}
    subjects = set()
    for pin in sorted(pins, key=lambda x: x.reference()):
        # Index keys are exact byte pins. Keep noncanonical JSON numbers
        # exact for duplicate detection, never for a positive grant.
        row = json.loads(
            materials[pin].content, object_pairs_hook=_unique_pairs, parse_float=Decimal
        )
        try:
            subject, reason = _subject(slot, context_hash, row, subjects)
            item = None
            if subject is not None:
                item, reason = _portion(
                    scope, slot, course, subject, pin, row, editions, available, cache
                )
        except LunchPreviewUnavailable:
            raise
        except (ValueError, TypeError, DecimalException, OverflowError, RecursionError):
            item, reason = None, "INVALID_EVIDENCE"
        if item is None:
            held.append((pin.reference(), reason))
            continue
        _require(
            chosen_versions.setdefault(item.food_id, item.composition_id)
            == item.composition_id
        )
        # Sorted independent decision pins break ties between approved portions.
        pools[item.member_id].setdefault((item.code, item.food_id), item)
    if not all(pools.values()):
        return ReadySelection(release, (), tuple(held))
    left, right = pools.values()
    common = left.keys() & right.keys()
    return ReadySelection(
        release,
        tuple(pool[min(common or pool.keys())] for pool in (left, right)),
        tuple(held),
    )


class ReadyProductSelector:
    """Select a component on one isolated SQLite snapshot and one held release."""

    code = "READY_PRODUCT"
    version = 1

    def __init__(self, read, tables, release, materials, holder):
        self._read = read
        self._tables = tables
        self._release = release
        self._materials = tuple(materials)
        self._holder = holder

    def select(self, household, day, position, course, additional=None):
        extra = {} if additional is None else additional
        if (
            not _id(household)
            or type(day) is not date
            or type(position) is not int
            or position < 1
            or type(course) is not MealCourseKind
            or not isinstance(extra, Mapping)
            or not all(
                _id(m) and type(ids) is frozenset and all(_id(i) for i in ids)
                for m, ids in extra.items()
            )
        ):
            raise LunchPreviewUnavailable(PreviewFailure.INVALID, stage="request")
        hold = getattr(self._holder, "try_hold_current", None)
        if self._release is None or not callable(hold):
            raise LunchPreviewUnavailable(PreviewFailure.NO_SOURCE, stage="source")
        try:
            week = day - timedelta(days=day.weekday())
            result = None
            with localcontext(calculation_context()), self._read() as scope:
                slot = _read_slot(
                    scope, household, week, day, position, extra, _now, self._tables
                )
                ages = {
                    m.id: _age_years(m, local_date=day)
                    for m in scope.members.list_members(household)
                }
                _require(
                    len(slot.member_ids) == 2
                    and all((ages[m] or 0) >= 18 for m in slot.member_ids)
                )
                context = _scope_document(household, week, slot, rule=self)
                context["course"] = course.value
                with hold(household, week) as lease:
                    if lease is None:
                        raise LunchPreviewUnavailable(
                            PreviewFailure.BUSY, stage="source"
                        )
                    materials = _index(self._release, self._materials)
                    pin = lease.current_pin()
                    doc = _verified_json(self._release, pin)
                    _require(
                        doc.keys() == {"scope", "expires_at", "decisions"}
                        and _json_bytes(doc["scope"]) == _json_bytes(context)
                    )
                    expires = datetime.fromisoformat(doc["expires_at"])
                    _require(expires > _now())
                    selection = _choose(
                        scope, slot, course, context, pin, doc, materials
                    )
                    _require(lease.current_pin() == pin and expires > _now())
                    result = selection
            _require(result is not None)
            return result
        except LunchPreviewUnavailable:
            raise
        except (
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            OverflowError,
            DecimalException,
            OSError,
            RecursionError,
        ) as exc:
            raise LunchPreviewUnavailable(
                PreviewFailure.EDITION, stage="ready_product"
            ) from exc
