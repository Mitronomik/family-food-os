"""The finite Sunday offers must match the candidates published before generation."""

import json
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest
from app.domain.composite_lunch_selection import (
    LunchSelectionStatus,
    select_initial_lunch,
)
from app.services.initial_week_qualification import CurrentAdmissionUnavailable
from app.tests.initial_week_qualification import TechnicalEpoch, TechnicalWeekSource
from app.tests.persistence.test_initial_week_generation import (
    WEEK,
    _assert_empty_plan_and_shopping,
    _fresh_db,
    _generate,
)
from app.tests.persistence.test_initial_week_generation import (
    seed as seed,  # noqa: PLC0414 -- expose the shared pytest fixture
)


def _select(slot, options):
    return select_initial_lunch(
        plan_id=slot.plan_id,
        event_id=slot.event_id,
        role=slot.role,
        member_ids=slot.member_ids,
        targets_kcal=slot.targets_kcal,
        options=options,
        exclusions_by_member=slot.exclusions_by_member,
    )


@pytest.mark.parametrize("change", ["maximum_mass", "additional_candidate"])
def test_scored_offers_must_match_issued_bytes_even_for_unchanged_winner(
    seed, tmp_path, monkeypatch, change
):
    source = TechnicalWeekSource(seed.archive)
    with source.hold_current(seed.household, WEEK) as original:
        candidate_pin = original.candidates
        material = original.material("candidates")
        assert material.matches(candidate_pin)
        declared = json.loads(material.content)["initial_slot_pools_v1"]
        assert [row["day"] for row in declared] == [
            (WEEK + timedelta(days=n)).isoformat() for n in range(7)
        ]
        assert all(len(row["options"]) == 1 for row in declared)
    issued_options = TechnicalEpoch.options_for_slot
    visited = []

    def substitute(epoch, slot):
        options = issued_options(epoch, slot)
        visited.append(slot.day)
        if slot.day != WEEK + timedelta(days=6):
            return options
        assert epoch.candidates == candidate_pin
        (issued,) = options
        if change == "maximum_mass":
            # 75 g remains permitted with either maximum. The actual winner and
            # every assigned gram are unchanged although the source scope differs.
            joint = issued.joint_portions
            bounds = dict(joint.mass_bounds_by_member)
            member = slot.member_ids[0]
            assert bounds[member].maximum_g == Decimal(200)
            bounds[member] = replace(bounds[member], maximum_g=Decimal(199))
            altered = (
                replace(
                    issued, joint_portions=replace(joint, mass_bounds_by_member=bounds)
                ),
            )
        else:
            # Inject a real additional recipe version using the Monday source
            # facts. The family has no admissible alternative under this mass
            # range, so including the forged offer cannot improve the winner.
            (alternate,) = issued_options(epoch, replace(slot, day=WEEK))
            assert len(alternate.components) > len(issued.components)
            joint = alternate.joint_portions
            alternate = replace(
                alternate,
                qualification_pin="unissued-sunday-alternative",
                joint_portions=replace(
                    joint,
                    mass_bounds_by_member={
                        m: replace(bound, minimum_g=Decimal(180))
                        for m, bound in joint.mass_bounds_by_member.items()
                    },
                ),
            )
            assert _select(slot, (alternate,)).status is LunchSelectionStatus.INFEASIBLE
            altered = (*options, alternate)
        winner = _select(slot, options)
        assert winner.status is LunchSelectionStatus.PROPOSED
        assert _select(slot, altered) == winner
        return altered

    monkeypatch.setattr(TechnicalEpoch, "options_for_slot", substitute)
    path = tmp_path / "substitution.sqlite"
    with (
        _fresh_db(path, seed) as engine,
        pytest.raises(
            CurrentAdmissionUnavailable,
            match="расходятся с исходной редакцией кандидатов",
        ),
    ):
        _generate(engine, source, seed)
    assert visited == [WEEK + timedelta(days=n) for n in range(7)]
    _assert_empty_plan_and_shopping(path)
