"""Closed preview only. The ordinary active recipe and week paths are unchanged."""

from app.services.culinary_lunch import CHICKEN_POTATO
from app.services.initial_week_recipe_facts import validate_assignment_membership
from app.services.preview_pair_facts import verify_pair_facts
from app.services.preview_pair_release import _document, verify_distributions
from app.services.preview_pair_roles import verify_preview_roles
from app.services.single_lunch_preview import (
    SingleLunchPreviewService,
)


class PairLunchPreviewService(SingleLunchPreviewService):
    _rule = CHICKEN_POTATO

    def _check(self, scope, epoch, slot, options, portions=None):
        package = epoch.package
        role = verify_preview_roles(
            epoch, slot, options, policy=epoch.policy, pins=package.role_pins
        )
        membership = verify_pair_facts(
            scope, self._nutrition, slot, options, _document(package.composition)
        )
        distributions = verify_distributions(package, slot, options, portions)
        # The existing selector checks the exact closure against exclusions
        # while exploring the complete space. Re-read all local facts before
        # independently checking the selected recipients.
        if portions is not None:
            validate_assignment_membership(
                membership,
                tuple((p.recipe_version_id, p.member_id) for p in portions),
                members=set(slot.member_ids),
                effective=slot.exclusions_by_member,
            )
        return role, distributions

    def _qualify(self, scope, epoch, slot, options):
        evidence = self._check(scope, epoch, slot, options)
        return options, evidence, evidence[1]

    def _selected_role(self, scope, epoch, slot, options, portions, selected, evidence):
        checked = self._check(scope, epoch, slot, options, portions)
        role, _ = checked
        if (
            checked != evidence
            or role.decision.reference() != selected.evidence_pins[0]
        ):
            raise ValueError("Selected role differs from the verified release")
        return role

    @staticmethod
    def _bases(epoch, assignment_pin, context, portions, role):
        grants = SingleLunchPreviewService._bases(
            epoch, assignment_pin, context, portions, role
        )
        package = epoch.package
        pins = {}
        for pin in (
            *grants,
            package.release.pin(),
            package.role_pins.rights,
            package.role_pins.compatibility,
        ):
            if pins.setdefault((pin.id, pin.revision), pin) != pin:
                raise ValueError("Conflicting release, rights or source pin")
        return tuple(sorted(pins.values(), key=lambda p: (p.id, p.revision, p.sha256)))
