# verify_columns.py
from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    res = db.session.execute(text("PRAGMA table_info(class_entry);")).fetchall()
    print("class_entry columns:", [r[1] for r in res])
