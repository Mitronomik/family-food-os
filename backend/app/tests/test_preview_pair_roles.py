"""Artificial, pre-issued role evidence. No approval of a recipe or a serving."""

import json
from dataclasses import asdict, replace
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest
from app.domain.initial_admission_receipt import HistoricalMaterial
from app.domain.meal_compositions import MealCourseKind, rule_snapshot_digest
from app.domain.meal_patterns import MealRole
from app.services.culinary_lunch import (
    CHICKEN_POTATO,
    PITTA_LUNCH,
    SelectedRole,
    qualify_culinary_options,
)
from app.services.initial_week_qualification import InitialWeekSlot
from app.services.preview_pair_roles import PreviewRolePins, verify_preview_roles
from app.services.single_lunch_preview import _project, _rank, _scope_document
from app.tests.test_composite_lunch_selection import _joint_control


def _material(name, payload):
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return HistoricalMaterial(name, "test-1", raw)


def issue_roles(slot, policy, parts, *, defect=None):
    """The test issuer creates claims independently of the verifier and selector."""
    materials = {}

    def add(name, value):
        material = _material(name, value)
        materials[name] = material
        return asdict(material.pin())

    def claim(subject, value):
        body = ["BOILED_CHICKEN_MASHED_POTATO", 1, subject, value]
        if defect == "foreign_class":
            body[0] = PITTA_LUNCH.code
        return {**value, "basis": add("fact-" + subject, body)}

    forms = ("WHOLE_BOILED_CHICKEN_PORTION", "MILK_BUTTER_MASHED_POTATO")
    codes = ("BOILED_CHICKEN_MAIN_PRODUCT", "SCHOOL2022_54_11G_MASHED_POTATO")
    versions = {}
    for i, part in enumerate(parts):
        key = str(part.recipe_version_id)
        row = {
            "course": part.course.value,
            "form": forms[i],
            "recipe_source": part.source_pin,
            "code": codes[i],
            "version": 1,
            "nutrition": part.nutrition_pin,
        }
        if i and defect in row:
            row[defect] = True if defect == "version" else "substitution"
        versions[key] = claim(key, row)
    members = {
        str(m): claim(str(m), {"profile": slot.member_scopes[m].profile_digest})
        for m in slot.member_ids
    }
    if defect == "extra_member":
        members[str(uuid4())] = next(iter(members.values()))
    evidence = add("bundle", {"members": members, "versions": versions})
    menu = add("pair-source", "synthetic example of joint service only")
    rights = add("pair-rights", "synthetic permission for role verification")
    if defect == "swap_purposes":
        menu, rights = rights, menu
    decision = add(
        "BOILED_CHICKEN_MASHED_POTATO",
        {
            "class": ["BOILED_CHICKEN_MASHED_POTATO", 1],
            "structure": rule_snapshot_digest(CHICKEN_POTATO),
            "policy": asdict(policy),
            "evidence": evidence,
            "compatibility": menu,
            "rights": menu if defect == "same_source" else rights,
        },
    )
    assert decision == asdict(materials[CHICKEN_POTATO.code].pin())
    return materials


@pytest.fixture
def pair():
    _, people, original = _joint_control(2)
    a, b = people
    slot = InitialWeekSlot(
        original.plan_id,
        original.event_id,
        date(2027, 1, 4),
        1,
        1,
        MealRole.LUNCH,
        tuple(people),
        {a: Decimal(150), b: Decimal(300)},
        {a: frozenset({uuid4()}), b: frozenset()},
        {
            m: SimpleNamespace(
                selection_id=uuid4(),
                methodology_id=uuid4(),
                profile_digest=str(i + 1) * 64,
            )
            for i, m in enumerate(people)
        },
    )
    policy = _material(
        "policy", _scope_document(uuid4(), slot.day, slot, rule=CHICKEN_POTATO)
    ).pin()
    sources = (
        "1c7ee5c0d09e8dd5872bcee7bd6a7fa2c7d414fa96738a22971cb71c28efd72d",
        "c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d",
    )
    courses = (MealCourseKind.MAIN, MealCourseKind.SIDE)
    parts = tuple(
        replace(
            p, course=courses[i], source_pin=sources[i], nutrition_pin=str(i + 3) * 64
        )
        for i, p in enumerate(original.components[:2])
    )
    joint = original.joint_portions
    option = replace(
        original,
        rule=CHICKEN_POTATO,
        components=parts,
        member_course_maxima={m: dict.fromkeys(courses, 1) for m in people},
        joint_portions=replace(
            joint,
            choices_by_member={
                m: {
                    p.recipe_version_id: joint.choices_by_member[m][p.recipe_version_id]
                    for p in parts
                }
                for m in people
            },
        ),
    )
    return slot, policy, option


