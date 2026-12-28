from core.phishing import analyze_message, analyze_url
from tests.conftest import register


def test_lookalike():
    report = analyze_url("http://instagram-login-secure.example/verify")
    assert report["risk"] in {"MEDIUM", "HIGH"}
    assert report["opened"] is False
    names = {item["name"] for item in report["indicators"]}
    assert "lookalike" in names or "credential_path" in names


def test_safe_not_guaranteed():
    report = analyze_url("https://www.instagram.com/hacked/")
    assert report["disclaimer"].startswith("A heuristic scanner cannot guarantee")
    assert report["opened"] is False


def test_message():
    report = analyze_message("URGENT: your account will be disabled in 24 hours. Send your password and OTP.")
    assert report["risk"] in {"MEDIUM", "HIGH"}
    assert report["indicators"]


def test_ip_and_homograph():
    ip_report = analyze_url("http://192.0.2.10/login")
    assert any(item["name"] == "ip_host" for item in ip_report["indicators"])
    homo = analyze_url("https://instagrаm.com/")  # Cyrillic 'а'
    assert any(item["name"] == "homograph" for item in homo["indicators"])


def test_scan_route(client):
    register(client)
    response = client.post(
        "/phishing",
        data={"kind": "url", "payload": "http://instagram-verify.example/login"},
        follow_redirects=True,
    )
    assert b"Risk" in response.data
    assert b"cannot guarantee" in response.data
