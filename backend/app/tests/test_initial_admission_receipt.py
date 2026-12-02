"""Structural and byte-level checks. These synthetic assertions grant no source authority."""

import json
from copy import deepcopy
from dataclasses import replace
from decimal import Decimal
from hashlib import sha256
from uuid import UUID

import pytest
from app.domain.initial_admission_projection import assignment_rows
from app.domain.initial_admission_receipt import (
    InitialAdmissionReceiptError,
    _digest,
    assignment_scope_digest,
    make_initial_receipt,
    read_initial_receipt,
)
from app.tests.test_initial_admission_projection import _week


def _pin(label, revision="2026-A"):
    return {
        "id": label,
        "revision": revision,
        "sha256": sha256((label + revision).encode()).hexdigest(),
    }


def _receipt_inputs(detail, edition="1"):
    methods = {
        p.member_id: p.reference_methodology_selection_id
        for p in detail.reference_methodology_pins
    }
    members = [
        {
            "member_id": str(p.member_id),
            "selection_id": str(p.selection_id),
            "methodology_id": str(methods[p.member_id]),
            "stored": [str(UUID(int=92, version=4)), str(UUID(int=91, version=4))],
            "additional": [],
            "targets": [
                {
                    "code": "ENERGY_KCAL",
                    "unit": "kcal",
                    "period": "DAY",
                    "value": "2000.000000",
                },
                {"code": "FIBER_G", "unit": "g", "period": "DAY", "value": None},
            ],
        }
        for p in detail.member_selections
    ]
    inputs = {
        "planner_version": "planner-v0.5",
        "config_version": detail.plan.config_version,
        "canonical_version": 1,
        "household_id": str(detail.plan.household_id),
        "week_start": detail.plan.week_start.isoformat(),
        "members": members,
        "candidates": _pin("catalogue_snapshot"),
        "policy": _pin("policy", edition),
    }
    bases, bindings = {}, []
    for row in assignment_rows(detail):
        fingerprint = assignment_scope_digest(row)
        binding = {
            k: v for k, v in row.items() if k not in ("recipe_version_id", "portion")
        }
        axes = [
            "COMPOSITION",
            "ROLE_COMPATIBILITY",
            "TECHNOLOGY",
            "PORTION",
            "NUTRITION",
        ]
        if row["source_kind"] == "COOK_COMPOSITION":
            axes.append("STRUCTURE")
        refs = []
        for axis in axes:
            # One decision can cover many assignments. Portion decisions here are individual.
            code = f"{axis}-{row['member_id']}" if axis == "PORTION" else axis
            if code not in bases:
                bases[code] = {
                    **_pin(code, edition),
                    "axis": axis,
                    "evidence": _pin("menu", edition),
                    "scope": [],
                }
            bases[code]["scope"].append(fingerprint)
            refs.append({"id": code, "revision": edition})
        bindings.append({**binding, "bases": refs})
    return {"inputs": inputs, "bases": list(bases.values()), "bindings": bindings}


@pytest.mark.parametrize(
    ("domain", "body", "expected"),
    [
        (
            "input",
            {"a": [1, 2], "b": "1.000000"},
            "84a60db12ba92859a2d6088a30f79619b13ad40a28ffcf2f5baeb7eee973e1f3",
        ),
        (
            "result",
            {"a": [1, 2], "b": "1.000000"},
            "a398198ce0f146a7d55ad525ba5f1ce765e286768f2dd7b58245f816eae16179",
        ),
        (
            "payload",
            {"a": [1, 2], "b": "1.000000"},
            "7b0a8a7c6c94581d0efdfcad4c0f8e782e16ff54260a5313753671709bedbaf1",
        ),
        (
            "input",
            {"value": None},
            "ef39b4e63500ced80fb4c5ccb2413bbd7cd3b52e2e41bb20ab867bfb54165e8c",
        ),
        (
            "input",
            {"value": "0.000000"},
            "ddb06028c9cd546cc8f3d47ebd2d32db893a41d75f6fe54cfbfef3199e7882dc",
        ),
        (
            "input",
            {"a": "пример"},
            "246415749dde115ab832f8b7d27112144495f6976d6d3c3be1192597ad20edb7",
        ),
    ],
)
def test_hash_vectors(domain, body, expected):
    assert _digest(domain, body) == expected


