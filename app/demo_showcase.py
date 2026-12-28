"""Explicitly seed a clearly synthetic 100-candidate hiring showcase.

This is never run on application startup. It requires both an explicit CLI confirmation
and PLACEAI_ALLOW_DEMO_SEED=1. All identities use the reserved .test domain, student
accounts are inactive, and every generated PDF is watermarked as synthetic demo data.

Example:
  PLACEAI_ALLOW_DEMO_SEED=1 PLACEAI_DEMO_RECRUITER_PASSWORD='...' \
    python -m scripts.seed_hiring_showcase --execute --confirm-demo-only \
    --create-demo-workspace

To seed into an already provisioned demo recruiter/campus, omit
--create-demo-workspace and provide their demo email / demo organization slug.
"""

from __future__ import annotations

import argparse
import os
import secrets
import re
import sys
import uuid
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas as pdf_canvas
from sqlalchemy.orm import Session

from app.config import get_settings
from app.login_email import SHOWCASE_RECRUITER_EMAIL
from app.database import SessionLocal
from app.models import (
    Application,
    ApplicationStatus,
    ApprovalStatus,
    Job,
    Organization,
    OrganizationType,
    RecruiterProfile,
    RefreshSession,
    Resume,
    StudentProfile,
    User,
    UserRole,
)
from app.storage import save_file
from app.utils import get_hashed_password


CANDIDATE_COUNT = 100
JOB_TITLE = "DEMO SHOWCASE - Graduate Software Engineer"
REQUIRED_SKILLS = [
    "Python",
    "SQL",
    "REST APIs",
    "Docker",
    "PostgreSQL",
    "Git",
    "JavaScript",
    "React",
]
DEMO_SCORE_PREFIX = "DEMO ONLY:"
EMPLOYER_SLUG = "placeai-demo-employer"
EMPLOYER_NAME = "Example Technologies (DEMO)"
CAMPUS_NAME = "PlaceAI Demo Campus"

SKILL_PROFILES = [
    ["Python", "SQL", "REST APIs", "Docker", "PostgreSQL", "Git", "FastAPI", "JavaScript", "React"],
    ["Python", "SQL", "REST APIs", "Docker", "PostgreSQL", "Git", "FastAPI"],
    ["JavaScript", "React", "REST APIs", "SQL", "Git", "Node.js", "Docker"],
    ["Python", "SQL", "Docker", "PostgreSQL", "Git", "AWS", "Linux"],
    ["Java", "Spring Boot", "SQL", "REST APIs", "Git", "Docker", "PostgreSQL"],
    ["Python", "Pandas", "NumPy", "SQL", "scikit-learn", "Git", "FastAPI"],
    ["JavaScript", "React", "Node.js", "SQL", "Git", "Docker", "REST APIs"],
    ["Go", "Docker", "PostgreSQL", "REST APIs", "Git", "AWS", "Linux"],
    ["Python", "SQL", "JavaScript", "REST APIs", "Git", "Docker", "React", "PostgreSQL"],
    ["Python", "Git", "Linux", "Docker"],
]

PROJECT_TEMPLATES = [
    {
        "title": "Campus Hiring Workflow API",
        "description": "Designed REST endpoints for applications and recruiter review using FastAPI and PostgreSQL. Added input validation, role-based access checks and automated tests.",
        "technologies": ["Python", "FastAPI", "REST APIs", "PostgreSQL", "Docker"],
        "impact": "Documented API test coverage and repeatable local deployment.",
    },
    {
        "title": "Retail Analytics Pipeline",
        "description": "Built a batch data pipeline to clean transaction records, load SQL tables and expose summary metrics for a dashboard.",
        "technologies": ["Python", "SQL", "Pandas", "PostgreSQL", "Git"],
        "impact": "Processed a synthetic 25,000-row dataset for a portfolio demonstration.",
    },
    {
        "title": "Inventory Management Dashboard",
        "description": "Created a responsive dashboard with authenticated API calls, reusable React components and server-side data validation.",
        "technologies": ["JavaScript", "React", "REST APIs", "SQL", "Git"],
        "impact": "Added searchable tables and clear empty/error states.",
    },
    {
        "title": "Containerized Service Monitor",
        "description": "Packaged a small service and its database in Docker Compose, then documented health checks and recovery steps.",
        "technologies": ["Docker", "PostgreSQL", "Linux", "Git"],
        "impact": "Made the demo environment reproducible from a single compose command.",
    },
    {
        "title": "Student Performance Explorer",
        "description": "Prepared and analyzed academic-style sample data, then exposed queryable summaries through a small REST service.",
        "technologies": ["Python", "SQL", "Pandas", "FastAPI"],
        "impact": "Compared cohort-level trends using a repeatable analysis notebook.",
    },
]

