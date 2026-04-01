# fix_schema.py
# Safely add missing columns to SQLite tables used by the app.
# Run once. Requires your venv active and app/models importable.

from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    engine = db.get_engine()
    conn = engine.connect()

    def get_cols(table):
        res = conn.execute(text(f"PRAGMA table_info({table});")).fetchall()
        return [r[1] for r in res]

    changes = []

    # 1) student.created_at  (DATETIME)
    tbl = "student"
    need = "created_at"
    cols = get_cols(tbl)
    if need not in cols:
        print(f"Adding column {tbl}.{need} ...")
        conn.execute(text(f"ALTER TABLE {tbl} ADD COLUMN {need} DATETIME"))
        changes.append(f"{tbl}.{need}")

    # 2) class_entry.published (INTEGER default 0)
    tbl = "class_entry"
    need = "published"
    cols = get_cols(tbl)
    if need not in cols:
        print(f"Adding column {tbl}.{need} ...")
        conn.execute(text(f"ALTER TABLE {tbl} ADD COLUMN {need} INTEGER DEFAULT 0"))
        changes.append(f"{tbl}.{need}")

    # 3) class_entry.created_at (DATETIME)
    tbl = "class_entry"
    need = "created_at"
    cols = get_cols(tbl)
    if need not in cols:
        print(f"Adding column {tbl}.{need} ...")
        conn.execute(text(f"ALTER TABLE {tbl} ADD COLUMN {need} DATETIME"))
        changes.append(f"{tbl}.{need}")

    # 4) faculty.email (TEXT)
    tbl = "faculty"
    need = "email"
    cols = get_cols(tbl)
    if need not in cols:
        print(f"Adding column {tbl}.{need} ...")
        conn.execute(text(f"ALTER TABLE {tbl} ADD COLUMN {need} TEXT"))
        changes.append(f"{tbl}.{need}")

    # 5) any other columns you expect? add checks here similarly.

    if changes:
        print("Added columns:", changes)
    else:
        print("No missing columns detected. Database schema already up-to-date.")

    conn.close()
