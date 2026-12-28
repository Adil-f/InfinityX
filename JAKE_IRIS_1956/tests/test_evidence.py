import io

from tests.conftest import png_bytes, register


def _ready(client):
    register(client)
    client.post(
        "/recovery",
        data={"username": "owner.ig", "category": "Content removal"},
        follow_redirects=True,
    )


def test_magic_and_upload_download(client):
    _ready(client)
    uploaded = client.post(
        "/evidence",
        data={"case_id": "1", "file": (io.BytesIO(png_bytes()), "notice.png")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"notice.png" in uploaded.data
    download = client.get("/evidence/1/download")
    assert download.status_code == 200
    assert download.data.startswith(b"\x89PNG")


def test_invalid_file_rejection(client):
    _ready(client)
    bad = client.post(
        "/evidence",
        data={"case_id": "1", "file": (io.BytesIO(b"not-a-png"), "notice.png")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"not a PNG" in bad.data
    exe = client.post(
        "/evidence",
        data={"case_id": "1", "file": (io.BytesIO(b"MZ"), "payload.exe")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"Only PNG" in exe.data