BRANCHES = ["Computer Science", "Information Technology", "Data Science", "Electronics", "Computer Engineering"]
DEGREES = ["B.Tech", "B.E."]
CERTIFICATIONS = [
    "AWS Cloud Practitioner - learning pathway (demo)",
    "SQL Fundamentals - course completion (demo)",
    "Python Programming - course completion (demo)",
    "Git and GitHub Basics - course completion (demo)",
]


def build_demo_candidate(number: int) -> dict[str, Any]:
    """Return a deterministic synthetic candidate profile with job-relevant evidence."""
    if not 1 <= number <= CANDIDATE_COUNT:
        raise ValueError("Candidate number must be from 1 to 100.")

    skills = list(SKILL_PROFILES[(number - 1) % len(SKILL_PROFILES)])
    if number % 7 == 0:
        skills = skills[:-1]
    if number % 11 == 0 and "Python" in skills:
        skills.remove("Python")
    if number % 13 == 0:
        skills.extend(["Communication", "Problem solving"])

    project_count = 1 if number % 4 == 0 else 2
    first_project = PROJECT_TEMPLATES[(number - 1) % len(PROJECT_TEMPLATES)]
    second_project = PROJECT_TEMPLATES[(number + 1) % len(PROJECT_TEMPLATES)]
    projects = [dict(first_project)]
    if project_count == 2:
        projects.append(dict(second_project))

    experience = []
    if number % 3 != 0:
        experience.append(
            {
                "company": "Demo Labs (synthetic)",
                "role": "Software Engineering Intern",
                "duration": "8 weeks (demo scenario)",
                "description": (
                    "Contributed to a supervised portfolio exercise involving API testing, "
                    "SQL queries, code review and documentation."
                ),
            }
        )
    elif number % 5 == 0:
        experience.append(
            {
                "company": "Demo Data Studio (synthetic)",
                "role": "Data Engineering Trainee",
                "duration": "6 weeks (demo scenario)",
                "description": "Prepared sample datasets, checked data quality and wrote repeatable SQL transformations.",
            }
        )

    achievements = []
    if number % 4 != 0:
        achievements.append(
            "Completed a portfolio pipeline over a synthetic 25,000-row dataset and documented validation checks."
        )
    if number % 6 == 0:
        achievements.append(
            "Reduced repeated manual test steps by approximately 30% in a classroom project; illustrative demo metric."
        )

    certifications = [CERTIFICATIONS[(number - 1) % len(CERTIFICATIONS)]] if number % 3 != 0 else []
    branch = BRANCHES[(number - 1) % len(BRANCHES)]
    cgpa = round(6.2 + ((number * 17) % 34) / 10, 2)

    return {
        "number": number,
        "name": f"Demo Candidate {number:03d}",
        "email": f"demo-candidate-{number:03d}@placeai.test",
        "username": f"demo-candidate-{number:03d}",
        "degree": DEGREES[(number - 1) % len(DEGREES)],
        "branch": branch,
        "graduation_year": 2027,
        "cgpa": min(cgpa, 9.6),
        "skills": sorted(set(skills), key=str.casefold),
        "projects": projects,
        "experience": experience,
        "achievements": achievements,
        "certifications": certifications,
        "education": [
            {
                "institution": CAMPUS_NAME,
                "degree": DEGREES[(number - 1) % len(DEGREES)],
                "field": branch,
                "year": "2027",
                "cgpa_or_percentage": f"{min(cgpa, 9.6):.2f}/10",
            }
        ],
        "summary": (
            "SYNTHETIC DEMO PROFILE. Illustrative graduate profile for demonstrating "
            "resume parsing, job-specific evidence matching and recruiter review."
        ),
    }


