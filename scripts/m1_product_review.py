"""Private M1 review on a disposable snapshot. No issuer, writer or Planner hook."""

import json
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256

from scripts import audit_m1_school_lunch as school
from scripts import foodos_source_agreement as reference

# Leads named in docs/family-food/m1-product-review.md. None are assignments
# of a supplier to a canonical food. Even a matching declaration needs review.
LEADS = {
    "CHICKEN_BREAST": ("SAYAN_212", "FROZEN_SKINLESS_FILLET", "THAW_AND_TRIM"),
    "ONION_BULB_FRESH": ("ROSHAL_ONION", "UNPEELED_BULB", "DECLARATION_MISSING"),
    "PARSLEY": ("ROSHAL_GREENS", "FRESH_GREENS", "LEAF_NOT_ROOT"),
    "SALT_IODIZED": ("MEIRA_6414201631033", "KI_E535", "GRADE_IODINE_AND_ADDITIVE"),
    "WATER": ("VIVIDI_SNOW", "STILL_WATER", "CONDITIONING_AND_BROTH_SOURCE"),
}


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _card():
    path = "r3c-post-r3b-catalogue-gate/frozen-batch.json"
    raw = (school.DATA / path).read_bytes()
    _require(sha256(raw).hexdigest() == school.PINS[path], "R3-C")
    (card,) = (
        r
        for r in json.loads(raw)["selected"]
        if r["canonical_code"] == reference.CHICKEN
    )
    return card


def _check_version(detail, candidate, card):
    v, p = detail.version, candidate.declared_portion
    source = card["source_recipe_id"]
    edition = "c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d"
    _require(
        p is not None
        and detail.recipe.is_active
        and detail.recipe.id == v.recipe_id
        and detail.recipe.canonical_code
        == candidate.canonical_code
        == p.recipe_code
        == reference.CHICKEN
        and v.id == candidate.recipe_version_id == p.recipe_version_id
        and v.version_number == p.version_number == 2
        and v.source_name == "ru-school2022"
        and v.source_recipe_id == candidate.source_recipe_id == p.source == source
        and v.source_document_sha256
        == candidate.source_document_sha256
        == p.edition
        == edition
        and v.source_version == candidate.source_version == "sha256:" + edition
        and p.locator == "PDF 131"
        and p.package_sha
        == reference.PINS["data/curation/declared-macros-v1/portions.json"]
        and v.verification_status == candidate.verification_status == "SOURCE_VERIFIED"
        and v.rights_review_status == candidate.rights_review_status == "REVIEWED"
        and v.source_original_servings == v.base_servings == 1
        and v.source_output_g == candidate.source_output_g == p.output_g == 80
        and v.source_output_text
        == f"выход 80 г; точный source-card output для {source}",
        "VERSION_OR_SOURCE",
    )
    _require(
        not detail.equipment
        and [
            (s.recipe_version_id, s.position, s.instruction, s.stage_code)
            for s in detail.steps
        ]
        == [
            (v.id, i, text, None) for i, text in enumerate(card["consumer_steps_ru"], 1)
        ],
        "PROCESS",
    )


def report(assessment, detail):
    """Join the shared queue to the exact card. UUIDs stay on the private copy."""
    assessment = assessment.catalogue_baseline()
    card = _card()
    (c,) = (x for x in assessment.candidates if x.canonical_code == reference.CHICKEN)
    _check_version(detail, c, card)
    _require(not c.excluded_members and c.unresolved_members, "OUTSIDE_REVIEW_QUEUE")
    groups = assessment.shared_membership_review()
    required = card["ingredients"]
    _require(
        len(c.ingredient_facts)
        == len(detail.ingredients)
        == len(required)
        == len(LEADS),
        "ROW_COUNT",
    )
    products = []
    touched = set()
    for pos, (line, fact, src) in enumerate(
        zip(detail.ingredients, c.ingredient_facts, required, strict=True), 1
    ):
        code = src["food_code"]
        net = src["net_g"]
        gross = src["gross_g"]
        label = f"{src['source_label']}: брутто {gross} г; нетто {net} г"
        _require(
            line.position == pos
            and line.recipe_version_id == detail.version.id
            and line.id == fact.recipe_ingredient_id
            and line.food_ingredient_id == fact.food_ingredient_id
            and fact.canonical_code == code
            and line.source_amount_text == label
            and line.quantity == fact.quantity == Decimal(net)
            and line.unit == fact.unit == fact.default_unit == "g"
            and not line.optional
            and not fact.optional
            and fact.is_active
            and not fact.nested_food_ingredient_ids
            and not fact.membership_complete
            and line.prep_note is None,
            "INPUT_OR_BINDING",
        )
        (group,) = (g for g in groups if g.canonical_code == code)
        _require(
            group.food_ingredient_id == line.food_ingredient_id
            and group.rows.count((detail.version.id, line.id)) == 1,
            "QUEUE",
        )
        touched.update(v for v, _ in group.rows)
        supplier, form, question = LEADS[code]
        products.append(
            {
                "position": pos,
                "row_id": str(line.id),
                "food_id": str(line.food_ingredient_id),
                "code": code,
                "gross_g": gross,
                "net_g": net,
                "lead": supplier,
                "form_to_check": form,
                "open_question": question,
                "queue_rows": len(group.rows),
            }
        )
    _require(
        len({r["row_id"] for r in products})
        == len({r["food_id"] for r in products})
        == 5,
        "IDENTITY",
    )
    return {
        "source": card["source_recipe_id"],
        "version": detail.version.version_number,
        "version_id": str(detail.version.id),
        "edition": detail.version.source_document_sha256,
        "process_sha256": card["source_process_text_sha256"],
        "products": products,
        "related_versions_including_target": len(touched),
        "related_rows_including_target": sum(x["queue_rows"] for x in products),
        "other_queued_rows": sum(
            len(g.rows) for g in groups if g.canonical_code not in LEADS
        ),
        "review_status": "MANUFACTURER_SPECIFICATIONS_NOT_BOUND",
        "may_assign": False,
        "may_publish": False,
    }


