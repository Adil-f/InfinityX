"""Recovery case helpers."""

import secrets

from core.database import STATUSES, db, utcnow
from core.diagnostics import CATEGORIES, validate_profile_url, validate_username


def new_case_code() -> str:
    return "IRX-" + secrets.token_hex(4).upper()


def create_case(user_id: int, username: str, profile_url: str, profile_id: str, category: str):
    handle, err = validate_username(username)
    if err:
        return None, err
    url, err = validate_profile_url(profile_url, handle)
    if err:
        return None, err
    if category not in CATEGORIES:
        return None, "Choose a supported account problem category."
    now = utcnow()
    code = new_case_code()
    cur = db().execute(
        """INSERT INTO cases(
            case_code, user_id, ig_username, profile_url, profile_id, problem_category,
            diagnosed_category, status, created_at, updated_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (
            code,
            user_id,
            handle,
            url,
            (profile_id or "").strip()[:64] or None,
            category,
            category,
            "DRAFT",
            now,
            now,
        ),
    )
    db().commit()
    row = db().execute("SELECT * FROM cases WHERE id=?", (cur.lastrowid,)).fetchone()
    return row, None


def get_case(case_id: int, user_id: int):
    return db().execute(
        "SELECT * FROM cases WHERE id=? AND user_id=?", (case_id, user_id)
    ).fetchone()


def list_cases(user_id: int):
    return db().execute(
        "SELECT * FROM cases WHERE user_id=? ORDER BY id DESC", (user_id,)
    ).fetchall()


def update_case_fields(case_id: int, **fields):
    if not fields:
        return
    fields["updated_at"] = utcnow()
    assignments = ", ".join(f"{k}=?" for k in fields)
    values = list(fields.values()) + [case_id]
    db().execute(f"UPDATE cases SET {assignments} WHERE id=?", values)
    db().commit()


def set_status(case_row, new_status: str, restored_confirm: bool = False) -> str | None:
    if new_status not in STATUSES:
        return "Unknown status."
    current = case_row["status"]
    if new_status == "SUBMITTED BY USER" and current == "DRAFT":
        return "Generate or mark the appeal ready before recording a user submission."
    if new_status == "ACCOUNT RESTORED — USER VERIFIED" and not restored_confirm:
        return "Confirm that you personally regained access before marking the account restored."
    fields = {"status": new_status}
    if new_status == "ACCOUNT RESTORED — USER VERIFIED":
        fields["restored_confirmed"] = 1
    update_case_fields(case_row["id"], **fields)
    return None