def calculate_demo_score(candidate: dict[str, Any]) -> tuple[float, dict[str, float]]:
    """Calculate an illustrative score using the same category weights as the AI rubric.

    These values are deliberately marked as demo-only. They are not AI output, verified
    competency, or a hiring recommendation. Recruiters can run live AI screening later.
    """
    skill_set = {str(skill).casefold() for skill in candidate["skills"]}
    skill_score = 100 * sum(skill.casefold() in skill_set for skill in REQUIRED_SKILLS) / len(REQUIRED_SKILLS)

    project_terms = " ".join(
        " ".join(
            [
                project.get("title", ""),
                project.get("description", ""),
                project.get("impact", ""),
                " ".join(project.get("technologies", [])),
            ]
        )
        for project in candidate["projects"]
    ).casefold()
    project_matches = sum(skill.casefold() in project_terms for skill in REQUIRED_SKILLS)
    project_score = min(100.0, 35.0 + 18.0 * len(candidate["projects"]) + 5.0 * project_matches)

    experience_score = 42.0 if not candidate["experience"] else 82.0
    if len(candidate["experience"]) > 1:
        experience_score = 94.0

    achievement_score = min(100.0, 48.0 + 26.0 * len(candidate["achievements"]))
    education_score = 72.0
    if candidate["branch"] in {"Computer Science", "Information Technology", "Data Science", "Computer Engineering"}:
        education_score += 18.0
    if candidate["certifications"]:
        education_score += 10.0
    education_score = min(100.0, education_score)

    breakdown = {
        "required_skill_evidence": round(skill_score, 1),
        "project_depth_and_relevance": round(project_score, 1),
        "experience_and_responsibilities": round(experience_score, 1),
        "measurable_achievements": round(achievement_score, 1),
        "education_and_certifications": round(education_score, 1),
    }
    score = (
        0.30 * skill_score
        + 0.25 * project_score
        + 0.20 * experience_score
        + 0.15 * achievement_score
        + 0.10 * education_score
    )
    return round(max(0.0, min(100.0, score)), 1), breakdown


def demo_outcome_for_rank(rank: int) -> tuple[ApplicationStatus, str, str | None]:
    """Return a deterministic showcase funnel outcome for a 100-candidate cohort."""
    if rank <= 5:
        return ApplicationStatus.hired, "joined", None
    if rank <= 13:
        return ApplicationStatus.offered, "offer", None
    if rank <= 25:
        return ApplicationStatus.interview, "technical-round-1", None
    if rank <= 40:
        return ApplicationStatus.shortlisted, "shortlisted", None
    return ApplicationStatus.rejected, "not-selected", (
        "DEMO ONLY: This synthetic scenario did not show enough evidence for all "
        "role requirements. Review the candidate's missing role skills and project "
        "evidence; missing resume evidence does not prove the candidate lacks a skill."
    )


def _draw_wrapped(
    drawing: pdf_canvas.Canvas,
    text: str,
    x: float,
    y: float,
    max_width: float,
    *,
    font: str = "Helvetica",
    size: float = 8.5,
    leading: float = 11,
) -> float:
    drawing.setFont(font, size)
    words = str(text).split()
    line = ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if line and stringWidth(candidate, font, size) > max_width:
            drawing.drawString(x, y, line)
            y -= leading
            line = word
        else:
            line = candidate
    if line:
        drawing.drawString(x, y, line)
        y -= leading
    return y


