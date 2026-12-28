from tests.conftest import register


def _case(client):
    register(client)
    client.post(
        "/recovery",
        data={"username": "owner.ig", "category": "Disabled account"},
        follow_redirects=True,
    )
    client.post(
        "/recovery/1",
        data={
            "action": "diagnose",
            "notification": "We disabled your account.",
            "explanation": "Please review.",
        },
        follow_redirects=True,
    )


def test_versions(client):
    _case(client)
    response = client.post("/recovery/1/appeals", follow_redirects=True)
    assert response.status_code == 200
    assert b"formal" in response.data
    assert b"concise" in response.data
    assert b"evidence" in response.data
    assert b"has not been submitted" in response.data or b"not a submission" in response.data


def test_save_and_tracking(client, app):
    _case(client)
    client.post("/recovery/1/appeals", follow_redirects=True)
    page = client.get("/appeals/1")
    assert b"formal" in page.data
    saved = client.post(
        "/appeals/1",
        data={"appeal_id": 1, "body": "Edited draft for @owner.ig"},
        follow_redirects=True,
    )
    assert b"Edited draft" in saved.data
    recorded = client.post(
        "/recovery/1",
        data={"action": "submit_record", "meta_reference": "REF-123"},
        follow_redirects=True,
    )
    assert b"SUBMITTED BY USER" in recorded.data
    with app.app_context():
        from core.database import db

        row = db().execute("SELECT status, meta_reference FROM cases WHERE id=1").fetchone()
        assert row["status"] == "SUBMITTED BY USER"
        assert row["meta_reference"] == "REF-123"
        restored = client.post(
            "/recovery/1",
            data={"action": "status", "status": "ACCOUNT RESTORED — USER VERIFIED"},
            follow_redirects=True,
        )
        assert b"Confirm that you personally regained access" in restored.data
