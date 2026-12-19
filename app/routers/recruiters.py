from __future__ import annotations

import json
from collections import Counter
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import require_recruiter
from app.models import Application, Job, RecruiterProfile, StudentProfile, User
from app.placement_access import job_is_available
from app.schemas import CompanyTrustAssessment, MockInterviewDetailOut, RecruiterAnalyticsOut, RecruiterProfileCreate, RecruiterProfileOut, SkillDistribution, StudentProfileOut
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
    profile = _profile(current_user, db)
    jobs = profile.jobs
    apps = [a for j in jobs for a in j.applications]
    return {
        "verified": profile.is_verified,
        "active_jobs": sum(1 for j in jobs if job_is_available(j)),
        "applications": len(apps),
        "shortlisted": sum(1 for a in apps if a.status.value == "shortlisted"),
        "interviews": sum(1 for a in apps if a.status.value == "interview"),
        "offers": sum(1 for a in apps if a.status.value == "offered"),
        "hired": sum(1 for a in apps if a.status.value == "hired"),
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


@router.get("/students/search", response_model=List[StudentProfileOut])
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
    return [student_out(student) for student in students[:limit]]


@router.get("/students/{student_id}", response_model=StudentProfileOut)
def get_student(student_id: str, current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    profile = _profile(current_user, db)
    student = db.query(StudentProfile).filter(StudentProfile.id == student_id).first()
    if not student or not _can_access_student(profile, student, db):
        raise HTTPException(status_code=404, detail="Candidate not found or not available in your pipeline")
    return student_out(student)


@router.get("/students/{student_id}/resume")
def download_student_resume(student_id: str, current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    profile = _profile(current_user, db)
    student = db.query(StudentProfile).filter(StudentProfile.id == student_id).first()
    if not student or not _can_access_student(profile, student, db) or not student.resume:
        raise HTTPException(status_code=404, detail="Resume not available")
    return file_download_response(db, student.resume.filepath, media_type="application/pdf", filename=student.resume.original_filename)


@router.get("/analytics", response_model=RecruiterAnalyticsOut)
def analytics(current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    profile = _profile(current_user, db)
    applications = [a for j in profile.jobs for a in j.applications]
    cgpas = [a.student.cgpa for a in applications if a.student and a.student.cgpa is not None]
    skills = Counter()
    for app in applications:
        if app.student:
            skills.update(app.student.skills)
    return RecruiterAnalyticsOut(
        total_jobs=len(profile.jobs),
        total_applications=len(applications),
        average_cgpa=round(sum(cgpas) / len(cgpas), 2) if cgpas else None,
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
