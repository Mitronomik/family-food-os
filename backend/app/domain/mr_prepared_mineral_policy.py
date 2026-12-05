"""Owner-approved source policy for four declared elements in one edition of MR."""

import re

MANIFEST = "data/curation/mr-prepared-minerals-v1/decisions.json"
MANIFEST_SHA256 = "1973155ac02cf591fab5a5b3edb1a6f34180e478023f34ff72b1d049bc780de7"
EDITION_SHA256 = "973acb53eee7a04c76853dff80988a0f9b70e704495b715639cd8a34a747293e"
RULE = "MR_PREPARED_MINERALS_V1"
# Removing an edition withdraws permission to publish or consume derived values.
ACTIVE_EDITIONS = frozenset({EDITION_SHA256})


def permits_reference(reference, source_name, edition):
    if not reference.startswith("data/curation/mr-prepared-minerals-"):
        return True
    return (
        edition in ACTIVE_EDITIONS
        and source_name == "RU_MR_2_4_0162_19"
        and re.fullmatch(
            re.escape(MANIFEST) + r"#cards\.[0-9]+\.[0-9]+а?@sha256:[a-f0-9]{64}",
            reference,
        )
        is not None
    )