def build_demo_resume_pdf(candidate: dict[str, Any]) -> bytes:
    """Render an individual, realistic-looking but unmistakably synthetic PDF resume."""
    output = BytesIO()
    drawing = pdf_canvas.Canvas(output, pagesize=A4, pageCompression=0)
    drawing.setTitle(f"Synthetic Demo Resume - {candidate['name']}")
    drawing.setAuthor("PlaceAI Demo Data Generator")
    page_width, page_height = A4

    drawing.saveState()
    drawing.translate(page_width / 2, page_height / 2)
    drawing.rotate(32)
    drawing.setFillColor(HexColor("#e7eaf0"))
    drawing.setFont("Helvetica-Bold", 25)
    drawing.drawCentredString(0, 0, "SYNTHETIC DEMO - NOT A REAL PERSON")
    drawing.restoreState()

    left = 48
    width = page_width - 96
    y = page_height - 52
    drawing.setFillColor(HexColor("#162b46"))
    drawing.setFont("Helvetica-Bold", 17)
    drawing.drawString(left, y, candidate["name"])
    y -= 17
    drawing.setFillColor(HexColor("#40536b"))
    drawing.setFont("Helvetica", 9)
    drawing.drawString(left, y, "GRADUATE SOFTWARE ENGINEER | SYNTHETIC SHOWCASE PROFILE")
    y -= 14
    drawing.drawString(left, y, f"{candidate['email']} | {CAMPUS_NAME} | Graduation: 2027")
    y -= 21

    def heading(label: str) -> None:
        nonlocal y
        drawing.setFillColor(HexColor("#162b46"))
        drawing.setFont("Helvetica-Bold", 10)
        drawing.drawString(left, y, label.upper())
        y -= 6
        drawing.setStrokeColor(HexColor("#bdc8d6"))
        drawing.line(left, y, left + width, y)
        y -= 11

    drawing.setFillColor(HexColor("#28384b"))
    y = _draw_wrapped(drawing, candidate["summary"], left, y, width, size=8.5)
    y -= 4

    heading("Skills")
    y = _draw_wrapped(drawing, ", ".join(candidate["skills"]), left, y, width, size=8.5)
    y -= 4

    heading("Projects")
    for project in candidate["projects"]:
        drawing.setFillColor(HexColor("#24364b"))
        y = _draw_wrapped(drawing, project["title"], left, y, width, font="Helvetica-Bold", size=8.7)
        y = _draw_wrapped(drawing, project["description"], left + 8, y, width - 8, size=8)
        y = _draw_wrapped(
            drawing,
            "Tools: " + ", ".join(project["technologies"]) + ". " + project["impact"],
            left + 8,
            y,
            width - 8,
            size=7.7,
        )
        y -= 3

    heading("Experience")
    if candidate["experience"]:
        for row in candidate["experience"]:
            y = _draw_wrapped(
                drawing,
                f"{row['role']} - {row['company']} ({row['duration']})",
                left,
                y,
                width,
                font="Helvetica-Bold",
                size=8.5,
            )
            y = _draw_wrapped(drawing, row["description"], left + 8, y, width - 8, size=8)
    else:
        y = _draw_wrapped(drawing, "No formal internship listed; projects are shown as portfolio evidence.", left, y, width, size=8)

    y -= 3
    heading("Education")
    education = candidate["education"][0]
    y = _draw_wrapped(
        drawing,
        f"{education['degree']} - {education['field']} | {CAMPUS_NAME} | {education['cgpa_or_percentage']} | 2027",
        left,
        y,
        width,
        size=8.5,
    )

    if candidate["achievements"]:
        y -= 3
        heading("Achievements")
        for item in candidate["achievements"]:
            y = _draw_wrapped(drawing, "- " + item, left, y, width, size=8)

    if candidate["certifications"]:
        y -= 3
        heading("Certifications")
        y = _draw_wrapped(drawing, ", ".join(candidate["certifications"]), left, y, width, size=8)

    drawing.setFillColor(HexColor("#a32626"))
    drawing.setFont("Helvetica-Bold", 7.5)
    drawing.drawString(left, 27, "DEMO DATA ONLY - FICTIONAL PROFILE - DO NOT CONTACT OR TREAT AS A REAL APPLICANT")
    drawing.showPage()
    drawing.save()
    return output.getvalue()


def _ensure_demo_organization(
    db: Session,
    *,
    slug: str,
    name: str,
    kind: OrganizationType,
    create: bool,
) -> Organization:
    organization = db.query(Organization).filter(Organization.slug == slug).first()
    if organization:
        existing_kind = organization.organization_type
        if existing_kind != kind or "demo" not in organization.name.casefold():
            raise RuntimeError(f"Refusing to use non-demo organization: {slug}")
        return organization
    if not create:
        raise RuntimeError(
            f"Demo organization '{slug}' does not exist. Re-run with --create-demo-workspace."
        )
    organization = Organization(
        name=name,
        slug=slug,
        organization_type=kind,
        country="India",
        is_active=True,
    )
    db.add(organization)
    db.flush()
    return organization


