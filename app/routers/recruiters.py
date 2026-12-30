from __future__ import annotations

import json
import re
from collections import Counter
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import require_recruiter
from app.models import Application, ApplicationStatus, ApprovalStatus, InterviewEvaluation, InterviewSchedule, Job, Offer, RecruiterProfile, StudentProfile, User
from app.placement_access import utcnow_naive
from app.schemas import CompanyTrustAssessment, MockInterviewDetailOut, RecruiterAnalyticsOut, RecruiterCandidateCompareRequest, RecruiterCandidatePreviewOut, RecruiterProfileCreate, RecruiterProfileOut, SkillDistribution, StudentProfileOut
from app.services import company_trust_assessment, student_out
from app.storage import file_download_response

settings = get_settings()
router = APIRouter(prefix="/recruiters", tags=["Recruiters"])


def _profile(current_user: User, db: Session) -> RecruiterProfile:
    profile = db.query(RecruiterProfile).filter(RecruiterProfile.user_id == current_user.id).first()
    if not profile:
        profile = RecruiterProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def _candidate_ids(profile: RecruiterProfile, db: Session) -> set[str]:
    rows = db.query(Application.student_id).join(Job, Application.job_id == Job.id).filter(Job.recruiter_id == profile.id).all()
    return {row[0] for row in rows}


def _can_access_student(profile: RecruiterProfile, student: StudentProfile, db: Session) -> bool:
    if not student.placement_opt_in:
        return False
    if settings.allow_talent_pool_search:
        return True
    return student.id in _candidate_ids(profile, db)


def _json_list(raw: str | None, *, nested_key: str | None = None) -> list:
    try:
        value = json.loads(raw or "[]")
    except (json.JSONDecodeError, TypeError):
        return []
    if nested_key and isinstance(value, dict):
        value = value.get(nested_key, [])
    return value if isinstance(value, list) else []


