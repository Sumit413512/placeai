"""Queue role-specific report links for verified PlaceAI recipients."""
from __future__ import annotations

from hashlib import sha256
import json
from urllib.parse import urlencode, urlsplit

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app import processing_queue
from app.config import get_settings
from app.email_delivery import send_transactional_email, transactional_email_configured
from app.models import Application, ApplicationStatus, ApprovalStatus, CandidateRankingResult, CandidateRankingRun, Job, ProcessingJob, RecruiterProfile, StudentProfile, User, UserRole
from app.partnership_hiring import agreement_recorded
from app.partnership_shortlist import shortlist_members
from app.partnership_screening import VERSION
from app.processing_worker import ProcessingTaskError, register_handler
from app.trial_demo_access import is_trial_demo_job

TASK = "hiring_report_email"
DISPATCH_TASK = "partnership_screening_email_batch"
BATCH_LIMIT = 100


def _eligible(user: User | None, role: UserRole) -> bool:
    return bool(user and user.is_active and user.email_verified and user.email and user.role == role)


def report_delivery_available(job: Job) -> bool:
    settings = get_settings()
    return (
        job.is_active and job.approval_status == ApprovalStatus.approved and not is_trial_demo_job(job)
        and (not job.partnership_hiring or agreement_recorded(job.recruiter))
        and settings.hiring_report_email_enabled and settings.processing_queue_enabled
        and transactional_email_configured(settings)
    )


def _require_delivery(job: Job) -> None:
    if not report_delivery_available(job):
        raise HTTPException(503, "Report email delivery is currently unavailable. Download the PDF in PlaceAI.")


def approved_training_resource(job_id: str) -> dict[str, str] | None:
    """Read approved role-level training links from application configuration."""
    config = get_settings().role_training_resources
    if not config:
        return None
    try:
        records = json.loads(config)
        entry = records.get(job_id) if isinstance(records, dict) else None
        if not isinstance(entry, dict):
            return None
        title = entry.get("title")
        url = entry.get("url")
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 140:
            return None
        if (not isinstance(url, str) or not 1 <= len(url) <= 500
                or any(char.isspace() or char == "\\" for char in url)):
            return None
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username
                or parsed.password or parsed.query or parsed.fragment):
            return None
        return {"title": title.strip(), "url": url}
    except (ValueError, TypeError):
        return None


def _shortlist_snapshot(db: Session, job: Job) -> list[str]:
    if job.partnership_hiring:
        return [row.application_id for row in shortlist_members(db, job.id).with_entities(Application.id.label("application_id"))]
    return list(db.scalars(
        select(Application.id)
        .where(Application.job_id == job.id, Application.status == ApplicationStatus.shortlisted)
        .order_by(Application.id)
    ))


def queue_shortlist_email(db: Session, job: Job, recruiter: User) -> dict:
    _require_delivery(job)
    if not _eligible(recruiter, UserRole.recruiter):
        raise HTTPException(403, "Verify your account email before requesting a shortlist email.")
    ids = _shortlist_snapshot(db, job)
    if not ids:
        raise HTTPException(409, "Shortlist at least one applicant before requesting an email.")
    fingerprint = sha256("\n".join(ids).encode()).hexdigest()
    task = processing_queue.enqueue(
        db, task_type=TASK, idempotency_key=f"shortlist:{job.id}:{recruiter.id}:{fingerprint}",
        resource_id=job.id, owner_user_id=recruiter.id,
        payload={"kind": "shortlist", "recipient_user_id": recruiter.id}, max_attempts=1,
    )
    state = task.state
    db.commit()
    return {"state": state, "candidate_count": len(ids)}