@dataclass(frozen=True)
class SpecificationCopy:
    """Independent review material, not a credential. Never store private bytes."""

    row_id: str
    food_id: str
    lead: str
    form: str
    manufacturer: str
    revision: str
    declared_inputs: tuple[str, ...]
    document: bytes
    status: str


def _fingerprints(packet, copies):
    _require(set(copies) == set(LEADS), "INCOMPLETE_SET")
    result = {}
    for product in packet["products"]:
        code = product["code"]
        copy = copies[code]
        _require(
            isinstance(copy, SpecificationCopy) and copy.status == "CURRENT",
            "SOURCE_NOT_CURRENT",
        )
        _require(
            (copy.row_id, copy.food_id, copy.lead, copy.form)
            == (
                product["row_id"],
                product["food_id"],
                product["lead"],
                product["form_to_check"],
            ),
            "WRONG_PRODUCT",
        )
        _require(
            isinstance(copy.document, bytes)
            and copy.document.strip()
            and isinstance(copy.declared_inputs, tuple)
            and copy.declared_inputs
            and all(
                isinstance(s, str) and s.strip()
                for s in (copy.manufacturer, copy.revision, *copy.declared_inputs)
            ),
            "MISSING_EVIDENCE",
        )
        result[code] = (
            copy.manufacturer,
            copy.revision,
            copy.declared_inputs,
            sha256(copy.document).hexdigest(),
        )
    return result


def compare_copies(assessment, detail, previous_packet, previous_copies, fresh_copies):
    """Reject drift even if the supplier kept the same revision label.

    The caller obtains both sets independently. No authentication, approval
    or disjointness can be inferred from equal documents or self-reported status.
    """
    packet = report(assessment, detail)
    _require(packet == previous_packet, "REPEAT_REVIEW")
    old = _fingerprints(packet, previous_copies)
    new = _fingerprints(packet, fresh_copies)
    _require(old == new, "SOURCE_CONFLICT")
    return {code: values[-1] for code, values in new.items()}


# All fields are measured grams. Reused broth is transferred, never a new input.
# Values may be missing even when an adjacent stage has a measured total.
STAGES = {
    "first_cook": (("net_inputs",), ("portioned_meat", "broth", "first_removed")),
    "broth_transfer": (("broth",), ("broth_reused", "broth_set_aside")),
    "second_cook": (
        ("portioned_meat", "broth_reused"),
        ("cooked_meat", "final_broth", "second_removed"),
    ),
    "meat_split": (("cooked_meat",), ("meat_1", "meat_2", "meat_left", "meat_removed")),
    "broth_split": (
        ("final_broth",),
        ("broth_1", "broth_2", "broth_left", "broth_removed"),
    ),
}


def balance_g(measurements):
    """Signed discrepancies, not evaporation, approval or a scaling rule."""
    names = {name for stage in STAGES.values() for side in stage for name in side}
    _require(names.issuperset(measurements), "UNKNOWN_MEASUREMENT")
    values = {}
    for key, value in measurements.items():
        if value is not None:
            _require(
                isinstance(value, Decimal) and value.is_finite() and value >= 0, "GRAMS"
            )
            values[key] = Fraction(value)
    result = {}
    for stage, (incoming, outgoing) in STAGES.items():
        if any(name not in values for name in incoming + outgoing):
            result[stage] = None
        else:
            result[stage] = sum(values[n] for n in incoming) - sum(
                values[n] for n in outgoing
            )
    return result
