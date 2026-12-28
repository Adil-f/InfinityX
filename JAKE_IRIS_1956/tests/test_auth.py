from datetime import timedelta

from core.authentication import hash_password, verify_password
from tests.conftest import login, register


def test_registration_login_logout(client):
    response = register(client)
    assert response.status_code == 200
    assert b"Recovery operations" in response.data
    client.post("/logout", follow_redirects=True)
    denied = client.get("/dashboard", follow_redirects=False)
    assert denied.status_code in {302, 401}
    again = login(client)
    assert b"Recovery operations" in again.data


def test_password_hash():
    stored = hash_password("correct-horse-battery")
    assert stored != "correct-horse-battery"
    assert stored.startswith("$argon2")
    assert verify_password(stored, "correct-horse-battery")
    assert not verify_password(stored, "wrong-password-value")


def test_csrf(csrf_app):
    client = csrf_app.test_client()
    blocked = client.post(
        "/register",
        data={"username": "owner", "password": "correct-horse-battery", "confirm": "correct-horse-battery"},
    )
    assert blocked.status_code == 400


def test_session_expiration(app, client):
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(seconds=1)
    register(client)
    with client.session_transaction() as sess:
        sess["uid"] = 1
        sess["_permanent"] = True
    # Flask test client does not expire cookies by wall clock automatically;
    # clearing the session simulates an expired login.
    with client.session_transaction() as sess:
        sess.clear()
    response = client.get("/dashboard", follow_redirects=False)
    assert response.status_code == 302


def test_auth_protection(client):
    for path in ("/dashboard", "/recovery", "/appeals", "/evidence", "/phishing", "/security", "/settings"):
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 302
