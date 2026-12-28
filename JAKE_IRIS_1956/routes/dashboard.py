from flask import Blueprint, render_template, session

from core.authentication import login_required
from core.database import db
from core.reminders import list_reminders

bp = Blueprint("dashboard", __name__)


def _count(sql, params):
    return int(db().execute(sql, params).fetchone()["n"])


@bp.route("/dashboard")
@login_required
def home():
    uid = session["uid"]
    stats = {
        "total_cases": _count("SELECT COUNT(*) AS n FROM cases WHERE user_id=?", (uid,)),
        "active_cases": _count(
            "SELECT COUNT(*) AS n FROM cases WHERE user_id=? AND status NOT IN ('REJECTED','ACCOUNT RESTORED — USER VERIFIED')",
            (uid,),
        ),
        "submitted": _count(
            "SELECT COUNT(*) AS n FROM cases WHERE user_id=? AND status IN ('SUBMITTED BY USER','PENDING','ACCEPTED','REJECTED','ACCOUNT RESTORED — USER VERIFIED')",
            (uid,),
        ),
        "pending": _count(
            "SELECT COUNT(*) AS n FROM cases WHERE user_id=? AND status IN ('SUBMITTED BY USER','PENDING')",
            (uid,),
        ),
        "restored": _count(
            "SELECT COUNT(*) AS n FROM cases WHERE user_id=? AND status='ACCOUNT RESTORED — USER VERIFIED'",
            (uid,),
        ),
        "rejected": _count(
            "SELECT COUNT(*) AS n FROM cases WHERE user_id=? AND status='REJECTED'",
            (uid,),
        ),
        "security_alerts": _count(
            "SELECT COUNT(*) AS n FROM security_assessments WHERE user_id=?",
            (uid,),
        ),
        "phishing_scans": _count(
            "SELECT COUNT(*) AS n FROM phishing_scans WHERE user_id=?",
            (uid,),
        ),
        "evidence_count": _count(
            "SELECT COUNT(*) AS n FROM evidence WHERE user_id=?",
            (uid,),
        ),
    }
    distribution = db().execute(
        "SELECT status, COUNT(*) AS n FROM cases WHERE user_id=? GROUP BY status",
        (uid,),
    ).fetchall()
    activity = db().execute(
        "SELECT * FROM activity WHERE user_id=? ORDER BY id DESC LIMIT 12",
        (uid,),
    ).fetchall()
    reminders = list_reminders(uid)
    return render_template(
        "dashboard.html",
        stats=stats,
        distribution=distribution,
        activity=activity,
        reminders=reminders,
    )
