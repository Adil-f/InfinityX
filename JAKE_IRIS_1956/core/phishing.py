"""Heuristic URL and message scanner. Never opens the submitted URL."""

from __future__ import annotations

import ipaddress
import json
import re
from urllib.parse import unquote, urlparse

from core.database import db, utcnow

OFFICIAL_HOSTS = {
    "instagram.com",
    "www.instagram.com",
    "help.instagram.com",
    "facebook.com",
    "www.facebook.com",
    "meta.com",
    "www.meta.com",
    "meta.ai",
    "www.meta.ai",
    "accountscenter.instagram.com",
}

LOOKALIKE_TOKENS = (
    "instagram",
    "instagrarn",
    "lnstagram",
    "instagran",
    "faceb00k",
    "facebook",
    "meta-support",
    "account-verify",
)

SUSPICIOUS_PATH = (
    "login",
    "verify",
    "secure",
    "unlock",
    "appeal",
    "confirm",
    "password",
    "recover",
)

MESSAGE_PATTERNS = [
    (r"\bpassword\b", "The message asks about a password."),
    (r"\botp\b|\bone[- ]time\b|\bverification code\b", "The message asks for a one-time code."),
    (r"\bclick (here|this link)\b", "The message pressures the reader to click a link."),
    (r"\b(suspend|disabled|locked).{0,40}(24 hours|immediately|urgent)", "The message uses urgent account-loss language."),
    (r"\bwhatsapp\b|\btelegram\b", "The message tries to move the conversation off Instagram."),
    (r"\bseed phrase\b|\bbackup code", "The message asks for recovery secrets."),
]


def _has_homograph(host: str) -> bool:
    try:
        host.encode("ascii")
    except UnicodeEncodeError:
        return True
    return any(ord(ch) > 127 for ch in host)


def _decode_host(host: str) -> str:
    try:
        return host.encode("ascii").decode("idna")
    except (UnicodeError, UnicodeDecodeError):
        return host


def analyze_url(raw: str) -> dict:
    indicators = []
    score = 0
    text = (raw or "").strip()
    if not text:
        return _result("LOW", 0, [{"name": "empty", "detail": "No URL was provided."}], text)

    candidate = text if "://" in text else "http://" + text
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"}:
        indicators.append({"name": "scheme", "detail": "Only http and https URLs can be assessed."})
        score += 40
    if parsed.username or parsed.password:
        indicators.append({"name": "userinfo", "detail": "The URL embeds credentials in the authority section."})
        score += 35
    host = (parsed.hostname or "").strip(".").lower()
    if not host:
        indicators.append({"name": "syntax", "detail": "The URL has no hostname."})
        score += 50
        return _finish(score, indicators, text)

    if _has_homograph(host) or host.startswith("xn--") or ".xn--" in host:
        indicators.append({"name": "homograph", "detail": "The hostname uses internationalized or lookalike characters."})
        score += 40

    decoded = _decode_host(host)
    try:
        ipaddress.ip_address(decoded)
        indicators.append({"name": "ip_host", "detail": "The URL uses an IP address instead of a domain name."})
        score += 30
    except ValueError:
        pass

    if decoded in OFFICIAL_HOSTS or decoded.endswith(".instagram.com") or decoded.endswith(".facebook.com"):
        indicators.append({"name": "official_host", "detail": f"{decoded} matches a known official Meta host."})
    else:
        for token in LOOKALIKE_TOKENS:
            if token in decoded.replace("-", ""):
                indicators.append(
                    {
                        "name": "lookalike",
                        "detail": f"The hostname contains '{token}' but is not an official Meta domain.",
                    }
                )
                score += 35
                break
        if decoded.count("-") >= 3:
            indicators.append({"name": "hyphen_host", "detail": "The hostname uses many hyphens."})
            score += 10

    path = unquote(parsed.path or "").lower()
    query = unquote(parsed.query or "").lower()
    if any(word in path or word in query for word in SUSPICIOUS_PATH) and decoded not in OFFICIAL_HOSTS:
        indicators.append({"name": "credential_path", "detail": "The path or query looks like a login or recovery lure."})
        score += 20

    if parsed.scheme == "http":
        indicators.append({"name": "http", "detail": "The URL is not using HTTPS."})
        score += 10

    if "@" in text.split("://", 1)[-1].split("/", 1)[0]:
        indicators.append({"name": "at_sign", "detail": "An @ in the host area can hide the real destination."})
        score += 25

    # Redirect analysis is limited to inspecting the submitted string. This scanner never fetches the URL.
    if "redirect" in query or "url=" in query or "next=" in query:
        indicators.append(
            {
                "name": "redirect_param",
                "detail": "The URL contains a redirect parameter. The destination was not opened.",
            }
        )
        score += 15

    if not indicators:
        indicators.append({"name": "no_flags", "detail": "No heuristic flags fired. This is not a safety guarantee."})
    return _finish(score, indicators, text)


def analyze_message(raw: str) -> dict:
    text = (raw or "").strip()
    indicators = []
    score = 0
    if not text:
        return _result("LOW", 0, [{"name": "empty", "detail": "No message was provided."}], text)
    lowered = text.lower()
    for pattern, detail in MESSAGE_PATTERNS:
        if re.search(pattern, lowered):
            indicators.append({"name": "message_pattern", "detail": detail})
            score += 18
    urls = re.findall(r"https?://[^\s]+|www\.[^\s]+", text, flags=re.I)
    for url in urls[:5]:
        nested = analyze_url(url)
        if nested["risk"] != "LOW":
            indicators.append(
                {
                    "name": "embedded_url",
                    "detail": f"Embedded URL scored {nested['risk']}: {url[:120]}",
                }
            )
            score += 20 if nested["risk"] == "HIGH" else 10
    if "instagram" in lowered and urls and not any("instagram.com" in u.lower() for u in urls):
        indicators.append({"name": "brand_mismatch", "detail": "The message mentions Instagram but links elsewhere."})
        score += 20
    if not indicators:
        indicators.append({"name": "no_flags", "detail": "No heuristic flags fired. This is not a safety guarantee."})
    return _finish(score, indicators, text)


def _finish(score: int, indicators: list, original: str) -> dict:
    score = max(0, min(100, score))
    if score >= 50:
        risk = "HIGH"
    elif score >= 20:
        risk = "MEDIUM"
    else:
        risk = "LOW"
    return _result(risk, score, indicators, original)


def _result(risk: str, score: int, indicators: list, original: str) -> dict:
    return {
        "risk": risk,
        "score": score,
        "indicators": indicators,
        "input": original[:2000],
        "opened": False,
        "disclaimer": "A heuristic scanner cannot guarantee that a website or message is safe.",
        "generated_at": utcnow(),
    }


def save_scan(user_id: int, input_type: str, report: dict) -> int:
    cur = db().execute(
        """INSERT INTO phishing_scans(user_id, input_type, input_text, risk, score, report_json, created_at)
           VALUES (?,?,?,?,?,?,?)""",
        (
            user_id,
            input_type,
            report["input"],
            report["risk"],
            report["score"],
            json.dumps(report),
            utcnow(),
        ),
    )
    db().commit()
    return int(cur.lastrowid)