class _Issued(dict):
    def __init__(self, documents):
        super().__init__(documents)
        self.original = {name: doc.pin() for name, doc in documents.items()}


def _issued(pair, defect=None):
    slot, policy, option = pair
    materials = issue_roles(slot, policy, option.components, defect=defect)
    pin = materials[CHICKEN_POTATO.code].pin()
    return _Issued(materials), pin, replace(option, qualification_pin=pin.reference())


def _check(pair, materials, pin, *options):
    slot, policy, _ = pair
    pins = PreviewRolePins(
        decision=pin,
        compatibility=materials.original["pair-source"],
        rights=materials.original["pair-rights"],
        evidence=materials.original["bundle"],
    )
    epoch = SimpleNamespace(
        current_culinary_attestation=lambda slot, p: materials.get(p.id)
    )
    return verify_preview_roles(epoch, slot, tuple(options), policy=policy, pins=pins)


def test_second_class_checks_preissued_facts_before_existing_selector(pair):
    slot, _, _ = pair
    docs, pin, offer = _issued(pair)
    role = _check(pair, docs, pin, offer)
    assert role.matches(pin, docs["bundle"].pin())
    assert not SelectedRole(pin.reference()).matches(pin, docs["bundle"].pin())
    assert not role.matches(pin, docs["pair-source"].pin())
    selected = _rank(slot, (offer,))
    portions, batches = _project(slot, selected, (offer,), rule=CHICKEN_POTATO)
    assert len(portions) == 4 and len(batches) == 2
    assert {p.factor for p in portions} == {Decimal("0.5"), Decimal(1)}
    with pytest.raises(ValueError):
        _project(slot, selected, (offer,))
    with pytest.raises(ValueError):
        qualify_culinary_options(None, slot, (offer,))


@pytest.mark.parametrize(
    "defect",
    [
        "course",
        "form",
        "recipe_source",
        "code",
        "version",
        "nutrition",
        "extra_member",
        "foreign_class",
        "same_source",
        "swap_purposes",
    ],
)
def test_correct_digest_does_not_authorize_another_claim(pair, defect):
    docs, pin, offer = _issued(pair, defect)
    with pytest.raises(ValueError):
        _check(pair, docs, pin, offer)


@pytest.mark.parametrize(
    "name",
    ["pair-source", "pair-rights", "bundle", CHICKEN_POTATO.code, "member", "recipe"],
)
def test_revoking_one_preissued_material_is_enough(pair, name):
    docs, pin, offer = _issued(pair)
    _check(pair, docs, pin, offer)
    if name == "member":
        name = "fact-" + str(pair[0].member_ids[0])
    if name == "recipe":
        name = "fact-" + str(offer.components[1].recipe_version_id)
    del docs[name]
    with pytest.raises(ValueError):
        _check(pair, docs, pin, offer)


def test_wrong_policy_and_mixed_classes_never_fall_through(pair):
    slot, policy, _ = pair
    docs, pin, offer = _issued(pair)
    with pytest.raises(ValueError):
        _check((slot, replace(policy, revision="other"), offer), docs, pin, offer)
    for wrong in (
        PITTA_LUNCH,
        SelectedRole,
        replace(CHICKEN_POTATO, version=2),
        replace(CHICKEN_POTATO, code="UNKNOWN"),
    ):
        with pytest.raises(ValueError):
            _check(pair, docs, pin, offer, replace(offer, rule=wrong))


def test_current_offer_must_match_local_profile_and_exact_source(pair):
    slot, policy, _ = pair
    docs, pin, offer = _issued(pair)
    scopes = dict(slot.member_scopes)
    scopes[slot.member_ids[0]] = SimpleNamespace(profile_digest="e" * 64)
    with pytest.raises(ValueError):
        _check((replace(slot, member_scopes=scopes), policy, offer), docs, pin, offer)
    main, side = offer.components
    for wrong in (
        replace(offer, components=(main,)),
        replace(offer, components=(main, replace(side, source_pin="c" * 64))),
        replace(offer, components=(main, replace(side, nutrition_pin="a" * 64))),
        replace(offer, event_id=uuid4()),
        replace(offer, standalone=True),
        replace(offer, qualification_pin="other"),
    ):
        with pytest.raises(ValueError):
            _check(pair, docs, pin, wrong)
    docs["pair-rights"] = replace(docs["pair-rights"], content=b"changed")
    with pytest.raises(ValueError):
        _check(pair, docs, pin, offer)
