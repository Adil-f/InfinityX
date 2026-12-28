from core.database import db


def test_schema(app):
    with app.app_context():
        names = {
            row["name"]
            for row in db().execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
    for table in (
        "users",
        "cases",
        "diagnostics",
        "appeals",
        "evidence",
        "phishing_scans",
        "activity",
        "reminders",
    ):
        assert table in names
