"""Read the pinned decisions for declared fat and thiamin in an MR portion."""

import hashlib
import json
from decimal import Decimal
from pathlib import Path

from app.domain import mr_prepared_portion_policy as policy


def source_manifest() -> dict:
    path = Path(__file__).resolve().parents[3] / policy.MANIFEST
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != policy.MANIFEST_SHA256:
        raise ValueError("Изменился закреплённый набор решений по жирам и тиамину МР.")
    return json.loads(raw)


def decision_reference(card: str) -> str:
    # The digest covers this exact card and its parent decision; the fragment selects it.
    if card not in source_manifest()["cards"]:
        raise ValueError("Карта вне области допуска жиров и тиамина.")
    return f"{policy.MANIFEST}@sha256:{policy.MANIFEST_SHA256}#cards.{card}"


def admitted_amounts(card: str) -> dict[str, Decimal]:
    cells = source_manifest()["cards"][card]["cells"]
    return {
        code: Decimal(cell["lexeme"].replace(",", "."))
        for code, cell in cells.items()
        if "lexeme" in cell
    }