def _ensure_demo_recruiter(
    db: Session,
    *,
    email: str,
    employer: Organization,
    create: bool,
    execute: bool,
    recruiter_password: str | None = None,
) -> tuple[User, RecruiterProfile]:
    email = email.strip().lower()
    if not email.endswith(".test") or not re.search(r"(demo|showcase)", email):
        raise RuntimeError("The demo recruiter email must contain 'demo' or 'showcase' and end in .test.")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        if not create:
            raise RuntimeError(
                f"Demo recruiter '{email}' does not exist. Re-run with --create-demo-workspace."
            )
        password = recruiter_password or os.getenv("PLACEAI_DEMO_RECRUITER_PASSWORD", "")
        if execute and len(password) < 14:
            raise RuntimeError(
                "Set PLACEAI_DEMO_RECRUITER_PASSWORD to a strong password (14+ characters) "
                "before creating the demo recruiter."
            )
        password_hash = (
            get_hashed_password(password, check_breach=False)
            if execute
            else "dry-run-password-hash-not-committed"
        )
        username = "showcase-recruiter"
        if db.query(User).filter(User.username == username).first():
            username = "showcase-recruiter-" + uuid.uuid4().hex[:8]
        user = User(
            email=email,
            username=username,
            hashed_password=password_hash,
            role=UserRole.recruiter,
            organization_id=employer.id,
            is_active=True,
            email_verified=True,
            must_change_password=False,
        )
        db.add(user)
        db.flush()
    elif user.role != UserRole.recruiter or user.organization_id != employer.id:
        raise RuntimeError("The supplied demo recruiter is not scoped to the demo employer organization.")
    elif recruiter_password:
        if len(recruiter_password) < 14:
            raise RuntimeError("The demo recruiter password must contain at least 14 characters.")
        user.hashed_password = get_hashed_password(recruiter_password, check_breach=False)
        user.must_change_password = False
        user.auth_version = int(user.auth_version or 1) + 1
        db.query(RefreshSession).filter(
            RefreshSession.user_id == user.id,
            RefreshSession.revoked_at.is_(None),
        ).update(
            {RefreshSession.revoked_at: datetime.now(timezone.utc).replace(tzinfo=None)},
            synchronize_session=False,
        )

    recruiter = db.query(RecruiterProfile).filter(RecruiterProfile.user_id == user.id).first()
    if not recruiter:
        if not create:
            raise RuntimeError("The demo recruiter profile does not exist; use --create-demo-workspace.")
        recruiter = RecruiterProfile(
            user_id=user.id,
            full_name="PlaceAI Demo Recruiter",
            company_name=EMPLOYER_NAME,
            company_website="https://example.test",
            industry="Software / Technology (demo)",
            designation="Showcase Recruiter",
            is_verified=True,
            company_verification_status="demo",
            company_verification_confidence=100,
        )
        db.add(recruiter)
        db.flush()
    if "demo" not in (recruiter.company_name or "").casefold() or not recruiter.is_verified:
        raise RuntimeError("The recruiter profile must be a verified demo company. Refusing a live company account.")
    return user, recruiter


def _get_or_create_job(db: Session, recruiter: RecruiterProfile, campus: Organization) -> Job:
    job = (
        db.query(Job)
        .filter(Job.recruiter_id == recruiter.id, Job.title == JOB_TITLE)
        .first()
    )
    if job:
        if (
            "demo" not in job.title.casefold()
            or "demo only" not in job.description.casefold()
            or job.visibility != "campus"
            or job.target_organization_id != campus.id
        ):
            raise RuntimeError("The existing showcase job is not safely scoped to the demo campus.")
        return job

    job = Job(
        recruiter_id=recruiter.id,
        title=JOB_TITLE,
        description=(
            "DEMO ONLY: A synthetic graduate software engineer vacancy for demonstrating "
            "PlaceAI's job-specific resume matching and recruiter review workflow. "
            "Illustrative requirements: build Python services, SQL data workflows, REST APIs, "
            "containerized applications and modern JavaScript / React interfaces. "
            "All applicants and outcomes in this showcase are fictional."
        ),
        location="India (demo)",
        job_type="Full-time",
        salary_range="Illustrative demo range only",
        experience_required="Graduate / entry level",
        is_active=True,
        approval_status=ApprovalStatus.approved,
        visibility="campus",
        target_organization_id=campus.id,
        deadline=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=30),
    )
    job.required_skills = list(REQUIRED_SKILLS)
    job.preferred_roles = ["Graduate Software Engineer", "Backend Developer", "Full Stack Developer"]
    db.add(job)
    db.flush()
    return job


