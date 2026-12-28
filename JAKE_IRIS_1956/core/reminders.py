"""Follow-up reminders. A 12–24 hour plan is never a restoration deadline."""

from datetime import datetime, timedelta, timezone

from core.database import db, utcnow


def schedule_follow_up(case_id: int, hours: int, note: str) -> str:
    hours = 12 if hours < 12 else 24 if hours > 24 else hours
    due = (datetime.now(timezone.utc) + timedelta(hours=hours)).replace(microsecond=0).isoformat()
    db().execute(
        "INSERT INTO reminders(case_id, due_at, note, done) VALUES (?,?,?,0)",
        (case_id, due, note[:400]),
    )
    db().execute(
        "UPDATE cases SET follow_up_at=?, updated_at=? WHERE id=?",
        (due, utcnow(), case_id),
    )
    db().commit()
    return due


def list_reminders(user_id: int):
    return db().execute(
        """SELECT reminders.*, cases.case_code, cases.ig_username
           FROM reminders JOIN cases ON cases.id = reminders.case_id
           WHERE cases.user_id=? ORDER BY reminders.due_at""",
        (user_id,),
    ).fetchall()
