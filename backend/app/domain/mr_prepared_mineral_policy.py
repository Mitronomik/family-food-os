"""Owner-approved source policy for four declared elements in one edition of MR."""

MANIFEST = "data/curation/mr-prepared-minerals-v1/decisions.json"
MANIFEST_SHA256 = "f7f97465dc98f22e62400d1f09d62972dabb9cd24b3524c7334d692a9570a0ae"
EDITION_SHA256 = "973acb53eee7a04c76853dff80988a0f9b70e704495b715639cd8a34a747293e"
RULE = "MR_PREPARED_MINERALS_V1"
CODES = frozenset({"CALCIUM", "MAGNESIUM", "PHOSPHORUS", "IRON"})
ACTIVE_EDITIONS = frozenset({EDITION_SHA256})
HISTORICAL_READABLE_EDITIONS = frozenset({EDITION_SHA256})
