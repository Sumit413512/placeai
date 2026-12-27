#!/usr/bin/env python3
"""Create an isolated, fictional PlaceAI recruiter showcase dataset.

This script deliberately refuses to run against production, Vercel, Postgres, or an
ordinary local database. It is intended only for a dedicated Render demo service with
an ephemeral SQLite database at /tmp/placeai-demo.db.
"""
from __future__ import annotations

import argparse
import os
import random
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

from argon2 import PasswordHasher
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from sqlalchemy.engine import make_url

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.storage import save_file
from app.models import (
    Application,
    ApplicationStatus,
    ApprovalStatus,
    DriveStage,
    DriveStatus,
    Job,
    Organization,
    OrganizationType,
    PlacementDrive,
    RecruiterProfile,
    Resume,
    StudentProfile,
    User,
    UserRole,
)
from app import array_readiness_models, lab_models, models, technical_practice  # noqa: F401

DEMO_RECRUITER_EMAIL = "demo.recruiter@placeai.invalid"
DEMO_RECRUITER_USERNAME = "placeai_demo_recruiter"
DEMO_COMPANY_SLUG = "placeai-demo-company"
DEMO_COLLEGE_SLUG = "placeai-demo-institute"
DEMO_JOB_TITLE = "[DEMO] Graduate Software Engineer"
DEMO_COUNT = 100
DEMO_DATABASE_PATH = Path(tempfile.gettempdir()) / "placeai-demo.db"
DEMO_UPLOAD_PATH = Path(tempfile.gettempdir()) / "placeai-demo-uploads"

FIRST_NAMES = [
    "Aarav", "Aditi", "Advait", "Ananya", "Arjun", "Diya", "Ishaan", "Kavya",
    "Krish", "Meera", "Neha", "Nikhil", "Pranav", "Riya", "Saanvi", "Samar",
    "Tanvi", "Vedant", "Vihaan", "Zoya",
]
LAST_NAMES = [
    "Sharma", "Patel", "Deshmukh", "Kulkarni", "Iyer", "Reddy", "Nair",
    "Joshi", "Mehta", "Khan", "Gupta", "Rao", "Pillai", "Jadhav", "Singh",
    "Menon", "Shah", "Verma", "Bose", "Das",
]
SKILL_POOL = [
    "Python", "Java", "JavaScript", "TypeScript", "React", "FastAPI", "Node.js",
    "SQL", "PostgreSQL", "Docker", "AWS", "Git", "REST APIs", "Linux",
    "Kafka", "Spark", "Power BI", "Pandas", "scikit-learn", "C++",
    "HTML", "CSS", "Tailwind CSS", "Redis", "pytest", "CI/CD",
]
CERTIFICATIONS = [
    "AWS Cloud Practitioner (demo)", "Python Programming Certificate (demo)",
    "SQL for Data Analysis (demo)", "Git and GitHub Foundations (demo)",
    "Cloud Fundamentals (demo)", "Applied Machine Learning (demo)",
]
PROJECTS = [
    ("Campus Hiring Insights Dashboard", "Built a dashboard to explore application trends, shortlist rates and role-fit evidence using a synthetic dataset."),
    ("Retail Demand Forecasting", "Created a forecasting prototype and compared baseline models; documented evaluation metrics and limitations."),
    ("Secure Task Management API", "Implemented authenticated REST endpoints, validation, relational persistence and automated tests."),
    ("Streaming Event Monitor", "Processed simulated event streams and created operational metrics for latency and throughput."),
    ("Cloud Deployment Lab", "Containerised a sample web service and documented CI checks, deployment steps and rollback considerations."),
    ("Student Performance Explorer", "Prepared a tabular dataset, performed exploratory analysis and presented interpretable visual summaries."),
    ("Smart Inventory Portal", "Developed role-based workflows, search, pagination and database-backed inventory operations."),
    ("Document Search Prototype", "Built a small text retrieval prototype and evaluated relevance using a labelled synthetic sample."),
]
EXPERIENCE = [
    ("Software Engineering Intern", "Demo Labs", "8 weeks", "Implemented API validation, wrote unit tests and documented a small feature under mentor review."),
    ("Data Analytics Intern", "Sample Analytics Studio", "10 weeks", "Cleaned structured datasets, created repeatable analysis notebooks and presented findings."),
    ("Cloud Engineering Trainee", "Fictional Cloud Works", "6 weeks", "Practised container builds, deployment checks, logging and basic cloud resource configuration."),
]
REJECTION_REASONS = [
    "DEMO-ONLY recruiter note: the supplied resume did not show enough evidence of production API ownership required for this role.",
    "DEMO-ONLY recruiter note: project descriptions did not yet demonstrate the required database design depth for this role.",
    "DEMO-ONLY recruiter note: the application did not include clear evidence of deployment or operational responsibility.",
    "DEMO-ONLY recruiter note: required role-specific skills were not sufficiently evidenced in the submitted profile and resume.",
    "DEMO-ONLY recruiter note: the demonstrated project scope was below the depth requested for this particular graduate role.",
]
STATUS_GROUPS = [
    (5, ApplicationStatus.hired, "joined"),
    (10, ApplicationStatus.offered, "offer"),
    (15, ApplicationStatus.interview, "technical-round-1"),
    (20, ApplicationStatus.shortlisted, "shortlisted"),
    (25, ApplicationStatus.rejected, "not-selected"),
    (25, ApplicationStatus.applied, "registration"),
]


