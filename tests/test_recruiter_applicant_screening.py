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
from app.models import (
    AuditEvent,
    Application,
    ApplicationStatus,
    Job,
    RecruiterProfile,
    Resume,
    StudentProfile,
    User,
    UserRole,
)
from app.routers import enterprise, jobs, recruiters


@pytest.fixture
def screening_context():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    db = sessions()

    recruiter_user = User(
        email="screening-recruiter@example.test",
        username="screening-recruiter",
        hashed_password="test-only",
        role=UserRole.recruiter,
        is_active=True,
    )
    other_user = User(
        email="screening-other@example.test",
        username="screening-other",
        hashed_password="test-only",
        role=UserRole.recruiter,
        is_active=True,
    )
    db.add_all([recruiter_user, other_user])
    db.flush()

    recruiter = RecruiterProfile(user_id=recruiter_user.id, company_name="Northstar Hiring", is_verified=True)
    other_recruiter = RecruiterProfile(user_id=other_user.id, company_name="Other Hiring", is_verified=True)
    db.add_all([recruiter, other_recruiter])
    db.flush()

    job = Job(recruiter_id=recruiter.id, title="Backend Engineer", description="Build reliable APIs.")
    job.required_skills = ["Python", "Java"]
    other_job = Job(recruiter_id=other_recruiter.id, title="Other role", description="Not owned by this recruiter.")
    db.add_all([job, other_job])
    db.flush()

    def create_student(username, name, cgpa, year, skills, *, college="Northstar Institute", resume=False):
        user = User(
            email=username + "@example.test",
            username=username,
            hashed_password="test-only",
            role=UserRole.student,
            is_active=True,
        )
        db.add(user)
        db.flush()
        student = StudentProfile(
            user_id=user.id,
            full_name=name,
            college=college,
            degree="B.Tech",
            branch="Computer Science",
            cgpa=cgpa,
            graduation_year=year,
            placement_opt_in=True,
            is_verified=True,
        )
        student.skills = skills
        student.desired_roles = ["Backend Developer"]
        db.add(student)
        db.flush()
        if resume:
            student.resume = Resume(
                original_filename=username + "-resume.pdf",
                filepath="test-only/" + username + ".pdf",
                is_parsed=False,
            )
            db.flush()
        return student

    first = create_student("asha", "Asha Rao", 8.9, 2026, ["Python", "SQL"], resume=True)
    second = create_student("rohan", "Rohan Shah", 7.2, 2027, ["Java", "Spring"])
    third = create_student("meera", "Meera Nair", 9.1, 2026, ["Python", "FastAPI"])
    foreign = create_student("dev", "Dev Patel", 9.8, 2026, ["Python"], college="South Institute")

    foreign_application = Application(
        student_id=foreign.id,
        job_id=other_job.id,
        status=ApplicationStatus.applied,
    )
    db.add_all([
        Application(
            student_id=first.id,
            job_id=job.id,
            status=ApplicationStatus.applied,
            applied_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=3),
            ai_match_score=69,
        ),
        Application(
            student_id=second.id,
            job_id=job.id,
            status=ApplicationStatus.shortlisted,
            pipeline_stage_key="technical-round-1",
            applied_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=2),
            ai_match_score=91,
        ),
        Application(
            student_id=third.id,
            job_id=job.id,
            status=ApplicationStatus.applied,
            applied_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1),
            ai_match_score=None,
        ),
        foreign_application,
    ])
    db.commit()

    def database():
        with sessions() as session:
            yield session

    app = FastAPI()
    app.include_router(jobs.router)
    app.include_router(enterprise.router)
    app.include_router(recruiters.router)
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[require_recruiter] = lambda: recruiter_user
    app.dependency_overrides[get_current_user] = lambda: recruiter_user

    try:
        with TestClient(app) as client:
            yield {
                "client": client,
                "job_id": job.id,
                "other_job_id": other_job.id,
                "foreign_application_id": foreign_application.id,
                "sessions": sessions,
                "recruiter_user_id": recruiter_user.id,
            }
    finally:
        app.dependency_overrides.clear()
        db.close()
        engine.dispose()


