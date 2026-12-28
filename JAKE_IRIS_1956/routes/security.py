import json

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from core.authentication import login_required
from core.database import db, log_activity, utcnow
from core.diagnostics import assess_risk
from core.security import SECURITY_CHECKLIST, reject_credential_fields

bp = Blueprint("security", __name__)


@bp.route("/security", methods=["GET", "POST"])
@login_required
def centre():
    uid = session["uid"]
    report = None
    if request.method == "POST":
        blocked = reject_credential_fields(request.form)
        if blocked:
            flash(blocked, "error")
            return redirect(url_for("security.centre"))
        report = assess_risk(request.form)
        db().execute(
            "INSERT INTO security_assessments(user_id, report_json, created_at) VALUES (?,?,?)",
            (uid, json.dumps(report), utcnow()),
        )
        db().commit()
        log_activity(uid, "security", f"Preventive assessment: {report['risk_category']}")
        flash("Preventive assessment saved from the information you supplied.", "ok")
    history = db().execute(
        "SELECT * FROM security_assessments WHERE user_id=? ORDER BY id DESC LIMIT 8",
        (uid,),
    ).fetchall()
    parsed = []
    for row in history:
        parsed.append({"created_at": row["created_at"], "report": json.loads(row["report_json"])})
    return render_template(
        "security.html",
        checklist=SECURITY_CHECKLIST,
        report=report,
        history=parsed,
    )
