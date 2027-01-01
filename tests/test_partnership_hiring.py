from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.dependencies import require_platform_admin, require_recruiter, require_student
from app.models import AuditEvent, RecruiterProfile, Resume, StudentProfile, User, UserRole
from app.routers import jobs, platform, students


def test_partnership_agreement_and_application_requirements():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    app = FastAPI()
    for routes in (jobs.router, platform.router, students.router):
        app.include_router(routes)

    def database():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = database
    try:
        with Session(engine, expire_on_commit=False) as db:
            admin = User(username="partnership-reviewer", email="reviewer@example.test", hashed_password="test-only",
                         role=UserRole.platform_admin)
            employer = User(username="partnership-employer", email="employer@example.test", hashed_password="test-only",
                            role=UserRole.recruiter)
            applicant = User(username="partnership-applicant", email="applicant@example.test", hashed_password="test-only",
                             role=UserRole.student)
            db.add_all([admin, employer, applicant])
            db.flush()
            profile = RecruiterProfile(user_id=employer.id, company_name="Test Partner", is_verified=True)
            student = StudentProfile(user_id=applicant.id, full_name="Test Applicant")
            db.add_all([profile, student])
            db.commit()
            student_id = student.id

        app.dependency_overrides[require_platform_admin] = lambda: admin
        app.dependency_overrides[require_recruiter] = lambda: employer
        app.dependency_overrides[require_student] = lambda: applicant
        listing = {"title": "Internship role", "description": "A test role with a student application.", "job_type": "Internship"}

        with TestClient(app) as client:
            partner_listing = {**listing, "partnership_hiring": True}
            assert client.post("/jobs", json=partner_listing).status_code == 409
            ordinary = client.post("/jobs", json=listing)
            assert ordinary.status_code == 201, ordinary.text
            assert ordinary.json()["partnership_hiring"] is False
            agreement_url = f"/platform/registrations/{employer.id}/partnership-agreement"
            agreement = {"reference": "PARTNER-2026/001", "signed_on": "2026-01-01"}
            first = client.put(agreement_url, json=agreement)
            assert first.status_code == 200, first.text
            assert client.put(agreement_url, json=agreement).json() == first.json()
            with Session(engine) as db:
                events = db.query(AuditEvent).filter_by(action="platform.partnership_agreement.recorded")
                assert events.count() == 1

            posted = client.post("/jobs", json=partner_listing)
            assert posted.status_code == 201, posted.text
            assert "agreement_reference" not in posted.json()
            url = f"/students/jobs/{posted.json()['id']}"
            detail = client.get(url)
            assert detail.status_code == 200, detail.text
            assert detail.json()["can_apply"] is False
            assert "resume" in detail.json()["application_readiness"]["missing"]
            assert client.post(url + "/apply", json={}).status_code == 422

            with Session(engine) as db:
                student = db.get(StudentProfile, student_id)
                student.college = "Test University"
                student.degree = "B.Tech"
                student.branch = "Computer Science"
                student.graduation_year = 2027
                student.cgpa = 8.2
                student.phone = "+910000000000"
                student.skills = ["Python"]
                student.resume = Resume(original_filename="resume.pdf", filepath="test-only/resume.pdf")
                db.commit()

            assert client.get(url).json()["can_apply"] is True
            submitted = client.post(url + "/apply", json={})
            assert submitted.status_code == 201, submitted.text
            assert client.get(url).json()["can_apply"] is False
    finally:
        engine.dispose()
