"""Appeal drafts only. Generating a draft never marks an appeal as submitted."""

from core.database import db, utcnow

VERSIONS = ("formal", "concise", "evidence")


def _safe(text: str | None, fallback: str = "not provided") -> str:
    value = (text or "").strip()
    return value if value else fallback


def generate_appeals(case_row, evidence_names: list[str], prior_count: int) -> dict:
    username = case_row["ig_username"]
    category = case_row["diagnosed_category"] or case_row["problem_category"]
    notice = _safe(case_row["notification_text"], "No official notification text was recorded.")
    explanation = _safe(
        case_row["user_explanation"],
        "The account owner has not added a personal explanation yet.",
    )
    evidence = ", ".join(evidence_names) if evidence_names else "No files have been attached in this workspace."
    history = (
        f"This workspace already stores {prior_count} earlier draft(s) for this case."
        if prior_count
        else "No earlier appeal drafts are stored for this case."
    )
    formal = (
        f"Subject: Request for review of Instagram account @{username}\n\n"
        f"Hello Instagram Support,\n\n"
        f"I am the owner of the Instagram account @{username}. "
        f"I am requesting a review of a restriction that I understand as: {category}.\n\n"
        f"The exact notice I received reads:\n{notice}\n\n"
        f"My explanation:\n{explanation}\n\n"
        f"Supporting materials I can provide: {evidence}.\n"
        f"{history}\n\n"
        f"I ask that you review this decision using the information associated with my account. "
        f"I will complete any identity check that Instagram requests through official channels.\n\n"
        f"Thank you for your time.\n"
        f"Account owner of @{username}"
    )
    concise = (
        f"Hello, I own @{username}. I received this notice: {notice} "
        f"I believe the issue is {category}. {explanation} "
        f"Please review the account. Evidence available: {evidence}."
    )
    detailed = (
        f"Account: @{username}\n"
        f"Reported restriction type: {category}\n"
        f"Official notice (as recorded by the account owner):\n{notice}\n\n"
        f"Owner explanation:\n{explanation}\n\n"
        f"Evidence inventory:\n{evidence}\n\n"
        f"Appeal history in this local workspace:\n{history}\n\n"
        f"Request: Please re-review the account and tell me if additional official verification is required. "
        f"I am not asking this third-party workspace to contact Meta on my behalf. "
        f"I will submit any appeal myself through Instagram or Meta support.\n"
    )
    drafts = {"formal": formal, "concise": concise, "evidence": detailed}
    banned = ("guarantee", "lawyer", "lawsuit", "we will sue")
    for body in drafts.values():
        lowered = body.lower()
        if any(term in lowered for term in banned):
            raise ValueError("Appeal engine produced disallowed language")
    return drafts


def save_drafts(case_id: int, drafts: dict) -> None:
    now = utcnow()
    for version, body in drafts.items():
        existing = db().execute(
            "SELECT id FROM appeals WHERE case_id=? AND version=?",
            (case_id, version),
        ).fetchone()
        if existing:
            db().execute(
                "UPDATE appeals SET body=?, updated_at=? WHERE id=?",
                (body, now, existing["id"]),
            )
        else:
            db().execute(
                "INSERT INTO appeals(case_id, version, body, created_at, updated_at) VALUES (?,?,?,?,?)",
                (case_id, version, body, now, now),
            )
    db().commit()


def list_appeals(case_id: int):
    return db().execute(
        "SELECT * FROM appeals WHERE case_id=? ORDER BY version", (case_id,)
    ).fetchall()


def update_appeal(appeal_id: int, case_id: int, body: str) -> bool:
    cur = db().execute(
        "UPDATE appeals SET body=?, updated_at=? WHERE id=? AND case_id=?",
        (body, utcnow(), appeal_id, case_id),
    )
    db().commit()
    return cur.rowcount > 0
