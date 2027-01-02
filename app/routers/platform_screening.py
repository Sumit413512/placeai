"""Private, draft-only screening for verified partnership jobs."""

from __future__ import annotations

import json
from io import BytesIO
from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field, field_validator
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate
from sqlalchemy.orm import Session

from app import processing_queue
from app.config import get_settings
from app.database import get_db
from app.dependencies import require_platform_admin
from app.hiring_delivery import queue_approved_feedback_emails
from app.models import Application, ApplicationStatus, ApprovalStatus, CandidateRankingResult, CandidateRankingRun, Job, ProcessingJob, RecruiterProfile, User, utcnow
from app.partnership_hiring import agreement_recorded
from app.partnership_screening import BATCH_SIZE, CONTEXT_EVIDENCE_VERSION, DIMENSIONS, EVIDENCE_VERSION, VERSION, ScreeningRubric
from app.services import record_audit


router = APIRouter(prefix="/screening")
_ACTIVE = ("queued", "running", "retrying")
_PRIVATE = {"Cache-Control": "private, no-store"}
_JOB_SCOPE = (
    Job.partnership_hiring.is_(True),
    Job.approval_status == ApprovalStatus.approved,
    RecruiterProfile.is_verified.is_(True),
    RecruiterProfile.agreement_reference.is_not(None),
    RecruiterProfile.agreement_signed_on.is_not(None),
)


class ShortlistApproval(BaseModel):
    application_ids: list[str] = Field(min_length=1, max_length=1000)

    @field_validator("application_ids")
    @classmethod
    def unique_application_ids(cls, values: list[str]) -> list[str]:
        if len(set(values)) != len(values) or any(not 1 <= len(value) <= 80 for value in values):
            raise ValueError("Choose each application once.")
        return values


def _job(db: Session, job_id: str, *, lock: bool = False) -> Job:
    query = db.query(Job).join(RecruiterProfile).filter(Job.id == job_id, *_JOB_SCOPE)
    if lock:
        query = query.with_for_update(of=Job)
    job = query.one_or_none()
    if not job or not agreement_recorded(job.recruiter):
        raise HTTPException(404, "Eligible partnership role not found.")
    return job


def _run(db: Session, job_id: str, run_id: str) -> CandidateRankingRun:
    _job(db, job_id)
    run = db.query(CandidateRankingRun).filter_by(id=run_id, job_id=job_id, prompt_version=VERSION).one_or_none()
    if not run:
        raise HTTPException(404, "Screening run not found.")
    return run


def _run_summary(run: CandidateRankingRun) -> dict:
    snapshot = json.loads(run.applicant_snapshot_json)
    return {
        "id": run.id,
        "status": run.status,
        "target_count": snapshot["rubric"]["target_count"],
        "total_applicants": run.total_applicants,
        "processed_applicants": run.processed_applicants,
        "scored_applicants": run.scored_applicants,
        "created_at": run.created_at,
        "completed_at": run.completed_at,
        "shortlist_approved_at": run.shortlist_approved_at,
    }


