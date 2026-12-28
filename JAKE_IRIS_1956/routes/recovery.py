import json

from flask import Blueprint, flash, redirect, render_template, request, send_file, session, url_for
from io import BytesIO

from core.appeal_engine import generate_appeals, list_appeals, save_drafts
from core.authentication import login_required
from core.cases import create_case, get_case, list_cases, set_status, update_case_fields
from core.database import STATUSES, db, log_activity, utcnow
from core.diagnostics import CATEGORIES, build_report, latest_diagnostic, save_diagnostic
from core.evidence import list_case_evidence
from core.pdf_reports import case_report_pdf
from core.reminders import schedule_follow_up
from core.security import reject_credential_fields

bp = Blueprint("recovery", __name__)

WORKFLOW = [
    "Identify the account issue.",
    "Review the exact official notification.",
    "Identify the appropriate official recovery route.",
    "Prepare an accurate appeal draft if a review is offered.",
    "Open the official submission page yourself.",
    "Complete any identity verification only on Meta channels.",
    "Record the submission date and any Meta reference number.",
    "Schedule a reasonable follow-up reminder.",
    "Update the case from the actual Meta response.",
    "Confirm restored access yourself before marking the account restored.",
]


@bp.route("/recovery", methods=["GET", "POST"])
@login_required
def centre():
    uid = session["uid"]
    if request.method == "POST":
        blocked = reject_credential_fields(request.form)
        if blocked:
            flash(blocked, "error")
            return redirect(url_for("recovery.centre"))
        row, err = create_case(
            uid,
            request.form.get("username") or "",
            request.form.get("profile_url") or "",
            request.form.get("profile_id") or "",
            request.form.get("category") or "",
        )
        if err:
            flash(err, "error")
            return redirect(url_for("recovery.centre"))
        log_activity(uid, "case", f"Created case {row['case_code']} for @{row['ig_username']}")
        flash("Recovery case created. Next, record the exact Instagram notice.", "ok")
        return redirect(url_for("recovery.diagnostics", case_id=row["id"]))
    return render_template(
        "recovery.html",
        cases=list_cases(uid),
        categories=CATEGORIES,
        workflow=WORKFLOW,
        prefill={
            "username": request.args.get("username") or "",
            "profile_url": request.args.get("profile_url") or "",
            "profile_id": request.args.get("profile_id") or "",
        },
    )


@bp.route("/recovery/<int:case_id>", methods=["GET", "POST"])
@login_required
def diagnostics(case_id):
    uid = session["uid"]
    case_row = get_case(case_id, uid)
    if not case_row:
        flash("Case not found.", "error")
        return redirect(url_for("recovery.centre"))
    if request.method == "POST":
        blocked = reject_credential_fields(request.form)
        if blocked:
            flash(blocked, "error")
            return redirect(url_for("recovery.diagnostics", case_id=case_id))
        action = request.form.get("action") or "diagnose"
        if action == "diagnose":
            notice = (request.form.get("notification") or "").strip()
            explanation = (request.form.get("explanation") or "").strip()
            update_case_fields(
                case_id,
                notification_text=notice,
                user_explanation=explanation,
            )
            case_row = get_case(case_id, uid)
            report = build_report(
                case_row,
                notice,
                case_row["problem_category"],
                explanation,
            )
            update_case_fields(case_id, diagnosed_category=report["analysis"]["likely_category"])
            save_diagnostic(case_id, report)
            log_activity(uid, "diagnostic", f"Diagnostic saved for {case_row['case_code']}")
            flash("Diagnostic report generated from the information you provided.", "ok")
        elif action == "note":
            body = (request.form.get("note") or "").strip()
            if body:
                db().execute(
                    "INSERT INTO notes(case_id, body, created_at) VALUES (?,?,?)",
                    (case_id, body[:4000], utcnow()),
                )
                db().commit()
                flash("Note saved.", "ok")
        elif action == "status":
            err = set_status(
                case_row,
                request.form.get("status") or "",
                restored_confirm=request.form.get("restored_confirm") == "yes",
            )
            if err:
                flash(err, "error")
            else:
                log_activity(uid, "status", f"{case_row['case_code']} → {request.form.get('status')}")
                flash("Case status updated from your report. This is not a Meta confirmation.", "ok")
        elif action == "submit_record":
            reference = (request.form.get("meta_reference") or "").strip()[:80]
            update_case_fields(
                case_id,
                status="SUBMITTED BY USER",
                submitted_at=utcnow(),
                meta_reference=reference or None,
            )
            log_activity(uid, "submit", f"User recorded a submission for {case_row['case_code']}")
            flash("Submission recorded as user-reported. This app did not send anything to Meta.", "ok")
        elif action == "follow_up":
            hours = 24 if request.form.get("hours") == "24" else 12
            due = schedule_follow_up(
                case_id,
                hours,
                "Follow up on the official Meta response. This is not a restoration deadline.",
            )
            flash(f"Follow-up planned for {due}. Instagram does not guarantee a 12–24 hour outcome.", "ok")
        return redirect(url_for("recovery.diagnostics", case_id=case_id))

    notes = db().execute(
        "SELECT * FROM notes WHERE case_id=? ORDER BY id DESC", (case_id,)
    ).fetchall()
    report = latest_diagnostic(case_id)
    return render_template(
        "diagnostics.html",
        case=get_case(case_id, uid),
        report=report,
        notes=notes,
        statuses=STATUSES,
        appeals=list_appeals(case_id),
        evidence=list_case_evidence(case_id, uid),
        workflow=WORKFLOW,
    )


@bp.route("/recovery/<int:case_id>/appeals", methods=["POST"])
@login_required
def make_appeals(case_id):
    uid = session["uid"]
    case_row = get_case(case_id, uid)
    if not case_row:
        flash("Case not found.", "error")
        return redirect(url_for("recovery.centre"))
    evidence = [row["original_name"] for row in list_case_evidence(case_id, uid)]
    prior = len(list_appeals(case_id))
    drafts = generate_appeals(case_row, evidence, prior)
    save_drafts(case_id, drafts)
    if case_row["status"] == "DRAFT":
        update_case_fields(case_id, status="READY TO SUBMIT")
    log_activity(uid, "appeal", f"Appeal drafts generated for {case_row['case_code']}")
    flash("Three appeal drafts saved. Nothing was submitted to Meta.", "ok")
    return redirect(url_for("appeals.centre", case_id=case_id))


@bp.route("/recovery/<int:case_id>/pdf")
@login_required
def pdf(case_id):
    uid = session["uid"]
    case_row = get_case(case_id, uid)
    if not case_row:
        flash("Case not found.", "error")
        return redirect(url_for("recovery.centre"))
    payload = case_report_pdf(
        case_row,
        latest_diagnostic(case_id),
        list_appeals(case_id),
        list_case_evidence(case_id, uid),
    )
    return send_file(
        BytesIO(payload),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{case_row['case_code']}-report.pdf",
    )


@bp.route("/support")
@login_required
def support():
    return render_template("support.html")