def queue_student_report_emails(db: Session, job: Job) -> dict:
    _require_delivery(job)
    sent_or_scheduled = select(ProcessingJob.id).where(
        ProcessingJob.task_type == TASK,
        ProcessingJob.idempotency_key == "skill-evidence:" + Application.id,
    ).exists()
    rows = db.execute(
        select(Application.id, User.id)
        .join(StudentProfile, Application.student_id == StudentProfile.id)
        .join(User, StudentProfile.user_id == User.id)
        .where(
            Application.job_id == job.id,
            Application.status == ApplicationStatus.rejected,
            User.role == UserRole.student,
            User.is_active.is_(True),
            User.email_verified.is_(True),
            ~sent_or_scheduled,
        )
        .order_by(Application.id)
        .limit(BATCH_LIMIT + 1)
    ).all()
    for application_id, user_id in rows[:BATCH_LIMIT]:
        processing_queue.enqueue(
            db, task_type=TASK, idempotency_key=f"skill-evidence:{application_id}",
            resource_id=application_id, owner_user_id=user_id,
            payload={"kind": "skill_evidence", "recipient_user_id": user_id}, max_attempts=1,
        )
    db.commit()
    return {"queued": min(len(rows), BATCH_LIMIT), "has_more": len(rows) > BATCH_LIMIT}


def _available_screening_feedback(db: Session, run_id: str):
    return (
        db.query(Application.id, User.id.label("recipient_id"), Job)
        .join(CandidateRankingResult, CandidateRankingResult.application_id == Application.id)
        .join(CandidateRankingRun, CandidateRankingResult.run_id == CandidateRankingRun.id)
        .join(Job, Application.job_id == Job.id)
        .join(StudentProfile, Application.student_id == StudentProfile.id)
        .join(User, StudentProfile.user_id == User.id)
        .filter(
            CandidateRankingRun.id == run_id,
            CandidateRankingRun.job_id == Job.id,
            CandidateRankingRun.prompt_version == VERSION,
            CandidateRankingRun.shortlist_approved_at.is_not(None),
            Application.status != ApplicationStatus.withdrawn,
            User.role == UserRole.student,
            User.is_active.is_(True),
            User.email_verified.is_(True),
        )
    )


def queue_approved_feedback_emails(db: Session, job: Job, run: CandidateRankingRun, admin: User) -> dict:
    _require_delivery(job)
    if run.job_id != job.id or run.shortlist_approved_at is None:
        raise HTTPException(409, "Approve the shortlist before notifying applicants.")
    task = processing_queue.enqueue(db, task_type=DISPATCH_TASK, idempotency_key=f"{run.id}:start", resource_id=run.id, owner_user_id=admin.id)
    state = task.state
    db.commit()
    return {"state": state}


def dispatch_feedback_emails(db: Session, run_id: str | None, payload: dict) -> None:
    run = db.get(CandidateRankingRun, run_id) if run_id else None
    job = db.get(Job, run.job_id) if run else None
    if not run or not job or not report_delivery_available(job) or not run.shortlist_approved_at:
        raise ProcessingTaskError("HIRING_REPORT_ROLE_UNAVAILABLE", retryable=False)
    cursor = payload.get("after", "")
    if not isinstance(cursor, str) or len(cursor) > 80:
        raise ProcessingTaskError("HIRING_REPORT_CURSOR_INVALID", retryable=False)
    processing_queue.assert_lease(db)
    recipients = _available_screening_feedback(db, run.id).filter(Application.id > cursor).order_by(Application.id).limit(BATCH_LIMIT + 1).all()
    for application_id, recipient_id, _ in recipients[:BATCH_LIMIT]:
        processing_queue.enqueue(
            db, task_type=TASK, idempotency_key=f"screening:{run.id}:{application_id}", resource_id=application_id,
            owner_user_id=recipient_id, payload={"kind": "partnership_screening", "recipient_user_id": recipient_id, "run_id": run.id}, max_attempts=1,
        )
    if len(recipients) > BATCH_LIMIT:
        after = recipients[BATCH_LIMIT - 1].id
        processing_queue.enqueue(db, task_type=DISPATCH_TASK, idempotency_key=f"{run.id}:{after}", resource_id=run.id, payload={"after": after})
    db.commit()


