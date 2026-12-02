"""Private-to-tests source of synthetic grants, issued before Planner is called."""

import hashlib
import json
from contextlib import contextmanager
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid4

from app.domain.composite_lunch_selection import (
    JointLunchPortions,
    LunchComponentFacts,
    LunchMassBounds,
    LunchPortionChoice,
    QualifiedLunchStructure,
)
from app.domain.initial_admission_receipt import assignment_scope_digest
from app.domain.meal_compositions import (
    CourseCardinality,
    DraftMealStructureRule,
    MealCourseKind,
    RequiredCourseCoverage,
    rule_snapshot_digest,
)
from app.domain.meal_patterns import MealRole
from app.domain.recipe_nutrition_v2 import CanonicalNutrientAmount
from app.services.initial_admission_history import (
    HistoricalMaterial,
    HistoricalPin,
    HistoricalQualification,
)
from app.services.initial_week_pool import slot_pool_projection
from app.services.initial_week_qualification import (
    CurrentAdmissionUnavailable,
    CurrentDecision,
    InitialWeekSlot,
    qualification_reference,
)

AXES = ("COMPOSITION", "ROLE_COMPATIBILITY", "TECHNOLOGY", "PORTION", "NUTRITION")
CHICKEN = "BOILED_CHICKEN_MAIN_PRODUCT"
GOULASH = "SCHOOL2022_54_2M_BEEF_GOULASH"
# Independently stipulated technical composition closure for these two artificial
# grants. Never derive completeness from a missing binding or Nutrition graph.
SYNTHETIC_COMPLETE_FOODS = {
    CHICKEN: ("CHICKEN_CATEGORY_2_RAW",),
    GOULASH: (
        "BEEF_CATEGORY_1_RAW",
        "ONION_BULB_FRESH",
        "TOMATO_PUREE_PASTE",
        "BUTTER_PEASANT_72_5_UNSALTED",
        "FLOUR_WHEAT_HIGH_GRADE",
        "SALT_IODIZED",
        "WATER",
    ),
}


