"""Current source boundary for an internal, first composed MealPlan.

The source owner holds a stable edition and its utilization rights through the
caller's actual commit. No production provider or mutable permission flag is
registered by this module.
"""

import hashlib
import json
from collections.abc import Mapping
from contextlib import AbstractContextManager, ExitStack, contextmanager
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from app.domain.composite_lunch_selection import QualifiedLunchStructure
from app.domain.initial_admission_projection import assignment_rows, semantic_projection
from app.domain.initial_admission_receipt import (
    assignment_scope_digest,
    make_initial_receipt,
)
from app.domain.meal_patterns import MealRole
from app.domain.meal_plans import MealPlanDetail
from app.services.initial_admission_history import (
    HistoricalPin,
    InitialAdmissionArchive,
)
from app.services.meal_plan_contracts import MealPlanPersistenceConflictError


class CurrentAdmissionUnavailable(MealPlanPersistenceConflictError):
    """No current, commit-safe authority for the requested use."""


@dataclass(frozen=True)
class InitialMemberScope:
    selection_id: UUID
    methodology_id: UUID
    profile_digest: str
    daily_targets: tuple[tuple[str, str, str | None], ...]


@dataclass(frozen=True)
class InitialWeekSlot:
    plan_id: UUID
    event_id: UUID
    day: date
    position: int
    occurrence: int
    role: MealRole
    member_ids: tuple[UUID, ...]
    targets_kcal: Mapping[UUID, Decimal]
    exclusions_by_member: Mapping[UUID, frozenset[UUID]]
    member_scopes: Mapping[UUID, InitialMemberScope]


@dataclass(frozen=True)
class CurrentDecision:
    axis: str
    decision: HistoricalPin
    evidence: HistoricalPin


class InitialWeekEpoch(Protocol):
    policy: HistoricalPin
    candidates: HistoricalPin

    def options_for_slot(
        self, slot: InitialWeekSlot
    ) -> tuple[QualifiedLunchStructure, ...]:
        """Resolve the pinned alternatives against the actual slot and recipients."""
        ...

    def decisions_for(
        self, assignment: dict, *, inputs: dict, graph: dict
    ) -> tuple[CurrentDecision, ...]:
        """Return the owner's currently applicable decisions for this exact assignment."""
        ...


class InitialWeekAuthority(InitialAdmissionArchive, Protocol):
    def hold_current(
        self, household_id: UUID, week_start: date
    ) -> AbstractContextManager[InitialWeekEpoch]:
        """Serialize revocation and material/rights changes through consumer commit."""
        ...


@contextmanager
def hold_current_admission(authority, household_id, week_start):
    with ExitStack() as stack:
        try:
            epoch = stack.enter_context(
                authority.hold_current(household_id, week_start)
            )
        except OSError as exc:
            raise CurrentAdmissionUnavailable(
                "Не удалось открыть текущую редакцию допуска."
            ) from exc
        if epoch is None:
            raise CurrentAdmissionUnavailable(
                "Редакция допуска для этой недели недоступна."
            )
        yield epoch


def qualification_reference(pin: HistoricalPin) -> str:
    """The selector's opaque pin names an exact decision even if two editions have identical bytes."""
    return json.dumps(
        [pin.id, pin.revision, pin.sha256], ensure_ascii=False, separators=(",", ":")
    )


def nutrition_fingerprint(profile) -> str:
    """Bind canonical quantities, unknowns, calculation versions and exact input pins."""
    values = []
    for item in profile.per_base_serving:
        amount = item.amount
        encoded_amount = None
        if amount is not None:
            encoded_amount = format(amount, "f")
            if "." in encoded_amount:
                encoded_amount = encoded_amount.rstrip("0").rstrip(".")
            if amount.is_zero():
                encoded_amount = "0"
        values.append([item.code, encoded_amount])
    content = {
        "recipe": str(profile.recipe_version_id),
        "registry": profile.registry_version,
        "set": profile.nutrient_set_version,
        "method": profile.recipe_calculation_version,
        "composition": getattr(profile, "composition_calculation_version", None),
        "bindings": sorted(
            (str(pin.recipe_ingredient_id), str(pin.composition_version_id))
            for pin in getattr(profile, "bindings", ())
        ),
        "values": values,
    }
    encoded = json.dumps(
        content, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    return hashlib.sha256(
        b"FamilyFoodOS.initial-week.nutrition.v1\0" + encoded
    ).hexdigest()


def current_receipt(
    detail: MealPlanDetail, inputs: dict, epoch: InitialWeekEpoch, selected_pins
):
    if (asdict(epoch.policy), asdict(epoch.candidates)) != (
        inputs["policy"],
        inputs["candidates"],
    ):
        raise CurrentAdmissionUnavailable(
            "Редакция допуска или набора кандидатов изменилась."
        )
    graph = semantic_projection(detail)
    bases = {}
    bindings = []
    for assignment in assignment_rows(detail):
        fingerprint = assignment_scope_digest(assignment)
        try:
            grants = epoch.decisions_for(
                assignment.copy(), inputs=deepcopy(inputs), graph=deepcopy(graph)
            )
        except OSError as exc:
            raise CurrentAdmissionUnavailable(
                "Недоступен источник решений о назначениях."
            ) from exc
        if not isinstance(grants, tuple) or not grants:
            raise CurrentAdmissionUnavailable(
                "Отсутствует актуальный допуск назначения."
            )
        refs = []
        for grant in grants:
            if (
                not isinstance(grant, CurrentDecision)
                or not isinstance(grant.decision, HistoricalPin)
                or not isinstance(grant.evidence, HistoricalPin)
            ):
                raise CurrentAdmissionUnavailable(
                    "Источник вернул неподтверждённое решение."
                )
            pin = grant.decision
            if grant.axis == "ROLE_COMPATIBILITY" and selected_pins[
                assignment["day"], assignment["event_position"]
            ] != qualification_reference(pin):
                raise CurrentAdmissionUnavailable(
                    "Основание совместимости отличается от выбранного варианта."
                )
            key = (pin.id, pin.revision)
            material = {
                **asdict(pin),
                "axis": grant.axis,
                "evidence": asdict(grant.evidence),
            }
            if key not in bases:
                bases[key] = (material, [])
            elif bases[key][0] != material:
                raise CurrentAdmissionUnavailable(
                    "Одна редакция решения имеет несовместимые основания."
                )
            bases[key][1].append(fingerprint)
            refs.append({"id": pin.id, "revision": pin.revision})
        location = {
            key: value
            for key, value in assignment.items()
            if key not in ("recipe_version_id", "portion")
        }
        bindings.append({**location, "bases": refs})
    return make_initial_receipt(
        detail,
        inputs=inputs,
        bases=[{**basis, "scope": scope} for basis, scope in bases.values()],
        bindings=bindings,
    )
