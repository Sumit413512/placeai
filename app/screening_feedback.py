"""A student's privately downloadable report from an approved partnership run."""

from __future__ import annotations

import json
from io import BytesIO
from xml.sax.saxutils import escape, quoteattr

from fastapi import HTTPException, Response
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate
from sqlalchemy.orm import Session

from app.hiring_delivery import approved_training_resource
from app.models import Application, ApplicationStatus, ApprovalStatus, CandidateRankingResult, CandidateRankingRun, Job, RecruiterProfile
from app.partnership_screening import VERSION


def published_feedback(db: Session, student_id: str):
    return (
        db.query(CandidateRankingResult, CandidateRankingRun, Job.id.label("job_id"))
        .join(CandidateRankingRun, CandidateRankingResult.run_id == CandidateRankingRun.id)
        .join(Application, CandidateRankingResult.application_id == Application.id)
        .join(Job, CandidateRankingRun.job_id == Job.id)
        .join(RecruiterProfile, Job.recruiter_id == RecruiterProfile.id)
        .filter(
            Application.student_id == student_id,
            Application.job_id == Job.id,
            Application.status != ApplicationStatus.withdrawn,
            CandidateRankingRun.prompt_version == VERSION,
            CandidateRankingRun.shortlist_approved_at.is_not(None),
            Job.partnership_hiring.is_(True),
            Job.approval_status == ApprovalStatus.approved,
            RecruiterProfile.is_verified.is_(True),
            RecruiterProfile.agreement_reference.is_not(None),
            RecruiterProfile.agreement_signed_on.is_not(None),
        )
    )


def student_feedback_pdf(db: Session, student_id: str, application_id: str) -> Response:
    row = published_feedback(db, student_id).filter(Application.id == application_id).one_or_none()
    if not row:
        raise HTTPException(404, "Screening report not found.")
    result, run, job_id = row
    summary = json.loads(result.reasoning)
    job_title = json.loads(run.applicant_snapshot_json)["job_title"]
    development = result.shortlist_position is None
    title = "Your screening and development report" if development else "Your screening report"
    out = BytesIO()
    styles = getSampleStyleSheet()
    document = SimpleDocTemplate(out, pagesize=A4, title=f"PlaceAI | {title}")
    story = []

    def paragraph(value: str, style: str = "BodyText") -> None:
        story.append(Paragraph(escape(value), styles[style]))

    paragraph(title, "Title")
    paragraph(job_title, "Heading2")
    paragraph("You were outside the approved shortlist for this run." if development else "Congratulations, you were shortlisted for the next stage.")
    score = summary.get("score")
    paragraph(f"Screening score: {score:.1f} / 100" if score is not None else "Screening score unavailable. PlaceAI could not reliably score this resume.")
    paragraph("This review describes the evidence found in your submitted resume. Missing evidence does not mean you lack a skill.")
    explanations = {
        "documented": "Applied evidence found",
        "mentioned": "Mentioned in your resume. Add an example showing what you did and what changed.",
        "not_evidenced": "No supporting evidence found. Build or document a relevant example.",
        "not_reviewed": "Needs manual review. Make the section clear in a text-based resume.",
    }
    for category in summary["breakdown"]:
        paragraph(f"{category['label']} | {category['points']:.2f} / {category['weight']:.2f}", "Heading2")
        for criterion in category["criteria"]:
            paragraph(f"{criterion['criterion']} — {explanations[criterion['state']]}")
    if development:
        paragraph("Build evidence for your next application", "Heading2")
        paragraph("Choose one project criterion above. Practice it in a small project, then record your approach, your contribution and a result you can explain.")
        training = approved_training_resource(job_id)
        if training:
            paragraph("Optional training", "Heading2")
            story.append(Paragraph(f"<link color='#174d83' href={quoteattr(training['url'])}>{escape(training['title'])}</link>", styles["BodyText"]))
            paragraph("Training is voluntary and does not affect this screening outcome.")
    document.build(story)
    return Response(out.getvalue(), media_type="application/pdf", headers={
        "Cache-Control": "private, no-store",
        "Content-Disposition": 'attachment; filename="placeai-screening-report.pdf"',
    })
