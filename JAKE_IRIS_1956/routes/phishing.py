import json

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from core.extensions import limiter
from core.authentication import login_required
from core.database import db, log_activity
from core.phishing import analyze_message, analyze_url, save_scan

bp = Blueprint("phishing", __name__)


@bp.route("/phishing", methods=["GET", "POST"])
@login_required
@limiter.limit("30 per minute")
def centre():
    uid = session["uid"]
    report = None
    if request.method == "POST":
        kind = request.form.get("kind") or "url"
        raw = request.form.get("payload") or ""
        report = analyze_url(raw) if kind == "url" else analyze_message(raw)
        save_scan(uid, kind, report)
        log_activity(uid, "phishing", f"{kind} scan → {report['risk']}")
        flash("Scan complete. Suspicious links were not opened.", "ok")
    history = db().execute(
        "SELECT * FROM phishing_scans WHERE user_id=? ORDER BY id DESC LIMIT 12",
        (uid,),
    ).fetchall()
    parsed = []
    for row in history:
        parsed.append(
            {
                "created_at": row["created_at"],
                "risk": row["risk"],
                "score": row["score"],
                "input_type": row["input_type"],
                "input_text": row["input_text"],
                "report": json.loads(row["report_json"]),
            }
        )
    return render_template("phishing.html", report=report, history=parsed)
