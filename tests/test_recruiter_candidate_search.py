from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.dependencies import require_recruiter
from app.models import Application, Job, RecruiterProfile, StudentProfile, User, UserRole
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
    db.add_all([
        Application(student_id=own_candidate.id, job_id=own_job.id),
        Application(student_id=second_own_candidate.id, job_id=own_job.id),
        Application(student_id=opted_out_candidate.id, job_id=own_job.id),
        Application(student_id=other_recruiter_candidate.id, job_id=other_job.id),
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
            "set_talent_pool": lambda enabled: setattr(recruiters.settings, "allow_talent_pool_search", enabled),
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