def validate_demo_environment(confirm: bool) -> None:
    settings = get_settings()
    raw_url = os.getenv("DATABASE_URL", "").strip()
    if not confirm:
        raise SystemExit("Refusing to seed: pass --confirm-demo-environment explicitly.")
    if settings.environment != "test" or os.getenv("ENVIRONMENT", "").lower() != "test" or os.getenv("PLACEAI_DEMO_MODE", "").lower() != "true":
        raise SystemExit("Refusing to seed: this must be a dedicated ENVIRONMENT=test demo service.")
    if os.getenv("DEMO_SEED_CONFIRMATION") != "PLACEAI_DEMO_ONLY":
        raise SystemExit("Refusing to seed: DEMO_SEED_CONFIRMATION is missing.")
    if settings.running_on_vercel or not raw_url:
        raise SystemExit("Refusing to seed: Vercel and implicit database URLs are not allowed.")
    parsed = make_url(raw_url)
    if parsed.get_backend_name() != "sqlite" or Path(parsed.database or "").resolve() != DEMO_DATABASE_PATH.resolve():
        raise SystemExit("Refusing to seed: DATABASE_URL must point to the dedicated placeai-demo.db SQLite file in the system temp directory.")
    if settings.upload_dir.resolve() != DEMO_UPLOAD_PATH.resolve():
        raise SystemExit("Refusing to seed: UPLOAD_DIR must point to the dedicated placeai-demo-uploads temp directory.")
    password = os.getenv("DEMO_RECRUITER_PASSWORD", "")
    if len(password) < 14:
        raise SystemExit("Refusing to seed: set a strong DEMO_RECRUITER_PASSWORD (14+ characters).")


def _org(db, slug: str, name: str, kind: OrganizationType, city: str) -> Organization:
    row = db.query(Organization).filter(Organization.slug == slug).first()
    if row and row.organization_type != kind:
        raise RuntimeError(f"Demo organization slug {slug!r} is already used by another organization type.")
    if not row:
        row = Organization(slug=slug, name=name, organization_type=kind)
        db.add(row)
    row.name = name
    row.city = city
    row.state = "Maharashtra"
    row.country = "India"
    row.is_active = True
    return row


def _candidate_name(index: int) -> str:
    return f"{FIRST_NAMES[(index - 1) % len(FIRST_NAMES)]} {LAST_NAMES[((index - 1) // len(FIRST_NAMES)) % len(LAST_NAMES)]}"


def _candidate_skills(index: int) -> list[str]:
    rng = random.Random(20261227 + index)
    count = 4 + (index % 7)
    return rng.sample(SKILL_POOL, count)


def _candidate_status(index: int) -> tuple[ApplicationStatus, str]:
    cursor = 0
    for count, status, stage in STATUS_GROUPS:
        cursor += count
        if index <= cursor:
            return status, stage
    return ApplicationStatus.applied, "registration"


def _candidate_score(index: int) -> float:
    rng = random.Random(991 + index)
    return round(max(31.0, min(98.0, 98.0 - (index - 1) * 0.61 + rng.uniform(-3.5, 3.5))), 1)


