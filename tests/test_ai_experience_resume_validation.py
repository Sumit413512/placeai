from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.app import app
from app.database import Base, get_db
from app.models import Resume, StudentProfile, User, UserRole
from app.student_entitlements import require_student_premium_access
from app.ai_rate_limit import student_ai_guard
from app.routers import ai_experience


VALID_DATA = {
    "skills": ["Python", "SQL", "Python"],
    "experience": [{"company": "Acme", "role": "Developer", "duration": "1 year", "description": "Built APIs"}],
    "education": [{"institution": "Northstar", "degree": "B.Tech", "field": "Computer Science", "year": 2026}],
    "certifications": ["Cloud Practitioner"],
    "languages": ["English"],
    "summary": "A factual software engineering graduate with API development experience.",
}


@pytest.fixture
def live_resume_context(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    db = sessions()

    user = User(
        email="resume-parser@example.test",
        username="resume-parser-student",
        hashed_password="test-only",
        role=UserRole.student,
        is_active=True,
    )
    db.add(user)
    db.flush()
    profile = StudentProfile(user_id=user.id, full_name="Test Student")
    profile.skills = ["Manually Entered Skill"]
    profile.certifications = ["Existing Certification"]
    profile.resume = Resume(
        original_filename="resume.pdf",
        filepath="test-resume.pdf",
        is_parsed=False,
        ai_parsed_data_json=json.dumps({"summary": "previous valid resume"}),
    )
    db.add(profile)
    db.commit()

    def database():
        with sessions() as session:
            yield session

    app.dependency_overrides[get_db] = database
    app.dependency_overrides[require_student_premium_access] = lambda: user
    app.dependency_overrides[student_ai_guard] = lambda: None

    provider = {"raw": json.dumps(VALID_DATA)}
    monkeypatch.setattr(ai_experience, "read_file_bytes", lambda _db, _path: b"synthetic-pdf")
    monkeypatch.setattr(ai_experience, "extract_resume_text", lambda _data: "Readable test resume text " * 10)
    monkeypatch.setattr(ai_experience, "call_ai_text", lambda *_args, **_kwargs: provider["raw"])

    with TestClient(app) as client:
        yield {
            "client": client,
            "db": db,
            "sessions": sessions,
            "user": user,
            "profile_id": profile.id,
            "resume_id": profile.resume.id,
            "provider": provider,
        }

    app.dependency_overrides.clear()
    db.close()
    engine.dispose()


def _saved(context):
    with context["sessions"]() as db:
        profile = db.get(StudentProfile, context["profile_id"])
        resume = db.get(Resume, context["resume_id"])
        return {
            "skills": list(profile.skills or []),
            "certifications": list(profile.certifications or []),
            "resume_data": resume.ai_parsed_data,
            "is_parsed": resume.is_parsed,
        }


def test_live_application_route_is_the_v2_resume_parser(live_resume_context):
    route = next(
        route for route in app.routes
        if getattr(route, "path", None) == "/ai/parse-resume"
        and "POST" in getattr(route, "methods", set())
    )
    assert route.endpoint is ai_experience.parse_resume_v2

    response = live_resume_context["client"].post("/ai/parse-resume")
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["skills"] == ["Python", "SQL"]
    saved = _saved(live_resume_context)
    assert saved["is_parsed"] is True
    assert saved["resume_data"]["skills"] == ["Python", "SQL"]
    assert saved["skills"] == ["Manually Entered Skill", "Python", "SQL"]
    assert saved["certifications"] == ["Existing Certification", "Cloud Practitioner"]


@pytest.mark.parametrize(
    "raw",
    [
        None,
        "",
        "   ",
        "not-json",
        "[]",
        "null",
        json.dumps({"skills": "Python"}),
        json.dumps({"skills": ["Python"], "experience": [None]}),
        json.dumps({"skills": ["Python"], "education": [{"institution": []}]}),
        json.dumps({"skills": ["Python"], "summary": {"private": "object"}}),
        json.dumps({"skills": [True]}),
        json.dumps({"skills": [], "experience": [], "education": [], "certifications": [], "languages": [], "summary": ""}),
    ],
)
def test_live_parser_rejects_bad_ai_payload_without_mutating_existing_data(live_resume_context, raw):
    before = _saved(live_resume_context)
    live_resume_context["provider"]["raw"] = raw
    response = live_resume_context["client"].post("/ai/parse-resume")
    assert response.status_code == 502, response.text
    assert _saved(live_resume_context) == before


def test_live_parser_commit_failure_rolls_back_and_returns_generic_503(
    live_resume_context,
    monkeypatch,
    caplog,
):
    original_commit = Session.commit
    original_rollback = Session.rollback
    rollback_calls = {"count": 0}

    def fail_after_flush(session):
        session.flush()
        raise SQLAlchemyError("candidate@example.test SECRET_SQL_PARAMETER")

    def count_rollback(session):
        rollback_calls["count"] += 1
        return original_rollback(session)

    before = _saved(live_resume_context)
    monkeypatch.setattr(Session, "commit", fail_after_flush)
    monkeypatch.setattr(Session, "rollback", count_rollback)
    response = live_resume_context["client"].post("/ai/parse-resume")

    assert response.status_code == 503
    assert response.json()["detail"] == "Resume data could not be saved. Please try again."
    assert rollback_calls["count"] >= 1
    assert "candidate@example.test" not in caplog.text
    assert "SECRET_SQL_PARAMETER" not in caplog.text

    monkeypatch.setattr(Session, "commit", original_commit)
    monkeypatch.setattr(Session, "rollback", original_rollback)
    assert _saved(live_resume_context) == before
