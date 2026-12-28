from tests.conftest import register


def test_error_handling(client):
    missing = client.get("/this-page-does-not-exist")
    assert missing.status_code == 404
    assert b"unavailable" in missing.data
    register(client)
    bad = client.post(
        "/recovery",
        data={"username": "???", "category": "Disabled account"},
        follow_redirects=True,
    )
    assert b"username" in bad.data.lower()


def test_rejects_instagram_password_field(client):
    response = client.post(
        "/register",
        data={
            "username": "owner",
            "password": "correct-horse-battery",
            "confirm": "correct-horse-battery",
            "instagram_password": "should-never-be-accepted",
        },
    )
    assert response.status_code == 400
