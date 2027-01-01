"""Temporary preview fixture: never enabled in production or on PostgreSQL."""
import os
from sqlalchemy.orm import Session
from app.models import AccountProtection, StudentProfile, User, UserRole

EMAIL = "labs-preview-20261204@example.com"
USERNAME = "labs-preview-20261204"
USER_ID = "5ca6b421-3f0e-49f0-9e65-1d01cc4ad778"


def configured(settings, engine):
    digest = os.getenv("PLACEAI_PREVIEW_STUDENT_HASH", "")
    return bool(
        settings.running_on_vercel and settings.environment == "test"
        and os.getenv("VERCEL_ENV") == "preview"
        and os.getenv("VERCEL_GIT_COMMIT_REF") == "feat/coding-lab-foundation-20261204"
        and settings.database_url.startswith("sqlite:")
        and engine.dialect.name == "sqlite" and settings.auto_create_schema
        and digest.startswith("$argon2id$") and len(digest) < 500
    )


def seed_preview_student(settings, engine):
    if _role_review_configured(settings, engine):
        _seed_role_review(engine)
        return
    if not configured(settings, engine):
        return
    digest = os.environ["PLACEAI_PREVIEW_STUDENT_HASH"]
    with Session(engine) as db:
        existing = db.query(User).filter_by(email=EMAIL).first()
        if existing:
            # Never overwrite an account or its authentication state.
            return
        user = User(id=USER_ID, email=EMAIL, username=USERNAME, hashed_password=digest,
                    role=UserRole.student, is_active=True, email_verified=True,
                    workspace_guide_pending=False)
        db.add(user)
        db.flush()
        db.add_all([AccountProtection(user_id=user.id, verification_required=False),
                    StudentProfile(user_id=user.id, full_name="Labs Preview Student")])
        db.commit()


def preview_student_ready(settings, engine):
    if _role_review_configured(settings, engine):
        with Session(engine) as db:
            return all(db.get(User, identifier) is not None for identifier in ("review-student", "review-recruiter"))
    if not configured(settings, engine):
        return None
    with Session(engine) as db:
        user = db.get(User, USER_ID)
        return bool(user and user.email == EMAIL and user.role == UserRole.student
                    and user.is_active and user.email_verified
                    and user.hashed_password == os.environ["PLACEAI_PREVIEW_STUDENT_HASH"]
                    and db.get(AccountProtection, USER_ID)
                    and db.query(StudentProfile).filter_by(user_id=USER_ID).first())


def _role_review_configured(settings, engine):
    return bool(
        settings.running_on_vercel
        and settings.environment == "test"
        and os.getenv("VERCEL_ENV") == "preview"
        and os.getenv("VERCEL_GIT_COMMIT_REF") == "demo/partnership-role-review"
        and settings.database_url == "sqlite:////tmp/placeai-partnership-role-review.db"
        and engine.dialect.name == "sqlite"
        and settings.auto_create_schema
        and not settings.processing_queue_enabled
        and not settings.hiring_report_email_enabled
        and all(
            value.startswith("$argon2id$") and len(value) < 500
            for value in (
                os.getenv("PLACEAI_ROLE_REVIEW_STUDENT_HASH", ""),
                os.getenv("PLACEAI_ROLE_REVIEW_RECRUITER_HASH", ""),
            )
        )
    )


def _seed_role_review(engine):
    """Create a fictional, read-through hiring example in preview SQLite."""
    import json
    from datetime import date

    from app.models import (
        Application, ApplicationStatus, ApprovalStatus, CandidateRankingResult,
        CandidateRankingRun, Job, Organization, OrganizationType, RecruiterProfile, utcnow,
    )
    from app.partnership_screening import ScreeningRubric, VERSION, score_resume

    with Session(engine) as db:
        if db.get(User, "review-student") or db.get(User, "review-recruiter"):
            return
        campus = Organization(id="review-campus", name="PlaceAI Demo College", slug="role-review-campus", organization_type=OrganizationType.institution, is_active=True)
        employer = Organization(id="review-employer", name="PlaceAI Demo Employer", slug="role-review-employer", organization_type=OrganizationType.employer, is_active=True)
        db.add_all([campus, employer])
        db.flush()
        for name, role, organization_id in (
            ("student", UserRole.student, campus.id),
            ("recruiter", UserRole.recruiter, employer.id),
        ):
            identifier = f"review-{name}"
            db.add(User(
                id=identifier, email=f"placeai-review-{name}@example.com", username=identifier,
                role=role, hashed_password=os.environ[f"PLACEAI_ROLE_REVIEW_{name.upper()}_HASH"],
                organization_id=organization_id, is_active=True, email_verified=False,
                workspace_guide_pending=False,
            ))
        db.flush()
        db.add_all([
            AccountProtection(user_id="review-student", verification_required=False),
            AccountProtection(user_id="review-recruiter", verification_required=False),
            StudentProfile(id="review-candidate", user_id="review-student", organization_id=campus.id,
                           full_name="Demo Student", college=campus.name, phone="0000000000", placement_opt_in=True),
            RecruiterProfile(id="review-company", user_id="review-recruiter", company_name=employer.name,
                             full_name="Demo Recruiter", is_verified=True,
                             company_verification_status="demo", agreement_reference="SYNTHETIC-REVIEW",
                             agreement_signed_on=date(2027, 1, 1)),
        ])
        db.flush()
        job = Job(id="review-role", title="Demo Partnership · Backend Intern",
                  recruiter_id="review-company", description="Fictional role for testing private reports. Build and test backend APIs.",
                  job_type="Internship", required_skills_json='["Python"]', partnership_hiring=True,
                  visibility="campus", target_organization_id=campus.id, approval_status=ApprovalStatus.approved, is_active=True)
        db.add(job)
        db.flush()
        db.add(Application(id="review-application", student_id="review-candidate",
                           job_id=job.id, status=ApplicationStatus.shortlisted, pipeline_stage_key="eligibility-screening"))
        db.flush()
        rubric = ScreeningRubric(target_count=1, skills=["Python"], projects=["REST API | REST APIs"])
        evidence = score_resume(rubric, [
            {"page": 1, "line": 1, "quote": "Projects"},
            {"page": 1, "line": 2, "quote": "Built and tested REST APIs using Python."},
        ])
        now = utcnow()
        db.add(CandidateRankingRun(
            id="review-run", job_id=job.id, recruiter_id="review-company", prompt_version=VERSION,
            status="completed", total_applicants=1, processed_applicants=1, scored_applicants=1,
            next_offset=1, completed_at=now, shortlist_approved_at=now,
            applicant_snapshot_json=json.dumps({"job_title": job.title, "rubric": rubric.model_dump(), "applicants": ["review-application"]}),
        ))
        db.flush()
        db.add(CandidateRankingResult(
            id="review-result", run_id="review-run", application_id="review-application",
            snapshot_position=0, shortlist_position=1, score=evidence["score"], reasoning=json.dumps(evidence),
        ))
        db.commit()
