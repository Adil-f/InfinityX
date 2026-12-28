from io import BytesIO

from flask import Blueprint, current_app, flash, redirect, render_template, request, send_file, session, url_for

from core.authentication import login_required
from core.backup import backup_bytes, restore_from_bytes
from core.database import log_activity

bp = Blueprint("settings", __name__)


@bp.route("/settings")
@login_required
def home():
    return render_template("settings.html")


@bp.route("/settings/backup")
@login_required
def backup():
    uid = session["uid"]
    payload = backup_bytes()
    log_activity(uid, "backup", "Downloaded a local backup archive")
    return send_file(
        BytesIO(payload),
        mimetype="application/zip",
        as_attachment=True,
        download_name="jake_iris_1956_backup.zip",
    )


@bp.route("/settings/restore", methods=["POST"])
@login_required
def restore():
    uid = session["uid"]
    upload = request.files.get("backup")
    if not upload:
        flash("Choose a backup ZIP.", "error")
        return redirect(url_for("settings.home"))
    data = upload.read()
    if len(data) > current_app.config["BACKUP_MAX_BYTES"]:
        flash("Backup exceeds the restore size limit.", "error")
        return redirect(url_for("settings.home"))
    err = restore_from_bytes(data)
    if err:
        flash(err, "error")
    else:
        session.clear()
        flash("Backup restored. Sign in again with the restored local account.", "ok")
        return redirect(url_for("auth.login"))
    log_activity(uid, "restore", "Restore attempted")
    return redirect(url_for("settings.home"))
