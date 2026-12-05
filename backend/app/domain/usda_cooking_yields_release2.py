"""Edition pins for the USDA Cooking Yields Release 2 source policy."""

from dataclasses import dataclass

METHODOLOGY = "USDA_CookingYields_MeatPoultry02.pdf"
METHODOLOGY_SHA256 = "69492fdf8334e8fbcf4a9204e70d685cbca5cf32f6e99a6648976db833e53765"
# Physical (one-based) PDF pages, independently checked on these exact bytes.
PDF_PAGE_COUNTS = {METHODOLOGY_SHA256: 30}


POLICY = "USDA_COOKING_YIELDS_RELEASE_2_V1"
CONTRACT_SHA256 = "2f47e3847dbcecab1fb3cf859276ffff17a95106310041e15cd45bf5feba2094"
SOURCE = (
    "https://catalog.data.gov/dataset/usda-table-of-cooking-yields-for-meat-and-poultry"
)
TABLE = "USDA_CookingYields_MeatPoultry02_0.csv"
DICTIONARY = "USDA_CookingYields_MeatPoultry02_DD.csv"
WORKBOOK = "USDA_CookingYields_MeatPoultry02.xlsx"
FILES = {
    TABLE: (
        21559,
        "e6144d36488781c3eab2428bd4fd576d85092a93fc709aa05868d20fe6ba1f4f",
    ),
    DICTIONARY: (
        1677,
        "a58e2eaca6ea1ebd2d8f24ef8130f0bc02d6621459b267278ade96e891f18870",
    ),
    METHODOLOGY: (
        100996,
        METHODOLOGY_SHA256,
    ),
    WORKBOOK: (
        35078,
        "13bd2cec633841867bf8532ed57114c81f3791b9bcd35a396dec6a1b960773ff",
    ),
}

PROCESS_CONDITIONS = frozenset(
    (
        "sample_size",
        "pretreatment",
        "heat_medium",
        "equipment",
        "endpoint",
        "weighing_interval",
        "liquid_disposition",
        "Wcr_basis",
        "Wch_basis",
    )
)

# Publication reads the latest reviewed pair. Historical receipts may resolve
# only their original pair. A replaced or unavailable pin never selects a newer
# study or assignment. No qualified extracts have been accepted in this release.
FilePin = tuple[str, int, str]


@dataclass(frozen=True)
class EvidenceEdition:
    study: FilePin | None = None
    assignment: FilePin | None = None

    def matches(self, study_digest: str, assignment_digest: str) -> bool:
        return bool(
            self.study
            and self.assignment
            and self.study[2] == study_digest
            and self.assignment[2] == assignment_digest
        )


REVIEWED_EXTRACT_EDITIONS: tuple[EvidenceEdition, ...] = ()


def current_extracts() -> EvidenceEdition:
    return (
        REVIEWED_EXTRACT_EDITIONS[-1]
        if REVIEWED_EXTRACT_EDITIONS
        else EvidenceEdition()
    )
