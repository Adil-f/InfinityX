"""Application security helpers. Instagram credentials are never accepted."""

from datetime import datetime, timedelta, timezone

from flask import request

from core.database import db, utcnow

FORBIDDEN_FIELDS = {
    "instagram_password",
    "ig_password",
    "otp",
    "one_time_code",
    "sessionid",
    "session_cookie",
    "backup_code",
    "backup_codes",
    "auth_token",
    "access_token",
}


def client_ip() -> str:
    return (request.headers.get("X-Forwarded-For") or request.remote_addr or "unknown").split(
        ","
    )[0].strip()


def record_login_attempt(username: str | None, success: bool) -> None:
    db().execute(
        "INSERT INTO login_attempts(ip, username, success, created_at) VALUES (?,?,?,?)",
        (client_ip(), username, 1 if success else 0, utcnow()),
    )
    db().commit()


def recent_failed_logins(username: str | None = None, minutes: int = 15) -> int:
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).replace(
        microsecond=0
    ).isoformat()
    if username:
        row = db().execute(
            """SELECT COUNT(*) AS n FROM login_attempts
               WHERE success=0 AND created_at>=? AND (ip=? OR username=?)""",
            (cutoff, client_ip(), username),
        ).fetchone()
    else:
        row = db().execute(
            "SELECT COUNT(*) AS n FROM login_attempts WHERE success=0 AND created_at>=? AND ip=?",
            (cutoff, client_ip()),
        ).fetchone()
    return int(row["n"])


def reject_credential_fields(form) -> str | None:
    keys = {str(k).lower() for k in form.keys()}
    hit = keys & FORBIDDEN_FIELDS
    if hit:
        return "This application never collects Instagram passwords, OTPs, cookies, backup codes, or tokens."
    return None


SECURITY_CHECKLIST = [
    {
        "id": "unique_password",
        "title": "Unique password",
        "detail": "Use a password that is not reused on email or other social accounts. This app never asks for it.",
    },
    {
        "id": "two_factor",
        "title": "Two-factor authentication",
        "detail": "Turn on 2FA in Instagram Accounts Center. Prefer an authenticator app over SMS when available.",
    },
    {
        "id": "recovery_email",
        "title": "Recovery email security",
        "detail": "Protect the email and phone number linked to Instagram. Losing them makes recovery harder.",
    },
    {
        "id": "devices",
        "title": "Recognized devices",
        "detail": "Review Login activity in Instagram and log out of devices you do not recognize.",
    },
    {
        "id": "third_party",
        "title": "Third-party apps",
        "detail": "Remove apps and websites you no longer use from Instagram's Apps and websites settings.",
    },
    {
        "id": "phishing",
        "title": "Phishing awareness",
        "detail": "Instagram will not ask for your password by DM. Open instagram.com or the official app yourself.",
    },
    {
        "id": "post_recovery",
        "title": "Post-recovery protection",
        "detail": "After access returns, change the password, review sessions, and confirm contact details.",
    },
]
