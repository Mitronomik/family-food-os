"""Immutable basis for an internally generated initial composite MealPlan."""

MIGRATION_ID = "0047_meal_plan_initial_admission_receipts"
SQLITE_MIGRATION_MODE = "foreign_key_rebuild"

_TABLE = "meal_plan_initial_admission_receipts"

# WITHOUT ROWID makes plan_id the only possible replacement key, even when
# recursive_triggers is OFF and REPLACE would bypass the DELETE trigger.
_TABLE_SQL = f"""CREATE TABLE {_TABLE} (
    plan_id CHAR(32) PRIMARY KEY NOT NULL
        REFERENCES meal_plans(id) ON DELETE RESTRICT,
    payload_json TEXT NOT NULL CHECK (
        typeof(payload_json) = 'text' AND instr(payload_json, char(0)) = 0
        AND json_valid(payload_json) AND json_type(payload_json) = 'object'
    ),
    payload_sha256 CHAR(64) NOT NULL CHECK (
        typeof(payload_sha256) = 'text' AND instr(payload_sha256, char(0)) = 0
        AND length(payload_sha256) = 64 AND payload_sha256 NOT GLOB '*[^0-9a-f]*'
    )
) WITHOUT ROWID"""

_GUARD = "BEGIN SELECT RAISE(ABORT, 'immutable MealPlan admission receipt'); END"
_SCHEMA_SQL = (
    _TABLE_SQL,
    f"CREATE TRIGGER trg_{_TABLE}_no_update BEFORE UPDATE ON {_TABLE} {_GUARD}",
    f"CREATE TRIGGER trg_{_TABLE}_no_delete BEFORE DELETE ON {_TABLE} {_GUARD}",
    f"""CREATE TRIGGER trg_{_TABLE}_no_replace BEFORE INSERT ON {_TABLE}
        WHEN EXISTS (SELECT 1 FROM {_TABLE} WHERE plan_id = NEW.plan_id)
        {_GUARD}""",
)


def upgrade(db):
    for statement in _SCHEMA_SQL:
        db.execute(statement)


def schema_matches(db, *, applied: bool) -> bool:
    # SQLite retains the migration's CREATE statements in sqlite_master.
    # Comparing them also detects a correctly named but weakened CHECK/trigger.
    rows = db.execute(
        "SELECT sql FROM sqlite_master WHERE tbl_name = ? COLLATE NOCASE AND sql IS NOT NULL",
        (_TABLE,),
    )
    actual = {row[0] for row in rows}
    return actual == (set(_SCHEMA_SQL) if applied else set())