def _bytes(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def _pin(material):
    return HistoricalPin(
        material.id, material.revision, hashlib.sha256(material.content).hexdigest()
    )


def _rule(composed):
    requirements = [CourseCardinality(MealCourseKind.MAIN, 1, 1)]
    if composed:
        requirements.append(CourseCardinality(MealCourseKind.SECOND, 0, 1))
    return DraftMealStructureRule(
        "TEST_ONLY_CHICKEN_AND_OPTIONAL_GOULASH" if composed else "TEST_ONLY_CHICKEN",
        1,
        MealRole.LUNCH,
        tuple(requirements),
        RequiredCourseCoverage.PER_PARTICIPANT,
    )


def _edition_options(slot, scope, recipes, role_reference):
    record = scope["slots"].get(slot.day.isoformat())
    if (
        record is None
        or slot.occurrence != 1
        or slot.position != record["position"]
        or slot.role.value != record["role"]
        or set(map(str, slot.member_ids)) != record["members"].keys()
    ):
        return ()
    composed = record["composed"]
    facts = []
    offers = {m: {} for m in slot.member_ids}
    for code in record["courses"]:
        source = recipes[code]
        version = UUID(source["version"])
        course = MealCourseKind(source["course"])
        facts.append(
            LunchComponentFacts(
                version,
                course,
                source["source_pin"],
                Decimal(source["kcal"]),
                frozenset(UUID(i) for i in source["foods"]),
                source["synthetic_composition_complete"],
                frozenset(Decimal(n) for n in source["synthetic_batch_factors"]),
                source["nutrition_pin"],
                tuple(
                    CanonicalNutrientAmount(k, None if v is None else Decimal(v))
                    for k, v in source["nutrients"]
                ),
            )
        )
        for member in slot.member_ids:
            factor = record["members"][str(member)].get(str(version))
            if factor is not None:
                offers[member][version] = (
                    LunchPortionChoice(
                        Decimal(factor), Decimal(source["synthetic_mass_g"])
                    ),
                )
    rule = _rule(composed)
    return (
        QualifiedLunchStructure(
            slot.plan_id,
            slot.event_id,
            rule,
            role_reference,
            tuple(facts),
            {m: {} for m in slot.member_ids},
            {m: {f.course: 1 for f in facts} for m in slot.member_ids},
            not composed,
            JointLunchPortions(
                offers,
                {
                    m: LunchMassBounds(
                        *(Decimal(g) for g in record["synthetic_member_mass_bounds_g"])
                    )
                    for m in slot.member_ids
                },
            ),
        ),
    )


def _publish_slot_pools(scope, recipes, role_reference):
    # Scoring later instantiates different graph IDs. The source's scope is
    # calendar/role/attendee based and independent of caller exclusions.
    projections = []
    for day, record in sorted(scope["slots"].items()):
        members = tuple(sorted(UUID(m) for m in record["members"]))
        slot = InitialWeekSlot(
            plan_id=uuid4(),
            event_id=uuid4(),
            day=date.fromisoformat(day),
            position=record["position"],
            occurrence=1,
            role=MealRole(record["role"]),
            member_ids=members,
            targets_kcal={},
            exclusions_by_member={},
            member_scopes={},
        )
        options = _edition_options(slot, scope, recipes, role_reference)
        projections.append(slot_pool_projection(slot, options))
    return projections


def issue_grants(directory, home, week, subjects, recipes, *, composed_offsets=(0,)):
    """The test-source publisher predeclares the allowed slot/member/portion matrix.

    Every quantity used as a physical authorization here is synthetic. The
    underlying catalogue identities and canonical nutrition come from the DB.
    The fixture has no access to a generated plan, projection or receipt.
    """
    by_course = {record["course"]: code for code, record in recipes.items()}
    main, second = by_course["MAIN"], by_course["SECOND"]
    members = tuple(subjects)
    slots = {}
    for offset in range(7):
        composed = offset in composed_offsets
        portions = {m: {recipes[main]["version"]: "1.000000"} for m in members}
        if composed:
            portions[members[1]][recipes[second]["version"]] = "1.000000"
        slots[(week + timedelta(days=offset)).isoformat()] = {
            "position": 1,
            "role": "LUNCH",
            "composed": composed,
            "courses": [main, second] if composed else [main],
            "rule": rule_snapshot_digest(_rule(composed)),
            "members": portions,
            "synthetic_member_mass_bounds_g": ["1", "200"],
        }
    for edition in ("1", "2"):
        scope = {
            "household": str(home),
            "week": week.isoformat(),
            "subjects": subjects,
            "slots": slots,
        }
        docs = {
            "policy": {
                "purpose": "synthetic engineering fixture only",
                "planner_version": "initial-composite-lunch-v1",
                "config_version": "initial-composite-week-v1",
                "scope": scope,
                "edition": edition,
            },
            "candidates": {
                "recipes": recipes,
                "ordering": "source-and-course",
                "tie": "canonical-version",
            },
            "evidence": {
                "scope": scope,
                "catalogue": recipes,
                "purpose": "synthetic grants only",
            },
        }
        for axis in (*AXES, "STRUCTURE"):
            docs[axis] = {
                "axis": axis,
                "granted": True,
                "evidence_sha256": hashlib.sha256(_bytes(docs["evidence"])).hexdigest(),
            }
            # The role ruling is reissued byte-for-byte; its revision changes.
            if axis != "ROLE_COMPATIBILITY":
                docs[axis]["edition"] = edition
        role = HistoricalMaterial(
            "ROLE_COMPATIBILITY", edition, _bytes(docs["ROLE_COMPATIBILITY"])
        )
        docs["candidates"]["initial_slot_pools_v1"] = _publish_slot_pools(
            scope, recipes, qualification_reference(_pin(role))
        )
        (directory / f"edition-{edition}.json").write_bytes(_bytes(docs))


class TechnicalWeekSource:
    """Immutable editions; the active test source is fixed for its lifetime."""

    def __init__(self, path, edition="1"):
        self.path = Path(path)
        self.edition = edition

    def _edition(self, revision):
        if revision not in ("1", "2"):
            raise CurrentAdmissionUnavailable("Unknown technical edition")
        return TechnicalEpoch(
            json.loads((self.path / f"edition-{revision}.json").read_bytes()), revision
        )

    @contextmanager
    def hold_current(self, household_id, week_start):
        epoch = self._edition(self.edition)
        if not epoch.in_scope(household_id, week_start):
            raise CurrentAdmissionUnavailable("Foreign technical Household or week")
        yield epoch

    def restore_snapshot(self, household_id, week_start, kind, pin, context):
        epoch = self._edition(pin.revision)
        if (
            kind in ("policy", "candidates")
            and pin.id == kind
            and epoch.in_scope(household_id, week_start)
        ):
            material = epoch.material(kind)
            inputs = json.loads(context.inputs_json)
            if material.matches(pin) and all(
                inputs[key] == epoch.documents["policy"][key]
                for key in ("planner_version", "config_version")
            ):
                return material
        return None

    def restore_qualification(
        self,
        household_id,
        week_start,
        policy,
        candidates,
        decision,
        context,
        assignments,
    ):
        epoch = self._edition(policy.revision)
        if (
            not epoch.in_scope(household_id, week_start)
            or policy != epoch.policy
            or candidates != epoch.candidates
        ):
            return None
        if decision.id not in (*AXES, "STRUCTURE") or not epoch.material(
            decision.id
        ).matches(decision):
            return None
        inputs, graph = json.loads(context.inputs_json), json.loads(context.graph_json)
        return HistoricalQualification(
            decision.id,
            epoch.material(decision.id),
            epoch.material("evidence"),
            frozenset(
                assignment_scope_digest(row)
                for row in assignments
                if decision.id in epoch.axes_for(row, inputs, graph)
            ),
            context.input_digest,
            context.result_digest,
        )


def _portions_covered(event, slot, recipes):
    """Apply the preissued member/recipe masses and pooled batch sizes to actual servings."""
    by_version = {recipes[code]["version"]: recipes[code] for code in slot["courses"]}
    sums = {}
    meals = {member: Decimal(0) for member in slot["members"]}
    assigned = set()
    for part in event.get("components", [event]):
        version = part.get("recipe_version_id")
        if version not in by_version or version in sums:
            return False
        source = by_version[version]
        total = Decimal(0)
        for serving in part["servings"]:
            member = serving["member_id"]
            choice = slot["members"].get(member, {}).get(version)
            if choice != serving["portion"] or (member, version) in assigned:
                return False
            assigned.add((member, version))
            total += Decimal(choice)
            # This mass was issued for this specific factor, not inferred
            # from an assumed conversion from recipe inputs or batch yield.
            meals[member] += Decimal(source["synthetic_mass_g"])
        if total not in {Decimal(f) for f in source["synthetic_batch_factors"]}:
            return False
        sums[version] = total
    expected = {
        (member, version)
        for member, offered in slot["members"].items()
        for version in offered
    }
    minimum, maximum = map(Decimal, slot["synthetic_member_mass_bounds_g"])
    return assigned == expected and all(
        minimum <= mass <= maximum for mass in meals.values()
    )


class TechnicalEpoch:
    def __init__(self, documents, edition):
        self.documents = documents
        self.edition = edition
        self.scope = documents["policy"]["scope"]
        self.recipes = documents["candidates"]["recipes"]
        self.policy = _pin(self.material("policy"))
        self.candidates = _pin(self.material("candidates"))

    def material(self, name):
        return HistoricalMaterial(name, self.edition, _bytes(self.documents[name]))

    def in_scope(self, household, week):
        return (str(household), week.isoformat()) == (
            self.scope["household"],
            self.scope["week"],
        )

    def options_for_slot(self, slot):
        if any(
            slot.member_scopes[m].profile_digest
            != self.scope["subjects"][str(m)]["profile_digest"]
            for m in slot.member_ids
        ):
            return ()
        return _edition_options(
            slot,
            self.scope,
            self.recipes,
            qualification_reference(_pin(self.material("ROLE_COMPATIBILITY"))),
        )

    def axes_for(self, row, inputs, graph):
        evidence = self.documents["evidence"]
        if evidence["scope"] != self.scope or evidence["catalogue"] != self.recipes:
            return ()
        slot = self.scope["slots"].get(row["day"])
        if slot is None or row["event_position"] != slot["position"]:
            return ()
        member, recipe = row["member_id"], row["recipe_version_id"]
        if slot["members"].get(member, {}).get(recipe) != row["portion"]:
            return ()
        source = next(
            (s for s in self.recipes.values() if s["version"] == recipe), None
        )
        subject = next((m for m in inputs["members"] if m["member_id"] == member), None)
        grant = self.scope["subjects"][member]
        profiles = {
            p["member_id"]: p["member_snapshot_sha256"]
            for p in graph["methodology_pins"]
        }
        if (
            profiles.get(member) != grant["profile_digest"]
            or source is None
            or subject is None
            or subject["selection_id"] != grant["selection"]
            or subject["methodology_id"] != grant["method"]
            or set(subject["stored"] + subject["additional"]) & set(source["foods"])
        ):
            return ()
        if (subject["stored"] or subject["additional"]) and not source[
            "catalogue_membership_complete"
        ]:
            return ()
        event = next(
            (
                e
                for e in graph["events"]
                if e["day"] == row["day"]
                and e["event_position"] == row["event_position"]
            ),
            None,
        )
        if (
            not event
            or event["role"] != slot["role"]
            or not _portions_covered(event, slot, self.recipes)
        ):
            return ()
        meal_targets = [
            t
            for t in subject["targets"]
            if t["code"] == "ENERGY_KCAL"
            and t["period"] == "MEAL"
            and t.get("day") == row["day"]
            and t.get("event_position") == row["event_position"]
            and t["unit"] == "kcal"
        ]
        if len(meal_targets) != 1 or Decimal(meal_targets[0]["value"]) != Decimal(
            grant["meal_kcal"]
        ):
            return ()
        if slot["composed"]:
            if (
                event["source_kind"] != "COOK_COMPOSITION"
                or event["rule_snapshot_sha256"] != slot["rule"]
            ):
                return ()
            if not any(
                c["component_position"] == row.get("component_position")
                and c["recipe_version_id"] == recipe
                and c["course"] == source["course"]
                for c in event["components"]
            ):
                return ()
            required = (*AXES, "STRUCTURE")
        elif event["source_kind"] == "COOK_RECIPE":
            required = AXES
        else:
            return ()
        evidence_pin = _pin(self.material("evidence"))
        return tuple(
            axis
            for axis in required
            if self.documents[axis]["granted"] is True
            and self.documents[axis]["axis"] == axis
            and self.documents[axis]["evidence_sha256"] == evidence_pin.sha256
        )

    def decisions_for(self, assignment, *, inputs, graph):
        axes = self.axes_for(assignment, inputs, graph)
        required = (
            (*AXES, "STRUCTURE")
            if assignment["source_kind"] == "COOK_COMPOSITION"
            else AXES
        )
        if set(axes) != set(required):
            raise CurrentAdmissionUnavailable(
                "No preissued synthetic grant for assignment"
            )
        return tuple(
            CurrentDecision(
                axis, _pin(self.material(axis)), _pin(self.material("evidence"))
            )
            for axis in axes
        )
