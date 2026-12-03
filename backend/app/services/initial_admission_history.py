"""Replay the source pins of one historical initial MealPlan admission."""

import json
from dataclasses import dataclass
from datetime import date
from typing import Protocol
from uuid import UUID

from app.domain.initial_admission_projection import assignment_rows, semantic_projection
from app.domain.initial_admission_receipt import (
    HistoricalMaterial as HistoricalMaterial,
)
from app.domain.initial_admission_receipt import (
    HistoricalPin as HistoricalPin,
)
from app.domain.initial_admission_receipt import (
    InitialAdmissionReceipt,
    assignment_scope_digest,
)
from app.domain.meal_plans import MealPlanDetail
from app.services.culinary_lunch import PITTA_LUNCH, verify_archived_lunches
from app.services.meal_plan_contracts import MealPlanPersistenceError


class InitialAdmissionHistoryUnavailable(MealPlanPersistenceError):
    """The household cannot currently retrieve a necessary historical artifact."""


class InitialAdmissionHistoryInvalid(MealPlanPersistenceError):
    """Available historical material contradicts this specific plan or receipt."""


@dataclass(frozen=True)
class HistoricalPlanContext:
    """Immutable verified input and graph for applying an archived decision.

    Graph bytes include meal roles, courses, the structure rule, every portion
    and the pinned member snapshot fingerprints. Input bytes include the
    corresponding member targets and both effective exclusion sets. Neither
    projection exposes the underlying personal profile or free text.
    """

    inputs_json: str
    graph_json: str
    input_digest: str
    result_digest: str


@dataclass(frozen=True)
class HistoricalQualification:
    axis: str
    decision: HistoricalMaterial
    evidence: HistoricalMaterial
    applicable_assignments: frozenset[str]
    input_digest: str
    result_digest: str


class InitialAdmissionArchive(Protocol):
    """Read-only boundary to the owner of the pinned evidence, scoped by Household.

    An adapter must authorize historical access and decode the original edition.
    The candidate snapshot must restore candidates, ordering and tie-breaking
    for the pinned algorithm and configuration. It cannot return opaque bytes
    it cannot interpret. The adapter runs inside the authorized project boundary.
    No public or production source is registered here.
    """

    def restore_snapshot(
        self,
        household_id: UUID,
        week_start: date,
        kind: str,
        pin: HistoricalPin,
        context: HistoricalPlanContext,
    ) -> HistoricalMaterial | None: ...

    def restore_qualification(
        self,
        household_id: UUID,
        week_start: date,
        policy: HistoricalPin,
        candidates: HistoricalPin,
        decision: HistoricalPin,
        context: HistoricalPlanContext,
        assignments: tuple[dict, ...],
    ) -> HistoricalQualification | None:
        """Resolve the scope of the archived decision on candidate assignments.

        Derive axis, evidence and applicability from the source owner's actual
        record against the supplied meal and member context, including source
        rights and population. Bind the response to the evaluated input and
        result digests. The receipt's claimed axis, evidence and bindings are
        intentionally absent from the request. Current approval is separate.
        """
        ...


def verify_historical_admission(
    detail: MealPlanDetail,
    receipt: InitialAdmissionReceipt,
    archive: InitialAdmissionArchive | None,
) -> HistoricalMaterial:
    """Verify every archived grant and return the authenticated candidate snapshot."""
    if archive is None:
        raise InitialAdmissionHistoryUnavailable(
            "Архив оснований допуска для этой недели недоступен."
        )
    payload = json.loads(receipt.payload_json)
    inputs = payload["inputs"]
    household, week = detail.plan.household_id, detail.plan.week_start
    context = HistoricalPlanContext(
        inputs_json=json.dumps(
            inputs,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ),
        graph_json=json.dumps(
            semantic_projection(detail),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ),
        input_digest=receipt.input_digest,
        result_digest=receipt.result_digest,
    )
    pins = {}
    snapshots = {}
    for kind in ("policy", "candidates"):
        pin = HistoricalPin(**inputs[kind])
        try:
            material = archive.restore_snapshot(
                household,
                week,
                kind,
                pin,
                context,
            )
        except OSError as exc:
            raise InitialAdmissionHistoryUnavailable(
                "Архивный снимок недоступен."
            ) from exc
        if material is None:
            raise InitialAdmissionHistoryUnavailable("Архивный снимок недоступен.")
        if not isinstance(material, HistoricalMaterial) or not material.matches(pin):
            raise InitialAdmissionHistoryInvalid(
                "Редакция архивного снимка расходится с планом."
            )
        pins[kind] = pin
        snapshots[kind] = material

    rows = assignment_rows(detail)
    assignments = {assignment_scope_digest(row) for row in rows}
    role_grants = []
    for basis in payload["bases"]:
        decision = HistoricalPin(basis["id"], basis["revision"], basis["sha256"])
        try:
            grant = archive.restore_qualification(
                household,
                week,
                pins["policy"],
                pins["candidates"],
                decision,
                context,
                rows,
            )
        except OSError as exc:
            raise InitialAdmissionHistoryUnavailable(
                "Архивное основание недоступно."
            ) from exc
        if grant is None:
            raise InitialAdmissionHistoryUnavailable(
                "Архивное основание назначения недоступно."
            )
        if (
            not isinstance(grant, HistoricalQualification)
            or grant.axis != basis["axis"]
            or (decision.id == PITTA_LUNCH.code and grant.axis != "ROLE_COMPATIBILITY")
            or grant.input_digest != context.input_digest
            or grant.result_digest != context.result_digest
            or not isinstance(grant.decision, HistoricalMaterial)
            or not isinstance(grant.evidence, HistoricalMaterial)
            or not grant.decision.matches(decision)
            or not grant.evidence.matches(HistoricalPin(**basis["evidence"]))
            or not isinstance(grant.applicable_assignments, frozenset)
            or not grant.applicable_assignments <= assignments
            or not set(basis["scope"]) <= grant.applicable_assignments
        ):
            raise InitialAdmissionHistoryInvalid(
                "Архивное решение не подтверждает основание назначения."
            )
        if grant.axis == "ROLE_COMPATIBILITY":
            role_grants.append((grant, basis["scope"]))
    try:
        verify_archived_lunches(detail, rows, role_grants, snapshots["candidates"])
    except (
        AttributeError,
        IndexError,
        KeyError,
        TypeError,
        ValueError,
        RecursionError,
    ) as exc:
        raise InitialAdmissionHistoryInvalid(
            "Архив не подтверждает состав кулинарного класса для назначенного обеда."
        ) from exc
    return snapshots["candidates"]
