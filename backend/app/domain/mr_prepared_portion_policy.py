"""Declared total fat and thiamin on the exact prepared portions accepted in #372."""

from app.domain.mr_prepared_mineral_policy import EDITION_SHA256

RULE = "MR_PREPARED_FAT_THIAMIN_V1"
CODES = frozenset({"FAT_TOTAL", "THIAMIN"})
MANIFEST = "data/curation/mr-prepared-fat-thiamin-v1/decisions.json"
MANIFEST_SHA256 = "6adf7c97fe5205af5323f24c8e252ce3abd83c7ac4122aac455d4153ef292802"
# An edition can remain readable under one field policy after the other is revoked.
ACTIVE_EDITIONS = frozenset({EDITION_SHA256})
HISTORICAL_READABLE_EDITIONS = frozenset({EDITION_SHA256})
