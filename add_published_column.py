# add_published_column.py
from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    engine = db.get_engine()
    conn = engine.connect()

    # get existing columns
    res = conn.execute(text("PRAGMA table_info(class_entry);")).fetchall()
    cols = [r[1] for r in res]
    print("Existing class_entry columns:", cols)

    if 'published' in cols:
        print("Column 'published' already exists — no action needed.")
    else:
        print("Adding 'published' column to class_entry table...")
        # SQLite: add INTEGER column with default 0 (False)
        conn.execute(text("ALTER TABLE class_entry ADD COLUMN published INTEGER DEFAULT 0"))
        print("Added 'published' column (default 0).")

    conn.close()
