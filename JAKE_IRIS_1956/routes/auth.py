from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from core.extensions import limiter
from core.authentication import (
    create_user,
    get_user_by_name,
    login_user,
    logout_user,
    needs_rehash,
    user_count,
    validate_app_password,
    validate_app_username,
    verify_password,
    hash_password,
)
from core.database import db, log_activity
from core.security import recent_failed_logins, record_login_attempt, reject_credential_fields

bp = Blueprint("auth", __name__)


@bp.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def register():
    if session.get("uid"):
        return redirect(url_for("dashboard.home"))
    if request.method == "POST":
        blocked = reject_credential_fields(request.form)
        if blocked:
            flash(blocked, "error")
            return render_template("register.html"), 400
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm") or ""
        err = validate_app_username(username) or validate_app_password(password, confirm)
        if err:
            flash(err, "error")
            return render_template("register.html"), 400
        if get_user_by_name(username):
            flash("That local username is already registered.", "error")
            return render_template("register.html"), 400
        uid = create_user(username, password)
        user = get_user_by_name(username)
        login_user(user)
        log_activity(uid, "auth", "Local application account created")
        flash("Local workspace created. This login is not an Instagram login.", "ok")
        return redirect(url_for("dashboard.home"))
    return render_template("register.html", first_run=user_count() == 0)


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("8 per minute")
def login():
    if session.get("uid"):
        return redirect(url_for("dashboard.home"))
    if request.method == "POST":
        blocked = reject_credential_fields(request.form)
        if blocked:
            flash(blocked, "error")
            return render_template("login.html"), 400
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if recent_failed_logins(username) >= 8:
            record_login_attempt(username, False)
            flash("Too many failed attempts. Wait and try again.", "error")
            return render_template("login.html"), 429
        user = get_user_by_name(username)
        if not user or not verify_password(user["password"], password):
            record_login_attempt(username, False)
            flash("Local username or password is incorrect.", "error")
            return render_template("login.html"), 401
        if needs_rehash(user["password"]):
            db().execute(
                "UPDATE users SET password=? WHERE id=?",
                (hash_password(password), user["id"]),
            )
            db().commit()
        record_login_attempt(username, True)
        login_user(user)
        log_activity(user["id"], "auth", "Signed in to the local workspace")
        return redirect(url_for("dashboard.home"))
    return render_template("login.html", first_run=user_count() == 0)


@bp.route("/logout", methods=["POST"])
def logout():
    uid = session.get("uid")
    logout_user()
    if uid:
        log_activity(uid, "auth", "Signed out")
    flash("Signed out.", "ok")
    return redirect(url_for("auth.login"))
