from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.dependencies import require_recruiter
from app.models import (
    Application, InterviewEvaluation, InterviewSchedule, Job, MockInterview, Offer,
    RecruiterProfile, Resume, StudentProfile, User, UserRole,
)
from app.routers import recruiters


@pytest.fixture
def candidate_search(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    db = sessions()

    recruiter_user = User(
        email="recruiter@example.test",
        username="candidate-search-recruiter",
        hashed_password="test-only",
        role=UserRole.recruiter,
        is_active=True,
    )
    other_recruiter_user = User(
        email="other-recruiter@example.test",
        username="candidate-search-other-recruiter",
        hashed_password="test-only",
        role=UserRole.recruiter,
        is_active=True,
    )
    db.add_all([recruiter_user, other_recruiter_user])
    db.flush()

    recruiter_profile = RecruiterProfile(
        user_id=recruiter_user.id,
        company_name="Northstar Hiring",
        is_verified=True,
    )
    other_profile = RecruiterProfile(
        user_id=other_recruiter_user.id,
        company_name="Other Hiring",
        is_verified=True,
    )
    db.add_all([recruiter_profile, other_profile])
    db.flush()

    own_job = Job(
        recruiter_id=recruiter_profile.id,
        title="Backend Engineer",
        description="Build backend services for a test employer.",
    )
    other_job = Job(
        recruiter_id=other_profile.id,
        title="Frontend Engineer",
        description="Build frontend applications for another employer.",
    )
    db.add_all([own_job, other_job])
    db.flush()

    def student(name, *, college, degree, branch, year, cgpa, skills, roles, opted_in=True, target_role=None):
        user = User(
            email=f"{name.lower().replace(' ', '.')}@example.test",
            username=f"candidate-{name.lower().replace(' ', '-')}",
            hashed_password="test-only",
            role=UserRole.student,
            is_active=True,
        )
        db.add(user)
        db.flush()
        row = StudentProfile(
            user_id=user.id,
            full_name=name,
            college=college,
            degree=degree,
            branch=branch,
            graduation_year=year,
            cgpa=cgpa,
            placement_opt_in=opted_in,
            target_role=target_role,
        )
        row.skills = skills
        row.desired_roles = roles
        db.add(row)
        db.flush()
        return row

    own_candidate = student(
        "Asha Rao", college="Northstar Institute", degree="B.Tech",
        branch="Computer Science", year=2026, cgpa=8.7,
        skills=["Python", "SQL"], roles=["Backend Developer"],
    )
    second_own_candidate = student(
        "Rohan Shah", college="Northstar Institute", degree="B.E.",
        branch="Information Technology", year=2027, cgpa=7.2,
        skills=["Java", "Spring"], roles=["Backend Developer"],
    )
    opted_out_candidate = student(
        "Meera Nair", college="Northstar Institute", degree="B.Tech",
        branch="Computer Science", year=2026, cgpa=9.1,
        skills=["Python"], roles=["Backend Developer"], opted_in=False,
    )
    other_recruiter_candidate = student(
        "Dev Patel", college="South Institute", degree="B.Tech",
        branch="Computer Science", year=2026, cgpa=8.9,
        skills=["Python", "SQL"], roles=["Backend Developer"],
    )
    unconnected_candidate = student(
        "Ira Das", college="Independent Institute", degree="BCA",
        branch="Computer Applications", year=2028, cgpa=8.1,
        skills=["Python"], roles=["Data Analyst"],
    )
    own_application = Application(
        student_id=own_candidate.id,
        job_id=own_job.id,
        ai_match_score=86,
        ai_match_reasoning="Strong Python evidence; contact asha.personal@example.test or +91 98765 43210.",
    )
    second_application = Application(student_id=second_own_candidate.id, job_id=own_job.id)
    opted_out_application = Application(student_id=opted_out_candidate.id, job_id=own_job.id)
    other_application = Application(student_id=other_recruiter_candidate.id, job_id=other_job.id)
    foreign_application = Application(student_id=own_candidate.id, job_id=other_job.id)
    db.add_all([
        own_application, second_application, opted_out_application,
        other_application, foreign_application,
    ])
    db.flush()

    own_candidate.phone = "private-contact-number"
    own_candidate.target_role = "Backend Developer"
    from app import resume_evidence
    own_candidate.resume = Resume(
        original_filename="asha-resume.pdf",
        filepath="test-only-resume.pdf",
        is_parsed=True,
        ai_parsed_data_json=json.dumps({
            "summary": "Backend engineering student with Python and SQL project experience.",
            "skills": ["Python", "SQL"],
            "experience": [{
                "company": "Acme Labs", "role": "Engineering Intern",
                "duration": "3 months", "description": "Built an API test harness."
            }],
            "education": [{
                "institution": "Northstar Institute", "degree": "B.Tech",
                "field": "Computer Science", "year": "2026", "cgpa_or_percentage": "8.7"
            }],
            "certifications": ["AWS Cloud Practitioner"],
            "languages": ["English"],
            "email": "should-not-be-exposed@example.test",
        }),
        evidence_review_json=json.dumps({
            "version": resume_evidence.VERSION,
            "target_hash": resume_evidence.target_hash(own_candidate),
            "resume_score": 84,
            "role_score": 79,
            "target_role": "Backend Developer",
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }),
    )
    own_interview = InterviewSchedule(
        application_id=own_application.id,
        round_name="Technical Round",
        scheduled_at=datetime.now(timezone.utc).replace(tzinfo=None),
        mode="online",
        status="completed",
        attendance_status="present",
        result="proceed",
    )
    foreign_interview = InterviewSchedule(
        application_id=foreign_application.id,
        round_name="Other Employer Round",
        scheduled_at=datetime.now(timezone.utc).replace(tzinfo=None),
        mode="online",
        status="completed",
        attendance_status="present",
        result="proceed",
    )
    db.add_all([own_interview, foreign_interview])
    db.flush()
    db.add_all([
        InterviewEvaluation(
            interview_id=own_interview.id,
            technical_knowledge=8,
            communication=9,
            problem_solving=8,
            role_fit=9,
            recommendation="Proceed",
            notes="Human-reviewed evaluation for this recruiter.",
        ),
        InterviewEvaluation(
            interview_id=foreign_interview.id,
            technical_knowledge=10,
            communication=10,
            problem_solving=10,
            role_fit=10,
            recommendation="Proceed",
            notes="This belongs to another employer and must not appear.",
        ),
        Offer(
            application_id=own_application.id,
            company_name="Northstar Hiring",
            role="Backend Engineer",
            ctc_lpa=8.5,
            status="issued",
        ),
        Offer(
            application_id=foreign_application.id,
            company_name="Other Hiring",
            role="Other Employer Role",
            ctc_lpa=99.0,
            status="issued",
        ),
        MockInterview(
            student_id=own_candidate.id,
            job_id=own_job.id,
            questions_json='["private practice question"]',
            answers_json='["private practice answer"]',
            evaluation_json='{"private":"student practice"}',
            overall_score=99,
            overall_feedback="Private practice feedback",
        ),
    ])
    db.commit()

    def database():
        with sessions() as session:
            yield session

    app = FastAPI()
    app.include_router(recruiters.router)
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[require_recruiter] = lambda: recruiter_user
    monkeypatch.setattr(recruiters.settings, "allow_talent_pool_search", False)

    with TestClient(app) as client:
        yield {
            "client": client,
            "sessions": sessions,
            "recruiter_profile_id": recruiter_profile.id,
            "set_talent_pool": lambda enabled: setattr(recruiters.settings, "allow_talent_pool_search", enabled),
            "own_candidate_id": own_candidate.id,
            "second_own_candidate_id": second_own_candidate.id,
            "opted_out_candidate_id": opted_out_candidate.id,
            "other_recruiter_candidate_id": other_recruiter_candidate.id,
            "unconnected_candidate_id": unconnected_candidate.id,
        }

    app.dependency_overrides.clear()
    db.close()
    engine.dispose()


def test_candidate_search_applies_academic_skill_and_role_filters(candidate_search):
    client = candidate_search["client"]
    response = client.get(
        "/recruiters/students/search",
        params={
            "q": "Asha",
            "skills": "python,SQL",
            "desired_role": "backend",
            "college": "Northstar",
            "degree": "B.Tech",
            "branch": "Computer",
            "min_cgpa": 8.0,
            "max_cgpa": 9.0,
            "graduation_year_from": 2026,
            "graduation_year_to": 2026,
        },
    )

    assert response.status_code == 200, response.text
    rows = response.json()
    assert len(rows) == 1
    assert rows[0]["full_name"] == "Asha Rao"
    assert rows[0]["cgpa"] == 8.7
    assert "phone" not in rows[0]
    assert "email" not in rows[0]
    assert "linkedin_url" not in rows[0]


def test_candidate_search_keeps_recruiter_scope_and_student_opt_in(candidate_search):
    response = candidate_search["client"].get("/recruiters/students/search")

    assert response.status_code == 200, response.text
    names = {row["full_name"] for row in response.json()}
    assert names == {"Asha Rao", "Rohan Shah"}
    assert "Meera Nair" not in names
    assert "Dev Patel" not in names
    assert "Ira Das" not in names


def test_enabled_talent_pool_still_excludes_students_who_opted_out(candidate_search):
    candidate_search["set_talent_pool"](True)
    response = candidate_search["client"].get("/recruiters/students/search")

    assert response.status_code == 200, response.text
    names = {row["full_name"] for row in response.json()}
    assert names == {"Asha Rao", "Rohan Shah", "Dev Patel", "Ira Das"}
    assert "Meera Nair" not in names


def test_candidate_search_rejects_invalid_filter_ranges(candidate_search):
    client = candidate_search["client"]

    cgpa = client.get(
        "/recruiters/students/search",
        params={"min_cgpa": 9.0, "max_cgpa": 8.0},
    )
    years = client.get(
        "/recruiters/students/search",
        params={"graduation_year_from": 2028, "graduation_year_to": 2026},
    )

    assert cgpa.status_code == 422
    assert years.status_code == 422



def test_candidate_dossier_returns_only_recruiter_owned_records_and_shared_resume_evidence(candidate_search):
    response = candidate_search["client"].get(
        "/recruiters/students/" + candidate_search["own_candidate_id"] + "/intelligence"
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    candidate = payload["candidate"]
    assert candidate["full_name"] == "Asha Rao"
    assert candidate["skills"] == ["Python", "SQL"]
    assert "phone" not in candidate
    assert "email" not in candidate

    resume = payload["resume"]
    assert resume["parsed"] is True
    assert resume["summary"].startswith("Backend engineering student")
    assert resume["experience"][0]["company"] == "Acme Labs"
    assert resume["education"][0]["degree"] == "B.Tech"
    assert resume["certifications"] == ["AWS Cloud Practitioner"]
    assert resume["evidence_review"]["current"] is True
    assert resume["evidence_review"]["resume_score"] == 84
    assert resume["evidence_review"]["role_score"] == 79
    assert "email" not in resume

    assert len(payload["applications"]) == 1
    assert payload["applications"][0]["job_title"] == "Backend Engineer"
    assert len(payload["interviews"]) == 1
    assert payload["interviews"][0]["round_name"] == "Technical Round"
    assert payload["interviews"][0]["evaluation"]["human_reviewed"] is True
    assert payload["interviews"][0]["evaluation"]["recommendation"] == "Proceed"
    assert len(payload["offers"]) == 1
    assert payload["offers"][0]["ctc_lpa"] == 8.5
    assert "mock_interviews" not in payload
    assert "private practice" not in json.dumps(payload).lower()
    assert "your own jobs" in payload["privacy_note"].lower()


def test_candidate_dossier_denies_candidates_who_opted_out(candidate_search):
    response = candidate_search["client"].get(
        "/recruiters/students/" + candidate_search["opted_out_candidate_id"] + "/intelligence"
    )
    assert response.status_code == 404


def test_candidate_intelligence_ui_is_mirrored_and_uses_authorized_dossier():
    root = Path(__file__).resolve().parents[1]
    app_js = (root / "app/static/app.js").read_text(encoding="utf-8")
    public_js = (root / "public/static/app-core.js").read_text(encoding="utf-8")

    assert app_js == public_js
    assert "/intelligence" in app_js
    assert "Employer interviews and evaluations" in app_js
    assert "private student mock-interview practice sessions" not in app_js.lower()
    assert "candidate dossier" in app_js.lower()



def test_candidate_comparison_returns_side_by_side_recruiter_owned_evidence(candidate_search):
    response = candidate_search["client"].post(
        "/recruiters/students/compare",
        json={
            "student_ids": [
                candidate_search["own_candidate_id"],
                candidate_search["second_own_candidate_id"],
            ]
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert len(payload["candidates"]) == 2
    by_name = {row["candidate"]["full_name"]: row for row in payload["candidates"]}

    first = by_name["Asha Rao"]
    assert first["candidate"]["cgpa"] == 8.7
    assert first["resume"]["available"] is True
    assert first["resume"]["evidence_review"]["document_score"] == 84
    assert first["resume"]["evidence_review"]["role_evidence_score"] == 79
    assert first["recruiter_activity"]["application_count"] == 1
    reasoning = first["recruiter_activity"]["applications"][0]["ai_match_reasoning"]
    assert "asha.personal@example.test" not in reasoning
    assert "+91 98765 43210" not in reasoning
    assert first["recruiter_activity"]["applications"][0]["job_title"] == "Backend Engineer"
    assert first["recruiter_activity"]["interview_round_count"] == 1
    assert first["recruiter_activity"]["human_evaluation_count"] == 1
    assert first["recruiter_activity"]["average_human_evaluation"] == {
        "technical_knowledge": 8.0,
        "communication": 9.0,
        "problem_solving": 8.0,
        "role_fit": 9.0,
    }

    second = by_name["Rohan Shah"]
    assert second["resume"]["available"] is False
    assert second["resume"]["evidence_review"]["document_score"] is None
    assert second["recruiter_activity"]["application_count"] == 1
    assert second["recruiter_activity"]["interview_round_count"] == 0
    assert second["recruiter_activity"]["human_evaluation_count"] == 0
    assert all(value is None for value in second["recruiter_activity"]["average_human_evaluation"].values())

    privacy_note = payload["privacy_note"].lower()
    non_disclaimer_payload = dict(payload)
    non_disclaimer_payload["privacy_note"] = ""
    serialized = json.dumps(non_disclaimer_payload).lower()
    assert "private-contact-number" not in serialized
    assert "should-not-be-exposed@example.test" not in serialized
    assert "other employer role" not in serialized
    assert "other employer round" not in serialized
    assert "private practice question" not in serialized
    assert "private practice answer" not in serialized
    assert "private practice feedback" not in serialized
    assert "student practice" not in serialized
    assert "mock_interviews" not in payload
    assert "private student practice sessions are excluded" in privacy_note
    assert "automatic winner" in payload["comparison_note"].lower()


@pytest.mark.parametrize("candidate_key", ["opted_out_candidate_id", "other_recruiter_candidate_id"])
def test_candidate_comparison_hides_opted_out_and_other_recruiter_candidates(candidate_search, candidate_key):
    response = candidate_search["client"].post(
        "/recruiters/students/compare",
        json={
            "student_ids": [
                candidate_search["own_candidate_id"],
                candidate_search[candidate_key],
            ]
        },
    )

    assert response.status_code == 404


def test_candidate_comparison_allows_talent_pool_candidates_but_marks_missing_evidence(candidate_search):
    candidate_search["set_talent_pool"](True)
    response = candidate_search["client"].post(
        "/recruiters/students/compare",
        json={
            "student_ids": [
                candidate_search["own_candidate_id"],
                candidate_search["unconnected_candidate_id"],
            ]
        },
    )

    assert response.status_code == 200, response.text
    rows = response.json()["candidates"]
    unconnected = next(row for row in rows if row["candidate"]["full_name"] == "Ira Das")
    assert unconnected["recruiter_activity"]["application_count"] == 0
    assert unconnected["recruiter_activity"]["interview_round_count"] == 0
    assert unconnected["resume"]["available"] is False


@pytest.mark.parametrize(
    "student_ids",
    [
        [],
        ["one"],
        ["one", "one"],
        ["one", "two", "three", "four", "five"],
        ["one", " "],
    ],
)
def test_candidate_comparison_rejects_invalid_selection(student_ids, candidate_search):
    response = candidate_search["client"].post(
        "/recruiters/students/compare",
        json={"student_ids": student_ids},
    )

    assert response.status_code == 422


def test_candidate_search_matches_older_profiles_after_filtering(candidate_search):
    candidate_search["set_talent_pool"](True)
    with candidate_search["sessions"]() as db:
        older_candidate = db.get(StudentProfile, candidate_search["own_candidate_id"])
        older_candidate.target_role = "Contract Search Test Role"
        future = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=1)
        users = [
            User(email=f"recent-{index}@example.test", username=f"recent-{index}",
                 hashed_password="test-only", role=UserRole.student)
            for index in range(501)
        ]
        db.add_all(users)
        db.flush()
        db.add_all([
            StudentProfile(user_id=user.id, full_name="Recent candidate", placement_opt_in=True,
                           updated_at=future, skills_json='["Python tooling"]')
            for user in users
        ])
        db.commit()

    response = candidate_search["client"].get(
        "/recruiters/students/search",
        params={"skills": " python ", "desired_role": "contract search test", "limit": 1},
    )
    assert response.status_code == 200
    assert [row["id"] for row in response.json()] == [candidate_search["own_candidate_id"]]


def test_private_practice_is_not_listed_as_employer_interview_evidence(candidate_search):
    response = candidate_search["client"].get(
        f'/recruiters/students/{candidate_search["own_candidate_id"]}/interviews'
    )
    assert response.status_code == 200
    assert response.json() == []


def test_candidate_workspace_requires_current_recruiter_verification(candidate_search):
    with candidate_search["sessions"]() as db:
        recruiter = db.get(RecruiterProfile, candidate_search["recruiter_profile_id"])
        recruiter.is_verified = False
        db.commit()

    client = candidate_search["client"]
    candidate_url = f'/recruiters/students/{candidate_search["own_candidate_id"]}'
    for suffix in ("", "/resume", "/interviews", "/intelligence"):
        assert client.get(candidate_url + suffix).status_code == 403