def seed_showcase(
    db: Session,
    *,
    recruiter_email: str,
    organization_slug: str,
    create_workspace: bool,
    execute: bool,
    recruiter_password: str | None = None,
    start_number: int = 1,
    batch_size: int = CANDIDATE_COUNT,
) -> dict[str, int | str]:
    if not 1 <= start_number <= CANDIDATE_COUNT:
        raise ValueError("Demo batch start must be between 1 and 100.")
    if not 1 <= batch_size <= CANDIDATE_COUNT:
        raise ValueError("Demo batch size must be between 1 and 100.")
    end_number = min(CANDIDATE_COUNT, start_number + batch_size - 1)
    settings = get_settings()
    campus = _ensure_demo_organization(
        db,
        slug=organization_slug,
        name=CAMPUS_NAME,
        kind=OrganizationType.institution,
        create=create_workspace,
    )
    employer = _ensure_demo_organization(
        db,
        slug=EMPLOYER_SLUG,
        name=EMPLOYER_NAME,
        kind=OrganizationType.employer,
        create=create_workspace,
    )
    _user, recruiter = _ensure_demo_recruiter(
        db,
        email=recruiter_email,
        employer=employer,
        create=create_workspace,
        execute=execute,
        recruiter_password=recruiter_password,
    )
    job = _get_or_create_job(db, recruiter, campus)

    candidates = [build_demo_candidate(number) for number in range(1, CANDIDATE_COUNT + 1)]
    scored = [(candidate, *calculate_demo_score(candidate)) for candidate in candidates]
    scored.sort(key=lambda row: (-row[1], row[0]["number"]))

    existing_count = 0
    created_count = 0
    updated_count = 0
    dummy_hash = None
    if execute:
        dummy_hash = get_hashed_password(secrets.token_urlsafe(40), check_breach=False)

    selected_batch = scored[start_number - 1:end_number]
    for rank, (candidate, score, breakdown) in enumerate(selected_batch, start=start_number):
        user = db.query(User).filter(User.email == candidate["email"]).first()
        if user:
            if user.role != UserRole.student or user.is_active:
                raise RuntimeError(f"Refusing to reuse non-demo or active account: {candidate['email']}")
            student = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
            if not student or student.organization_id != campus.id or not (student.full_name or "").startswith("Demo Candidate "):
                raise RuntimeError(f"Refusing to overwrite a non-demo student profile: {candidate['email']}")
            existing_count += 1
        else:
            if not execute:
                created_count += 1
                continue
            user = User(
                email=candidate["email"],
                username=candidate["username"],
                hashed_password=dummy_hash,
                role=UserRole.student,
                organization_id=campus.id,
                is_active=False,
                email_verified=False,
                must_change_password=True,
            )
            db.add(user)
            db.flush()
            student = StudentProfile(
                user_id=user.id,
                organization_id=campus.id,
                full_name=candidate["name"],
                college=campus.name,
                degree=candidate["degree"],
                branch=candidate["branch"],
                graduation_year=candidate["graduation_year"],
                cgpa=candidate["cgpa"],
                placement_opt_in=True,
                is_verified=False,
                target_role="Graduate Software Engineer",
            )
            student.skills = candidate["skills"]
            student.certifications = candidate["certifications"]
            db.add(student)
            db.flush()
            created_count += 1

        if not execute:
            continue

        student.full_name = candidate["name"]
        student.college = campus.name
        student.degree = candidate["degree"]
        student.branch = candidate["branch"]
        student.graduation_year = candidate["graduation_year"]
        student.cgpa = candidate["cgpa"]
        student.skills = candidate["skills"]
        student.certifications = candidate["certifications"]
        student.placement_opt_in = True
        student.is_verified = False
        student.target_role = "Graduate Software Engineer"

        resume = db.query(Resume).filter(Resume.student_id == student.id).first()
        filename = f"demo-candidate-{candidate['number']:03d}-resume.pdf"
        if resume:
            if not resume.original_filename.startswith("demo-candidate-"):
                raise RuntimeError(f"Refusing to replace a non-demo resume for {candidate['email']}")
        else:
            pdf_bytes = build_demo_resume_pdf(candidate)
            reference = save_file(
                db,
                category="resume",
                original_filename=filename,
                mime_type="application/pdf",
                data=pdf_bytes,
                local_path=Path(settings.upload_dir) / f"demo-{student.id}-{uuid.uuid4().hex}.pdf",
            )
            resume = Resume(
                student_id=student.id,
                original_filename=filename,
                filepath=reference,
                is_parsed=True,
            )
            db.add(resume)
            db.flush()
        resume.ai_parsed_data = {
            "skills": candidate["skills"],
            "experience": candidate["experience"],
            "education": candidate["education"],
            "certifications": candidate["certifications"],
            "projects": candidate["projects"],
            "achievements": candidate["achievements"],
            "languages": ["English"],
            "summary": candidate["summary"],
        }
        resume.is_parsed = True

        application = (
            db.query(Application)
            .filter(Application.student_id == student.id, Application.job_id == job.id)
            .first()
        )
        status, stage, decision = demo_outcome_for_rank(rank)
        matched = [skill for skill in REQUIRED_SKILLS if skill.casefold() in {x.casefold() for x in candidate["skills"]}]
        missing = [skill for skill in REQUIRED_SKILLS if skill not in matched]
        reason = (
            f"{DEMO_SCORE_PREFIX} Illustrative weighted profile-fit score. "
            f"Skills {breakdown['required_skill_evidence']:.0f}/100; "
            f"projects {breakdown['project_depth_and_relevance']:.0f}/100; "
            f"experience {breakdown['experience_and_responsibilities']:.0f}/100; "
            f"achievements {breakdown['measurable_achievements']:.0f}/100; "
            f"education / certifications {breakdown['education_and_certifications']:.0f}/100. "
            "Synthetic resume content only; run live AI screening to replace this illustrative score."
        )
        if decision and missing:
            decision = (
                f"{DEMO_SCORE_PREFIX} Illustrative demo outcome only. "
                f"Required skills not evidenced in the synthetic profile: {', '.join(missing)}. "
                "This is missing resume evidence, not proof the candidate lacks those skills."
            )
        elif decision:
            decision = (
                f"{DEMO_SCORE_PREFIX} Illustrative demo outcome only. "
                "Project and experience evidence in this synthetic resume was less aligned with "
                "the showcase role than the profiles moved to the next stage."
            )

        if application and not (application.ai_match_reasoning or "").startswith(DEMO_SCORE_PREFIX):
            raise RuntimeError("Refusing to overwrite an application that is not marked as demo data.")
        if not application:
            application = Application(student_id=student.id, job_id=job.id)
            db.add(application)
        application.status = status
        application.pipeline_stage_key = stage
        application.ai_match_score = score
        application.ai_match_reasoning = reason
        application.recruiter_notes = decision
        application.applied_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=(candidate["number"] % 21))
        updated_count += 1

    result = {
        "job_id": job.id,
        "total_candidates": CANDIDATE_COUNT,
        "already_existing": existing_count,
        "new_candidates": created_count,
        "applications_created_or_updated": updated_count,
        "batch_start": start_number,
        "batch_end": end_number,
        "batch_size": len(selected_batch),
        "is_complete": end_number >= CANDIDATE_COUNT,
    }
    if execute:
        db.commit()
    else:
        db.rollback()
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a 100-student synthetic PlaceAI hiring showcase.")
    parser.add_argument("--recruiter-email", default=SHOWCASE_RECRUITER_EMAIL)
    parser.add_argument("--organization-slug", default="placeai-demo-campus")
    parser.add_argument("--create-demo-workspace", action="store_true")
    parser.add_argument("--execute", action="store_true", help="Commit the demo records. Without this, run a dry preview.")
    parser.add_argument("--confirm-demo-only", action="store_true", help="Required acknowledgement for writes.")
    args = parser.parse_args()

    if args.execute:
        if not args.confirm_demo_only:
            parser.error("--confirm-demo-only is required with --execute.")
        if os.getenv("PLACEAI_ALLOW_DEMO_SEED") != "1":
            parser.error("Set PLACEAI_ALLOW_DEMO_SEED=1 to enable demo-only writes.")
        if not args.recruiter_email.strip().lower().endswith(".test"):
            parser.error("The demo recruiter must use a reserved .test email address.")

    db: Session = SessionLocal()
    try:
        result = seed_showcase(
            db,
            recruiter_email=args.recruiter_email,
            organization_slug=args.organization_slug,
            create_workspace=args.create_demo_workspace,
            execute=args.execute,
        )
    except Exception as exc:
        db.rollback()
        print(f"Showcase seed failed safely: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()

    mode = "COMMITTED" if args.execute else "DRY RUN - no database changes saved"
    print(f"{mode}: {result}")
    print("All identities, resumes, scores and outcomes are synthetic demo data.")
    print("Do not present this dataset as genuine student applicants, hiring decisions or placement results.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