def _candidate_evidence(index: int, skills: list[str]) -> dict:
    rng = random.Random(5000 + index)
    project_count = 1 + (index % 3)
    selected_projects = rng.sample(PROJECTS, project_count)
    projects = [
        {
            "title": title,
            "description": description,
            "technologies": skills[: min(4, len(skills))],
        }
        for title, description in selected_projects
    ]
    experience = []
    if index % 3 != 0:
        role, company, duration, description = EXPERIENCE[index % len(EXPERIENCE)]
        experience = [{"role": role, "company": company, "duration": duration, "description": description}]
    certifications = rng.sample(CERTIFICATIONS, 1 + (index % 3))
    achievements = [
        f"Completed {2 + index % 5} role-relevant project milestones and documented the implementation (synthetic demo example).",
        f"Improved a sample workflow by {10 + (index * 7) % 35}% in a controlled classroom benchmark (synthetic demo example).",
    ][: 1 + (index % 2)]
    return {
        "skills": skills,
        "experience": experience,
        "education": [{
            "institution": "PlaceAI Demo Institute (Synthetic)",
            "degree": "B.Tech",
            "field": ["Computer Science", "Information Technology", "AI and Data Science", "Electronics"][index % 4],
            "year": "2027",
            "cgpa_or_percentage": f"{6.2 + (index % 37) / 10:.1f}/10",
        }],
        "certifications": certifications,
        "projects": projects,
        "achievements": achievements,
        "summary": "Synthetic showcase profile for demonstrating evidence-based candidate screening. This is fictional data and does not represent a real person.",
        "languages": ["English", "Hindi"],
    }


