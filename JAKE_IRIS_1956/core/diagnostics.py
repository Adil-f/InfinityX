"""Evidence-based diagnostics. A username cannot reveal private enforcement records."""

from __future__ import annotations

import json
import re
from urllib.parse import urlparse

from core.database import db, utcnow

CATEGORIES = (
    "Disabled account",
    "Suspended account",
    "Temporarily locked account",
    "Compromised account",
    "Hacked account",
    "Suspicious login",
    "Identity verification required",
    "Community Guidelines restriction",
    "Content removal",
    "Login failure",
    "Unknown restriction",
)

IG_USERNAME = re.compile(r"^[A-Za-z0-9._]{1,30}$")

KEYWORD_MAP = [
    ("Disabled account", ("disabled", "account was disabled", "we disabled")),
    ("Suspended account", ("suspended", "suspension")),
    ("Temporarily locked account", ("locked", "temporarily locked", "try again later")),
    ("Hacked account", ("hacked", "someone else", "email was changed", "password was changed")),
    ("Compromised account", ("compromised", "unauthorized access")),
    ("Suspicious login", ("suspicious login", "unusual login", "new login", "wasn't you")),
    ("Identity verification required", ("confirm your identity", "video selfie", "verify your identity")),
    ("Community Guidelines restriction", ("community guidelines", "community standards", "violat")),
    ("Content removal", ("removed", "we removed", "content was removed", "took down")),
    ("Login failure", ("can't log in", "cannot log in", "incorrect password", "login")),
]


def normalize_username(value: str) -> str:
    text = (value or "").strip()
    if text.startswith("@"):
        text = text[1:]
    return text


def validate_username(value: str) -> tuple[str | None, str | None]:
    username = normalize_username(value)
    if not username:
        return None, "Enter an Instagram username."
    if ".." in username or username.startswith(".") or username.endswith("."):
        return None, "That username is not a valid Instagram handle."
    if not IG_USERNAME.match(username):
        return None, "Instagram usernames use letters, numbers, periods, and underscores (max 30)."
    return username, None


def validate_profile_url(url: str, username: str) -> tuple[str | None, str | None]:
    text = (url or "").strip()
    if not text:
        return f"https://www.instagram.com/{username}/", None
    parsed = urlparse(text if "://" in text else "https://" + text)
    host = (parsed.hostname or "").lower()
    if host not in {"instagram.com", "www.instagram.com"}:
        return None, "Profile URL must be on instagram.com."
    if parsed.username or parsed.password:
        return None, "Profile URL must not include credentials."
    path = (parsed.path or "/").strip("/")
    parts = [p for p in path.split("/") if p]
    if not parts:
        return None, "Profile URL must include the username path."
    if parts[0].lower() in {"p", "reel", "reels", "stories", "accounts", "explore"}:
        return None, "Use the profile URL, not a post, reel, or login path."
    handle, err = validate_username(parts[0])
    if err:
        return None, err
    if handle.lower() != username.lower():
        return None, "Profile URL username does not match the entered username."
    return f"https://www.instagram.com/{handle}/", None


def classify_from_text(notification: str, selected: str) -> dict:
    text = (notification or "").strip()
    lowered = text.lower()
    matched = []
    for category, keys in KEYWORD_MAP:
        if any(k in lowered for k in keys):
            matched.append(category)
    confirmed = None
    source = "unknown"
    if text:
        source = "user_reported_notification"
        if matched:
            confirmed = matched[0]
    likely = confirmed or (selected if selected in CATEGORIES else "Unknown restriction")
    if not text and selected in CATEGORIES:
        likely = selected
        source = "user_selected_category"
    contributing = []
    if "email" in lowered and "changed" in lowered:
        contributing.append("The notice mentions an email change, which often appears in takeover cases.")
    if "guideline" in lowered or "standard" in lowered:
        contributing.append("The notice mentions Community Guidelines or Standards.")
    if "login" in lowered:
        contributing.append("The notice mentions login or access.")
    confidence = "low"
    if confirmed and selected == confirmed:
        confidence = "medium"
    elif confirmed:
        confidence = "medium"
    elif selected and selected != "Unknown restriction":
        confidence = "low"
    return {
        "likely_category": likely,
        "matched_categories": matched,
        "confirmed_reason": None,
        "user_reported_reason": text or None,
        "possible_contributing_factors": contributing,
        "unknown_or_unverified": confirmed is None,
        "evidence_source": source,
        "confidence": confidence,
        "disclaimer": (
            "A username alone cannot reveal private Instagram enforcement records. "
            "This report does not access Meta systems and does not state an official Meta decision."
        ),
    }