def _delivery_details(db: Session, resource_id: str | None, payload: dict) -> tuple[User, Job, str]:
    recipient_id = payload.get("recipient_user_id")
    user = db.get(User, recipient_id) if isinstance(recipient_id, str) else None
    if payload.get("kind") == "shortlist" and _eligible(user, UserRole.recruiter):
        job = db.scalar(
            select(Job).join(RecruiterProfile, Job.recruiter_id == RecruiterProfile.id)
            .where(Job.id == resource_id, RecruiterProfile.user_id == user.id, RecruiterProfile.is_verified.is_(True))
        )
        if job and _shortlist_snapshot(db, job):
            return user, job, "hiring_shortlist"
    elif payload.get("kind") == "skill_evidence" and _eligible(user, UserRole.student):
        job = db.scalar(
            select(Job).join(Application, Application.job_id == Job.id)
            .join(StudentProfile, StudentProfile.id == Application.student_id)
            .where(
                Application.id == resource_id,
                Application.status == ApplicationStatus.rejected,
                StudentProfile.user_id == user.id,
                or_(
                    Job.visibility == "public",
                    (StudentProfile.organization_id.is_not(None)
                     & (StudentProfile.organization_id == Job.target_organization_id)),
                ),
            )
        )
        if job:
            return user, job, "hiring_skill_evidence"
    elif payload.get("kind") == "partnership_screening" and _eligible(user, UserRole.student):
        run_id = payload.get("run_id")
        if isinstance(run_id, str) and len(run_id) <= 80:
            row = _available_screening_feedback(db, run_id).filter(Application.id == resource_id, User.id == user.id).one_or_none()
            if row:
                return user, row[2], "hiring_screening_report"
    raise ProcessingTaskError("HIRING_REPORT_RECIPIENT_UNAVAILABLE", retryable=False)


def deliver_report_email(db: Session, resource_id: str | None, payload: dict) -> None:
    user, job, view = _delivery_details(db, resource_id, payload)
    if (is_trial_demo_job(job) or not job.is_active or job.approval_status != ApprovalStatus.approved
            or (job.partnership_hiring and not agreement_recorded(job.recruiter))):
        raise ProcessingTaskError("HIRING_REPORT_ROLE_UNAVAILABLE", retryable=False)
    settings = get_settings()
    if not settings.hiring_report_email_enabled:
        raise ProcessingTaskError("HIRING_REPORT_EMAIL_DISABLED", retryable=False)
    recipient = user.email
    title = " ".join(job.title.split())[:180]
    label = {
        "hiring_shortlist": "Your recruiter shortlist",
        "hiring_skill_evidence": "Your private role skill evidence",
        "hiring_screening_report": "Your private screening report",
    }[view]
    reference = resource_id if view == "hiring_screening_report" else job.id
    link = f"{settings.base_url}/?{urlencode({view: reference})}"
    training_text = ""
    if view == "hiring_screening_report":
        shortlisted = db.query(CandidateRankingResult.id).filter(
            CandidateRankingResult.run_id == payload["run_id"],
            CandidateRankingResult.application_id == resource_id,
            CandidateRankingResult.shortlist_position.is_not(None),
        ).first()
        training = approved_training_resource(job.id) if shortlisted is None else None
        if training:
            training_text = f"\n\nOptional training: {training['title']}\n{training['url']}"
    processing_queue.assert_lease(db)
    db.rollback()
    outcome, _reason = send_transactional_email(
        settings, recipient=recipient, subject=f"{label} · PlaceAI",
        body=f"{label}\n\nRole: {title}\n\nSign in to PlaceAI to review or download the report:\n{link}{training_text}",
    )
    if outcome != "sent":
        raise ProcessingTaskError("HIRING_REPORT_EMAIL_NOT_CONFIRMED", retryable=False)


def register_hiring_delivery_handler() -> None:
    register_handler(TASK, deliver_report_email)
    register_handler(DISPATCH_TASK, dispatch_feedback_emails)
