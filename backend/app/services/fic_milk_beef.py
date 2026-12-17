"""Approved current recipe rows and source identities from #404."""

import hashlib
import json
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PACKAGE = ROOT / "data/curation/fic-milk-beef"
RECEIPT = ROOT / "docs/family-food/fic-nutrition-license-receipt.md"
MILK = "MILK_2_5"
BEEF = "BEEF_CATEGORY_1_RAW"
SOURCE_VERSION = "snapshot-2026-09-20-155107ddb381c147"
SOURCE_CODES = {MILK: "928", BEEF: "18"}
REVIEW = "docs/family-food/fic-milk-beef-input-contract.md"
PRODUCTS = {
    MILK: ("Молоко 2,5%", "dairy"),
    BEEF: ("Говядина I категории, сырая", "meat"),
}
ROWS_SHA = "1c73abc11e7b94e08dadf8f4283a0dee9dba924deb13686cb9ade344f165a653"
README_SHA = "98b46c20221d50c0554f043a38de60cd653f069eaa4f451e8539c11a2247863a"
RECEIPT_SHA = "8373beb545149d8828d0e1bd321ec5fee9a90f65d3992371f4ba40cd74858a7c"


def checked_bytes(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Изменилась проверенная выписка ФИЦ ({path.name}).")
    return raw


def approved_rows():
    checked_bytes(RECEIPT, RECEIPT_SHA)
    checked_bytes(PACKAGE / "README.md", README_SHA)
    rows = json.loads(checked_bytes(PACKAGE / "rows.json", ROWS_SHA))
    return frozenset(
        (code, version, seed, position, food, Decimal(net))
        for code, version, seed, position, food, net in rows
    )
