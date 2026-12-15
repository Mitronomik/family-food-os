"""One independently pinned local release. No issuer or database authority."""

import json
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal, DecimalException, Inexact, localcontext

from app.domain.initial_admission_receipt import HistoricalMaterial, HistoricalPin
from app.services.initial_week_pool import _canonical, _unique_pairs
from app.services.preview_pair_roles import PreviewRolePins


@dataclass(frozen=True)
class LocalPairPackage:
    release: HistoricalMaterial
    policy: HistoricalMaterial
    candidates: HistoricalMaterial
    assignments: HistoricalMaterial
    role_pins: PreviewRolePins
    attestations: tuple[HistoricalMaterial, ...]
    composition: HistoricalMaterial
    technology: HistoricalMaterial
    portions: HistoricalMaterial
    options: tuple
    grants: tuple


def _document(material):
    if not isinstance(material, HistoricalMaterial) or not material.content:
        raise ValueError("Missing sealed document")
    return json.loads(material.content, object_pairs_hook=_unique_pairs)


def _check_release(package, current):
    if not isinstance(current, HistoricalPin) or not package.release.matches(current):
        raise ValueError("No current independent authority for the release")
    names = (
        "policy",
        "candidates",
        "assignments",
        "composition",
        "technology",
        "portions",
    )
    pins = {k: getattr(package, k).pin() for k in names}
    documents = [current, *pins.values(), *(m.pin() for m in package.attestations)]
    if len({(p.id, p.revision) for p in documents}) != len(documents) or any(
        not p.id.strip() or not p.revision.strip() for p in documents
    ):
        raise ValueError("Missing or ambiguous material identity")
    identities = {(p.id, p.revision): p for p in documents}
    for _, grant, decision, evidence in package.grants:
        for pin, material in ((grant.decision, decision), (grant.evidence, evidence)):
            if (
                not isinstance(material, HistoricalMaterial)
                or not material.matches(pin)
                or identities.setdefault((pin.id, pin.revision), pin) != pin
            ):
                raise ValueError("Conflicting decision or evidence edition")
    declaration = _document(package.release)
    expiry = datetime.fromisoformat(declaration["expires_at"])
    if expiry <= datetime.now(UTC) or declaration != {
        "expires_at": declaration["expires_at"],
        "roles": asdict(package.role_pins),
        **{k: asdict(p) for k, p in pins.items()},
    }:
        raise ValueError("Release expired or contents substituted")


class LocalPairSource:
    """The holder outside the package owns current status, revocation and locking."""

    def __init__(self, package, holder):
        self._package = package
        self._holder = holder

    @contextmanager
    def try_hold_current(self, household, week):
        package = self._package
        completed = False
        with self._holder.try_hold_current(household, week) as lease:
            if lease is None:
                yield None
                return
            _check_release(package, lease.current_pin())
            yield _PairEpoch(package)
            _check_release(package, lease.current_pin())
            completed = True
        if not completed:
            raise ValueError("Holder suppressed an admission failure")


class _PairEpoch:
    def __init__(self, package):
        self.package = package
        self.policy = package.policy.pin()
        self.candidates = package.candidates.pin()
        self.assignments = package.assignments.pin()

    def preview_materials(self, slot):
        return self.package.policy, self.package.candidates

    def options_for_slot(self, slot):
        # Only transient graph IDs vary on replay. All other fields are sealed.
        return tuple(
            replace(o, plan_id=slot.plan_id, event_id=slot.event_id)
            for o in self.package.options
        )

    def current_culinary_attestation(self, slot, pin):
        return next((m for m in self.package.attestations if m.matches(pin)), None)

    def preview_decisions(self, context):
        required = {
            "COMPOSITION": self.package.composition.pin(),
            "TECHNOLOGY": self.package.technology.pin(),
            "PORTION": self.package.portions.pin(),
        }
        for _, grant, _, _ in self.package.grants:
            if grant.axis in required and grant.evidence != required[grant.axis]:
                raise ValueError("Evidence does not cover the inspected materials")
        return self.package.assignments, self.package.grants