OFFICIAL_ROUTES = {
    "Disabled account": {
        "primary": "https://help.instagram.com/366993040048856/",
        "label": "About disabled Instagram accounts",
        "steps": [
            "Open the Instagram app or instagram.com and try to log in with your own credentials.",
            "If Instagram says the account is disabled, follow the on-screen review request.",
            "If you never see a disabled message, the issue may be login trouble, a hack, or deletion.",
            "Deleted accounts cannot be restored, according to Instagram Help.",
        ],
    },
    "Suspended account": {
        "primary": "https://help.instagram.com/219845904844678/",
        "label": "Learn more about your Instagram account",
        "steps": [
            "Read the email and in-app notice Instagram sent, if any.",
            "Log in and follow the appeal instructions Instagram shows, if an appeal is offered.",
            "Keep a copy of the exact notice for your records.",
        ],
    },
    "Temporarily locked account": {
        "primary": "https://help.instagram.com/help/instagram/167719276701442/",
        "label": "I Can't Log In",
        "steps": [
            "Wait for any cooldown Instagram states in the notice.",
            "Use official login recovery if you cannot sign in.",
            "Do not use third-party unlock services.",
        ],
    },
    "Compromised account": {
        "primary": "https://www.instagram.com/hacked/",
        "label": "Instagram hacked recovery",
        "steps": [
            "Go to instagram.com/hacked and follow the official prompts.",
            "Check email for messages from security@mail.instagram.com.",
            "After access returns, change the password and enable two-factor authentication.",
        ],
    },
    "Hacked account": {
        "primary": "https://www.instagram.com/hacked/",
        "label": "Instagram hacked recovery",
        "steps": [
            "Visit https://www.instagram.com/hacked/ on a browser you control.",
            "Request a login link or security code through Instagram, not through this app.",
            "Identity checks such as a video selfie happen only on official Meta channels.",
        ],
    },
    "Suspicious login": {
        "primary": "https://help.instagram.com/help/instagram/149494825257596/",
        "label": "Recover and secure a hacked profile",
        "steps": [
            "If you can still log in, change the password and review login activity.",
            "Remove unrecognized sessions and third-party apps.",
            "If you cannot log in, use instagram.com/hacked.",
        ],
    },
    "Identity verification required": {
        "primary": "https://help.instagram.com/help/instagram/167719276701442/",
        "label": "I Can't Log In / identity confirmation",
        "steps": [
            "Complete identity checks only inside Instagram or official Meta email flows.",
            "Do not upload government ID to this unofficial application.",
            "Video selfies requested by Instagram are submitted to Meta, not here.",
        ],
    },
    "Community Guidelines restriction": {
        "primary": "https://help.instagram.com/477434105621119/",
        "label": "Instagram Community Guidelines",
        "steps": [
            "Read the exact notice. Only Instagram can confirm which rule was applied.",
            "If Instagram offers an appeal, submit it through the official in-app or Help flow.",
            "Prepare a factual statement; do not invent policy citations.",
        ],
    },
    "Content removal": {
        "primary": "https://help.instagram.com/",
        "label": "Instagram Help Centre",
        "steps": [
            "Open the removal notice in the app if you still have access.",
            "Use the official appeal option shown with that content decision, if present.",
            "Save screenshots of the notice as your own evidence.",
        ],
    },
    "Login failure": {
        "primary": "https://help.instagram.com/help/instagram/167719276701442/",
        "label": "I Can't Log In",
        "steps": [
            "Use Forgot password on the official login screen.",
            "If email or phone access is lost, follow Instagram's lost-access articles.",
            "This app cannot reset an Instagram password.",
        ],
    },
    "Unknown restriction": {
        "primary": "https://help.instagram.com/",
        "label": "Instagram Help Centre",
        "steps": [
            "Copy the exact on-screen or email notice before taking further action.",
            "Start from Instagram Help and the Meta AI support assistant if it is available for your account.",
            "Avoid anyone who asks for your password or promises a guaranteed unban.",
        ],
    },
}


