from pathlib import Path

from flask import Blueprint, flash, redirect, render_template, request, send_file, session, url_for

from core.authentication import login_required
from core.cases import get_case, list_cases
from core.database import log_activity
from core.evidence import evidence_dir, get_owned_evidence, list_user_evidence, store_upload

bp = Blueprint("evidence", __name__)


@bp.route("/evidence", methods=["GET", "POST"])
@login_required
def vault():
    uid = session["uid"]
    cases = list_cases(uid)
    if request.method == "POST":
        case_id = int(request.form.get("case_id") or 0)
        case_row = get_case(case_id, uid)
        upload = request.files.get("file")
        if not case_row:
            flash("Choose a recovery case you own.", "error")
            return redirect(url_for("evidence.vault"))
        if not upload or not upload.filename:
            flash("Choose a file to store.", "error")
            return redirect(url_for("evidence.vault"))
        data = upload.read()
        row, err = store_upload(uid, case_id, upload.filename, data)
        if err:
            flash(err, "error")
        else:
            log_activity(uid, "evidence", f"Stored {row['original_name']} on {case_row['case_code']}")
            flash("Evidence stored locally with a randomized filename.", "ok")
        return redirect(url_for("evidence.vault"))
    return render_template(
        "evidence.html",
        cases=cases,
        items=list_user_evidence(uid),
    )


@bp.route("/evidence/<int:evidence_id>/download")
@login_required
def download(evidence_id):
    uid = session["uid"]
    row = get_owned_evidence(evidence_id, uid)
    if not row:
        flash("Evidence not found.", "error")
        return redirect(url_for("evidence.vault"))
    path = evidence_dir() / row["stored_name"]
    if not path.exists():
        flash("Stored file is missing.", "error")
        return redirect(url_for("evidence.vault"))
    return send_file(
        path,
        mimetype=row["mime"],
        as_attachment=True,
        download_name=row["original_name"],
    )
