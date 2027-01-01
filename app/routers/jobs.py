from __future__ import annotations

from datetime import datetime, timezone
import mimetypes
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from app.storage import file_download_response
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import get_current_user, require_recruiter
from app.hiring_delivery import queue_shortlist_email, queue_student_report_emails, report_delivery_available
from app.partnership_hiring import agreement_recorded
from app.partnership_shortlist import approved_shortlist_member, require_shortlist_membership, shortlist_members, shortlist_pdf
from app.models import Application, ApplicationStatus, ApprovalStatus, DriveStatus, Job, Organization, PlacementDrive, RecruiterProfile, StudentProfile, User, UserRole
from app.schemas import ApplicantScreeningResult, ApplicationOut, ApplicationStatusUpdate, JobCreate, JobOut, JobUpdate
from app.services import application_out, create_notification, job_out, record_audit

router = APIRouter(prefix="/jobs", tags=["Jobs"])

_CAMPUS_MATERIAL_FIELDS = {
    "title",
    "description",
    "location",
    "job_type",
    "salary_range",
    "experience_required",
    "required_skills",
    "preferred_roles",
    "deadline",
    "partnership_hiring",
}
_JOB_UPDATE_LENGTH_LIMITS = {
    "location": 200,
    "job_type": 60,
    "salary_range": 120,
    "experience_required": 120,
    "visibility": 30,
    "target_organization_slug": 120,
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _deadline_has_passed(value: datetime | None) -> bool:
    if value is None:
        return False
    deadline = value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
    return deadline <= datetime.now(timezone.utc)


def _profile(current_user: User, db: Session) -> RecruiterProfile:
    profile = db.query(RecruiterProfile).filter(RecruiterProfile.user_id == current_user.id).first()
    if not profile:
        profile = RecruiterProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def _require_verified(profile: RecruiterProfile):
    if not profile.is_verified:
        raise HTTPException(status_code=403, detail="Recruiter account is awaiting verification")


def _resolve_active_org(slug: str, db: Session) -> Organization:
    org = db.query(Organization).filter(Organization.slug == slug.lower(), Organization.is_active.is_(True)).first()
    if not org:
        raise HTTPException(status_code=400, detail="Target institution was not found")
    return org


def _normalize_list(values: list[str] | None, limit: int) -> list[str]:
    return [str(value).strip() for value in (values or []) if str(value).strip()][:limit]


def _validate_update_lengths(update: dict) -> None:
    for field, limit in _JOB_UPDATE_LENGTH_LIMITS.items():
        value = update.get(field)
        if value is not None and len(str(value)) > limit:
            raise HTTPException(status_code=422, detail=f"{field} must be {limit} characters or fewer")


def _material_job_change(job: Job, update: dict) -> bool:
    for field in _CAMPUS_MATERIAL_FIELDS:
        if field not in update:
            continue
        new_value = update[field]
        if field == "required_skills":
            new_value = _normalize_list(new_value, 50)
            old_value = list(job.required_skills)
        elif field == "preferred_roles":
            new_value = _normalize_list(new_value, 20)
            old_value = list(job.preferred_roles)
        else:
            old_value = getattr(job, field)
        if new_value != old_value:
            return True
    return False


def _notify_campus_reapproval(db: Session, current_user: User, job: Job) -> None:
    if not job.target_organization_id:
        return
    record_audit(
        db,
        current_user,
        "recruiter.campus_job.reapproval_required",
        organization_id=job.target_organization_id,
        entity_type="job",
        entity_id=job.id,
        metadata={"title": job.title, "approval_status": ApprovalStatus.pending.value},
    )
    admins = db.query(User).filter(
        User.organization_id == job.target_organization_id,
        User.role == UserRole.institution_admin,
        User.is_active.is_(True),
    ).all()
    for admin in admins:
        create_notification(
            db,
            admin.id,
            "Campus job changed — reapproval required",
            f"{job.recruiter.company_name or 'A recruiter'} changed {job.title}. Review the updated listing before it returns to students.",
            organization_id=job.target_organization_id,
            category="approval",
            priority="high",
            link="jobs",
        )


@router.get("/my/listings", response_model=List[JobOut])
def my_job_listings(current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    profile = _profile(current_user, db)
    jobs = db.query(Job).filter(Job.recruiter_id == profile.id).order_by(Job.created_at.desc()).all()
    return [job_out(j) for j in jobs]


@router.get("", response_model=List[JobOut])
def list_jobs(search: Optional[str] = Query(None), job_type: Optional[str] = Query(None), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(Job).filter(Job.is_active.is_(True), Job.approval_status == ApprovalStatus.approved)
    if current_user.role == UserRole.student:
        query = query.filter(or_(Job.deadline.is_(None), Job.deadline > _utcnow()))
        student = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
        if current_user.organization_id and student and student.is_verified:
            open_campus_jobs = db.query(PlacementDrive.job_id).filter(
                PlacementDrive.organization_id == current_user.organization_id,
                PlacementDrive.status == DriveStatus.open,
                or_(PlacementDrive.registration_deadline.is_(None), PlacementDrive.registration_deadline > _utcnow()),
            )
            query = query.filter(or_(Job.visibility == "public", Job.id.in_(open_campus_jobs)))
        else:
            query = query.filter(Job.visibility == "public")
    elif current_user.role == UserRole.institution_admin:
        query = query.filter(or_(Job.visibility == "public", Job.target_organization_id == current_user.organization_id))
    elif current_user.role == UserRole.recruiter:
        profile = db.query(RecruiterProfile).filter(RecruiterProfile.user_id == current_user.id).first()
        if profile:
            query = query.filter(or_(Job.visibility == "public", Job.recruiter_id == profile.id))
        else:
            query = query.filter(Job.visibility == "public")
    if search:
        query = query.filter(or_(Job.title.ilike(f"%{search}%"), Job.description.ilike(f"%{search}%")))
    if job_type:
        query = query.filter(Job.job_type.ilike(f"%{job_type}%"))
    return [job_out(j) for j in query.order_by(Job.created_at.desc()).limit(200).all()]


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if current_user.role == UserRole.platform_admin:
        return job_out(job)

    if current_user.role == UserRole.recruiter:
        profile = db.query(RecruiterProfile).filter(RecruiterProfile.user_id == current_user.id).first()
        if profile and job.recruiter_id == profile.id:
            return job_out(job)

    if not job.is_active or job.approval_status != ApprovalStatus.approved:
        raise HTTPException(status_code=404, detail="Job not found")
    if current_user.role == UserRole.student and _deadline_has_passed(job.deadline):
        raise HTTPException(status_code=404, detail="Job not found")
    if job.visibility == "public":
        return job_out(job)
    if current_user.role == UserRole.institution_admin and current_user.organization_id and job.target_organization_id == current_user.organization_id:
        return job_out(job)
    if current_user.role == UserRole.student and current_user.organization_id and job.target_organization_id == current_user.organization_id:
        student = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id, StudentProfile.is_verified.is_(True)).first()
        if student:
            drive = db.query(PlacementDrive).filter(
                PlacementDrive.job_id == job.id,
                PlacementDrive.organization_id == current_user.organization_id,
                PlacementDrive.status == DriveStatus.open,
            ).first()
            if drive and not _deadline_has_passed(drive.registration_deadline):
                return job_out(job)
    raise HTTPException(status_code=404, detail="Job not found")


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(data: JobCreate, current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    profile = _profile(current_user, db)
    _require_verified(profile)
    if data.partnership_hiring and not agreement_recorded(profile):
        raise HTTPException(409, "A platform administrator must record your signed agreement before publishing a partnership role.")
    visibility = data.visibility.lower().strip()
    if visibility not in {"public", "campus"}:
        raise HTTPException(status_code=400, detail="visibility must be public or campus")
    if data.deadline is not None and _deadline_has_passed(data.deadline):
        raise HTTPException(status_code=400, detail="Application deadline must be in the future")

    target_slug = (data.target_organization_slug or "").strip() or None
    if visibility != "campus" and target_slug:
        raise HTTPException(status_code=400, detail="Target institution is only valid for campus jobs")

    target_org = None
    if visibility == "campus":
        if not target_slug:
            raise HTTPException(status_code=400, detail="Campus jobs require a target institution code")
        target_org = _resolve_active_org(target_slug, db)

    job = Job(
        recruiter_id=profile.id,
        partnership_hiring=data.partnership_hiring,
        title=data.title,
        description=data.description,
        location=data.location,
        job_type=data.job_type,
        salary_range=data.salary_range,
        experience_required=data.experience_required,
        deadline=data.deadline,
        visibility=visibility,
        target_organization_id=target_org.id if target_org else None,
        approval_status=ApprovalStatus.pending if visibility == "campus" else ApprovalStatus.approved,
        is_active=visibility != "campus",
    )
    job.required_skills = _normalize_list(data.required_skills, 50)
    job.preferred_roles = _normalize_list(data.preferred_roles, 20)
    db.add(job)
    db.flush()
    if target_org:
        record_audit(db, current_user, "recruiter.campus_job.submitted", organization_id=target_org.id, entity_type="job", entity_id=job.id, metadata={"title": job.title, "company": profile.company_name})
        admins = db.query(User).filter(User.organization_id == target_org.id, User.role == UserRole.institution_admin).all()
        for admin in admins:
            create_notification(db, admin.id, "Campus job awaiting approval", f"{profile.company_name or 'A recruiter'} submitted {job.title} for campus approval.", organization_id=target_org.id, category="approval", priority="high", link="jobs")
    db.commit()
    db.refresh(job)
    return job_out(job)


@router.put("/{job_id}", response_model=JobOut)
def update_job(job_id: str, data: JobUpdate, current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    profile = _profile(current_user, db)
    _require_verified(profile)
    job = db.query(Job).filter(Job.id == job_id, Job.recruiter_id == profile.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found or access denied")

    update = data.model_dump(exclude_unset=True)
    if update.get("partnership_hiring", job.partnership_hiring) and not agreement_recorded(profile):
        raise HTTPException(409, "A platform administrator must record your signed agreement before updating a partnership role.")
    _validate_update_lengths(update)
    target_slug_raw = update.pop("target_organization_slug", None)
    target_slug = str(target_slug_raw).strip() if target_slug_raw is not None else None
    target_slug = target_slug or None

    final_visibility = str(update.get("visibility", job.visibility)).lower().strip()
    if final_visibility not in {"public", "campus"}:
        raise HTTPException(status_code=400, detail="visibility must be public or campus")
    if final_visibility != "campus" and target_slug:
        raise HTTPException(status_code=400, detail="Target institution is only valid for campus jobs")

    visibility_changed = final_visibility != job.visibility
    target_org = job.target_institution
    target_changed = False
    if final_visibility == "campus":
        slug = target_slug or (job.target_institution.slug if job.target_institution else None)
        if not slug:
            raise HTTPException(status_code=400, detail="Campus jobs require a target institution code")
        target_org = _resolve_active_org(slug, db)
        target_changed = job.target_organization_id != target_org.id
    else:
        target_changed = job.target_organization_id is not None
        target_org = None

    material_changed = visibility_changed or target_changed or _material_job_change(job, update)

    if "required_skills" in update:
        update["required_skills"] = _normalize_list(update["required_skills"], 50)
    if "preferred_roles" in update:
        update["preferred_roles"] = _normalize_list(update["preferred_roles"], 20)

    requested_active = update.pop("is_active", None) if "is_active" in update else None
    update.pop("visibility", None)

    for field, value in update.items():
        if field == "required_skills":
            job.required_skills = value
        elif field == "preferred_roles":
            job.preferred_roles = value
        else:
            setattr(job, field, value)

    job.visibility = final_visibility
    job.target_organization_id = target_org.id if target_org else None

    if final_visibility == "campus":
        if material_changed:
            job.approval_status = ApprovalStatus.pending
            job.is_active = False
            _notify_campus_reapproval(db, current_user, job)
        elif job.approval_status != ApprovalStatus.approved:
            job.is_active = False
        elif requested_active is not None:
            job.is_active = bool(requested_active)
    else:
        job.approval_status = ApprovalStatus.approved
        if visibility_changed:
            job.is_active = True if requested_active is None else bool(requested_active)
        elif requested_active is not None:
            job.is_active = bool(requested_active)

    if job.target_organization_id:
        record_audit(db, current_user, "recruiter.campus_job.updated", organization_id=job.target_organization_id, entity_type="job", entity_id=job.id, metadata={"title": job.title, "approval_status": job.approval_status.value, "material_change": material_changed})
    db.commit()
    db.refresh(job)
    return job_out(job)


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(job_id: str, current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    """Archive a listing without destroying placement-drive or application history."""
    profile = _profile(current_user, db)
    job = db.query(Job).filter(Job.id == job_id, Job.recruiter_id == profile.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found or access denied")
    job.is_active = False
    record_audit(
        db,
        current_user,
        "recruiter.job.archived",
        organization_id=job.target_organization_id,
        entity_type="job",
        entity_id=job.id,
        metadata={"title": job.title, "visibility": job.visibility},
    )
    db.commit()


@router.get("/{job_id}/screening", response_model=ApplicantScreeningResult)
def screen_applicants(
    job_id: str,
    q: Optional[str] = Query(None, max_length=120),
    status_filter: Optional[str] = Query(None, max_length=24),
    stage_filter: Optional[str] = Query(None, max_length=120),
    match_bucket: str = Query("all", pattern="^(all|strong|below|unscored)$"),
    match_threshold: int = Query(70, ge=0, le=100),
    skill: Optional[str] = Query(None, max_length=80),
    min_cgpa: Optional[float] = Query(None, ge=0, le=10),
    max_cgpa: Optional[float] = Query(None, ge=0, le=10),
    graduation_year_from: Optional[int] = Query(None, ge=1970, le=2100),
    graduation_year_to: Optional[int] = Query(None, ge=1970, le=2100),
    has_resume: Optional[bool] = None,
    sort_by: str = Query("match", pattern="^(match|recent|cgpa|name)$"),
    offset: int = Query(0, ge=0, le=100000),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    """Return a paginated, recruiter-owned applicant screening queue.

    Screening uses existing application statuses and evidence. It does not create
    a second candidate record or infer a hiring decision.
    """
    profile = _profile(current_user, db)
    _require_verified(profile)
    job = db.query(Job).filter(Job.id == job_id, Job.recruiter_id == profile.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found or access denied")

    if min_cgpa is not None and max_cgpa is not None and min_cgpa > max_cgpa:
        raise HTTPException(status_code=422, detail="min_cgpa cannot exceed max_cgpa")
    if (
        graduation_year_from is not None
        and graduation_year_to is not None
        and graduation_year_from > graduation_year_to
    ):
        raise HTTPException(status_code=422, detail="graduation_year_from cannot exceed graduation_year_to")

    selected_status = None
    if status_filter:
        try:
            selected_status = ApplicationStatus(status_filter)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Invalid application status filter") from exc

    base_query = db.query(Application).filter(Application.job_id == job.id)
    total_applicants = base_query.count()
    status_counts = {status.value: 0 for status in ApplicationStatus}
    grouped_statuses = (
        db.query(Application.status, func.count(Application.id))
        .filter(Application.job_id == job.id)
        .group_by(Application.status)
        .all()
    )
    for application_status, count in grouped_statuses:
        key = application_status.value if hasattr(application_status, "value") else str(application_status)
        status_counts[key] = int(count)

    grouped_stages = (
        db.query(Application.pipeline_stage_key, func.count(Application.id))
        .filter(Application.job_id == job.id)
        .group_by(Application.pipeline_stage_key)
        .all()
    )
    stage_counts = {
        (stage_key or "registration"): int(count)
        for stage_key, count in grouped_stages
    }
    ai_scored_applicants = base_query.filter(Application.ai_match_score.isnot(None)).count()
    ai_strong_matches = base_query.filter(Application.ai_match_score >= match_threshold).count()
    ai_below_threshold = base_query.filter(
        Application.ai_match_score.isnot(None),
        Application.ai_match_score < match_threshold,
    ).count()
    ai_unscored_applicants = total_applicants - ai_scored_applicants

    query = (
        db.query(Application)
        .options(
            joinedload(Application.job).joinedload(Job.recruiter),
            joinedload(Application.student).joinedload(StudentProfile.resume),
        )
        .join(StudentProfile, Application.student_id == StudentProfile.id)
        .filter(Application.job_id == job.id)
    )
    if job.partnership_hiring:
        query = query.filter(approved_shortlist_member())
    if selected_status is not None:
        query = query.filter(Application.status == selected_status)
    if match_bucket == "strong":
        query = query.filter(Application.ai_match_score >= match_threshold)
    elif match_bucket == "below":
        query = query.filter(Application.ai_match_score.isnot(None), Application.ai_match_score < match_threshold)
    elif match_bucket == "unscored":
        query = query.filter(Application.ai_match_score.is_(None))
    if stage_filter:
        query = query.filter(Application.pipeline_stage_key == stage_filter.strip())
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                StudentProfile.full_name.ilike(term),
                StudentProfile.college.ilike(term),
                StudentProfile.degree.ilike(term),
                StudentProfile.branch.ilike(term),
                StudentProfile.skills_json.ilike(term),
                StudentProfile.desired_roles_json.ilike(term),
            )
        )
    if skill and skill.strip():
        term = f'%"{skill.strip()}"%'
        query = query.filter(StudentProfile.skills_json.ilike(term))
    if min_cgpa is not None:
        query = query.filter(StudentProfile.cgpa >= min_cgpa)
    if max_cgpa is not None:
        query = query.filter(StudentProfile.cgpa <= max_cgpa)
    if graduation_year_from is not None:
        query = query.filter(StudentProfile.graduation_year >= graduation_year_from)
    if graduation_year_to is not None:
        query = query.filter(StudentProfile.graduation_year <= graduation_year_to)
    if has_resume is True:
        query = query.filter(StudentProfile.resume.has())
    elif has_resume is False:
        query = query.filter(~StudentProfile.resume.has())

    filtered_applicants = query.count()
    if sort_by == "recent":
        query = query.order_by(Application.applied_at.desc(), Application.id.asc())
    elif sort_by == "cgpa":
        query = query.order_by(StudentProfile.cgpa.desc().nullslast(), Application.applied_at.desc())
    elif sort_by == "name":
        query = query.order_by(StudentProfile.full_name.asc().nullslast(), Application.applied_at.desc())
    else:
        query = query.order_by(
            func.coalesce(Application.ai_match_score, 0.0).desc(),
            Application.applied_at.desc(),
            Application.id.asc(),
        )

    rows = query.offset(offset).limit(limit).all()
    return ApplicantScreeningResult(
        job_id=job.id,
        job_title=job.title,
        total_applicants=total_applicants,
        filtered_applicants=filtered_applicants,
        offset=offset,
        limit=limit,
        has_more=offset + len(rows) < filtered_applicants,
        status_counts=status_counts,
        stage_counts=stage_counts,
        ai_scored_applicants=ai_scored_applicants,
        ai_strong_matches=ai_strong_matches,
        ai_below_threshold=ai_below_threshold,
        ai_unscored_applicants=ai_unscored_applicants,
        report_email_available=report_delivery_available(job),
        partnership_hiring=job.partnership_hiring,
        approved_shortlist_count=shortlist_members(db, job.id).order_by(None).count() if job.partnership_hiring else None,
        applicants=[application_out(application) for application in rows],
    )


@router.get("/{job_id}/applicants/{application_id}/resume")
def download_applicant_resume(
    job_id: str,
    application_id: str,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    """Download a resume only when the requesting recruiter owns the job."""
    profile = _profile(current_user, db)
    _require_verified(profile)
    job = db.query(Job).filter(Job.id == job_id, Job.recruiter_id == profile.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found or access denied")
    application = db.query(Application).filter(
        Application.id == application_id,
        Application.job_id == job.id,
    ).first()
    if not application or not application.student or not application.student.resume:
        raise HTTPException(status_code=404, detail="Applicant resume not found")
    require_shortlist_membership(db, job, [application.id])
    resume = application.student.resume
    return file_download_response(
        db,
        resume.filepath,
        filename=resume.original_filename or "candidate-resume.pdf",
        media_type=mimetypes.guess_type(resume.original_filename or "")[0] or "application/octet-stream",
    )


@router.get("/{job_id}/applicants/{application_id}/insights.pdf")
def download_applicant_insights_pdf(
    job_id: str,
    application_id: str,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    """Create an evidence-based candidate review PDF for the owning recruiter."""
    from io import BytesIO
    from xml.sax.saxutils import escape
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

    profile = _profile(current_user, db)
    _require_verified(profile)
    job = db.query(Job).filter(Job.id == job_id, Job.recruiter_id == profile.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found or access denied")
    application = db.query(Application).filter(Application.id == application_id, Application.job_id == job.id).first()
    if not application or not application.student:
        raise HTTPException(status_code=404, detail="Applicant not found")
    require_shortlist_membership(db, job, [application.id])
    student = application.student
    resume = student.resume
    parsed = resume.ai_parsed_data if resume else {}
    parsed = parsed if isinstance(parsed, dict) else {}
    required = [str(x) for x in (job.required_skills or []) if str(x).strip()]
    candidate_evidence = application_out(application)
    matched = list(candidate_evidence.matched_skills or [])
    gaps = list(candidate_evidence.skills_not_listed or [])
    score_is_demo = str(application.ai_match_reasoning or "").startswith("DEMO ONLY:")
    score_label = "Illustrative demo match score" if score_is_demo else "AI job-match score"
    assessment_heading = "Demo score explanation (synthetic)" if score_is_demo else "AI assessment"
    decision_heading = (
        "Demo outcome explanation (synthetic)"
        if str(application.recruiter_notes or "").startswith("DEMO ONLY:")
        else "Recruiter decision rationale"
    )
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=18*mm, bottomMargin=18*mm, title="Candidate evidence review")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Subhead", parent=styles["Heading2"], spaceBefore=10, spaceAfter=5))
    story = [
        Paragraph("PlaceAI | Candidate Evidence Review", styles["Title"]),
        Paragraph(escape(job.title) + " · " + escape(profile.company_name or "Recruiter"), styles["Heading2"]),
        Paragraph("Candidate: " + escape(student.full_name or "Student"), styles["Normal"]),
        Paragraph("Application status: " + escape(application.status.value if hasattr(application.status, "value") else str(application.status)), styles["Normal"]),
        Paragraph(escape(score_label) + ": " + (f"{application.ai_match_score:.1f}/100" if application.ai_match_score is not None else "Not scored"), styles["Normal"]),
        Spacer(1, 8),
        Paragraph("Role requirements evidence", styles["Subhead"]),
        Paragraph("Required skills found in profile/resume: " + escape(", ".join(matched) if matched else "None evidenced in supplied data"), styles["Normal"]),
        Paragraph("Required skills not found in supplied data: " + escape(", ".join(gaps) if gaps else "No listed gaps"), styles["Normal"]),
        Paragraph("Not found in supplied data does not prove the candidate lacks a skill.", styles["Italic"]),
        Paragraph(assessment_heading, styles["Subhead"]),
        Paragraph(escape(application.ai_match_reasoning or "No AI explanation is available. Review the resume and job requirements manually."), styles["BodyText"]),
        Paragraph(decision_heading, styles["Subhead"]),
        Paragraph(escape(application.recruiter_notes or "No recruiter-authored decision reason has been recorded. This report does not infer the reason for rejection from the AI score."), styles["BodyText"]),
        Paragraph("Resume evidence summary", styles["Subhead"]),
        Paragraph(escape(str(parsed.get("summary") or "No parsed resume summary is available.")), styles["BodyText"]),
        Paragraph("Project evidence", styles["Subhead"]),
    ]
    projects = parsed.get("projects") if isinstance(parsed.get("projects"), list) else []
    if projects:
        for project in projects[:10]:
            if isinstance(project, dict):
                label = str(project.get("title") or project.get("name") or "Project")
                detail = str(project.get("description") or project.get("impact") or "")
                story.append(Paragraph(escape(label + (": " + detail if detail else "")), styles["BodyText"]))
            else:
                story.append(Paragraph(escape(str(project)), styles["BodyText"]))
    else:
        story.append(Paragraph("No structured project evidence was extracted.", styles["BodyText"]))

    def add_evidence_section(title: str, rows: object, formatter):
        story.append(Paragraph(title, styles["Subhead"]))
        if not isinstance(rows, list) or not rows:
            story.append(Paragraph("No structured evidence was extracted.", styles["BodyText"]))
            return
        for row in rows[:10]:
            rendered = formatter(row)
            if rendered:
                story.append(Paragraph("• " + escape(rendered), styles["BodyText"]))

    add_evidence_section(
        "Internships and work experience",
        parsed.get("experience"),
        lambda row: " · ".join(str(row.get(key, "")).strip() for key in ("role", "company", "duration", "description") if str(row.get(key, "")).strip()) if isinstance(row, dict) else str(row),
    )
    add_evidence_section(
        "Measurable achievements",
        parsed.get("achievements"),
        lambda row: str(row),
    )
    add_evidence_section(
        "Education evidence",
        parsed.get("education"),
        lambda row: " · ".join(str(row.get(key, "")).strip() for key in ("degree", "field", "year", "cgpa_or_percentage") if str(row.get(key, "")).strip()) if isinstance(row, dict) else str(row),
    )
    add_evidence_section(
        "Certifications",
        parsed.get("certifications"),
        lambda row: str(row),
    )
    story.extend([
        Spacer(1, 10),
        Paragraph("Human review required", styles["Subhead"]),
        Paragraph("This report is decision support, not an automated hiring or rejection decision. Resume parsing and AI assessments may be incomplete or incorrect. Verify original documents, assess candidates consistently against published job criteria, and record the final decision with an authorized human reviewer.", styles["BodyText"]),
        Paragraph("Generated by PlaceAI · " + datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC"), styles["Italic"]),
    ])
    doc.build(story)
    return Response(content=output.getvalue(), media_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="candidate-insights-{application.id[:8]}.pdf"',
        "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
    })


@router.post("/{job_id}/reports/shortlist-email", status_code=202)
def request_shortlist_email(
    job_id: str, current_user: User = Depends(require_recruiter), db: Session = Depends(get_db),
):
    profile = _profile(current_user, db)
    _require_verified(profile)
    job = db.scalar(select(Job).where(Job.id == job_id, Job.recruiter_id == profile.id))
    if not job:
        raise HTTPException(404, "Job not found or access denied")
    return queue_shortlist_email(db, job, current_user)


@router.post("/{job_id}/reports/student-emails", status_code=202)
def request_student_report_emails(
    job_id: str, current_user: User = Depends(require_recruiter), db: Session = Depends(get_db),
):
    profile = _profile(current_user, db)
    _require_verified(profile)
    job = db.scalar(select(Job).where(Job.id == job_id, Job.recruiter_id == profile.id).with_for_update())
    if not job:
        raise HTTPException(404, "Job not found or access denied")
    if job.partnership_hiring:
        raise HTTPException(403, "PlaceAI admins send student reports for this partnership role.")
    return queue_student_report_emails(db, job)


@router.get("/{job_id}/applicants/export.pdf")
def export_applicant_match_report(
    job_id: str,
    bucket: str = Query("strong", pattern="^(strong|below|unscored|shortlisted)$"),
    match_threshold: int = Query(70, ge=0, le=100),
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    """Export a recruiter-owned shortlist or an AI screening register."""
    from io import BytesIO
    from xml.sax.saxutils import escape
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

    profile = _profile(current_user, db)
    _require_verified(profile)
    job = db.query(Job).filter(Job.id == job_id, Job.recruiter_id == profile.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found or access denied")
    if job.partnership_hiring:
        if bucket != "shortlisted":
            raise HTTPException(403, "PlaceAI manages screening reports for this role.")
        return shortlist_pdf(db, job)

    query = (
        db.query(Application)
        .options(joinedload(Application.student).joinedload(StudentProfile.resume))
        .join(StudentProfile, Application.student_id == StudentProfile.id)
        .filter(Application.job_id == job.id)
    )
    if bucket == "shortlisted":
        query = query.filter(Application.status == ApplicationStatus.shortlisted)
        title = "Recruiter-approved shortlist"
        bucket_note = "Candidates in the Shortlisted stage"
    elif bucket == "strong":
        query = query.filter(Application.ai_match_score >= match_threshold)
        title = "High match candidates"
        bucket_note = f"AI match score at or above {match_threshold}/100"
    elif bucket == "below":
        query = query.filter(
            Application.ai_match_score.isnot(None),
            Application.ai_match_score < match_threshold,
        )
        title = "Lower match candidates"
        bucket_note = f"AI match score below {match_threshold}/100"
    else:
        query = query.filter(Application.ai_match_score.is_(None))
        title = "Candidates awaiting screening"
        bucket_note = "No AI match score is available yet"

    candidate_count = query.count()
    if bucket == "shortlisted" and not candidate_count:
        raise HTTPException(status_code=409, detail="Shortlist at least one applicant before exporting.")
    if candidate_count > 2000:
        raise HTTPException(
            status_code=413,
            detail="This register contains more than 2,000 candidates. Apply filters and export a smaller group.",
        )
    rows = query.order_by(
        Application.ai_match_score.desc().nullslast(),
        Application.applied_at.desc(),
        Application.id.asc(),
    ).all()

    output = BytesIO()
    doc = SimpleDocTemplate(
        output, pagesize=landscape(A4),
        rightMargin=9*mm, leftMargin=9*mm, topMargin=10*mm, bottomMargin=12*mm,
        title=f"PlaceAI - {title}", author="PlaceAI",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "RegisterTitle", parent=styles["Title"], fontSize=16, leading=19,
        textColor=colors.HexColor("#17345c"), alignment=0, spaceAfter=3,
    )
    meta_style = ParagraphStyle(
        "RegisterMeta", parent=styles["Normal"], fontSize=8, leading=10,
        textColor=colors.HexColor("#536174"), spaceAfter=2,
    )
    header_style = ParagraphStyle(
        "RegisterHeader", parent=styles["Normal"], fontName="Helvetica-Bold",
        fontSize=6.5, leading=7.5, textColor=colors.white,
    )
    cell_style = ParagraphStyle(
        "RegisterCell", parent=styles["Normal"], fontSize=6.2, leading=7.4,
        textColor=colors.HexColor("#243247"), wordWrap="CJK",
    )
    muted_style = ParagraphStyle(
        "RegisterMutedCell", parent=cell_style, textColor=colors.HexColor("#5b6675"),
    )

    def cell(value: object, muted: bool = False) -> Paragraph:
        rendered = escape(str(value if value not in (None, "") else "—")).replace("\n", "<br/>")
        return Paragraph(rendered, muted_style if muted else cell_style)

    table_data = [[
        Paragraph("Candidate", header_style),
        Paragraph("College", header_style),
        Paragraph("Education / branch", header_style),
        Paragraph("Year", header_style),
        Paragraph("CGPA", header_style),
        Paragraph("AI match", header_style),
        Paragraph("Required skills evidenced", header_style),
        Paragraph("Evidence not found", header_style),
        Paragraph("Hiring status", header_style),
        Paragraph("Shortlisting remark", header_style),
    ]]
    progressed_states = {"shortlisted", "interview", "offered", "hired"}
    for application in rows:
        student = application.student
        evidence = application_out(application)
        score = application.ai_match_score
        status_value = application.status.value if hasattr(application.status, "value") else str(application.status)
        if status_value in progressed_states:
            remark = "Shortlisted / progressed"
        elif status_value in {"rejected", "withdrawn"}:
            remark = "Not shortlisted / not selected"
        elif score is not None and score >= match_threshold:
            remark = "High match - shortlist review"
        elif score is not None:
            remark = "Not shortlisted - below threshold; human review"
        else:
            remark = "Pending AI score - manual review"
        education = " / ".join(
            value for value in (
                getattr(student, "degree", None) if student else None,
                getattr(student, "branch", None) if student else None,
            ) if value
        )
        table_data.append([
            cell(student.full_name if student else None),
            cell(student.college if student else None, True),
            cell(education),
            cell(getattr(student, "graduation_year", None) if student else None),
            cell(getattr(student, "cgpa", None) if student else None),
            cell(f"{float(score):.1f}/100" if score is not None else "Not scored"),
            cell(", ".join(evidence.matched_skills or []) or "None evidenced"),
            cell(", ".join(evidence.skills_not_listed or []) or "No listed gaps"),
            cell(status_value.replace("_", " ")),
            cell(remark),
        ])

    table = LongTable(
        table_data,
        colWidths=[27*mm, 38*mm, 34*mm, 12*mm, 13*mm, 16*mm, 38*mm, 34*mm, 22*mm, 37*mm],
        repeatRows=1, splitByRow=1, hAlign="LEFT",
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17345c")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d5dce6")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f7fb")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    generated_at = datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC")
    story = [
        Paragraph("PlaceAI | " + escape(title), title_style),
        Paragraph(escape(job.title) + " · " + escape(profile.company_name or "Recruiter"), meta_style),
        Paragraph(f"{candidate_count} candidates · {escape(bucket_note)} · Generated {generated_at}", meta_style),
        Spacer(1, 5),
        table,
        Spacer(1, 7),
        Paragraph(
            "Match buckets organize applications for recruiter efficiency. A high score prompts human shortlist review, not automatic selection. "
            "A lower score or missing resume evidence is not proof that a candidate lacks a skill. Record final hiring decisions through authorized human review.",
            meta_style,
        ),
    ]
    doc.build(story)
    pdf_bytes = output.getvalue()
    if not pdf_bytes.startswith(b"%PDF-"):
        raise HTTPException(status_code=500, detail="Could not generate the applicant register PDF")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="placeai-{bucket}-applicants.pdf"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Length": str(len(pdf_bytes)),
        },
    )


@router.get("/{job_id}/applicants", response_model=List[ApplicationOut])
def list_applicants(
    job_id: str,
    response: Response,
    status_filter: Optional[str] = Query(None, max_length=24),
    offset: int = Query(0, ge=0, le=100000),
    limit: int = Query(100, ge=1, le=100),
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    """Return a bounded, recruiter-owned page of applications.

    The list response remains an array for existing callers. Pagination metadata is
    exposed through headers so clients can fetch subsequent pages without loading an
    entire job's applicant relationship into application memory.
    """
    profile = _profile(current_user, db)
    _require_verified(profile)
    job = db.query(Job).filter(Job.id == job_id, Job.recruiter_id == profile.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found or access denied")

    selected_status = None
    if status_filter:
        try:
            selected_status = ApplicationStatus(status_filter)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Invalid application status filter") from exc

    query = db.query(Application).filter(Application.job_id == job.id)
    if job.partnership_hiring:
        query = query.filter(approved_shortlist_member())
    if selected_status is not None:
        query = query.filter(Application.status == selected_status)
    total = query.count()
    rows = (
        query.options(
            joinedload(Application.job).joinedload(Job.recruiter),
            joinedload(Application.student).joinedload(StudentProfile.resume),
        )
        .order_by(
            func.coalesce(Application.ai_match_score, 0.0).desc(),
            Application.applied_at.desc(),
            Application.id.asc(),
        )
        .offset(offset)
        .limit(limit)
        .all()
    )
    response.headers["X-Total-Count"] = str(total)
    response.headers["X-Has-More"] = str(offset + len(rows) < total).lower()
    response.headers["X-Page-Size"] = str(limit)
    return [application_out(application) for application in rows]


@router.patch("/{job_id}/applicants/{application_id}/status", response_model=ApplicationOut)
def update_application_status(job_id: str, application_id: str, data: ApplicationStatusUpdate, current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    profile = _profile(current_user, db)
    _require_verified(profile)
    job = db.query(Job).filter(Job.id == job_id, Job.recruiter_id == profile.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found or access denied")
    application = db.query(Application).filter(Application.id == application_id, Application.job_id == job_id).first()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    require_shortlist_membership(db, job, [application.id])
    application.status = ApplicationStatus(data.status.value)
    stage_map = {"applied": "registration", "shortlisted": "eligibility-screening", "interview": "technical-round-1", "offered": "offer", "hired": "joined", "rejected": "rejected", "withdrawn": "withdrawn"}
    application.pipeline_stage_key = stage_map.get(data.status.value, application.pipeline_stage_key)
    if data.status.value == "rejected":
        reason = (data.recruiter_notes or "").strip()
        if not reason:
            raise HTTPException(status_code=422, detail="A decision reason is required when marking a candidate not selected")
        application.recruiter_notes = reason
    elif data.recruiter_notes is not None:
        application.recruiter_notes = data.recruiter_notes.strip()
    if application.student and application.student.user_id:
        create_notification(db, application.student.user_id, "Application status updated", f"Your {job.title} application is now {data.status.value.replace('_',' ')}.", organization_id=application.student.organization_id, category="application", priority="high" if data.status.value in {"interview","offered","hired"} else "normal", link="applications")
    if job.target_organization_id:
        record_audit(db, current_user, "recruiter.application.status_changed", organization_id=job.target_organization_id, entity_type="application", entity_id=application.id, metadata={"job_id": job.id, "status": application.status.value})
    db.commit()
    db.refresh(application)
    return application_out(application)
