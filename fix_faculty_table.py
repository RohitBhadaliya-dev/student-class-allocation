# fix_faculty_table.py
# Run once to repair faculty table schema (handles NOT NULL fid issues).
# Usage: .venv active, then `python fix_faculty_table.py`

from app import app
from models import db
from sqlalchemy import text
import datetime

def get_cols(conn, table):
    res = conn.execute(text(f"PRAGMA table_info({table});")).fetchall()
    return [r[1] for r in res]

with app.app_context():
    engine = db.get_engine()
    conn = engine.connect()

    # Inspect current faculty columns
    try:
        cols = get_cols(conn, "faculty")
    except Exception as e:
        print("Error reading faculty table:", e)
        conn.close()
        raise

    print("Existing faculty columns:", cols)

    # Desired schema columns
    desired_cols = ["id", "name", "email", "created_at"]

    # If table already matches desired simple schema, nothing to do
    if all(c in cols for c in desired_cols) and len(cols) == len(desired_cols):
        print("Faculty table already has desired schema. No changes needed.")
        conn.close()
        exit(0)

    # We'll create a new table faculty_new with desired schema (id primary key)
    # and then copy data over (mapping existing columns where possible).
    print("Creating faculty_new and migrating data...")

    # Create backup of existing table by renaming it (safe)
    try:
        conn.execute(text("ALTER TABLE faculty RENAME TO faculty_backup;"))
        print("Renamed existing table to 'faculty_backup'.")
    except Exception as e:
        print("Failed to rename existing table:", e)
        conn.close()
        raise

    # Create new faculty table with desired schema
    conn.execute(text("""
        CREATE TABLE faculty (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            created_at DATETIME
        )
    """))
    print("Created new 'faculty' table with columns (id, name, email, created_at).")

    # Copy data from backup
    # Determine available source columns in backup
    backup_cols = get_cols(conn, "faculty_backup")
    print("Backup columns:", backup_cols)

    # Build SELECT list mapping
    select_parts = []
    # name
    if "name" in backup_cols:
        select_parts.append("name")
    else:
        select_parts.append("'' AS name")
    # email
    if "email" in backup_cols:
        select_parts.append("email")
    else:
        select_parts.append("NULL AS email")
    # created_at: try created_at or createdAt or timestamp; else use current timestamp
    if "created_at" in backup_cols:
        select_parts.append("created_at")
    elif "createdAt" in backup_cols:
        select_parts.append("createdAt AS created_at")
    else:
        now = datetime.datetime.utcnow().isoformat(sep=' ')
        select_parts.append(f"'{now}' AS created_at")

    select_sql = ", ".join(select_parts)
    insert_sql = f"INSERT INTO faculty (name, email, created_at) SELECT {select_sql} FROM faculty_backup;"
    try:
        conn.execute(text(insert_sql))
        print("Copied data from faculty_backup into new faculty table.")
    except Exception as e:
        print("Error copying data into new faculty table:", e)
        # Attempt to restore backup if copy fails
        try:
            conn.execute(text("ALTER TABLE faculty RENAME TO faculty_failed;"))
            conn.execute(text("ALTER TABLE faculty_backup RENAME TO faculty;"))
            print("Restored original table due to failure.")
        except Exception as e2:
            print("Failed to restore original table automatically:", e2)
        conn.close()
        raise

    # If copy succeeded, keep backup (don't drop immediately). Optionally rename for clarity.
    print("Migration complete. Old table left as 'faculty_backup'.")
    conn.close()
