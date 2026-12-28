import io

from tests.conftest import png_bytes, register


def test_roundtrip(client, app):
    register(client)
    client.post(
        "/recovery",
        data={"username": "owner.ig", "category": "Login failure"},
        follow_redirects=True,
    )
    client.post(
        "/evidence",
        data={"case_id": "1", "file": (io.BytesIO(png_bytes()), "shot.png")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    backup = client.get("/settings/backup")
    assert backup.status_code == 200
    assert backup.data[:2] == b"PK"
    restored = client.post(
        "/settings/restore",
        data={"backup": (io.BytesIO(backup.data), "backup.zip")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"Sign in" in restored.data or b"Login" in restored.data or b"workspace" in restored.data.lower()
    client.post("/login", data={"username": "owner", "password": "correct-horse-battery"}, follow_redirects=True)
    dash = client.get("/dashboard")
    assert b"Total cases" in dash.data
    vault = client.get("/evidence")
    assert b"shot.png" in vault.data


def test_pdf_report(client):
    register(client)
    client.post(
        "/recovery",
        data={"username": "owner.ig", "category": "Hacked account"},
        follow_redirects=True,
    )
    pdf = client.get("/recovery/1/pdf")
    assert pdf.status_code == 200
    assert pdf.data.startswith(b"%PDF")