def official_guidance(category: str) -> dict:
    return OFFICIAL_ROUTES.get(category, OFFICIAL_ROUTES["Unknown restriction"])


def build_report(case_row, notification: str, selected: str, explanation: str) -> dict:
    analysis = classify_from_text(notification, selected)
    category = analysis["likely_category"]
    guidance = official_guidance(category)
    appeal_appropriate = category in {
        "Disabled account",
        "Suspended account",
        "Community Guidelines restriction",
        "Content removal",
        "Unknown restriction",
    }
    return {
        "case_code": case_row["case_code"],
        "ig_username": case_row["ig_username"],
        "profile_url": case_row["profile_url"],
        "selected_category": selected,
        "analysis": analysis,
        "user_explanation": explanation or None,
        "official_guidance": guidance,
        "appeal_appropriate": appeal_appropriate,
        "meta_ai_note": (
            "Meta AI support assistant availability depends on regional rollout, account eligibility, "
            "and whether you can open Instagram or the Help Centre. Opening Meta AI or this page does "
            "not submit an appeal."
        ),
        "accuracy_rule": (
            "This diagnostic is not an official Meta decision. An appeal draft is not a submission. "
            "A submitted appeal is not a restored account."
        ),
        "generated_at": utcnow(),
    }


def save_diagnostic(case_id: int, report: dict) -> None:
    db().execute(
        "INSERT INTO diagnostics(case_id, report_json, created_at) VALUES (?,?,?)",
        (case_id, json.dumps(report), utcnow()),
    )
    db().commit()


def latest_diagnostic(case_id: int):
    row = db().execute(
        "SELECT * FROM diagnostics WHERE case_id=? ORDER BY id DESC LIMIT 1",
        (case_id,),
    ).fetchone()
    if not row:
        return None
    return json.loads(row["report_json"])


RISK_INDICATORS = [
    ("warnings", "Recent account warnings", "medium"),
    ("removals", "Content removal notifications", "medium"),
    ("login_alerts", "Login alerts", "medium"),
    ("third_party", "Suspicious third-party application access", "high"),
    ("sessions", "Unrecognized sessions", "high"),
    ("security_notices", "Security notifications", "medium"),
    ("violations", "Reported policy violations", "high"),
]


def assess_risk(form: dict) -> dict:
    findings = []
    score = 0
    weights = {"low": 1, "medium": 2, "high": 3}
    for key, label, weight in RISK_INDICATORS:
        raw = (form.get(key) or "").strip()
        present = bool(raw) and raw.lower() not in {"no", "none", "n/a", "na"}
        if present:
            score += weights[weight]
            findings.append(
                {
                    "indicator": label,
                    "present": True,
                    "user_evidence": raw[:1000],
                    "explanation": f"You reported {label.lower()}. This is a user-supplied signal, not a Meta finding.",
                    "weight": weight,
                }
            )
        else:
            findings.append(
                {
                    "indicator": label,
                    "present": False,
                    "user_evidence": None,
                    "explanation": "No user-supplied evidence for this indicator.",
                    "weight": weight,
                }
            )
    if score >= 8:
        category = "ELEVATED"
        confidence = "medium"
    elif score >= 4:
        category = "MODERATE"
        confidence = "medium"
    elif score >= 1:
        category = "WATCH"
        confidence = "low"
    else:
        category = "LOW"
        confidence = "low"
    actions = [
        "Review Instagram login activity and log out of unknown sessions.",
        "Remove unused third-party apps.",
        "Enable two-factor authentication.",
        "Keep recovery email and phone number under your control.",
        "Read any official warning in full and keep a copy.",
    ]
    return {
        "risk_category": category,
        "score": score,
        "confidence": confidence,
        "findings": findings,
        "recommended_actions": actions,
        "disclaimer": (
            "This preventive review uses only information you typed. It does not predict Instagram's "
            "internal ban decisions and does not monitor or scrape any account."
        ),
        "generated_at": utcnow(),
    }
