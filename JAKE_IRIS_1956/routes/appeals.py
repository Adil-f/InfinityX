from io import BytesIO

from flask import Blueprint, flash, redirect, render_template, request, send_file, session, url_for

from core.appeal_engine import list_appeals, update_appeal
from core.authentication import login_required
from core.cases import get_case, list_cases
from core.database import log_activity
from core.pdf_reports import appeal_pdf

bp = Blueprint("appeals", __name__)


@bp.route("/appeals")
@bp.route("/appeals/<int:case_id>", methods=["GET", "POST"])
@login_required
def centre(case_id=None):
    uid = session["uid"]
    cases = list_cases(uid)
    if case_id is None:
        if cases:
            return redirect(url_for("appeals.centre", case_id=cases[0]["id"]))
        return render_template("appeals.html", cases=cases, case=None, appeals=[])
    case_row = get_case(case_id, uid)
    if not case_row:
        flash("Case not found.", "error")
        return redirect(url_for("appeals.centre"))
    if request.method == "POST":
        appeal_id = int(request.form.get("appeal_id") or 0)
        body = request.form.get("body") or ""
        if update_appeal(appeal_id, case_id, body[:20000]):
            log_activity(uid, "appeal", f"Edited appeal draft on {case_row['case_code']}")
            flash("Draft updated. Saving a draft does not submit it.", "ok")
        else:
            flash("Appeal draft not found.", "error")
        return redirect(url_for("appeals.centre", case_id=case_id))
    return render_template(
        "appeals.html",
        cases=cases,
        case=case_row,
        appeals=list_appeals(case_id),
    )


@bp.route("/appeals/<int:case_id>/<int:appeal_id>/pdf")
@login_required
def pdf(case_id, appeal_id):
    uid = session["uid"]
    case_row = get_case(case_id, uid)
    if not case_row:
        flash("Case not found.", "error")
        return redirect(url_for("appeals.centre"))
    rows = [row for row in list_appeals(case_id) if row["id"] == appeal_id]
    if not rows:
        flash("Appeal draft not found.", "error")
        return redirect(url_for("appeals.centre", case_id=case_id))
    payload = appeal_pdf(case_row, rows[0])
    return send_file(
        BytesIO(payload),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{case_row['case_code']}-{rows[0]['version']}.pdf",
    )
