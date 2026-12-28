import io
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402


@pytest.fixture()
def app(tmp_path):
    db_path = tmp_path / "test.sqlite3"
    storage = tmp_path / "storage"
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key-not-for-production-use-32b",
            "DATABASE": str(db_path),
            "STORAGE": str(storage),
            "WTF_CSRF_ENABLED": False,
            "RATELIMIT_ENABLED": False,
            "SESSION_COOKIE_SECURE": False,
        }
    )
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def csrf_app(tmp_path):
    return create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key-not-for-production-use-32b",
            "DATABASE": str(tmp_path / "csrf.sqlite3"),
            "STORAGE": str(tmp_path / "storage"),
            "WTF_CSRF_ENABLED": True,
            "RATELIMIT_ENABLED": False,
        }
    )


def register(client, username="owner", password="correct-horse-battery"):
    return client.post(
        "/register",
        data={"username": username, "password": password, "confirm": password},
        follow_redirects=True,
    )


def login(client, username="owner", password="correct-horse-battery"):
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )


def png_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), color=(200, 20, 40)).save(buf, format="PNG")
    return buf.getvalue()
