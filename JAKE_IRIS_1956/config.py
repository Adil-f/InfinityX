import os
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or None
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("APP_ENV") == "production" or os.getenv(
        "SESSION_COOKIE_SECURE"
    ) in {"1", "true", "True"}
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_REFRESH_EACH_REQUEST = True
    DATABASE = os.getenv("DATABASE_PATH", str(ROOT / "instance" / "app.sqlite3"))
    STORAGE = os.getenv("STORAGE_PATH", str(ROOT / "storage"))
    WTF_CSRF_TIME_LIMIT = 3600
    WTF_CSRF_SSL_STRICT = os.getenv("APP_ENV") == "production"
    EVIDENCE_MAX_BYTES = 8 * 1024 * 1024
    BACKUP_MAX_BYTES = 16 * 1024 * 1024
    LOGIN_RATE = "8 per minute"
    REGISTER_RATE = "5 per minute"
    SCAN_RATE = "30 per minute"