def test_replay_preserves_editions_order_and_unknowns():
    detail = _week()
    args = _receipt_inputs(detail)
    first = make_initial_receipt(detail, **args)
    assert (
        read_initial_receipt(detail, first.payload_json, first.payload_sha256) == first
    )
    for name in ("bases", "bindings"):
        args[name].reverse()
    for b in args["bindings"]:
        b["bases"].reverse()
    for b in args["bases"]:
        b["scope"].reverse()
    args["inputs"]["members"].reverse()
    for m in args["inputs"]["members"]:
        m["stored"].reverse()
        m["targets"].reverse()
    assert make_initial_receipt(detail, **args) == first
    updated = make_initial_receipt(detail, **_receipt_inputs(detail, "2"))
    assert first.result_digest == updated.result_digest
    assert first.input_digest != updated.input_digest
    assert first.payload_sha256 != updated.payload_sha256
    for member in args["inputs"]["members"]:
        next(t for t in member["targets"] if t["code"] == "FIBER_G")["value"] = (
            "0.000000"
        )
    zero = make_initial_receipt(detail, **args)
    assert zero.input_digest != first.input_digest
    assert zero.result_digest == first.result_digest


def test_rejects_rebinding_across_individual_standalone_servings():
    detail = _week()
    args = _receipt_inputs(detail)
    ordinary = [b for b in args["bindings"] if b["source_kind"] == "COOK_RECIPE"]
    a, b = ordinary[:2]
    assert a["member_id"] != b["member_id"]
    a["bases"], b["bases"] = b["bases"], a["bases"]
    with pytest.raises(InitialAdmissionReceiptError):
        make_initial_receipt(detail, **args)


@pytest.mark.parametrize(
    "defect",
    [
        "extra_field",
        "unknown_source_field",
        "private_profile",
        "wrong_method",
        "wrong_household",
        "wrong_configuration",
        "missing_member",
        "extra_exclusion",
        "empty_targets",
        "wrong_amount",
        "no_unit",
        "duplicate_targets",
        "missing_binding",
        "duplicate_binding",
        "invented_component",
        "fractional_position",
        "wrong_portion",
        "unreferenced_basis",
        "wrong_revision",
        "wrong_axis",
        "duplicate_basis",
        "extra_scope",
        "missing_scope",
        "source_conflict",
    ],
)
def test_rejects_incomplete_ambiguous_or_unbound_receipts(defect):
    detail = _week()
    args = _receipt_inputs(detail)
    inputs, bases, bindings = args["inputs"], args["bases"], args["bindings"]
    member, target = inputs["members"][0], inputs["members"][0]["targets"][0]
    if defect == "extra_field":
        inputs["untrusted"] = {}
    elif defect == "unknown_source_field":
        bases[0]["evidence"]["url"] = "unverified"
    elif defect == "private_profile":
        member["birth_date"] = "2001-01-01"
    elif defect == "wrong_method":
        member["methodology_id"] = inputs["members"][1]["methodology_id"]
    elif defect == "wrong_household":
        inputs["household_id"] = member["member_id"]
    elif defect == "wrong_configuration":
        inputs["config_version"] = "other"
    elif defect == "missing_member":
        inputs["members"].pop()
    elif defect == "extra_exclusion":
        member["stored"].append(member["stored"][0])
    elif defect == "empty_targets":
        member["targets"] = []
    elif defect == "wrong_amount":
        target["value"] = "1.1"
    elif defect == "no_unit":
        target["unit"] = None
    elif defect == "duplicate_targets":
        member["targets"].append(deepcopy(target))
    elif defect == "missing_binding":
        bindings.pop()
    elif defect == "duplicate_binding":
        bindings.append(deepcopy(bindings[0]))
    elif defect == "invented_component":
        next(b for b in bindings if b["source_kind"] == "COOK_RECIPE")[
            "component_position"
        ] = 1
    elif defect == "fractional_position":
        bindings[0]["event_position"] = True
    elif defect == "wrong_portion":
        old = detail.servings[0]
        detail = replace(
            detail,
            servings=(
                replace(old, portion_servings=old.portion_servings * 2),
                *detail.servings[1:],
            ),
        )
    elif defect == "unreferenced_basis":
        bases.append({**bases[0], "id": "unused"})
    elif defect == "wrong_revision":
        bindings[0]["bases"][0]["revision"] = "42"
    elif defect == "wrong_axis":
        bases[0]["axis"] = "PORTION"
    elif defect == "duplicate_basis":
        bases.append(deepcopy(bases[0]))
    elif defect == "extra_scope":
        bases[0]["scope"].append("5" * 64)
    elif defect == "missing_scope":
        bases[0]["scope"].pop()
    elif defect == "source_conflict":
        bases[0]["evidence"]["sha256"] = "5" * 64
    with pytest.raises(InitialAdmissionReceiptError):
        make_initial_receipt(detail, **args)


