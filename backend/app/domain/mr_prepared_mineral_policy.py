"""Owner-approved source policy for four declared elements in one edition of MR."""

MANIFEST = "data/curation/mr-prepared-minerals-v1/decisions.json"
MANIFEST_SHA256 = "4df68b303ff015594a07940e097c51d7c457c98bedfc9eb44c29baad384577c9"
EDITION_SHA256 = "973acb53eee7a04c76853dff80988a0f9b70e704495b715639cd8a34a747293e"
RULE = "MR_PREPARED_MINERALS_V1"
CODES = frozenset({"CALCIUM", "MAGNESIUM", "PHOSPHORUS", "IRON"})
ACTIVE_EDITIONS = frozenset({EDITION_SHA256})
HISTORICAL_READABLE_EDITIONS = frozenset({EDITION_SHA256})
