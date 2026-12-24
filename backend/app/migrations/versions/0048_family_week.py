"""Private household mode. No changes to the strict versions or receipts."""
MIGRATION_ID = "0048_family_week"


def upgrade(db):
    if not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")
    db.execute("""CREATE TABLE family_space (
        singleton INTEGER PRIMARY KEY CHECK(singleton=1), household TEXT NOT NULL,
        revision INTEGER NOT NULL, report TEXT NOT NULL, signature TEXT NOT NULL, profile TEXT)""")
    db.execute("""CREATE TABLE family_recipe (
        id TEXT PRIMARY KEY, body TEXT NOT NULL, active INTEGER NOT NULL)""")
    db.execute("""CREATE TABLE family_stock (
        stock TEXT PRIMARY KEY, food_id TEXT NOT NULL UNIQUE, body TEXT NOT NULL)""")
    db.execute("""CREATE TABLE family_history (
        revision INTEGER PRIMARY KEY, plan TEXT NOT NULL, closed INTEGER NOT NULL,
        occurred TEXT NOT NULL)""")
    db.execute("""CREATE TABLE family_receipt (
        request_key TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, result TEXT NOT NULL)""")
