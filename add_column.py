# add_column.py — add missing created_at column to student table (SQLite)
from app import app
from models import db
import sqlalchemy

with app.app_context():
    engine = db.get_engine()
    conn = engine.connect()
    # Check if column exists first
    res = conn.execute(sqlalchemy.text("PRAGMA table_info(student);"))
    cols = [r[1] for r in res.fetchall()]
    if 'created_at' in cols:
        print("Column 'created_at' already exists in student table.")
    else:
        print("Adding column 'created_at' to student table...")
        conn.execute(sqlalchemy.text("ALTER TABLE student ADD COLUMN created_at DATETIME"))
        print("Done.")
    conn.close()
