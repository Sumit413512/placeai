"""Access to the exact candidate list approved by a PlaceAI administrator."""

from __future__ import annotations

from io import BytesIO
from xml.sax.saxutils import escape

from fastapi import HTTPException, Response
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, TableStyle
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Application, ApplicationStatus, CandidateRankingResult, CandidateRankingRun, Job, StudentProfile, User
from app.partnership_hiring import agreement_recorded
from app.partnership_screening import VERSION


def _approved_membership():
    return (
        CandidateRankingRun.prompt_version == VERSION,
        CandidateRankingRun.shortlist_approved_at.is_not(None),
        CandidateRankingResult.shortlist_position.is_not(None),
        Application.status != ApplicationStatus.withdrawn,
    )


def approved_shortlist_member():
    return (
        select(CandidateRankingResult.id)
        .join(CandidateRankingRun, CandidateRankingResult.run_id == CandidateRankingRun.id)
        .where(
            CandidateRankingResult.application_id == Application.id,
            CandidateRankingRun.job_id == Application.job_id,
            *_approved_membership(),
        )
        .correlate(Application)
        .exists()
    )


def recruiter_application_visible():
    """Filter a recruiter application query that already joins Job."""
    return or_(Job.partnership_hiring.is_(False), approved_shortlist_member())


def shortlist_members(db: Session, job_id: str):
    return (
        db.query(CandidateRankingResult)
        .join(CandidateRankingRun, CandidateRankingResult.run_id == CandidateRankingRun.id)
        .join(Application, CandidateRankingResult.application_id == Application.id)
        .filter(
            CandidateRankingRun.job_id == job_id,
            Application.job_id == job_id,
            *_approved_membership(),
        )
        .order_by(CandidateRankingResult.shortlist_position)
    )


def require_shortlist_membership(db: Session, job: Job, application_ids: list[str]) -> None:
    if job.partnership_hiring and shortlist_members(db, job.id).filter(Application.id.in_(application_ids)).order_by(None).count() != len(application_ids):
        raise HTTPException(403, "PlaceAI must approve these applicants before they can move through the hiring pipeline.")


def shortlist_pdf(db: Session, job: Job) -> Response:
    if not agreement_recorded(job.recruiter):
        raise HTTPException(404, "Partnership shortlist not found.")
    rows = (
        shortlist_members(db, job.id)
        .join(StudentProfile, Application.student_id == StudentProfile.id)
        .join(User, StudentProfile.user_id == User.id)
        .with_entities(StudentProfile.full_name, User.email, User.email_verified, StudentProfile.phone, StudentProfile.college)
        .all()
    )
    if not rows:
        raise HTTPException(409, "PlaceAI has no approved shortlist to share for this role.")

    out = BytesIO()
    document = SimpleDocTemplate(out, pagesize=landscape(A4), title="PlaceAI | Approved applicant shortlist")
    styles = getSampleStyleSheet()

    def cell(value: str | None) -> Paragraph:
        return Paragraph(escape(value or "Not available"), styles["BodyText"])

    table = LongTable(
        [[cell(label) for label in ("Candidate", "Email", "Phone", "College")], *[
            [cell(name), cell(email if verified else None), cell(phone), cell(college)]
            for name, email, verified, phone, college in rows
        ]],
        colWidths=(165, 220, 130, 170),
        repeatRows=1,
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dceafd")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f8fc")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    document.build([
        Paragraph("PlaceAI-approved shortlist", styles["Title"]),
        Paragraph(escape(job.title), styles["Heading2"]),
        Paragraph(f"{len(rows)} candidate(s) approved for the next stage. Private hiring report.", styles["BodyText"]),
        table,
    ])
    return Response(out.getvalue(), media_type="application/pdf", headers={
        "Cache-Control": "private, no-store",
        "Content-Disposition": 'attachment; filename="placeai-approved-shortlist.pdf"',
    })
