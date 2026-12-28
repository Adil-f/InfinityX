from core.diagnostics import validate_profile_url, validate_username
from tests.conftest import register


def test_username():
    handle, err = validate_username("@Jake.Iris")
    assert err is None
    assert handle == "Jake.Iris"
    _, err = validate_username("bad name")
    assert err
    url, err = validate_profile_url("https://instagram.com/p/abc", "jake")
    assert err
    url, err = validate_profile_url("https://www.instagram.com/jake/", "jake")
    assert err is None
    assert url.endswith("/jake/")


def test_create_and_diagnose(client):
    register(client)
    created = client.post(
        "/recovery",
        data={
            "username": "@owner.ig",
            "profile_url": "https://www.instagram.com/owner.ig/",
            "category": "Disabled account",
        },
        follow_redirects=True,
    )
    assert created.status_code == 200
    assert b"IRX-" in created.data
    diagnosed = client.post(
        "/recovery/1",
        data={
            "action": "diagnose",
            "notification": "Your account was disabled for not following Community Guidelines.",
            "explanation": "I believe this was a mistake.",
        },
        follow_redirects=True,
    )
    assert b"Diagnostic report" in diagnosed.data
    assert b"cannot reveal private Instagram enforcement" in diagnosed.data
    assert b"not an official Meta decision" in diagnosed.data
