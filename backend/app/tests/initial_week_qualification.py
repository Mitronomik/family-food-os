"""Private-to-tests source of synthetic grants, issued before Planner is called."""

import hashlib
import json
from contextlib import contextmanager
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from uuid import UUID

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
from app.services.initial_week_qualification import (
    CurrentAdmissionUnavailable,
    CurrentDecision,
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


def issue_grants(directory, home, week, subjects, recipes, *, composed_offset=0):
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
        composed = offset == composed_offset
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
        record = self.scope["slots"].get(slot.day.isoformat())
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
            source = self.recipes[code]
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
                qualification_reference(_pin(self.material("ROLE_COMPATIBILITY"))),
                tuple(facts),
                {m: {} for m in slot.member_ids},
                {m: {f.course: 1 for f in facts} for m in slot.member_ids},
                not composed,
                JointLunchPortions(
                    offers,
                    {
                        m: LunchMassBounds(
                            *(
                                Decimal(g)
                                for g in record["synthetic_member_mass_bounds_g"]
                            )
                        )
                        for m in slot.member_ids
                    },
                ),
            ),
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
        if (
            source is None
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
        if not event or event["role"] != slot["role"]:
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