@router.get("/jobs")
def screening_jobs(
    response: Response,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    response.headers.update(_PRIVATE)
    rows = db.query(Job.id, Job.title, RecruiterProfile.company_name).join(RecruiterProfile).filter(*_JOB_SCOPE).order_by(Job.created_at.desc(), Job.id).offset(offset).limit(limit + 1).all()
    return {"items": [{"id": row.id, "title": row.title, "company_name": row.company_name} for row in rows[:limit]], "has_more": len(rows) > limit}


@router.get("/jobs/{job_id}")
def screening_job(
    job_id: str,
    response: Response,
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    response.headers.update(_PRIVATE)
    job = _job(db, job_id)
    run = db.query(CandidateRankingRun).filter_by(job_id=job.id, prompt_version=VERSION).order_by(CandidateRankingRun.created_at.desc(), CandidateRankingRun.id).first()
    return {
        "id": job.id,
        "title": job.title,
        "description": job.description,
        "required_skills": job.required_skills,
        "dimensions": [{"key": key, "label": label, "weight": weight} for key, (label, weight) in DIMENSIONS.items()],
        "latest_run": _run_summary(run) if run else None,
    }


@router.post("/jobs/{job_id}/runs", status_code=status.HTTP_202_ACCEPTED)
def start_screening(
    job_id: str,
    rubric: ScreeningRubric,
    response: Response,
    admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    response.headers.update(_PRIVATE)
    settings = get_settings()
    if not settings.processing_queue_enabled:
        raise HTTPException(503, "Background screening is unavailable.")
    job = _job(db, job_id, lock=True)
    if db.query(CandidateRankingRun.id).filter(CandidateRankingRun.job_id == job.id, CandidateRankingRun.shortlist_approved_at.is_not(None)).first():
        raise HTTPException(409, "The shortlist for this role has already been approved.")
    active = db.query(CandidateRankingRun).filter(CandidateRankingRun.job_id == job.id, CandidateRankingRun.status.in_(_ACTIVE)).first()
    rubric_json = rubric.model_dump()
    if active:
        task = db.get(ProcessingJob, active.processing_job_id) if active.processing_job_id else None
        if task and task.state == "failed":
            active.status = "failed"
            db.flush()
        elif active.prompt_version == VERSION and json.loads(active.applicant_snapshot_json)["rubric"] == rubric_json:
            return _run_summary(active)
        else:
            raise HTTPException(409, "This role already has a screening run in progress.")

    evidence_version = VERSION
    if settings.screening_evidence_v3_enabled:
        evidence_version = CONTEXT_EVIDENCE_VERSION
    elif settings.screening_evidence_v2_enabled:
        evidence_version = EVIDENCE_VERSION
    ids = [row.id for row in db.query(Application.id).filter(Application.job_id == job.id, Application.status != ApplicationStatus.withdrawn).order_by(Application.id)]
    if not ids:
        raise HTTPException(409, "This role has no applications to screen.")
    run = CandidateRankingRun(
        job_id=job.id,
        recruiter_id=job.recruiter_id,
        requested_by_user_id=admin.id,
        applicant_snapshot_json=json.dumps({
            "applicants": ids,
            "rubric": rubric_json,
            "job_title": job.title,
            "evidence_version": evidence_version,
        }, separators=(",", ":")),
        total_applicants=len(ids),
        batch_size=BATCH_SIZE,
        prompt_version=VERSION,
    )
    db.add(run)
    db.flush()
    task = processing_queue.enqueue(db, task_type="candidate_ranking_batch", idempotency_key=f"{run.id}:0", resource_id=run.id, owner_user_id=admin.id, payload={"offset": 0, "batch_size": BATCH_SIZE})
    run.processing_job_id = task.id
    record_audit(db, admin, "platform.screening.started", entity_type="job", entity_id=job.id, metadata={"run_id": run.id, "applicant_count": len(ids), "target_count": rubric.target_count})
    db.commit()
    return _run_summary(run)


def _results(db: Session, run: CandidateRankingRun):
    return db.query(CandidateRankingResult).join(Application).filter(
        CandidateRankingResult.run_id == run.id,
        Application.job_id == run.job_id,
        Application.status != ApplicationStatus.withdrawn,
    )


@router.post("/jobs/{job_id}/runs/{run_id}/approve-shortlist")
def approve_screening_shortlist(
    job_id: str,
    run_id: str,
    approval: ShortlistApproval,
    response: Response,
    admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    response.headers.update(_PRIVATE)
    job = _job(db, job_id, lock=True)
    run = _run(db, job.id, run_id)
    ids = approval.application_ids
    if run.shortlist_approved_at:
        prior = {row.application_id for row in db.query(CandidateRankingResult.application_id).filter(CandidateRankingResult.run_id == run.id, CandidateRankingResult.shortlist_position.is_not(None))}
        if prior == set(ids):
            return _run_summary(run)
        raise HTTPException(409, "An approved shortlist can no longer be edited here.")
    latest = db.query(CandidateRankingRun.id).filter_by(job_id=job.id, prompt_version=VERSION).order_by(CandidateRankingRun.created_at.desc(), CandidateRankingRun.id).first()
    if run.status != "completed" or not latest or latest.id != run.id:
        raise HTTPException(409, "Only the latest completed screening run can be approved.")
    if len(ids) > _run_summary(run)["target_count"]:
        raise HTTPException(422, "The review exceeds the requested shortlist size.")

    statuses = (ApplicationStatus.applied, ApplicationStatus.shortlisted, ApplicationStatus.interview, ApplicationStatus.offered, ApplicationStatus.hired)
    applications = {
        row.id: row for row in db.query(Application).filter(Application.job_id == job.id, Application.id.in_(ids), Application.status.in_(statuses)).order_by(Application.id).with_for_update()
    }
    results = _results(db, run).filter(CandidateRankingResult.application_id.in_(ids)).order_by(CandidateRankingResult.score.desc(), CandidateRankingResult.snapshot_position).all()
    if len(applications) != len(ids) or len(results) != len(ids):
        raise HTTPException(409, "One or more chosen applications are no longer eligible or are outside this run.")

    for position, result in enumerate(results, 1):
        result.shortlist_position = position
        application = applications[result.application_id]
        if application.status == ApplicationStatus.applied:
            application.status = ApplicationStatus.shortlisted
            application.pipeline_stage_key = "eligibility-screening"
    run.shortlist_approved_at = utcnow()
    run.shortlist_approved_by_user_id = admin.id
    record_audit(db, admin, "platform.screening.shortlist_approved", entity_type="job", entity_id=job.id, metadata={"run_id": run.id, "candidate_count": len(ids)})
    db.commit()
    return _run_summary(run)


@router.get("/jobs/{job_id}/runs/{run_id}")
def screening_results(
    job_id: str,
    run_id: str,
    response: Response,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    response.headers.update(_PRIVATE)
    run = _run(db, job_id, run_id)
    summary = _run_summary(run)
    if run.status != "completed":
        return {**summary, "items": [], "has_more": False, "review_boundary": None}
    order = (CandidateRankingResult.score.desc(), CandidateRankingResult.snapshot_position.asc())
    results = _results(db, run)
    rows = results.order_by(*order).offset(offset).limit(limit + 1).all()
    boundary = results.filter(CandidateRankingResult.score > 0).order_by(*order).offset(summary["target_count"] - 1).first()
    return {
        **summary,
        "has_more": len(rows) > limit,
        "review_boundary": boundary.score if boundary else None,
        "items": [
            {"candidate_number": row.snapshot_position + 1, "application_id": row.application_id, "shortlisted": row.shortlist_position is not None, **json.loads(row.reasoning)}
            for row in rows[:limit]
        ],
    }


@router.get("/jobs/{job_id}/runs/{run_id}/reports/{application_id}.pdf")
def screening_report(
    job_id: str,
    run_id: str,
    application_id: str,
    _admin: User = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    run = _run(db, job_id, run_id)
    result = _results(db, run).filter(CandidateRankingResult.application_id == application_id).one_or_none() if run.status == "completed" else None
    if not result:
        raise HTTPException(404, "Screening report not found.")
    job_title = json.loads(run.applicant_snapshot_json)["job_title"]
    report = json.loads(result.reasoning)
    out = BytesIO()
    styles = getSampleStyleSheet()
    document = SimpleDocTemplate(out, pagesize=A4, title="PlaceAI | Screening evidence report")
    story = []

    def paragraph(value: str, style: str = "BodyText") -> None:
        story.append(Paragraph(escape(value), styles[style]))

    paragraph("Screening evidence report", "Title")
    paragraph(f"{job_title} | Candidate {result.snapshot_position + 1}", "Heading2")
    score = report["score"]
    paragraph(f"Screening score: {score:.1f} / 100" if score is not None else "Manual review needed: resume evidence could not be scored.")
    paragraph(f"Evidence scoring: {report.get('evidence_version', report['rubric_version'])} | Draft for PlaceAI review")
    paragraph("Resume evidence is self-reported. Missing evidence means no supporting entry was found during this review.")
    for dimension in report["breakdown"]:
        paragraph(f"{dimension['label']} | {dimension['points']:.2f} / {dimension['weight']:.2f}", "Heading2")
        for criterion in dimension["criteria"]:
            source = criterion["source"]
            location = f" (resume page {source['page']}, line {source['line']})" if source else ""
            paragraph(f"{criterion['criterion']} — {criterion['state'].replace('_', ' ')}{location}")
    document.build(story)
    return Response(out.getvalue(), media_type="application/pdf", headers={**_PRIVATE, "Content-Disposition": 'attachment; filename="screening-evidence.pdf"'})


@router.post("/jobs/{job_id}/runs/{run_id}/feedback-emails", status_code=status.HTTP_202_ACCEPTED)
def send_screening_feedback_emails(job_id: str, run_id: str, response: Response, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    response.headers.update(_PRIVATE)
    return queue_approved_feedback_emails(db, _job(db, job_id), _run(db, job_id, run_id), admin)