@router.get("/dashboard")
def dashboard(current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    """Return recruiter dashboard counts using bounded SQL aggregates.

    Avoid loading every job and application relationship merely to display totals.
    The database performs the counts and groups statuses for the recruiter's jobs.
    """
    profile = _profile(current_user, db)
    now = utcnow_naive()
    active_jobs = (
        db.query(func.count(Job.id))
        .filter(
            Job.recruiter_id == profile.id,
            Job.is_active.is_(True),
            Job.approval_status == ApprovalStatus.approved,
            or_(Job.deadline.is_(None), Job.deadline > now),
        )
        .scalar()
        or 0
    )
    grouped_statuses = (
        db.query(Application.status, func.count(Application.id))
        .join(Job, Application.job_id == Job.id)
        .filter(Job.recruiter_id == profile.id)
        .group_by(Application.status)
        .all()
    )
    status_counts = {status.value: 0 for status in ApplicationStatus}
    for status, count in grouped_statuses:
        key = status.value if hasattr(status, "value") else str(status)
        status_counts[key] = int(count)

    return {
        "verified": profile.is_verified,
        "active_jobs": int(active_jobs),
        "applications": sum(status_counts.values()),
        "shortlisted": status_counts[ApplicationStatus.shortlisted.value],
        "interviews": status_counts[ApplicationStatus.interview.value],
        "offers": status_counts[ApplicationStatus.offered.value],
        "hired": status_counts[ApplicationStatus.hired.value],
    }


@router.get("/profile", response_model=RecruiterProfileOut)
def get_recruiter_profile(current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    return _profile(current_user, db)


@router.put("/profile", response_model=RecruiterProfileOut)
def update_recruiter_profile(data: RecruiterProfileCreate, current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    profile = _profile(current_user, db)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    jobs = list(profile.jobs)
    if jobs:
        complete = sum(1 for j in jobs if all([j.title, j.description, j.location, j.job_type, j.required_skills]))
        profile.job_consistency_score = round(complete / len(jobs) * 100, 1)
    db.commit()
    db.refresh(profile)
    return profile


@router.get("/company-trust", response_model=CompanyTrustAssessment)
def company_trust(current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    """Return an evidence-based company trust review for the signed-in recruiter."""
    return company_trust_assessment(_profile(current_user, db), db)


@router.get("/students/search", response_model=List[RecruiterCandidatePreviewOut])
def search_students(
    q: str | None = Query(default=None, max_length=120),
    skills: str | None = Query(default=None, max_length=500),
    desired_role: str | None = Query(default=None, max_length=120),
    college: str | None = Query(default=None, max_length=160),
    degree: str | None = Query(default=None, max_length=120),
    branch: str | None = Query(default=None, max_length=120),
    min_cgpa: float | None = Query(default=None, ge=0, le=10),
    max_cgpa: float | None = Query(default=None, ge=0, le=10),
    graduation_year: int | None = Query(default=None, ge=1970, le=2100),
    graduation_year_from: int | None = Query(default=None, ge=1970, le=2100),
    graduation_year_to: int | None = Query(default=None, ge=1970, le=2100),
    limit: int = Query(default=100, ge=1, le=100),
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    """Search only placement-opted-in candidates within the recruiter's allowed scope."""
    profile = _profile(current_user, db)
    if not profile.is_verified:
        raise HTTPException(status_code=403, detail="Recruiter account is awaiting verification")
    if min_cgpa is not None and max_cgpa is not None and min_cgpa > max_cgpa:
        raise HTTPException(status_code=422, detail="Minimum CGPA cannot exceed maximum CGPA")
    if graduation_year_from is not None and graduation_year_to is not None and graduation_year_from > graduation_year_to:
        raise HTTPException(status_code=422, detail="Graduation year range is invalid")

    query = db.query(StudentProfile).filter(StudentProfile.placement_opt_in.is_(True))
    if not settings.allow_talent_pool_search:
        candidate_ids = _candidate_ids(profile, db)
        if not candidate_ids:
            return []
        query = query.filter(StudentProfile.id.in_(candidate_ids))

    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(or_(
            StudentProfile.full_name.ilike(term),
            StudentProfile.college.ilike(term),
            StudentProfile.degree.ilike(term),
            StudentProfile.branch.ilike(term),
        ))
    if college and college.strip():
        query = query.filter(StudentProfile.college.ilike(f"%{college.strip()}%"))
    if degree and degree.strip():
        query = query.filter(StudentProfile.degree.ilike(f"%{degree.strip()}%"))
    if branch and branch.strip():
        query = query.filter(StudentProfile.branch.ilike(f"%{branch.strip()}%"))
    if min_cgpa is not None:
        query = query.filter(StudentProfile.cgpa >= min_cgpa)
    if max_cgpa is not None:
        query = query.filter(StudentProfile.cgpa <= max_cgpa)
    if graduation_year is not None:
        query = query.filter(StudentProfile.graduation_year == graduation_year)
    if graduation_year_from is not None:
        query = query.filter(StudentProfile.graduation_year >= graduation_year_from)
    if graduation_year_to is not None:
        query = query.filter(StudentProfile.graduation_year <= graduation_year_to)

    # Skills and desired roles are stored as JSON text. Read a bounded candidate set,
    # then compare parsed profile values rather than relying on fragile substring SQL.
    students = query.order_by(StudentProfile.updated_at.desc()).limit(500).all()
    wanted_skills = {
        value.strip().casefold()
        for value in (skills or "").split(",")
        if value.strip()
    }
    if wanted_skills:
        students = [
            student for student in students
            if wanted_skills.intersection(
                str(value).strip().casefold() for value in student.skills if str(value).strip()
            )
        ]

    role_term = (desired_role or "").strip().casefold()
    if role_term:
        students = [
            student for student in students
            if role_term in (student.target_role or "").casefold()
            or any(role_term in str(role).casefold() for role in student.desired_roles)
        ]
    return [{
        "id": student.id,
        "full_name": student.full_name,
        "college": student.college,
        "degree": student.degree,
        "branch": student.branch,
        "graduation_year": student.graduation_year,
        "cgpa": student.cgpa,
        "skills": _safe_dossier_list(student.skills, limit=30),
        "has_resume": student.resume is not None,
        "is_verified": bool(student.is_verified),
    } for student in students[:limit]]


@router.get("/students/{student_id}", response_model=StudentProfileOut)
def get_student(student_id: str, current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    profile = _profile(current_user, db)
    student = db.query(StudentProfile).filter(StudentProfile.id == student_id).first()
    if not student or not _can_access_student(profile, student, db):
        raise HTTPException(status_code=404, detail="Candidate not found or not available in your pipeline")
    return student_out(student)


def _safe_dossier_text(value, limit: int = 800):
    if not isinstance(value, str):
        return None
    value = value.strip()
    return value[:limit] if value else None


def _safe_dossier_list(values, *, limit: int = 12, item_limit: int = 240):
    if not isinstance(values, list):
        return []
    result = []
    for value in values[:limit]:
        if isinstance(value, str):
            text = _safe_dossier_text(value, item_limit)
            if text:
                result.append(text)
    return result


def _safe_resume_records(values, allowed_fields: tuple[str, ...], *, limit: int = 8):
    if not isinstance(values, list):
        return []
    result = []
    for row in values[:limit]:
        if not isinstance(row, dict):
            continue
        cleaned = {}
        for key in allowed_fields:
            value = _safe_dossier_text(row.get(key), 500)
            if value:
                cleaned[key] = value
        if cleaned:
            result.append(cleaned)
    return result


@router.get("/students/{student_id}/intelligence")
def candidate_intelligence(
    student_id: str,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    """Return a recruiter-scoped candidate dossier, excluding private student practice activity."""
    profile = _profile(current_user, db)
    if not profile.is_verified:
        raise HTTPException(status_code=403, detail="Verified recruiter access required")

    student = db.query(StudentProfile).filter(StudentProfile.id == student_id).first()
    if not student or not _can_access_student(profile, student, db):
        raise HTTPException(status_code=404, detail="Candidate not found or not available in your pipeline")

    applications = (
        db.query(Application)
        .join(Job, Application.job_id == Job.id)
        .filter(
            Application.student_id == student.id,
            Job.recruiter_id == profile.id,
        )
        .order_by(Application.applied_at.desc())
        .limit(100)
        .all()
    )
    application_ids = [application.id for application in applications]

    interviews = []
    offers = []
    if application_ids:
        interview_rows = (
            db.query(InterviewSchedule)
            .filter(InterviewSchedule.application_id.in_(application_ids))
            .order_by(InterviewSchedule.scheduled_at.desc())
            .limit(100)
            .all()
        )
        interview_ids = [row.id for row in interview_rows]
        evaluations = (
            db.query(InterviewEvaluation)
            .filter(InterviewEvaluation.interview_id.in_(interview_ids))
            .all()
            if interview_ids else []
        )
        evaluation_by_interview = {row.interview_id: row for row in evaluations}
        application_by_id = {row.id: row for row in applications}
        for interview in interview_rows:
            application = application_by_id.get(interview.application_id)
            evaluation = evaluation_by_interview.get(interview.id)
            interviews.append({
                "id": interview.id,
                "application_id": interview.application_id,
                "job_title": application.job.title if application and application.job else None,
                "round_name": interview.round_name,
                "scheduled_at": interview.scheduled_at.isoformat() if interview.scheduled_at else None,
                "mode": interview.mode,
                "status": interview.status,
                "attendance_status": interview.attendance_status,
                "result": interview.result,
                "evaluation": ({
                    "technical_knowledge": evaluation.technical_knowledge,
                    "communication": evaluation.communication,
                    "problem_solving": evaluation.problem_solving,
                    "role_fit": evaluation.role_fit,
                    "recommendation": _safe_dossier_text(evaluation.recommendation, 120),
                    "notes": _safe_dossier_text(evaluation.notes, 1200),
                    "human_reviewed": True,
                } if evaluation else None),
            })

        offer_rows = (
            db.query(Offer)
            .filter(Offer.application_id.in_(application_ids))
            .order_by(Offer.created_at.desc())
            .limit(100)
            .all()
        )
        offers = [{
            "id": offer.id,
            "application_id": offer.application_id,
            "company_name": _safe_dossier_text(offer.company_name, 250),
            "role": _safe_dossier_text(offer.role, 220),
            "ctc_lpa": offer.ctc_lpa,
            "fixed_pay_lpa": offer.fixed_pay_lpa,
            "variable_pay_lpa": offer.variable_pay_lpa,
            "location": _safe_dossier_text(offer.location, 220),
            "joining_date": offer.joining_date.isoformat() if offer.joining_date else None,
            "status": offer.status,
            "ppo_status": _safe_dossier_text(offer.ppo_status, 80),
            "has_offer_letter": bool(offer.offer_letter_path),
            "created_at": offer.created_at.isoformat() if offer.created_at else None,
        } for offer in offer_rows]

    resume = student.resume
    parsed = resume.ai_parsed_data if resume else None
    parsed = parsed if isinstance(parsed, dict) else {}
    resume_available = resume is not None
    resume_evidence = {
        "available": False,
        "current": False,
        "resume_score": None,
        "role_score": None,
        "target_role": None,
        "generated_at": None,
        "note": "Resume review scores describe document coverage, not verified skills or job suitability.",
    }
    if resume_available:
        try:
            from app import resume_evidence as resume_evidence_service

            review = resume_evidence_service.saved_review(student)
            if review:
                current = review.get("target_hash") == resume_evidence_service.target_hash(student)
                resume_evidence.update({
                    "available": True,
                    "current": current,
                    "resume_score": review.get("resume_score"),
                    "role_score": review.get("role_score") if current else None,
                    "target_role": _safe_dossier_text(review.get("target_role"), 160) if current else None,
                    "generated_at": _safe_dossier_text(review.get("generated_at"), 80),
                })
                if not current:
                    resume_evidence["note"] = "The saved role review is out of date. Resume scores describe document coverage, not verified skills or job suitability."
        except (TypeError, ValueError, KeyError):
            # Resume evidence is optional and must never make the candidate dossier unavailable.
            pass

    resume_payload = {
        "available": resume_available,
        "uploaded_at": resume.uploaded_at.isoformat() if resume and resume.uploaded_at else None,
        "parsed": bool(resume and resume.is_parsed and parsed),
        "summary": _safe_dossier_text(parsed.get("summary"), 1200),
        "skills": _safe_dossier_list(parsed.get("skills")),
        "experience": _safe_resume_records(
            parsed.get("experience"), ("company", "role", "duration", "description")
        ),
        "education": _safe_resume_records(
            parsed.get("education"), ("institution", "degree", "field", "year", "cgpa_or_percentage")
        ),
        "certifications": _safe_dossier_list(parsed.get("certifications")),
        "languages": _safe_dossier_list(parsed.get("languages")),
        "evidence_review": resume_evidence,
    }

    application_payload = [{
        "id": application.id,
        "job_id": application.job_id,
        "job_title": application.job.title if application.job else None,
        "company_name": application.job.recruiter.company_name if application.job and application.job.recruiter else None,
        "job_type": application.job.job_type if application.job else None,
        "status": application.status.value if hasattr(application.status, "value") else str(application.status),
        "pipeline_stage": application.pipeline_stage_key,
        "ai_match_score": application.ai_match_score,
        "ai_match_reasoning": _safe_dossier_text(application.ai_match_reasoning, 1200),
        "applied_at": application.applied_at.isoformat() if application.applied_at else None,
        "updated_at": application.updated_at.isoformat() if application.updated_at else None,
    } for application in applications]

    return {
        "candidate": {
            "id": student.id,
            "full_name": _comparison_text(student.full_name, 200),
            "college": _comparison_text(student.college, 250),
            "degree": _comparison_text(student.degree, 120),
            "branch": _comparison_text(student.branch, 120),
            "graduation_year": student.graduation_year,
            "cgpa": student.cgpa,
            "current_semester": student.current_semester,
            "skills": _safe_dossier_list(student.skills, limit=30),
            "desired_roles": _safe_dossier_list(student.desired_roles, limit=20),
            "target_role": _safe_dossier_text(student.target_role, 160),
            "certifications": _safe_dossier_list(student.certifications, limit=30),
            "ai_summary": _safe_dossier_text(student.ai_summary, 1200),
            "is_verified": bool(student.is_verified),
            "profile_updated_at": student.updated_at.isoformat() if student.updated_at else None,
        },
        "resume": resume_payload,
        "applications": application_payload,
        "interviews": interviews,
        "offers": offers,
        "privacy_note": (
            "This dossier includes only applications, employer interview evaluations and offers "
            "connected to your own jobs. Private student mock-interview practice sessions and "
            "personal contact details are not included."
        ),
        "decision_note": (
            "AI match scores and resume document-review scores are supporting evidence only. "
            "They are not verified competency scores or automated hiring recommendations."
        ),
    }


def _comparison_text(value, limit: int = 180):
    if not isinstance(value, str):
        return None
    value = re.sub(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", "[redacted contact]", value)
    value = re.sub(r"(?<!\d)(?:\+?\d[\d\s().-]{8,}\d)(?!\d)", "[redacted contact]", value)
    value = " ".join(value.split())
    return value[:limit] or None


def _comparison_list(values, *, limit: int = 20):
    if not isinstance(values, list):
        return []
    rows = []
    for value in values[:limit]:
        cleaned = _comparison_text(value, 160)
        if cleaned:
            rows.append(cleaned)
    return rows


@router.post("/students/compare")
def compare_candidates(
    data: RecruiterCandidateCompareRequest,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    """Compare 2–4 opted-in candidates using only evidence visible to this recruiter."""
    profile = _profile(current_user, db)
    if not profile.is_verified:
        raise HTTPException(status_code=403, detail="Verified recruiter access required")

    requested_ids = data.student_ids
    rows = db.query(StudentProfile).filter(StudentProfile.id.in_(requested_ids)).all()
    candidate_by_id = {row.id: row for row in rows}
    if len(candidate_by_id) != len(requested_ids):
        raise HTTPException(status_code=404, detail="One or more candidates are not available")
    if any(not _can_access_student(profile, candidate_by_id[student_id], db) for student_id in requested_ids):
        raise HTTPException(status_code=404, detail="One or more candidates are not available")

    comparisons = []
    for student_id in requested_ids:
        student = candidate_by_id[student_id]
        applications = (
            db.query(Application)
            .join(Job, Application.job_id == Job.id)
            .filter(
                Application.student_id == student.id,
                Job.recruiter_id == profile.id,
            )
            .order_by(Application.applied_at.desc(), Application.id.asc())
            .limit(50)
            .all()
        )
        application_ids = [application.id for application in applications]
        interview_rows = []
        evaluations = []
        if application_ids:
            interview_rows = (
                db.query(InterviewSchedule)
                .filter(InterviewSchedule.application_id.in_(application_ids))
                .order_by(InterviewSchedule.scheduled_at.desc())
                .limit(100)
                .all()
            )
            interview_ids = [row.id for row in interview_rows]
            if interview_ids:
                evaluations = (
                    db.query(InterviewEvaluation)
                    .filter(InterviewEvaluation.interview_id.in_(interview_ids))
                    .all()
                )

        dimensions = ("technical_knowledge", "communication", "problem_solving", "role_fit")
        averages = {}
        for dimension in dimensions:
            values = [
                getattr(evaluation, dimension)
                for evaluation in evaluations
                if getattr(evaluation, dimension) is not None
            ]
            averages[dimension] = round(sum(values) / len(values), 1) if values else None

        resume = student.resume
        parsed = resume.ai_parsed_data if resume else {}
        parsed = parsed if isinstance(parsed, dict) else {}
        resume_review = {
            "available": False,
            "current": False,
            "document_score": None,
            "role_evidence_score": None,
            "target_role": None,
            "note": "Resume scores describe document coverage, not verified competency or job suitability.",
        }
        if resume:
            try:
                from app import resume_evidence as resume_evidence_service

                review = resume_evidence_service.saved_review(student)
                if review:
                    current = review.get("target_hash") == resume_evidence_service.target_hash(student)
                    resume_review.update({
                        "available": True,
                        "current": current,
                        "document_score": review.get("resume_score"),
                        "role_evidence_score": review.get("role_score") if current else None,
                        "target_role": _comparison_text(review.get("target_role"), 160) if current else None,
                    })
                    if not current:
                        resume_review["note"] = "The saved role-evidence review is stale; rerun the review before using it."
            except (TypeError, ValueError, KeyError):
                pass

        experience = []
        if isinstance(parsed.get("experience"), list):
            for item in parsed["experience"][:8]:
                if not isinstance(item, dict):
                    continue
                role = _comparison_text(item.get("role"), 120)
                duration = _comparison_text(item.get("duration"), 60)
                if role or duration:
                    experience.append({"role": role, "duration": duration})

        comparisons.append({
            "candidate": {
                "id": student.id,
                "full_name": _safe_dossier_text(student.full_name, 200),
                "college": _safe_dossier_text(student.college, 250),
                "degree": _safe_dossier_text(student.degree, 120),
                "branch": _safe_dossier_text(student.branch, 120),
                "graduation_year": student.graduation_year,
                "cgpa": student.cgpa,
                "skills": _comparison_list(student.skills, limit=30),
                "desired_roles": _comparison_list(student.desired_roles, limit=20),
                "certifications": _comparison_list(student.certifications, limit=30),
                "verified_profile": bool(student.is_verified),
            },
            "resume": {
                "available": bool(resume),
                "parsed": bool(resume and resume.is_parsed and parsed),
                "skills": _comparison_list(parsed.get("skills"), limit=30),
                "certifications": _comparison_list(parsed.get("certifications"), limit=20),
                "experience_roles": experience,
                "evidence_review": resume_review,
            },
            "recruiter_activity": {
                "application_count": len(applications),
                "applications": [{
                    "job_title": _comparison_text(application.job.title if application.job else None, 200),
                    "status": application.status.value if hasattr(application.status, "value") else str(application.status),
                    "pipeline_stage": _comparison_text(application.pipeline_stage_key, 120),
                    "ai_match_score": application.ai_match_score,
                    "ai_match_reasoning": _comparison_text(application.ai_match_reasoning, 800),
                } for application in applications],
                "interview_round_count": len(interview_rows),
                "human_evaluation_count": len(evaluations),
                "average_human_evaluation": averages,
            },
        })

    return {
        "candidates": comparisons,
        "comparison_note": (
            "This is a side-by-side evidence view, not an overall score or automatic winner. "
            "Self-reported and resume-extracted skills are unverified claims. Missing evidence "
            "means not recorded here, not that a candidate lacks the skill. Interview averages "
            "include only human evaluations recorded for this recruiter's own applications. "
            "Resume scores measure document coverage, not competency."
        ),
        "privacy_note": (
            "Only opted-in candidates available under your recruiter access policy are included. "
            "Application, interview and evaluation data is limited to your own jobs. "
            "Personal contact details and private student practice sessions are excluded."
        ),
    }


@router.get("/students/{student_id}/resume")
def download_student_resume(student_id: str, current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    profile = _profile(current_user, db)
    student = db.query(StudentProfile).filter(StudentProfile.id == student_id).first()
    if not student or not _can_access_student(profile, student, db) or not student.resume:
        raise HTTPException(status_code=404, detail="Resume not available")
    return file_download_response(db, student.resume.filepath, media_type="application/pdf", filename=student.resume.original_filename)


@router.get("/analytics", response_model=RecruiterAnalyticsOut)
def analytics(current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    """Aggregate recruiter analytics in SQL and read only skill payloads for the top list."""
    profile = _profile(current_user, db)
    total_jobs = (
        db.query(func.count(Job.id))
        .filter(Job.recruiter_id == profile.id)
        .scalar()
        or 0
    )
    total_applications, average_cgpa = (
        db.query(func.count(Application.id), func.avg(StudentProfile.cgpa))
        .join(Job, Application.job_id == Job.id)
        .outerjoin(StudentProfile, Application.student_id == StudentProfile.id)
        .filter(Job.recruiter_id == profile.id)
        .one()
    )

    # Skills are stored as JSON text, so count them in Python while selecting only
    # that narrow column rather than hydrating Application/Student/Resume objects.
    skill_rows = (
        db.query(StudentProfile.skills_json)
        .join(Application, Application.student_id == StudentProfile.id)
        .join(Job, Application.job_id == Job.id)
        .filter(Job.recruiter_id == profile.id)
        .yield_per(500)
    )
    skills = Counter()
    for (skills_json,) in skill_rows:
        try:
            candidate_skills = json.loads(skills_json or "[]")
        except (TypeError, json.JSONDecodeError):
            candidate_skills = []
        if isinstance(candidate_skills, list):
            skills.update(
                value
                for value in (str(skill).strip() for skill in candidate_skills)
                if value
            )

    return RecruiterAnalyticsOut(
        total_jobs=int(total_jobs),
        total_applications=int(total_applications),
        average_cgpa=round(float(average_cgpa), 2) if average_cgpa is not None else None,
        top_skills=[SkillDistribution(skill=k, count=v) for k, v in skills.most_common(10)],
    )


@router.get("/students/{student_id}/interviews", response_model=List[MockInterviewDetailOut])
def student_interviews(student_id: str, current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    profile = _profile(current_user, db)
    student = db.query(StudentProfile).filter(StudentProfile.id == student_id).first()
    if not student or not _can_access_student(profile, student, db):
        raise HTTPException(status_code=404, detail="Candidate not found or not available in your pipeline")

    results = []
    for iv in sorted(student.mock_interviews, key=lambda x: x.created_at, reverse=True):
        # Candidate access does not grant one employer visibility into coaching sessions
        # for another employer's role.
        if not iv.job or iv.job.recruiter_id != profile.id:
            continue
        results.append(MockInterviewDetailOut(
            id=iv.id,
            job_id=iv.job_id,
            job_title=iv.job.title,
            company_name=iv.job.recruiter.company_name if iv.job.recruiter else None,
            questions=_json_list(iv.questions_json),
            answers=_json_list(iv.answers_json),
            evaluations=_json_list(iv.evaluation_json, nested_key="evaluations"),
            overall_score=iv.overall_score,
            overall_feedback=iv.overall_feedback,
            created_at=iv.created_at,
        ))
    return results