def verify_distributions(package, slot, options, selected=None):
    """Bind all choices in one joint pool and recheck the selected distribution."""
    try:
        with localcontext() as arithmetic:
            arithmetic.prec = 50
            arithmetic.traps[Inexact] = True
            return _checked_distributions(package, slot, options, selected)
    except DecimalException as exc:
        raise ValueError("Inexact or invalid batch total") from exc


def _checked_distributions(package, slot, options, selected):
    (offer,) = options
    process = _document(package.technology)
    rulings = _document(package.portions)
    if not isinstance(process, list) or not isinstance(rulings, list):
        raise TypeError("Expected finite approved distributions")
    joint = offer.joint_portions
    members = set(slot.member_ids)
    versions = {c.recipe_version_id for c in offer.components}
    if (
        joint.choices_by_member.keys() != members
        or joint.mass_bounds_by_member.keys() != members
        or any(
            joint.mass_bounds_by_member[m] is None
            or joint.choices_by_member[m].keys() != versions
            for m in members
        )
    ):
        raise ValueError("Incomplete serving scope")
    choices = {}
    for member in members:
        for version in versions:
            for choice in joint.choices_by_member[member][version]:
                factor, grams = choice.factor, choice.edible_mass_g
                key = (version, member, _canonical(factor))
                if key in choices or not all(
                    isinstance(q, Decimal) and q.is_finite() and q > 0
                    for q in (factor, grams)
                ):
                    raise ValueError("Ambiguous portion or invalid mass")
                choices[key] = (factor, grams)
    approved, covered = set(), set()
    technologies = {}
    scales = {v: set() for v in versions}
    for batches, portions in zip(process, rulings, strict=True):
        if set(batches) != set(map(str, versions)) or set(portions) != set(
            map(str, versions)
        ):
            raise ValueError("Incomplete serving scope")
        allocation = set()
        for part in offer.components:
            version = part.recipe_version_id
            batch = batches[str(version)]
            rows = portions[str(version)]
            if set(rows) != set(map(str, members)):
                raise ValueError("Missing individual portion")
            total = mass = Decimal(0)
            cuts = {}
            for member in members:
                row = rows[str(member)]
                key = (version, member, row["factor"])
                factor, grams = choices[key]
                covered.add(key)
                cut = row["edible_part"]
                if (
                    not isinstance(cut, str)
                    or not cut.strip()
                    or row
                    != {
                        "factor": _canonical(factor),
                        "edible_g": _canonical(grams),
                        "edible_part": cut,
                        "batch": batch["id"],
                        "profile": part.nutrition_pin,
                        "recipient": slot.member_scopes[member].profile_digest,
                    }
                ):
                    raise ValueError("Unsupported edible portion or profile basis")
                cuts[str(member)] = cut
                allocation.add((version, member, factor, grams))
                total += factor
                mass += grams
            scales[version].add(total)
            if (
                not isinstance(batch["id"], str)
                or not batch["id"].strip()
                or technologies.setdefault((version, batch["id"]), batch) != batch
                or batch
                != {
                    "id": batch["id"],
                    "profile": part.nutrition_pin,
                    "factors": _canonical(total),
                    "edible_g": _canonical(mass),
                    "edible_parts": cuts,
                }
            ):
                raise ValueError("Batch distribution not supported by technology")
        if frozenset(allocation) in approved:
            raise ValueError("Ambiguous physical distribution")
        approved.add(frozenset(allocation))
    if (
        not approved
        or covered != choices.keys()
        or any(p.batch_factors != scales[p.recipe_version_id] for p in offer.components)
    ):
        raise ValueError("Unreviewed portion or scale")
    if (
        selected is not None
        and frozenset(
            (p.recipe_version_id, p.member_id, p.factor, p.edible_mass_g)
            for p in selected
        )
        not in approved
    ):
        raise ValueError("Selected distribution lacks a complete independent basis")
    return frozenset(approved)
