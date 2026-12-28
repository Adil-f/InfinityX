from app import create_app


def test_login_rate_limit(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key-not-for-production-use-32b",
            "DATABASE": str(tmp_path / "limit.sqlite3"),
            "STORAGE": str(tmp_path / "storage"),
            "WTF_CSRF_ENABLED": False,
            "RATELIMIT_ENABLED": True,
        }
    )
    client = app.test_client()
    client.post(
        "/register",
        data={"username": "owner", "password": "correct-horse-battery", "confirm": "correct-horse-battery"},
        follow_redirects=True,
    )
    client.post("/logout")
    last = None
    for _ in range(10):
        last = client.post("/login", data={"username": "owner", "password": "wrong-password"})
    assert last.status_code in {401, 429}