def test_applicant_screening_filters_status_skills_academics_and_resume(screening_context):
    response = screening_context["client"].get(
        f'/jobs/{screening_context["job_id"]}/screening',
        params={
            "status_filter": "applied",
            "skill": "Python",
            "min_cgpa": 8.0,
            "max_cgpa": 9.0,
            "graduation_year_from": 2026,
            "graduation_year_to": 2026,
            "has_resume": "true",
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total_applicants"] == 3
    assert payload["filtered_applicants"] == 1
    assert payload["status_counts"]["applied"] == 2
    assert payload["status_counts"]["shortlisted"] == 1
    assert payload["stage_counts"]["registration"] == 2
    assert payload["stage_counts"]["technical-round-1"] == 1
    assert payload["ai_scored_applicants"] == 2
    assert payload["ai_strong_matches"] == 1
    assert payload["ai_below_threshold"] == 1
    assert payload["ai_unscored_applicants"] == 1
    assert len(payload["applicants"]) == 1
    application = payload["applicants"][0]
    candidate = application["student"]
    assert candidate["full_name"] == "Asha Rao"
    assert candidate["has_resume"] is True
    assert candidate["is_verified"] is True
    assert application["required_skills"] == ["Python", "Java"]
    assert application["matched_skills"] == ["Python"]
    assert application["skills_not_listed"] == ["Java"]
    assert application["pipeline_stage_key"] == "registration"


def test_applicant_screening_search_sort_and_pagination(screening_context):
    client = screening_context["client"]
    job_id = screening_context["job_id"]

    response = client.get(f"/jobs/{job_id}/screening", params={"q": "Northstar", "sort_by": "name", "limit": 1})
    assert response.status_code == 200, response.text
    first_page = response.json()
    assert first_page["filtered_applicants"] == 3
    assert first_page["applicants"][0]["student"]["full_name"] == "Asha Rao"
    assert first_page["has_more"] is True

    stage_response = client.get(f"/jobs/{job_id}/screening", params={"stage_filter": "technical-round-1"})
    assert stage_response.status_code == 200, stage_response.text
    assert stage_response.json()["filtered_applicants"] == 1

    second_response = client.get(
        f"/jobs/{job_id}/screening",
        params={"q": "Northstar", "sort_by": "name", "limit": 1, "offset": 1},
    )
    assert second_response.status_code == 200, second_response.text
    second_page = second_response.json()
    assert second_page["applicants"][0]["student"]["full_name"] == "Meera Nair"
    assert second_page["has_more"] is True


def test_applicant_screening_rejects_invalid_filters_and_hides_other_jobs(screening_context):
    client = screening_context["client"]
    job_id = screening_context["job_id"]

    invalid_status = client.get(f"/jobs/{job_id}/screening", params={"status_filter": "pending"})
    invalid_cgpa = client.get(f"/jobs/{job_id}/screening", params={"min_cgpa": 9.0, "max_cgpa": 8.0})
    invalid_years = client.get(
        f"/jobs/{job_id}/screening",
        params={"graduation_year_from": 2028, "graduation_year_to": 2026},
    )
    foreign_job = client.get(f'/jobs/{screening_context["other_job_id"]}/screening')

    assert invalid_status.status_code == 422
    assert invalid_cgpa.status_code == 422
    assert invalid_years.status_code == 422
    assert foreign_job.status_code == 404



def test_recruiter_analytics_uses_clear_job_stage_and_ai_counts(screening_context):
    response = screening_context["client"].get("/enterprise/analytics/recruiter")
    assert response.status_code == 200, response.text
    payload = response.json()

    assert payload["applications"] == 3
    assert payload["qualified_candidates"] == 1
    assert payload["ai_below_threshold"] == 1
    assert payload["ai_unscored_candidates"] == 1
    assert payload["shortlisted_candidates"] == 1
    assert payload["interviews"] == 1
    assert payload["selected_candidates"] == 0
    assert payload["not_selected_candidates"] == 0
    assert payload["pipeline"]["Registration"] == 2
    assert payload["pipeline"]["Technical Round 1"] == 1

    job = payload["job_analytics"][0]
    assert job["applications"] == 3
    assert job["qualified_candidates"] == 1
    assert job["ai_below_threshold_candidates"] == 1
    assert job["ai_unscored_candidates"] == 1
    assert job["shortlisted_candidates"] == 1
    assert job["interviewed_candidates"] == 1
    assert job["stage_counts"]["Technical Round 1"] == 1


def test_recruiter_bulk_moves_selected_applicants_and_rejects_invalid_selection(screening_context):
    client = screening_context["client"]
    job_id = screening_context["job_id"]
    applicants = client.get(f"/jobs/{job_id}/screening").json()["applicants"]
    selected_ids = [applicants[0]["id"], applicants[1]["id"]]

    response = client.patch(
        f"/enterprise/jobs/{job_id}/applications/bulk-stage",
        json={"application_ids": selected_ids, "stage_key": "shortlisted"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["updated_count"] == 2
    assert response.json()["stage_names"] == ["Shortlisted"]

    updated = client.get(f"/jobs/{job_id}/screening").json()
    assert updated["status_counts"]["shortlisted"] == 2
    assert updated["stage_counts"]["shortlisted"] == 2

    duplicate = client.patch(
        f"/enterprise/jobs/{job_id}/applications/bulk-stage",
        json={"application_ids": [selected_ids[0], selected_ids[0]], "stage_key": "not-selected"},
    )
    assert duplicate.status_code == 422

    unknown = client.patch(
        f"/enterprise/jobs/{job_id}/applications/bulk-stage",
        json={"application_ids": [selected_ids[0], "not-an-application"], "stage_key": "not-selected"},
    )
    assert unknown.status_code == 404

    foreign_application = client.patch(
        f"/enterprise/jobs/{job_id}/applications/bulk-stage",
        json={
            "application_ids": [screening_context["foreign_application_id"]],
            "stage_key": "shortlisted",
        },
    )
    assert foreign_application.status_code == 404

    other_job_access = client.patch(
        f"/enterprise/jobs/{screening_context['other_job_id']}/applications/bulk-stage",
        json={"application_ids": [selected_ids[0]], "stage_key": "shortlisted"},
    )
    assert other_job_access.status_code == 404

    blank_stage = client.patch(
        f"/enterprise/jobs/{job_id}/applications/bulk-stage",
        json={"application_ids": [selected_ids[0]], "stage_key": "   "},
    )
    assert blank_stage.status_code == 422

    too_many = client.patch(
        f"/enterprise/jobs/{job_id}/applications/bulk-stage",
        json={"application_ids": [f"unknown-{index}" for index in range(101)], "stage_key": "not-selected"},
    )
    assert too_many.status_code == 422

    with screening_context["sessions"]() as db:
        audit_events = db.query(AuditEvent).filter(
            AuditEvent.action == "recruiter.applications.bulk_stage_changed",
            AuditEvent.entity_id == job_id,
        ).all()
        assert len(audit_events) == 1
        assert audit_events[0].actor_user_id == screening_context["recruiter_user_id"]
        assert audit_events[0].organization_id is None


def test_recruiter_can_record_shortlist_round_and_not_selected_outcomes(screening_context):
    client = screening_context["client"]
    job_id = screening_context["job_id"]
    applicants = client.get(f"/jobs/{job_id}/screening").json()["applicants"]
    application_id = applicants[0]["id"]

    shortlisted = client.patch(f"/enterprise/applications/{application_id}/pipeline/eligibility-screening")
    assert shortlisted.status_code == 200, shortlisted.text
    assert shortlisted.json()["status"] == "shortlisted"
    assert shortlisted.json()["stage_name"] == "Shortlisted"

    round_one = client.patch(f"/enterprise/applications/{application_id}/pipeline/technical-round-1")
    assert round_one.status_code == 200, round_one.text
    assert round_one.json()["status"] == "interview"

    not_selected = client.patch(
        f"/enterprise/applications/{application_id}/pipeline/not-selected",
        params={"decision_reason": "The resume did not evidence the required role-specific production experience."},
    )
    assert not_selected.status_code == 200, not_selected.text
    assert not_selected.json()["status"] == "rejected"
    assert not_selected.json()["stage_name"] == "Not selected"


def test_bulk_not_selected_requires_and_persists_human_reason(screening_context):
    client = screening_context["client"]
    job_id = screening_context["job_id"]
    application_id = client.get(f"/jobs/{job_id}/screening").json()["applicants"][0]["id"]

    missing = client.patch(
        f"/enterprise/jobs/{job_id}/applications/bulk-stage",
        json={"application_ids": [application_id], "stage_key": "not-selected"},
    )
    assert missing.status_code == 422

    reason = "The resume did not evidence the required production deployment experience."
    saved = client.patch(
        f"/enterprise/jobs/{job_id}/applications/bulk-stage",
        json={
            "application_ids": [application_id],
            "stage_key": "not-selected",
            "decision_reason": reason,
        },
    )
    assert saved.status_code == 200, saved.text
    with screening_context["sessions"]() as db:
        application = db.get(Application, application_id)
        assert application.status == ApplicationStatus.rejected
        assert application.recruiter_notes == reason



def test_legacy_applicant_endpoint_is_bounded_paginated_and_scoped(screening_context):
    client = screening_context["client"]
    job_id = screening_context["job_id"]

    first = client.get(f"/jobs/{job_id}/applicants", params={"offset": 0, "limit": 1})
    assert first.status_code == 200, first.text
    assert len(first.json()) == 1
    assert first.json()[0]["student"]["full_name"] == "Rohan Shah"
    assert first.headers["x-total-count"] == "3"
    assert first.headers["x-has-more"] == "true"
    assert first.headers["x-page-size"] == "1"

    second = client.get(f"/jobs/{job_id}/applicants", params={"offset": 1, "limit": 1})
    assert second.status_code == 200, second.text
    assert second.json()[0]["student"]["full_name"] == "Asha Rao"
    assert second.headers["x-has-more"] == "true"

    filtered = client.get(
        f"/jobs/{job_id}/applicants",
        params={"status_filter": "applied", "limit": 10},
    )
    assert filtered.status_code == 200, filtered.text
    assert len(filtered.json()) == 2
    assert filtered.headers["x-total-count"] == "2"
    assert filtered.headers["x-has-more"] == "false"

    assert client.get(f"/jobs/{job_id}/applicants", params={"status_filter": "pending"}).status_code == 422
    assert client.get(f"/jobs/{screening_context['other_job_id']}/applicants").status_code == 404


def test_recruiter_dashboard_uses_job_scoped_aggregate_counts(screening_context):
    response = screening_context["client"].get("/recruiters/dashboard")
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload == {
        "verified": True,
        "active_jobs": 1,
        "applications": 3,
        "shortlisted": 1,
        "interviews": 0,
        "offers": 0,
        "hired": 0,
    }


def test_recruiter_analytics_preserves_application_weighted_skill_counts(screening_context):
    response = screening_context["client"].get("/recruiters/analytics")
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total_jobs"] == 1
    assert payload["total_applications"] == 3
    assert payload["average_cgpa"] == 8.4
    assert {row["skill"]: row["count"] for row in payload["top_skills"]} == {
        "Python": 2,
        "SQL": 1,
        "Java": 1,
        "FastAPI": 1,
        "Spring": 1,
    }
