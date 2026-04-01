# config.py
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "data.db"))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Admin allowed IPs for onsite-only admin access. Put your office LAN IPs here (e.g. "192.168.1.10").
    # If empty list => allow admin login from anywhere (NOT recommended for production).
    ALLOWED_ADMIN_IPS = ["127.0.0.1"]