def _build_resume_pdf(name: str, index: int, skills: list[str], evidence: dict) -> bytes:
    from io import BytesIO

    buffer = BytesIO()
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="DemoNotice", parent=styles["Heading2"], alignment=TA_CENTER, textColor=colors.HexColor("#9B1C1C"), fontSize=11, spaceAfter=8))
    styles.add(ParagraphStyle(name="Section", parent=styles["Heading2"], fontSize=11, spaceBefore=9, spaceAfter=4))
    story = [
        Paragraph("SYNTHETIC DEMO RESUME — NOT A REAL PERSON", styles["DemoNotice"]),
        Paragraph(escape(name), styles["Title"]),
        Paragraph("Graduate Software Engineer Candidate · Fictional showcase profile", styles["Normal"]),
        Spacer(1, 5 * mm),
        Paragraph("Professional Summary", styles["Section"]),
        Paragraph(escape(evidence["summary"]), styles["BodyText"]),
        Paragraph("Technical Skills", styles["Section"]),
        Paragraph(escape(" · ".join(skills)), styles["BodyText"]),
        Paragraph("Projects", styles["Section"]),
    ]
    for project in evidence["projects"]:
        story.append(Paragraph(escape(project["title"]), styles["Heading3"]))
        story.append(Paragraph(escape(project["description"]), styles["BodyText"]))
        story.append(Paragraph("Technologies: " + escape(", ".join(project["technologies"])), styles["BodyText"]))
    story.append(Paragraph("Internship / Experience", styles["Section"]))
    if evidence["experience"]:
        for item in evidence["experience"]:
            story.append(Paragraph(escape(f'{item["role"]} · {item["company"]} · {item["duration"]}'), styles["Heading3"]))
            story.append(Paragraph(escape(item["description"]), styles["BodyText"]))
    else:
        story.append(Paragraph("No formal internship listed; project evidence is provided for review.", styles["BodyText"]))
    story.append(Paragraph("Education", styles["Section"]))
    for item in evidence["education"]:
        story.append(Paragraph(escape(f'{item["degree"]} · {item["field"]} · {item["institution"]} · CGPA {item["cgpa_or_percentage"]}'), styles["BodyText"]))
    story.append(Paragraph("Certifications", styles["Section"]))
    story.append(Paragraph(escape(" · ".join(evidence["certifications"])), styles["BodyText"]))
    story.append(Paragraph("Achievements", styles["Section"]))
    for item in evidence["achievements"]:
        story.append(Paragraph("• " + escape(item), styles["BodyText"]))

    def footer(canvas, _document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#777777"))
        canvas.drawCentredString(A4[0] / 2, 9 * mm, "PlaceAI demo showcase · synthetic data only · not a real candidate")
        canvas.restoreState()

    SimpleDocTemplate(buffer, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm, topMargin=15 * mm, bottomMargin=17 * mm, title=f"Synthetic demo resume {index:03d}").build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


def seed_demo() -> None:
    settings = get_settings()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        company_org = _org(db, DEMO_COMPANY_SLUG, "PlaceAI Demo Company", OrganizationType.employer, "Pune")
        college_org = _org(db, DEMO_COLLEGE_SLUG, "PlaceAI Demo Institute (Synthetic)", OrganizationType.institution, "Pune")
        db.flush()

        recruiter = db.query(User).filter(User.email == DEMO_RECRUITER_EMAIL).first()
        if recruiter and recruiter.role != UserRole.recruiter:
            raise RuntimeError("The reserved demo recruiter email is already used by a different role.")
        hasher = PasswordHasher()
        disabled_student_password_hash = hasher.hash(os.urandom(32).hex())
        if not recruiter:
            recruiter = User(
                email=DEMO_RECRUITER_EMAIL,
                username=DEMO_RECRUITER_USERNAME,
                hashed_password=hasher.hash(os.environ["DEMO_RECRUITER_PASSWORD"]),
                role=UserRole.recruiter,
                organization_id=company_org.id,
                is_active=True,
                email_verified=True,
                must_change_password=False,
                workspace_guide_pending=False,
            )
            db.add(recruiter)
            db.flush()
        else:
            recruiter.hashed_password = hasher.hash(os.environ["DEMO_RECRUITER_PASSWORD"])
            recruiter.organization_id = company_org.id
            recruiter.is_active = True
            recruiter.email_verified = True
        recruiter_profile = db.query(RecruiterProfile).filter(RecruiterProfile.user_id == recruiter.id).first()
        if not recruiter_profile:
            recruiter_profile = RecruiterProfile(user_id=recruiter.id)
            db.add(recruiter_profile)
        recruiter_profile.full_name = "PlaceAI Demo Recruiter"
        recruiter_profile.company_name = "PlaceAI Demo Company"
        recruiter_profile.company_website = "https://www.placeai.in"
        recruiter_profile.industry = "Software and Technology"
        recruiter_profile.designation = "Talent Acquisition Demo"
        recruiter_profile.official_email_domain = "placeai.invalid"
        recruiter_profile.company_verification_status = "demo_verified"
        recruiter_profile.company_verification_confidence = 100
        recruiter_profile.is_verified = True
        db.flush()

        job = db.query(Job).filter(Job.recruiter_id == recruiter_profile.id, Job.title == DEMO_JOB_TITLE).first()
        if not job:
            job = Job(recruiter_id=recruiter_profile.id, title=DEMO_JOB_TITLE, description="")
            db.add(job)
        job.description = (
            "SYNTHETIC DEMO ROLE. Graduate Software Engineer responsible for building reliable APIs, "
            "working with relational databases, writing automated tests, collaborating through Git, "
            "and explaining project decisions. Required evidence: Python or Java, SQL, REST APIs, "
            "Git, debugging and at least one substantial software project. Preferred: Docker, cloud "
            "deployment, CI/CD and practical internship experience. All applicants in this drive are fictional."
        )
        job.location = "Pune, Maharashtra (Demo)"
        job.job_type = "Full-time"
        job.salary_range = "Demo only"
        job.experience_required = "Fresh graduate / internship experience"
        job.required_skills = ["Python", "Java", "SQL", "REST APIs", "Git", "Debugging"]
        job.preferred_roles = ["Software Engineering", "Backend Engineering", "Cloud Engineering"]
        job.is_active = True
        job.approval_status = ApprovalStatus.approved
        job.visibility = "campus"
        job.target_organization_id = college_org.id
        job.deadline = datetime.utcnow() + timedelta(days=30)
        db.flush()

        drive = db.query(PlacementDrive).filter(
            PlacementDrive.job_id == job.id,
            PlacementDrive.organization_id == college_org.id,
            PlacementDrive.title == "2027 Graduate Engineering Demo Drive",
        ).first()
        if not drive:
            drive = PlacementDrive(
                organization_id=college_org.id,
                job_id=job.id,
                title="2027 Graduate Engineering Demo Drive",
                status=DriveStatus.open,
            )
            db.add(drive)
        drive.status = DriveStatus.open
        drive.notes = "SYNTHETIC DEMO DATA ONLY. No real students or employer decisions are represented."
        drive.registration_deadline = datetime.utcnow() + timedelta(days=30)
        db.flush()

        stage_rows = [
            ("registration", "Applied", 1, "registration", False),
            ("shortlisted", "Shortlisted", 2, "screening", False),
            ("technical-round-1", "Technical Interview", 3, "interview", False),
            ("offer", "Offer", 4, "offer", False),
            ("joined", "Hired", 5, "terminal", True),
            ("not-selected", "Not selected", 6, "terminal", True),
        ]
        for key, name, order_index, stage_type, terminal in stage_rows:
            stage = db.query(DriveStage).filter(DriveStage.drive_id == drive.id, DriveStage.stage_key == key).first()
            if not stage:
                stage = DriveStage(drive_id=drive.id, stage_key=key, name=name)
                db.add(stage)
            stage.name = name
            stage.order_index = order_index
            stage.stage_type = stage_type
            stage.is_terminal = terminal

        db.flush()
        for index in range(1, DEMO_COUNT + 1):
            name = _candidate_name(index)
            email = f"demo.student.{index:03d}@students.placeai.invalid"
            username = f"placeai_demo_student_{index:03d}"
            user = db.query(User).filter(User.email == email).first()
            if user and user.role != UserRole.student:
                raise RuntimeError(f"Reserved demo student email {email} is already used by another role.")
            if not user:
                user = User(
                    email=email,
                    username=username,
                    hashed_password=disabled_student_password_hash,
                    role=UserRole.student,
                    organization_id=college_org.id,
                    is_active=False,
                    email_verified=False,
                    must_change_password=True,
                    workspace_guide_pending=False,
                )
                db.add(user)
                db.flush()
            else:
                user.organization_id = college_org.id
                user.is_active = False
                user.email_verified = False

            student = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
            if not student:
                student = StudentProfile(user_id=user.id)
                db.add(student)
            skills = _candidate_skills(index)
            evidence = _candidate_evidence(index, skills)
            student.organization_id = college_org.id
            student.full_name = name
            student.college = "PlaceAI Demo Institute (Synthetic)"
            student.degree = "B.Tech"
            student.branch = evidence["education"][0]["field"]
            student.graduation_year = 2027
            student.cgpa = float(evidence["education"][0]["cgpa_or_percentage"].split("/")[0])
            student.bio = "Synthetic showcase profile. Not a real student."
            student.skills = skills
            student.desired_roles = ["Software Engineer", "Backend Engineer"]
            student.target_role = "Graduate Software Engineer"
            student.placement_opt_in = True
            student.is_verified = False
            student.certifications = evidence["certifications"]
            student.ai_summary = evidence["summary"]
            db.flush()

            filename = f"demo-student-{index:03d}-resume.pdf"
            pdf_bytes = _build_resume_pdf(name, index, skills, evidence)
            filepath = save_file(
                db,
                category="demo_resume",
                original_filename=filename,
                mime_type="application/pdf",
                data=pdf_bytes,
                local_path=settings.upload_dir / "demo-resumes" / filename,
            )
            resume = db.query(Resume).filter(Resume.student_id == student.id).first()
            if not resume:
                resume = Resume(student_id=student.id, original_filename=filename, filepath=filepath)
                db.add(resume)
            resume.original_filename = filename
            resume.filepath = filepath
            resume.ai_parsed_data = evidence
            resume.is_parsed = True

            status, stage_key = _candidate_status(index)
            application = db.query(Application).filter(
                Application.student_id == student.id,
                Application.job_id == job.id,
            ).first()
            if not application:
                application = Application(student_id=student.id, job_id=job.id)
                db.add(application)
            score = _candidate_score(index)
            application.drive_id = drive.id
            application.status = status
            application.pipeline_stage_key = stage_key
            application.ai_match_score = score
            application.ai_match_reasoning = (
                f"DEMO-SIMULATED assessment only: synthetic score {score:.1f}/100. "
                f"The fictional profile lists {', '.join(skills[:3])} and includes "
                f"{len(evidence['projects'])} project example(s). Review resume evidence manually; "
                "this is not a real AI decision or a real candidate assessment."
            )
            application.recruiter_notes = (
                REJECTION_REASONS[index % len(REJECTION_REASONS)]
                if status == ApplicationStatus.rejected
                else None
            )
            application.applied_at = datetime.utcnow() - timedelta(days=index % 28)
            application.updated_at = datetime.utcnow()

        db.commit()
        print(f"Created or refreshed {DEMO_COUNT} synthetic student applications and individual PDF resumes.")
        print(f"Demo recruiter account: {DEMO_RECRUITER_EMAIL}")
        print("All synthetic students are disabled login accounts; no real email addresses or contact details are used.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the isolated PlaceAI demo showcase database.")
    parser.add_argument("--confirm-demo-environment", action="store_true", help="Confirm that this is the dedicated demo-only SQLite service.")
    args = parser.parse_args()
    validate_demo_environment(args.confirm_demo_environment)
    seed_demo()


if __name__ == "__main__":
    main()
