"""Verify the role axis only, under a held, independently issued preview decision.

No issuer, activation or change to the week/receipt format. Version UUIDs and
Nutrition pins must also be compared with the catalogue in the same snapshot.
"""

import json
import re
from dataclasses import asdict, dataclass
from uuid import UUID

from app.domain.initial_admission_receipt import HistoricalMaterial, HistoricalPin
from app.domain.meal_compositions import MealCourseKind, rule_snapshot_digest
from app.domain.meal_patterns import MealRole
from app.services.culinary_lunch import (
    CHICKEN_POTATO,
    _bundle,
    _fact_pin,
    _member,
    _require_pin,
)
from app.services.school2022_corpus_prepared import EDITION, POTATO_REVIEWED_PIN

# Form, edition and identity are conjunctive, never inferred from the name.
PAIR_FORMS = {
    MealCourseKind.MAIN: (
        "WHOLE_BOILED_CHICKEN_PORTION",
        "BOILED_CHICKEN_MAIN_PRODUCT",
        "1c7ee5c0d09e8dd5872bcee7bd6a7fa2c7d414fa96738a22971cb71c28efd72d",
    ),
    MealCourseKind.SIDE: (
        "MILK_BUTTER_MASHED_POTATO",
        POTATO_REVIEWED_PIN.targets[0][0],
        EDITION,
    ),
}


@dataclass(frozen=True)
class PreviewRolePins:
    """Purpose-specific pins from the independent release, outside the decision."""

    decision: HistoricalPin
    compatibility: HistoricalPin
    rights: HistoricalPin
    evidence: HistoricalPin


@dataclass(frozen=True)
class PreviewRoles:
    """The selected role must reproduce both independent pins on all four rows."""

    decision: HistoricalPin
    evidence: HistoricalPin

    def matches(self, decision, evidence):
        return self.decision == decision and self.evidence == evidence


def _version_basis(bundle, part):
    key = str(part.recipe_version_id)
    row = bundle["versions"][key]
    form, code, digest = PAIR_FORMS[part.course]
    if (
        not isinstance(part.recipe_version_id, UUID)
        or part.recipe_version_id.version != 4
        or not isinstance(part.course, MealCourseKind)
        or part.source_pin != digest
        or not isinstance(part.nutrition_pin, str)
        or not re.fullmatch(r"[a-f0-9]{64}", part.nutrition_pin)
        or type(row["version"]) is not int
        or row
        != {
            "code": code,
            "version": 1,
            "course": part.course.value,
            "form": form,
            "recipe_source": digest,
            "nutrition": part.nutrition_pin,
            "basis": row["basis"],
        }
    ):
        raise ValueError("Unsupported version, role, form or source")
    return _fact_pin(row, key, CHICKEN_POTATO)


def verify_preview_roles(epoch, slot, options, *, policy, pins: PreviewRolePins):
    """The caller supplies pins from the current release, never from an offer."""
    decision = pins.decision
    if (
        slot.role is not MealRole.LUNCH
        or len(slot.member_ids) != 2
        or len(set(slot.member_ids)) != 2
        or not isinstance(options, tuple)
        or not options
        or decision.id != CHICKEN_POTATO.code
        or not isinstance(decision.revision, str)
        or not decision.revision.strip()
    ):
        raise ValueError("Outside the two-recipient preview class")

    used = set()

    def read(pin):
        key = (pin.id, pin.revision)
        if key in used:
            raise ValueError("Reused material identity across independent findings")
        used.add(key)
        material = epoch.current_culinary_attestation(slot, pin)
        if not isinstance(material, HistoricalMaterial) or not material.matches(pin):
            raise ValueError("Missing or revoked material")
        return material

    def independent(value):
        _require_pin(value)
        pin = HistoricalPin(**value)
        if pin.id == CHICKEN_POTATO.code:
            raise ValueError("Role decision cannot attest itself")
        return pin

    independent(asdict(policy))
    used.add((policy.id, policy.revision))
    raw = read(decision).content
    expected = {
        "class": [CHICKEN_POTATO.code, CHICKEN_POTATO.version],
        "structure": rule_snapshot_digest(CHICKEN_POTATO),
        "policy": asdict(policy),
        "compatibility": asdict(pins.compatibility),
        "rights": asdict(pins.rights),
        "evidence": asdict(pins.evidence),
    }
    if json.dumps(expected, sort_keys=True, separators=(",", ":")).encode() != raw:
        raise ValueError("Wrong class, structure or event policy")
    for field in ("compatibility", "rights"):
        read(independent(expected[field]))
    evidence = independent(expected["evidence"])
    bundle = _bundle(read(evidence))
    if (
        not isinstance(bundle["members"], dict)
        or not isinstance(bundle["versions"], dict)
        or set(bundle["members"]) != set(map(str, slot.member_ids))
    ):
        raise ValueError("Unreviewed recipient set")
    for member in slot.member_ids:
        pin = _member(
            bundle,
            str(member),
            slot.member_scopes[member].profile_digest,
            CHICKEN_POTATO,
        )
        read(independent(asdict(pin)))

    by_course = {}
    for offer in options:
        if (
            offer.rule != CHICKEN_POTATO
            or offer.standalone is not False
            or offer.joint_portions is None
            or offer.qualification_pin != decision.reference()
            or (offer.plan_id, offer.event_id) != (slot.plan_id, slot.event_id)
            or len(offer.components) != 2
            or {p.course for p in offer.components} != set(PAIR_FORMS)
        ):
            raise ValueError("Mixed or incomplete lunch class")
        for part in offer.components:
            fact = _version_basis(bundle, part)
            identity = (part.recipe_version_id, fact)
            if by_course.setdefault(part.course, identity) != identity:
                raise ValueError("Unapproved substitution within the pool")
    versions = {str(version) for version, _ in by_course.values()}
    if len(versions) != 2 or set(bundle["versions"]) != versions:
        raise ValueError("Evidence must cover the exact pair")
    for _, pin in by_course.values():
        read(independent(asdict(pin)))
    return PreviewRoles(decision, evidence)
