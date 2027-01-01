from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.dependencies import get_current_user, require_recruiter
from app.models import Application, ApplicationStatus, Job, RecruiterProfile, Resume, StudentProfile, User, UserRole
from app.routers import enterprise, jobs


@pytest.fixture
def resume_context(tmp_path):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    db = sessions()
    user = User(email="recruiter@example.test", username="recruiter", hashed_password="test", role=UserRole.recruiter, is_active=True)
    db.add(user)
    db.flush()
    recruiter = RecruiterProfile(user_id=user.id, company_name="Demo Company", is_verified=True)
    db.add(recruiter)
    db.flush()
    job = Job(recruiter_id=recruiter.id, title="Backend Engineer", description="Build APIs")
    job.required_skills = ["Python", "FastAPI", "Docker"]
    db.add(job)
    db.flush()
    student_user = User(email="student@example.test", username="student", hashed_password="test", role=UserRole.student, is_active=True)
    db.add(student_user)
    db.flush()
    student = StudentProfile(user_id=student_user.id, full_name="Demo Student", college="Demo College", degree="B.Tech", branch="CSE", cgpa=8.5, graduation_year=2027)
    student.skills = ["Python"]
    db.add(student)
    db.flush()
    resume_file = tmp_path / "demo.pdf"
    resume_file.write_bytes(b"%PDF-1.4 test")
    student.resume = Resume(original_filename="demo.pdf", filepath=str(resume_file), is_parsed=True)
    student.resume.ai_parsed_data = {"skills":["Python"],"summary":"Backend profile","projects":[{"title":"API","description":"Built APIs in FastAPI"}]}
    application = Application(student_id=student.id, job_id=job.id, status=ApplicationStatus.rejected, ai_match_score=61, ai_match_reasoning="Python is evidenced; FastAPI and Docker are not listed.")
    db.add(application)
    db.commit()
    def database():
        with sessions() as session:
            yield session
    app = FastAPI()
    app.include_router(jobs.router)
    app.include_router(enterprise.router)
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[require_recruiter] = lambda: user
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        with TestClient(app) as client:
            yield client, job.id, application.id
    finally:
        app.dependency_overrides.clear()
        db.close()
        engine.dispose()


def test_screening_exposes_resume_link_and_recruiter_can_download(resume_context):
    client, job_id, application_id = resume_context
    response = client.get(f"/jobs/{job_id}/screening")
    assert response.status_code == 200
    row = response.json()["applicants"][0]
    assert row["student"]["resume_download_url"] == f"/jobs/{job_id}/applicants/{application_id}/resume"
    # FastAPI is absent from the standalone skills list but is explicitly evidenced in a project.
    assert "FastAPI" in row["matched_skills"]
    assert row["skills_not_listed"] == ["Docker"]
    download = client.get(row["student"]["resume_download_url"])
    assert download.status_code == 200
    assert download.content.startswith(b"%PDF")
    assert "attachment" in download.headers.get("content-disposition", "")


def test_rejected_candidate_insights_pdf_contains_evidence_review(resume_context):
    client, job_id, application_id = resume_context
    response = client.get(f"/jobs/{job_id}/applicants/{application_id}/insights.pdf")
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["cache-control"] == "private, no-store"
    assert "attachment" in response.headers["content-disposition"]


def test_applicant_match_buckets_and_pdf_register_export(resume_context):
    client, job_id, application_id = resume_context
    lower = client.get(f"/jobs/{job_id}/screening?match_bucket=below&match_threshold=70")
    assert lower.status_code == 200
    assert lower.json()["filtered_applicants"] == 1
    assert lower.json()["ai_below_threshold"] == 1
    assert lower.json()["applicants"][0]["id"] == application_id

    strong = client.get(f"/jobs/{job_id}/screening?match_bucket=strong&match_threshold=70")
    assert strong.status_code == 200
    assert strong.json()["filtered_applicants"] == 0

    exported = client.get(f"/jobs/{job_id}/applicants/export.pdf?bucket=below&match_threshold=70")
    assert exported.status_code == 200
    assert exported.content.startswith(b"%PDF-")
    assert exported.headers["content-type"] == "application/pdf"
    assert "placeai-below-applicants.pdf" in exported.headers["content-disposition"]
    assert exported.headers["cache-control"] == "private, no-store"


def test_applicant_match_register_rejects_invalid_bucket(resume_context):
    client, job_id, _application_id = resume_context
    assert client.get(f"/jobs/{job_id}/applicants/export.pdf?bucket=all").status_code == 422


def test_resume_and_insights_routes_are_scoped_to_recruiter_owned_job(resume_context):
    client, _job_id, application_id = resume_context
    assert client.get(f"/jobs/not-owned/applicants/{application_id}/resume").status_code == 404
    assert client.get(f"/jobs/not-owned/applicants/{application_id}/insights.pdf").status_code == 404



def test_recruiter_must_record_job_related_reason_for_not_selected(resume_context):
    client, job_id, application_id = resume_context
    missing = client.patch(f"/enterprise/applications/{application_id}/pipeline/not-selected")
    assert missing.status_code == 422
    saved = client.patch(
        f"/enterprise/applications/{application_id}/pipeline/not-selected",
        params={"decision_reason": "The submitted resume did not evidence production Docker deployment experience required for this role."},
    )
    assert saved.status_code == 200, saved.text
    report = client.get(f"/jobs/{job_id}/applicants/{application_id}/insights.pdf")
    assert report.status_code == 200
    assert report.content.startswith(b"%PDF")


def test_status_endpoint_requires_human_reason_for_rejection(resume_context):
    client, job_id, application_id = resume_context
    missing = client.patch(
        f"/jobs/{job_id}/applicants/{application_id}/status",
        json={"status": "rejected"},
    )
    assert missing.status_code == 422
    saved = client.patch(
        f"/jobs/{job_id}/applicants/{application_id}/status",
        json={
            "status": "rejected",
            "recruiter_notes": "The application did not provide evidence of the required production API experience.",
        },
    )
    assert saved.status_code == 200, saved.text
    assert saved.json()["recruiter_notes"] == "The application did not provide evidence of the required production API experience."


def test_company_shortlist_contains_only_human_shortlisted_applications(resume_context):
    client, job_id, application_id = resume_context
    report_url = f"/jobs/{job_id}/applicants/export.pdf?bucket=shortlisted"
    assert client.get(report_url).status_code == 409

    moved = client.patch(
        f"/jobs/{job_id}/applicants/{application_id}/status",
        json={"status": "shortlisted"},
    )
    assert moved.status_code == 200, moved.text

    exported = client.get(report_url + "&match_threshold=100")
    assert exported.status_code == 200, exported.text
    assert exported.content.startswith(b"%PDF-")
    assert "placeai-shortlisted-applicants.pdf" in exported.headers["content-disposition"]
    assert exported.headers["cache-control"] == "private, no-store"
