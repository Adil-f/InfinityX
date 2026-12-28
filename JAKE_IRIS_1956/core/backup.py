"""Backup and restore of the local SQLite database and evidence files."""

from __future__ import annotations

import io
import json
import shutil
import sqlite3
import zipfile
from pathlib import Path

from flask import current_app

from core.database import init


def backup_bytes() -> bytes:
    db_path = Path(current_app.config["DATABASE"])
    storage = Path(current_app.config["STORAGE"]) / "evidence"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        if db_path.exists():
            zf.write(db_path, arcname="app.sqlite3")
        manifest = {"app": "JAKE_IRIS_1956", "files": []}
        if storage.exists():
            for item in storage.iterdir():
                if item.is_file():
                    zf.write(item, arcname=f"evidence/{item.name}")
                    manifest["files"].append(item.name)
        zf.writestr("manifest.json", json.dumps(manifest))
    return buf.getvalue()


def restore_from_bytes(data: bytes) -> str | None:
    if not data:
        return "Backup file is empty."
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        return "Backup is not a valid ZIP archive."
    names = set(zf.namelist())
    if "app.sqlite3" not in names or "manifest.json" not in names:
        return "Backup is missing the database or manifest."
    db_path = Path(current_app.config["DATABASE"])
    evidence = Path(current_app.config["STORAGE"]) / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    tmp = db_path.with_suffix(".restore")
    tmp.write_bytes(zf.read("app.sqlite3"))
    try:
        conn = sqlite3.connect(tmp)
        conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'").fetchone()
        conn.close()
    except sqlite3.Error:
        tmp.unlink(missing_ok=True)
        return "Backup database could not be opened."
    shutil.copy2(tmp, db_path)
    tmp.unlink(missing_ok=True)
    for name in names:
        if name.startswith("evidence/") and not name.endswith("/"):
            target = evidence / Path(name).name
            if ".." in Path(name).parts:
                continue
            target.write_bytes(zf.read(name))
    init()
    return None
