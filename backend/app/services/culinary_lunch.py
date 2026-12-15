"""Apply the first owner-defined ordinary lunch class inside a held admission epoch.

An authority resolving this class checks the owner's decision, use rights, exact
source revisions and independent version/recipient attestations under its lease.
Computing the expected decision bytes never issues a grant. The existing receipt
and archive must independently supply these same decision and evidence pins.
"""

import json
import re
from dataclasses import asdict, dataclass, replace

from app.domain.initial_admission_projection import member_snapshot_digest
from app.domain.initial_admission_receipt import (
    HistoricalMaterial,
    HistoricalPin,
    assignment_scope_digest,
)
from app.domain.meal_compositions import (
    CourseCardinality,
    DraftMealStructureRule,
    MealCourseKind,
    RequiredCourseCoverage,
    rule_snapshot_digest,
)
from app.domain.meal_patterns import MealRole

PITTA_LUNCH = DraftMealStructureRule(
    "CMP02_PITTA_HOUMOUS_SALAD",
    1,
    MealRole.LUNCH,
    (
        CourseCardinality(MealCourseKind.MAIN, 1, 1),
        CourseCardinality(MealCourseKind.SIDE, 1, 1),
    ),
    RequiredCourseCoverage.PER_PARTICIPANT,
)
# Same cardinalities, distinct evidence domain. No week or archive authority.
CHICKEN_POTATO = replace(PITTA_LUNCH, code="BOILED_CHICKEN_MASHED_POTATO")

_READY_FORMS = {
    MealCourseKind.MAIN: "TOASTED_PITTA_WITH_READY_HOUMOUS",
    MealCourseKind.SIDE: "FRESH_LETTUCE_TOMATO_CUCUMBER_RED_PEPPER_SALAD",
}
# FSS Menu A Friday/Lunch link and the complete ingredients fragment of its card.
_MENU = "4dfa4c7c66b5b969ae929f84daac78601dae4ea1e8ace8e6f536575fdb9fa2a2"
_CARD = "80a2181616af94577bff9622b87792b34c8193c725f61c112b6e477adc9f3eeb"


