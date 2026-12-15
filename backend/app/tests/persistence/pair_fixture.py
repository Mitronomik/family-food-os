"""Artificial documents for an isolated test. No production qualifications."""

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict, replace
from datetime import UTC, datetime
from decimal import Decimal
from decimal import Decimal as D
from threading import Lock

from app.domain.composite_lunch_selection import (
    JointLunchPortions,
    LunchComponentFacts,
    LunchMassBounds,
    LunchPortionChoice,
    QualifiedLunchStructure,
)
from app.persistence.sqlalchemy_core.composite_lunch_read import (
    _LunchReadScope,
    create_recipe_nutrition_v2_service,
    russian_reference_table_provider,
)
from app.services.composite_lunch_selection import _nutrient_units
from app.services.culinary_lunch import CHICKEN_POTATO
from app.services.initial_week_nutrition import nutrition_fingerprint
from app.services.initial_week_pool import slot_pool_projection
from app.services.initial_week_qualification import CurrentDecision
from app.services.preview_pair_release import LocalPairPackage
from app.services.preview_pair_roles import PAIR_FORMS, PreviewRolePins
from app.services.school2022_corpus_prepared import (
    POTATO_REVIEWED_PIN,
    food_identity_snapshot,
)
from app.services.single_lunch_preview import _read_slot, _scope_document
from app.tests.persistence.test_initial_week_generation import WEEK
from app.tests.test_preview_pair_roles import _material, issue_roles


class Holder:
    def __init__(self, pin):
        self.pin = pin
        self.lock = Lock()
        self.fail = False

    @contextmanager
    def try_hold_current(self, household, week):
        if not self.lock.acquire(blocking=False):
            yield None
            return
        try:
            yield self
        finally:
            self.lock.release()
            if self.fail:
                raise OSError("test release failure")

    def current_pin(self):
        return self.pin


def issue(
    engine,
    seed,
    *,
    defect=None,
    nested=None,
    additional=None,
    alternate=False,
    crossed=False,
):
    with _LunchReadScope(engine) as scope:
        slot = _read_slot(
            scope,
            seed.household,
            WEEK,
            WEEK,
            1,
            additional or {},
            lambda: datetime.now(UTC),
            russian_reference_table_provider,
        )
        parts, composition = issue_components(
            scope, create_recipe_nutrition_v2_service(engine), nested=nested
        )
    members = sorted(slot.member_ids)
    scope_doc = _scope_document(seed.household, WEEK, slot, rule=CHICKEN_POTATO)
    policy = _material("policy", scope_doc)
    attestations = issue_roles(slot, policy.pin(), parts)
    role = attestations[CHICKEN_POTATO.code]
    pins = PreviewRolePins(
        *(
            attestations[k].pin()
            for k in (CHICKEN_POTATO.code, "pair-source", "pair-rights", "bundle")
        )
    )
    declared = composition["versions"]["SIDE"]["rows"]
    if defect == "hidden":
        declared.pop()
    elif defect == "incomplete":
        declared[1]["food"]["complete"] = False
    elif defect == "identity":
        declared[0]["food"]["identity"]["canonical_code"] = "OTHER"
    elif defect == "extra":
        parts = (
            parts[0],
            replace(parts[1], present_food_ids=parts[1].present_food_ids | {seed.beef}),
        )
    elif defect == "unknown-uuid":
        declared[0]["food"]["id"] = str(seed.beef)
    choices = {m: {} for m in members}
    tech, portion, lines, batch = {}, {}, [], []
    for pos, (p, g) in enumerate(zip(parts, (75, 150), strict=True), 1):
        key = p.recipe_version_id
        cuts = {}
        rows = {}
        for i, m in enumerate(members):
            grams = (50, 100)[i] if pos == 1 and defect == "transfer" else g
            if defect == "inexact" and pos == 1 and i == 0:
                grams = "75.00000000000000000000000000001"
            choices[m][key] = (LunchPortionChoice(D(1), D(grams)),)
            lines.append(
                {
                    "member_id": str(m),
                    "component_position": pos,
                    "course": p.course.value,
                    "recipe_version_id": str(key),
                    "factor": "1",
                    "edible_mass_g": str(grams),
                }
            )
            cuts[str(m)] = f"test-part-{pos}-{i}"
            rows[str(m)] = {
                "factor": "1",
                "edible_g": str(grams if defect == "inexact" else g),
                "edible_part": "unsupported"
                if defect == "cut" and pos == 1
                else cuts[str(m)],
                "batch": str(pos),
                "profile": p.nutrition_pin,
                "recipient": slot.member_scopes[m].profile_digest,
            }
        batch.append([str(key), "2"])
        total = 2 * g + ((10 if pos == 1 else -10) if defect == "batch" else 0)
        tech[str(key)] = {
            "id": str(pos),
            "profile": p.nutrition_pin,
            "edible_parts": cuts,
            "edible_g": str(total),
            "factors": "2",
        }
        portion[str(key)] = rows
    if defect == "scale":
        parts = (replace(parts[0], batch_factors=frozenset({D(3)})), parts[1])
    processes, rulings = [tech], [portion]
    bounds = {m: LunchMassBounds(D(225), D(225)) for m in members}
    if alternate:
        # A second, independently issued synthetic distribution. Only the
        # second recipient has another allowed factor, on the SIDE.
        member = seed.members[1]
        version = parts[1].recipe_version_id
        choices[member][version] += (LunchPortionChoice(D("1.5"), D(225)),)
        bounds[member] = LunchMassBounds(D(225), D(300))
        parts = (parts[0], replace(parts[1], batch_factors=frozenset({D(2), D("2.5")})))
        processes.append(deepcopy(tech))
        rulings.append(deepcopy(portion))
        processes[1][str(version)].update(
            id="test-large", edible_g="375", factors="2.5"
        )
        for row in rulings[1][str(version)].values():
            row["batch"] = "test-large"
        rulings[1][str(version)][str(member)].update(factor="1.5", edible_g="225")
        if defect == "batch_conflict":
            processes[1][str(version)]["id"] = "2"
            for row in rulings[1][str(version)].values():
                row["batch"] = "2"
        batch[1][1] = "2.5"
        for line in lines:
            if line["course"] == "SIDE" and line["member_id"] == str(member):
                line.update(factor="1.5", edible_mass_g="225")
        if crossed:
            # One larger MAIN or one larger SIDE. Both cannot be enlarged.
            main = parts[0].recipe_version_id
            choices[member][main] += (LunchPortionChoice(D("1.25"), D("93.75")),)
            bounds[member] = LunchMassBounds(D(225), D("318.75"))
            parts = (
                replace(parts[0], batch_factors=frozenset({D("2.25"), D(2)})),
                parts[1],
            )
            processes[0][str(main)].update(
                id="test-extra", edible_g="168.75", factors="2.25"
            )
            for row in rulings[0][str(main)].values():
                row["batch"] = "test-extra"
            rulings[0][str(main)][str(member)].update(factor="1.25", edible_g="93.75")
    option = QualifiedLunchStructure(
        slot.plan_id,
        slot.event_id,
        CHICKEN_POTATO,
        role.pin().reference(),
        parts,
        {m: {} for m in members},
        {m: {p.course: 1 for p in parts} for m in members},
        joint_portions=JointLunchPortions(choices, bounds),
    )
    pool = slot_pool_projection(slot, (option,))
    candidates = _material("candidates", {"slot_pool": pool, "eligible_pool": pool})
    findings = {
        "COMPOSITION": _material("ingredients", composition),
        "TECHNOLOGY": _material("process", processes),
        "PORTION": _material("distribution", rulings),
        "ROLE_COMPATIBILITY": attestations["bundle"],
        "STRUCTURE": _material("structure", "test"),
        "NUTRITION": _material("profile", "test"),
    }
    grants = []
    bindings = []
    for i in range(4):
        for axis, evidence in sorted(findings.items()):
            if i == 3 and defect == "missing" and axis == "STRUCTURE":
                continue
            decision = (
                role
                if axis == "ROLE_COMPATIBILITY"
                else _material("decision-" + axis, axis)
            )
            if defect == "policy_collision" and axis == "NUTRITION":
                decision = replace(decision, id=policy.id, revision=policy.revision)
            grant = CurrentDecision(axis, decision.pin(), evidence.pin())
            grants.append((i, grant, decision, evidence))
            bindings.append(
                {
                    "index": i,
                    "axis": axis,
                    "decision": asdict(grant.decision),
                    "evidence": asdict(grant.evidence),
                }
            )
    assignment = _material(
        "assignments",
        {
            "context": {
                "scope": scope_doc,
                "policy": asdict(policy.pin()),
                "candidates": asdict(candidates.pin()),
                "portions": lines,
                "batch": batch,
            },
            "bindings": bindings,
        },
    )
    documents = {
        "policy": policy,
        "candidates": candidates,
        "assignments": assignment,
        "composition": findings["COMPOSITION"],
        "technology": findings["TECHNOLOGY"],
        "portions": findings["PORTION"],
    }
    release = _material(
        "release",
        dict(
            expires_at="2000-01-01T00:00:00+00:00"
            if defect == "expired"
            else "2099-01-01T00:00:00+00:00",
            roles=asdict(pins),
            **{k: asdict(v.pin()) for k, v in documents.items()},
        ),
    )
    return slot, LocalPairPackage(
        release,
        role_pins=pins,
        attestations=tuple(attestations.values()),
        options=(option,),
        grants=tuple(grants),
        **documents,
    )


