"""PDF recovery reports generated with ReportLab."""

from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def _p(text, style):
    safe = (
        (text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )
    return Paragraph(safe, style)


def case_report_pdf(case_row, diagnostic: dict | None, appeals, evidence_rows) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=f"Recovery report {case_row['case_code']}")
    styles = getSampleStyleSheet()
    story = [
        _p("JAKE_IRIS_1956 — INSTA RECOVERY X", styles["Title"]),
        _p("Local recovery report. This is not an official Meta document.", styles["Italic"]),
        Spacer(1, 12),
        _p(f"Case: {case_row['case_code']}", styles["Heading2"]),
        _p(f"Instagram username: @{case_row['ig_username']}", styles["Normal"]),
        _p(f"Status: {case_row['status']}", styles["Normal"]),
        _p(f"Created: {case_row['created_at']}", styles["Normal"]),
        _p(f"Category: {case_row['diagnosed_category'] or case_row['problem_category']}", styles["Normal"]),
        Spacer(1, 8),
        _p("Recorded notification", styles["Heading3"]),
        _p(case_row["notification_text"] or "None recorded.", styles["Normal"]),
        Spacer(1, 8),
        _p("Owner explanation", styles["Heading3"]),
        _p(case_row["user_explanation"] or "None recorded.", styles["Normal"]),
    ]
    if diagnostic:
        analysis = diagnostic.get("analysis") or {}
        story.extend(
            [
                Spacer(1, 8),
                _p("Diagnostic summary", styles["Heading3"]),
                _p(f"Likely category: {analysis.get('likely_category')}", styles["Normal"]),
                _p(f"Confidence: {analysis.get('confidence')}", styles["Normal"]),
                _p(analysis.get("disclaimer") or "", styles["Normal"]),
                _p(diagnostic.get("accuracy_rule") or "", styles["Normal"]),
            ]
        )
    story.append(Spacer(1, 8))
    story.append(_p("Appeal drafts (not submissions)", styles["Heading3"]))
    if appeals:
        for row in appeals:
            story.append(_p(f"Version: {row['version']}", styles["Heading4"]))
            story.append(_p(row["body"], styles["Normal"]))
            story.append(Spacer(1, 6))
    else:
        story.append(_p("No drafts saved.", styles["Normal"]))
    story.append(_p("Evidence inventory", styles["Heading3"]))
    if evidence_rows:
        for row in evidence_rows:
            story.append(
                _p(
                    f"{row['original_name']} · {row['mime']} · {row['size']} bytes · {row['created_at']}",
                    styles["Normal"],
                )
            )
    else:
        story.append(_p("No evidence files stored.", styles["Normal"]))
    story.append(Spacer(1, 12))
    story.append(
        _p(
            "Accuracy rule: a diagnostic is not a Meta decision; a draft is not a submission; "
            "a submission is not a restored account.",
            styles["Italic"],
        )
    )
    doc.build(story)
    return buf.getvalue()


def appeal_pdf(case_row, appeal_row) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title="Appeal draft")
    styles = getSampleStyleSheet()
    story = [
        _p("JAKE_IRIS_1956 appeal draft", styles["Title"]),
        _p("This draft has not been submitted to Meta.", styles["Italic"]),
        Spacer(1, 12),
        _p(f"Case {case_row['case_code']} · @{case_row['ig_username']} · {appeal_row['version']}", styles["Normal"]),
        Spacer(1, 8),
        _p(appeal_row["body"], styles["Normal"]),
    ]
    doc.build(story)
    return buf.getvalue()