def culinary_decision(evidence):
    """Canonical bytes that the source must have authorized for this exact edition."""
    content = json.dumps(
        {
            "class": [PITTA_LUNCH.code, PITTA_LUNCH.version],
            "structure": rule_snapshot_digest(PITTA_LUNCH),
            "menu": _MENU,
            "ingredients": _CARD,
            "workbook": "8181482e65a5d8cfb23817ff215092ade031979d92c2ded87594e6f300d6dafb",
            "evidence": asdict(evidence.pin()),
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    return HistoricalMaterial(PITTA_LUNCH.code, evidence.revision, content)


def _require_pin(value):
    if (
        not isinstance(value, dict)
        or set(value) != {"id", "revision", "sha256"}
        or not all(isinstance(value[k], str) and value[k].strip() for k in value)
        or not re.fullmatch(r"[a-f0-9]{64}", value["sha256"])
        or value["id"] == PITTA_LUNCH.code
    ):
        raise ValueError("Missing independent attestation")


def _unique_pairs(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Ambiguous culinary evidence")
    return result


@dataclass(frozen=True)
class SelectedRole:
    reference: str
    culinary_evidence: HistoricalPin | None = None

    def matches(self, decision, evidence):
        if decision.id == CHICKEN_POTATO.code or self.reference != decision.reference():
            return False
        if decision.id == PITTA_LUNCH.code:
            return self.culinary_evidence == evidence
        return self.culinary_evidence is None


def _bundle(evidence):
    bundle = json.loads(evidence.content, object_pairs_hook=_unique_pairs)
    if not isinstance(bundle, dict) or set(bundle) != {"members", "versions"}:
        raise ValueError("Unknown evidence format")
    return bundle


def _fact_pin(row, subject, rule=PITTA_LUNCH):
    """The embedded claim must reproduce the independently issued fact bytes."""
    basis = row["basis"]
    _require_pin(basis)
    facts = {k: v for k, v in row.items() if k != "basis"}
    claim = json.dumps(
        [rule.code, rule.version, subject, facts],
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    material = HistoricalMaterial(basis["id"], basis["revision"], claim)
    pin = HistoricalPin(**basis)
    if not material.matches(pin):
        raise ValueError("Fact pin does not cover this subject and claim")
    return pin


def _member(bundle, member, profile, rule=PITTA_LUNCH):
    row = bundle["members"][member]
    if set(row) != {"basis", "profile"} or row["profile"] != profile:
        raise ValueError("Recipient outside the reviewed population")
    return _fact_pin(row, member, rule)


def _version(bundle, version, course, source):
    row = bundle["versions"][version]
    if (
        set(row) != {"basis", "course", "form", "recipe_source"}
        or row["course"] != course
        or row["form"] != _READY_FORMS[course]
        or row["recipe_source"] != source
        or not re.fullmatch(r"[a-f0-9]{64}", source)
    ):
        raise ValueError("Unconfirmed role, ready form or recipe version")
    return _fact_pin(row, version)


def _track_fact(known, pin):
    key = pin.id, pin.revision
    if known.setdefault(key, pin.sha256) != pin.sha256:
        raise ValueError("Conflicting editions of an independent finding")


def _available_components(option, allowed):
    components = tuple(c for c in option.components if c.recipe_version_id in allowed)
    if {c.course for c in components} != set(_READY_FORMS):
        return None
    if components == option.components:
        return option

    def restrict(offers):
        return {
            member: {v: value for v, value in choices.items() if v in allowed}
            for member, choices in offers.items()
        }

    joint = option.joint_portions
    return replace(
        option,
        components=components,
        fixed_factors_by_member=restrict(option.fixed_factors_by_member),
        joint_portions=replace(
            joint, choices_by_member=restrict(joint.choices_by_member)
        )
        if joint
        else None,
    )


def _is_current(slot, fact, attest, known):
    _track_fact(known, fact)
    material = attest(slot, fact)
    return isinstance(material, HistoricalMaterial) and material.matches(fact)


def qualify_culinary_options(epoch, slot, options):
    """Assess the whole pinned pool and rank only options supported for this use."""
    verified = {}
    eligible = []
    known = {}
    for option in options:
        if not isinstance(option.rule, DraftMealStructureRule):
            raise TypeError("Missing versioned lunch structure")
        if option.rule.code == CHICKEN_POTATO.code:
            raise ValueError("This class is restricted to isolated lunch preview")
        if option.rule.code != PITTA_LUNCH.code:
            eligible.append(option)
            continue
        if (
            option.rule != PITTA_LUNCH
            or option.standalone
            or slot.role is not MealRole.LUNCH
        ):
            continue
        resolve = getattr(epoch, "current_culinary_evidence", None)
        attest = getattr(epoch, "current_culinary_attestation", None)
        if not callable(resolve) or not callable(attest):
            continue
        evidence = resolve(slot, option)
        if not isinstance(evidence, HistoricalMaterial) or not isinstance(
            evidence.content, bytes
        ):
            continue
        pin = evidence.pin()
        _require_pin(asdict(pin))
        if culinary_decision(evidence).pin().reference() != option.qualification_pin:
            continue
        bundle = _bundle(evidence)

        try:
            recipients = [
                _member(bundle, str(m), slot.member_scopes[m].profile_digest)
                for m in slot.member_ids
            ]
        except (KeyError, ValueError):
            continue
        if not all(_is_current(slot, fact, attest, known) for fact in recipients):
            continue
        allowed = set()
        for part in option.components:
            try:
                fact = _version(
                    bundle, str(part.recipe_version_id), part.course, part.source_pin
                )
            except (KeyError, ValueError):
                continue
            if _is_current(slot, fact, attest, known):
                allowed.add(part.recipe_version_id)
        narrowed = _available_components(option, allowed)
        if narrowed is not None:
            eligible.append(narrowed)
            verified[option.qualification_pin] = pin
    return tuple(eligible), verified


def verify_archived_lunches(detail, rows, role_grants, candidates):
    """Check the selected edition against original offers and actual recipients."""
    events = {e.id: (e.local_date.isoformat(), e.position) for e in detail.events}
    lunches = {
        events[c.event_id]: c
        for c in detail.compositions
        if c.rule.code == PITTA_LUNCH.code
    }
    if not lunches and not any(
        g.decision.id == PITTA_LUNCH.code for g, _ in role_grants
    ):
        return
    profiles = {
        str(p.member_id): member_snapshot_digest(p)
        for p in detail.reference_methodology_pins
    }
    slots = json.loads(candidates.content, object_pairs_hook=_unique_pairs)[
        "initial_slot_pools_v1"
    ]
    locations = {
        assignment_scope_digest(row): (row["day"], row["event_position"])
        for row in rows
    }
    rulings = {}
    for grant, scopes in role_grants:
        for location in {locations[scope] for scope in scopes}:
            if (location in lunches) != (grant.decision.id == PITTA_LUNCH.code):
                raise ValueError("Archived role decision belongs to another structure")
            if location in lunches and rulings.setdefault(location, grant) != grant:
                raise ValueError("Conflicting decisions for the same lunch")

    known = {}
    for location, comp in lunches.items():
        grant = rulings[location]
        if comp.rule != PITTA_LUNCH or grant.decision != culinary_decision(
            grant.evidence
        ):
            raise ValueError("Archived structure, decision or evidence differs")
        bundle = _bundle(grant.evidence)
        reference = grant.decision.pin().reference()
        pools = [s for s in slots if (s["day"], s["position"]) == location]
        if len(pools) != 1 or pools[0]["role"] != MealRole.LUNCH:
            raise ValueError("Ambiguous historical lunch pool")
        pool = pools[0]
        if pool["members"] != sorted({str(s.member_id) for s in comp.servings}):
            raise ValueError("Archived recipients differ")
        for field in ("options", "culinary_scored_options"):
            if field in pool:
                _verify_archived_option(comp, reference, pool[field], bundle, known)
        if "options" not in pool:
            raise ValueError("Missing original lunch pool")
        for serving in comp.servings:
            member = str(serving.member_id)
            _track_fact(known, _member(bundle, member, profiles[member]))


def _verify_archived_option(comp, reference, options, bundle, known):
    matched = [o for o in options if o["qualification_pin"] == reference]
    if len(matched) != 1:
        raise ValueError("Missing or ambiguous culinary option")
    option = matched[0]
    if option["standalone"] is not False or json.dumps(
        option["rule"], sort_keys=True
    ) != json.dumps(asdict(PITTA_LUNCH), sort_keys=True):
        raise ValueError("Archived structure differs")
    offered = {c["recipe_version_id"]: c for c in option["components"]}
    if len(offered) != len(option["components"]):
        raise ValueError("Duplicate archived recipe version")
    for part in comp.components:
        version = str(part.recipe_version_id)
        if offered[version]["course"] != part.course:
            raise ValueError("Archived course differs from selected version")
        _track_fact(
            known,
            _version(bundle, version, part.course, offered[version]["source_pin"]),
        )