def issue_components(scope, nutrition, *, nested=None):
    def finding(key):
        food = scope.food_ingredients.get(key)
        return {
            "id": str(key),
            "identity": food_identity_snapshot(food),
            "complete": True,
            "children": [],
        }

    parts, versions = [], {}
    for course, (_, code, digest) in PAIR_FORMS.items():
        recipe = scope.recipes.get_by_code(code)
        detail = scope.versions.get_current_verified(recipe.id)
        key = detail.version.id
        facts = scope.plans.get_diagnostic_recipe_facts({key})[key]
        profile = nutrition.prepared_canonical_nutrition_in_scope(scope, key)
        pin = nutrition_fingerprint(
            profile,
            recipe=detail,
            catalogue=scope,
            ingredient_facts=facts.ingredients,
            units=_nutrient_units(scope.nutrient_registry, profile.registry_version),
        )
        rows, present = [], set()
        for row in detail.ingredients:
            food = finding(row.food_ingredient_id)
            present.add(row.food_ingredient_id)
            if (
                nested is not None
                and food["identity"]["canonical_code"] == "BUTTER_PEASANT_72_5_UNSALTED"
            ):
                food["children"].append(finding(nested))
                present.add(nested)
            rows.append({"row_id": str(row.id), "position": row.position, "food": food})
        versions[course.value] = {
            "recipe_id": str(recipe.id),
            "version_id": str(key),
            "code": code,
            "version": 1,
            "source_sha256": digest,
            "rows": rows,
        }
        parts.append(
            LunchComponentFacts(
                key,
                course,
                digest,
                profile.per_serving_amount("ENERGY_KCAL"),
                frozenset(present),
                True,
                frozenset({Decimal(2)}),
                pin,
                profile.per_base_serving,
            )
        )
    return tuple(parts), {
        "manifest_sha256": POTATO_REVIEWED_PIN.sha256,
        "versions": versions,
    }
