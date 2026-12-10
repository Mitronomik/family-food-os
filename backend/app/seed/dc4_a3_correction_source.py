"""Original DC4-A3 correction artifact, validation and source-pinned successor seeds."""

import hashlib
import json
import re
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.db.config import REPOSITORY_ROOT
from app.services.food_recipes import RecipeCatalogueConflictError

PACKAGE = REPOSITORY_ROOT / "data/curation/dc4-a3-russian-step-corrections"
CORRECTIONS_PATH = PACKAGE / "corrections.json"
CORRECTIONS_GIT_BLOB_SHA = "ec1f8fca9ff8d3c4ac844f6eab0c3411ece54c68"
ASCII_WORD_RE = re.compile(r"[A-Za-z]{2,}")

CORRECTION_CODES = (
    "SCHOOL2022_54_1R_COD_CUTLET",
    "SCHOOL2022_54_2R_PINK_SALMON_CUTLET",
    "SCHOOL2022_54_3R_POLLOCK_CUTLET",
    "SCHOOL2022_54_10R_PINK_SALMON_TOMATO_VEGETABLES",
    "SCHOOL2022_54_11R_POLLOCK_TOMATO_VEGETABLES",
    "SCHOOL2022_54_8M_STEAMED_BEEF_MEATBALLS",
    "SCHOOL2022_54_11M_BEEF_PILAF",
)


def _git_blob_sha(raw: bytes) -> str:
    payload = b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw
    return hashlib.sha1(payload).hexdigest()


def _decimal(value: Any, *, field: str) -> Decimal:
    if not isinstance(value, str):
        raise TypeError(f"{field} must be a Decimal string.")
    parsed = Decimal(value)
    if not parsed.is_finite() or parsed < 0 or format(parsed, "f") != value:
        raise ValueError(f"{field} must be a canonical non-negative Decimal.")
    return parsed


def _load_corrections(path: Path = CORRECTIONS_PATH) -> dict[str, Any]:
    raw = path.read_bytes()
    if path == CORRECTIONS_PATH and _git_blob_sha(raw) != CORRECTIONS_GIT_BLOB_SHA:
        raise ValueError("DC4-A3 correction artifact Git blob changed.")
    payload = json.loads(raw.decode("utf-8"))
    if (
        payload.get("schema_version") != "DC4_A3_RUSSIAN_STEP_CORRECTION_V1"
        or payload.get("issue") != 176
        or payload.get("accepted_base") != "2a16521a69d48b6df6dcec944ef39fd270d0a95f"
        or payload.get("source_name") != "ru-school2022"
        or payload.get("source_document_sha256")
        != "c9264cf521ae699fb30a964d5668caec8f31ff1efc1f13a3dd055df40ebafb5d"
    ):
        raise ValueError("DC4-A3 correction artifact identity changed.")

    rows = payload.get("recipes")
    if not isinstance(rows, list):
        raise TypeError("DC4-A3 corrections must be a list.")
    codes = tuple(row.get("canonical_code") for row in rows)
    if codes != CORRECTION_CODES:
        raise ValueError("DC4-A3 correction recipe set/order changed.")

    for row in rows:
        old_steps = row.get("old_steps")
        new_steps = row.get("new_steps")
        if (
            not isinstance(old_steps, list)
            or not old_steps
            or not isinstance(new_steps, list)
            or len(old_steps) != len(new_steps)
            or old_steps == new_steps
            or any(not isinstance(step, str) or not step.strip() for step in new_steps)
            or any(ASCII_WORD_RE.search(step) for step in new_steps)
        ):
            raise ValueError(
                f"DC4-A3 Russian correction is invalid: {row.get('canonical_code')}."
            )
        _decimal(row.get("output_mass_g"), field="output_mass_g")
        _decimal(row.get("energy_kcal"), field="energy_kcal")
    return payload


def _assert_frozen_source_match(
    correction: dict[str, Any],
    old_seed,
    old_spec,
    artifact: dict[str, Any],
) -> None:
    if (
        old_seed.canonical_code != correction["canonical_code"]
        or old_seed.version.source_name != artifact["source_name"]
        or old_seed.version.source_recipe_id != correction["source_recipe_id"]
        or old_seed.version.source_version != artifact["source_version"]
        or old_seed.version.source_document_sha256 != artifact["source_document_sha256"]
        or (old_seed.version.rights_basis or "") != artifact["rights_basis"]
        or tuple(old_seed.version.steps) != tuple(correction["old_steps"])
        or old_spec.output_mass_g
        != _decimal(correction["output_mass_g"], field="output_mass_g")
        or dict(old_spec.expected_available_amounts).get("ENERGY_KCAL")
        != _decimal(correction["energy_kcal"], field="energy_kcal")
    ):
        raise RecipeCatalogueConflictError(
            f"DC4-A3 frozen source contract drifted: {old_seed.canonical_code}."
        )


def _successor_seed(old_seed, correction: dict[str, Any], artifact: dict[str, Any]):
    return replace(
        old_seed,
        version=replace(
            old_seed.version,
            change_note=artifact["change_note"],
            steps=tuple(correction["new_steps"]),
        ),
    )