@pytest.mark.parametrize(
    "defect",
    [
        "lf",
        "wrong_digest",
        "duplicate_key",
        "array_order",
        "unknown_version",
        "false_result",
        "new_key",
    ],
)
def test_read_never_canonicalizes_or_repairs_corrupt_json(defect):
    detail = _week()
    receipt = make_initial_receipt(detail, **_receipt_inputs(detail))
    raw, checksum = receipt.payload_json, receipt.payload_sha256
    if defect == "lf":
        raw += "\n"
    elif defect == "wrong_digest":
        checksum = "0" * 64
    elif defect == "duplicate_key":
        raw = raw.replace(
            '"canonical_version":1', '"canonical_version":1,"canonical_version":1'
        )
    else:
        body = json.loads(raw)
        if defect == "array_order":
            body["bindings"].reverse()
        elif defect == "unknown_version":
            body["version"] = True
        elif defect == "false_result":
            body["result_digest"] = "a" * 64
        elif defect == "new_key":
            body["description"] = "unwanted"
        raw = json.dumps(body, separators=(",", ":"), sort_keys=True)
        checksum = _digest("payload", body)
    with pytest.raises(InitialAdmissionReceiptError):
        read_initial_receipt(detail, raw, checksum)


def test_meal_targets_pin_the_actual_recipient_and_slot():
    detail = _week()
    args = _receipt_inputs(detail)
    member = args["inputs"]["members"][0]
    slots = sorted(
        {
            (row["day"], row["event_position"])
            for row in assignment_rows(detail)
            if row["member_id"] == member["member_id"]
        }
    )
    for day, position in slots[:2]:
        member["targets"].append(
            {
                "code": "ENERGY_KCAL",
                "unit": "kcal",
                "period": "MEAL",
                "day": day,
                "event_position": position,
                "value": "50.000000000000",
            }
        )
    receipt = make_initial_receipt(detail, **args)
    assert (
        read_initial_receipt(detail, receipt.payload_json, receipt.payload_sha256)
        == receipt
    )
    member["targets"][-1]["event_position"] += 50
    with pytest.raises(InitialAdmissionReceiptError):
        make_initial_receipt(detail, **args)


def test_meal_energy_replays_the_full_product_of_daily_energy_and_event_share():
    detail = _week()
    args = _receipt_inputs(detail)
    member = args["inputs"]["members"][0]
    row = next(
        r for r in assignment_rows(detail) if r["member_id"] == member["member_id"]
    )
    meal = {
        "code": "ENERGY_KCAL",
        "unit": "kcal",
        "period": "MEAL",
        "day": row["day"],
        "event_position": row["event_position"],
    }
    member["targets"].append(meal)
    share = Decimal("0.333333")
    receipts = []
    for daily_energy, expected in (
        ("2371.790000", "790.595876070000"),
        ("2371.790001", "790.595876403333"),
    ):
        meal["value"] = format(Decimal(daily_energy) * share, "f")
        assert meal["value"] == expected
        receipt = make_initial_receipt(detail, **args)
        assert (
            read_initial_receipt(detail, receipt.payload_json, receipt.payload_sha256)
            == receipt
        )
        receipts.append(receipt)
    assert receipts[0].input_digest != receipts[1].input_digest
    assert receipts[0].result_digest == receipts[1].result_digest

    for noncanonical in ("790.595876", "790.5958764033330", 790.595876):
        meal["value"] = noncanonical
        with pytest.raises(InitialAdmissionReceiptError):
            make_initial_receipt(detail, **args)
    meal["value"] = "790.595876403333"
    member["targets"][0]["value"] = "2371.790000000000"
    with pytest.raises(InitialAdmissionReceiptError):
        make_initial_receipt(detail, **args)
