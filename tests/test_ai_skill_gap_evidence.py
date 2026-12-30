from __future__ import annotations

import io
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.dependencies import require_student
from app.models import ApprovalStatus, Job, MockInterview, RecruiterProfile, Resume, StudentProfile, User, UserRole
from app.routers import ai as ai_router


def _resume_pdf(lines: list[str]) -> bytes:
    buffer = io.BytesIO()
    document = canvas.Canvas(buffer)
    for index, line in enumerate(lines):
        document.drawString(40, 800 - index * 22, line)
    document.save()
    return buffer.getvalue()


@pytest.fixture
def skill_gap_context(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    db = sessions()

    student_user = User(email="skill-gap-student@example.test", username="skill-gap-student",
                        hashed_password="test-only", role=UserRole.student, is_active=True)
    recruiter_user = User(email="skill-gap-recruiter@example.test", username="skill-gap-recruiter",
                          hashed_password="test-only", role=UserRole.recruiter, is_active=True)
    db.add_all([student_user, recruiter_user])
    db.flush()

    recruiter = RecruiterProfile(user_id=recruiter_user.id, company_name="Skill Gap Test Company", is_verified=True)
    db.add(recruiter)
    db.flush()
    job = Job(
        recruiter_id=recruiter.id,
        title="Backend Engineer",
        description="Build and maintain backend services and reliable APIs for the product.",
        is_active=True,
        approval_status=ApprovalStatus.approved,
        visibility="public",
    )
    job.required_skills = ["Python", "FastAPI", "SQL", "Docker", "AWS"]
    db.add(job)
    db.flush()

    profile = StudentProfile(
        user_id=student_user.id,
        full_name="Demo Student",
        degree="B.Tech",
        branch="Computer Science",
        graduation_year=2027,
    )
    profile.skills = ["Python", "SQL", "AWS"]
    profile.resume = Resume(
        original_filename="resume.pdf",
        filepath="private-resume-reference",
        is_parsed=True,
        ai_parsed_data_json=json.dumps({"skills": ["Python", "FastAPI"], "summary": "Backend engineer"}),
    )
    db.add(profile)
    db.flush()
    db.add(MockInterview(
        student_id=profile.id,
        job_id=job.id,
        questions_json="[]",
        answers_json="[]",
        overall_score=82,
    ))
    db.commit()

    raw_resume = _resume_pdf([
        "Education: Bachelor of Engineering",
        "Projects",
        "Built Python APIs and automated backend tests for a student product.",
        "Implemented FastAPI endpoints for internal services.",
        "Skills: SQL",
    ])

    def database():
        with sessions() as session:
            yield session

    app = FastAPI()
    app.include_router(ai_router.router)
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[require_student] = lambda: student_user
    app.dependency_overrides[ai_router.student_ai_guard] = lambda: None

    monkeypatch.setattr(ai_router, "read_file_bytes", lambda _db, _ref: raw_resume)
    monkeypatch.setattr(ai_router, "get_gemini_client", lambda: None)
    monkeypatch.setattr(ai_router, "call_gemini", lambda _client, _prompt: json.dumps([
        {"skill": "Docker", "resource": "Docker getting started",
         "url": "https://docs.docker.com/get-started/"},
        {"skill": "Injected skill", "resource": "Unrelated course",
         "url": "https://example.test/course"},
    ]))

    try:
        with TestClient(app) as client:
            yield client, job.id, profile.id, sessions
    finally:
        app.dependency_overrides.clear()
        db.close()
        engine.dispose()


def test_skill_gap_uses_profile_aliases_and_resume_quote_evidence(skill_gap_context):
    client, job_id, _profile_id, _sessions = skill_gap_context
    response = client.get(f"/ai/skill-gap/{job_id}")
    assert response.status_code == 200, response.text
    result = response.json()

    assert result["required_skills"] == ["Python", "FastAPI", "SQL", "Docker", "AWS"]
    assert result["matching_skills"] == ["Python", "FastAPI", "SQL", "AWS"]
    assert result["missing_skills"] == ["Docker"]
    assert result["match_percentage"] == 80.0
    assert result["resume_evidence_available"] is True
    assert result["resume_evidence_percentage"] == 50.0
    assert result["documented_skills"] == ["Python", "FastAPI"]
    assert result["partial_skills"] == ["SQL"]
    assert result["not_evidenced_skills"] == ["Docker"]
    assert result["profile_claimed_skills"] == ["Python", "SQL", "AWS"]
    assert result["profile_only_skills"] == ["AWS"]
    assert result["not_reviewed_skills"] == []
    evidence = {item["skill"]: item for item in result["evidence_items"]}
    assert evidence["Python"]["status"] == "documented"
    assert evidence["Python"]["evidence"][0]["page"] == 1
    assert "Built Python APIs" in evidence["Python"]["evidence"][0]["quote"]
    assert evidence["SQL"]["status"] == "partial"
    assert evidence["Docker"]["status"] == "not_found"
    assert evidence["AWS"]["profile_claim"] is True
    assert "profile" in evidence["AWS"]["explanation"].lower()
    assert result["assessment_summary"]["completed_attempts"] == 1
    assert result["assessment_summary"]["latest_score"] == 82
    assert "do not verify individual skills" in result["assessment_summary"]["note"]
    assert [item["skill"] for item in result["learning_suggestions"]] == ["Docker"]


def test_skill_gap_without_readable_resume_does_not_claim_skill_absence(skill_gap_context, monkeypatch):
    client, job_id, _profile_id, _sessions = skill_gap_context
    monkeypatch.setattr(ai_router, "read_file_bytes", lambda _db, _ref: None)
    response = client.get(f"/ai/skill-gap/{job_id}")
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["resume_evidence_available"] is False
    assert result["resume_evidence_percentage"] is None
    assert result["not_reviewed_skills"] == ["Python", "FastAPI", "SQL", "Docker", "AWS"]
    assert result["not_evidenced_skills"] == []
    assert result["profile_only_skills"] == []
    assert result["matching_skills"] == ["Python", "SQL", "AWS"]
    assert result["missing_skills"] == ["FastAPI", "Docker"]
    assert all(item["status"] == "not_reviewed" for item in result["evidence_items"])
    assert all("not evidence that you lack" in item["explanation"].lower() for item in result["evidence_items"])


def test_skill_gap_rejects_jobs_outside_student_visibility(skill_gap_context):
    client, job_id, _profile_id, sessions = skill_gap_context
    with sessions() as db:
        job = db.get(Job, job_id)
        job.visibility = "campus"
        job.target_organization_id = "another-campus"
        db.commit()
    response = client.get(f"/ai/skill-gap/{job_id}")
    assert response.status_code == 404


def test_skill_gap_pdf_is_student_scoped_and_private(skill_gap_context):
    from io import BytesIO
    from pypdf import PdfReader

    client, job_id, _profile_id, _sessions = skill_gap_context
    response = client.get(f"/ai/skill-gap/{job_id}/report.pdf")
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["cache-control"] == "private, no-store"
    assert "attachment" in response.headers["content-disposition"]
    text = "\\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(response.content)).pages)
    assert "Job-Specific Skill Evidence Report" in text
    assert "Python" in text and "FastAPI" in text and "Docker" in text
    assert "Built Python APIs" in text
    assert "Page 1" in text
    assert "not a certification" in text
