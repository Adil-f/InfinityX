import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, redirect, render_template, session, url_for
from config import Config
from core.database import close, init
from core.extensions import csrf, limiter

load_dotenv()


def _ensure_secret(app: Flask) -> None:
    if app.config.get("SECRET_KEY"):
        if len(app.config["SECRET_KEY"]) < 40 and not app.testing:
            raise RuntimeError("Use a random SECRET_KEY of at least 40 characters")
        return
    if app.testing:
        app.config["SECRET_KEY"] = "test-secret-key-not-for-production-use-32b"
        return
    path = Path(app.config["DATABASE"]).with_suffix(".key")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        import secrets

        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as handle:
            handle.write(secrets.token_hex(48))
    app.config["SECRET_KEY"] = path.read_text().strip()
    if len(app.config["SECRET_KEY"]) < 40:
        raise RuntimeError("Generated key is too short")


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    _ensure_secret(app)
    if os.getenv("APP_ENV") == "production":
        if not app.config.get("SECRET_KEY") or len(app.config["SECRET_KEY"]) < 40:
            raise RuntimeError("Generate a production SECRET_KEY first")
        from werkzeug.middleware.proxy_fix import ProxyFix

        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    csrf.init_app(app)
    limiter.init_app(app)

    Path(app.config["STORAGE"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    with app.app_context():
        init()

    app.teardown_appcontext(close)

    from routes import appeals, auth, dashboard, evidence, phishing, recovery, security, settings

    for module in (auth, dashboard, recovery, appeals, security, phishing, evidence, settings):
        app.register_blueprint(module.bp)

    @app.route("/")
    def index():
        if session.get("uid"):
            return redirect(url_for("dashboard.home"))
        return render_template("index.html")

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("errors/error.html", code=404, message="This page is unavailable."), 404

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(429)
    def problem(e):
        return render_template("errors/error.html", code=e.code, message=e.name), e.code

    @app.errorhandler(413)
    def too_large(_e):
        return render_template("errors/error.html", code=413, message="Upload is too large."), 413

    @app.after_request
    def headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; "
            "img-src 'self' data:; font-src 'self'; form-action 'self'; "
            "base-uri 'self'; frame-ancestors 'none'"
        )
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.before_request
    def check_session():
        from core.database import db

        if session.get("uid"):
            row = db().execute("SELECT revision FROM users WHERE id=?", (session["uid"],)).fetchone()
            if not row or session.get("revision") != row[0]:
                session.clear()

    @app.cli.command("reset-password")
    def reset_password():
        import click

        from core.authentication import hash_password
        from core.database import db

        name = click.prompt("Local username")
        pw = click.prompt("New app password", hide_input=True, confirmation_prompt=True)
        if len(pw) < 12:
            raise click.ClickException("Minimum 12 characters")
        with db():
            changed = db().execute(
                "UPDATE users SET password=?, revision=revision+1 WHERE username=?",
                (hash_password(pw), name),
            ).rowcount
        if not changed:
            raise click.ClickException("Unknown user")
        click.echo("Password updated. Existing sessions are invalid.")

    return app


if __name__ == "__main__":
    if os.getenv("APP_ENV") == "production":
        raise SystemExit("Use Gunicorn for production")
    create_app().run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False)
