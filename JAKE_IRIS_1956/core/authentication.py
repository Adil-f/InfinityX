import re
from functools import wraps

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from flask import flash, redirect, session, url_for

from core.database import db, utcnow

HASHER = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,32}$")
MIN_PASSWORD = 12


def hash_password(password: str) -> str:
    return HASHER.hash(password)


def verify_password(stored: str, password: str) -> bool:
    try:
        return HASHER.verify(stored, password)
    except (VerifyMismatchError, InvalidHashError, ValueError):
        return False


def needs_rehash(stored: str) -> bool:
    try:
        return HASHER.check_needs_rehash(stored)
    except (InvalidHashError, ValueError):
        return True


def validate_app_username(username: str) -> str | None:
    if not username or not USERNAME_RE.match(username):
        return "Use 3–32 letters, numbers, or underscores for the local app username."
    return None


def validate_app_password(password: str, confirm: str | None = None) -> str | None:
    if not password or len(password) < MIN_PASSWORD:
        return f"Use an app password of at least {MIN_PASSWORD} characters."
    if confirm is not None and password != confirm:
        return "The password confirmation does not match."
    lowered = password.lower()
    if lowered in {"password1234", "instagram123", "changeme1234"}:
        return "Choose a less common app password."
    return None


def user_count() -> int:
    row = db().execute("SELECT COUNT(*) AS n FROM users").fetchone()
    return int(row["n"])


def create_user(username: str, password: str) -> int:
    cur = db().execute(
        "INSERT INTO users(username, password, revision, created_at) VALUES (?,?,1,?)",
        (username, hash_password(password), utcnow()),
    )
    db().commit()
    return int(cur.lastrowid)


def get_user_by_name(username: str):
    return db().execute(
        "SELECT * FROM users WHERE username = ? COLLATE NOCASE", (username,)
    ).fetchone()


def get_user(user_id: int):
    return db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def login_user(user) -> None:
    session.clear()
    session.permanent = True
    session["uid"] = int(user["id"])
    session["revision"] = int(user["revision"])
    session["username"] = user["username"]


def logout_user() -> None:
    session.clear()


def current_user_id():
    return session.get("uid")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("uid"):
            flash("Sign in to continue.", "error")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped
