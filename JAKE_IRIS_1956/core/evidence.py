"""Local evidence vault. Government ID is not requested."""

from __future__ import annotations

import hashlib
import io
import secrets
from pathlib import Path

from flask import current_app
from PIL import Image, UnidentifiedImageError

from core.database import db, utcnow

ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".pdf", ".txt"}
MAGIC = {
    "png": b"\x89PNG\r\n\x1a\n",
    "jpeg": b"\xff\xd8\xff",
    "pdf": b"%PDF",
}


def evidence_dir() -> Path:
    path = Path(current_app.config["STORAGE"]) / "evidence"
    path.mkdir(parents=True, exist_ok=True)
    return path


def detect_kind(filename: str, data: bytes) -> tuple[str | None, str | None]:
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXT:
        return None, "Only PNG, JPG, JPEG, PDF, and TXT files are accepted."
    if ext == ".png":
        if not data.startswith(MAGIC["png"]):
            return None, "The file content is not a PNG image."
        try:
            Image.open(io.BytesIO(data)).verify()
        except (UnidentifiedImageError, OSError):
            return None, "The PNG image could not be verified."
        return "image/png", None
    if ext in {".jpg", ".jpeg"}:
        if not data.startswith(MAGIC["jpeg"]):
            return None, "The file content is not a JPEG image."
        try:
            Image.open(io.BytesIO(data)).verify()
        except (UnidentifiedImageError, OSError):
            return None, "The JPEG image could not be verified."
        return "image/jpeg", None
    if ext == ".pdf":
        if not data.startswith(MAGIC["pdf"]):
            return None, "The file content is not a PDF."
        return "application/pdf", None
    if ext == ".txt":
        if b"\x00" in data[:4096]:
            return None, "Binary content is not accepted as TXT."
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            return None, "TXT evidence must be UTF-8 text."
        return "text/plain", None
    return None, "Unsupported file type."


def store_upload(user_id: int, case_id: int, filename: str, data: bytes) -> tuple[dict | None, str | None]:
    max_bytes = current_app.config["EVIDENCE_MAX_BYTES"]
    if len(data) > max_bytes:
        return None, f"File exceeds the {max_bytes // (1024 * 1024)} MB limit."
    if not data:
        return None, "The uploaded file is empty."
    mime, err = detect_kind(filename, data)
    if err:
        return None, err
    stored = secrets.token_hex(16) + Path(filename).suffix.lower()
    dest = evidence_dir() / stored
    dest.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    cur = db().execute(
        """INSERT INTO evidence(case_id, user_id, original_name, stored_name, mime, size, sha256, created_at)
           VALUES (?,?,?,?,?,?,?,?)""",
        (case_id, user_id, Path(filename).name[:180], stored, mime, len(data), digest, utcnow()),
    )
    db().commit()
    row = db().execute("SELECT * FROM evidence WHERE id=?", (cur.lastrowid,)).fetchone()
    return dict(row), None


def get_owned_evidence(evidence_id: int, user_id: int):
    return db().execute(
        "SELECT * FROM evidence WHERE id=? AND user_id=?",
        (evidence_id, user_id),
    ).fetchone()


def list_case_evidence(case_id: int, user_id: int):
    return db().execute(
        "SELECT * FROM evidence WHERE case_id=? AND user_id=? ORDER BY id DESC",
        (case_id, user_id),
    ).fetchall()


def list_user_evidence(user_id: int):
    return db().execute(
        "SELECT * FROM evidence WHERE user_id=? ORDER BY id DESC",
        (user_id,),
    ).fetchall()
