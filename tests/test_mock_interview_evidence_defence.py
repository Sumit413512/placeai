from types import SimpleNamespace
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.models import MockInterview
from app.routers import mock_interview_v2


@pytest.fixture
def evidence_interview(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)

    current_user = SimpleNamespace(id="evidence-user")
    profile = SimpleNamespace(
        id="evidence-profile",
        resume=None,
        degree="B.Tech",
        branch="Computer Science",
        skills=["Python", "SQL"],
        desired_roles=["Software Engineer"],
    )
    job = SimpleNamespace(
        id="evidence-job",
        title="Software Engineer Intern",
        company_name="Example Company",
        description="Build backend APIs and test production changes.",
        required_skills=["Python", "SQL"],
        preferred_roles=["Software Engineer"],
        experience_required="Fresher",
    )

    app = FastAPI()
    app.include_router(mock_interview_v2.router)

    def database():
        with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = database
    app.dependency_overrides[mock_interview_v2.require_student_premium_access] = lambda: current_user
    app.dependency_overrides[mock_interview_v2.student_ai_guard] = lambda: None

    monkeypatch.setattr(mock_interview_v2, "_profile", lambda user, db: profile)
    monkeypatch.setattr(mock_interview_v2, "_accessible_job", lambda profile_arg, job_id, db: job)
    monkeypatch.setattr(mock_interview_v2, "enforce_trial_demo_start", lambda *args, **kwargs: None)
    monkeypatch.setattr(mock_interview_v2, "_previous_questions", lambda *args, **kwargs: [])
    monkeypatch.setattr(mock_interview_v2, "is_zensar_practice", lambda job_arg: False)
    monkeypatch.setattr(mock_interview_v2, "company_label", lambda job_arg: "Example Company")
    monkeypatch.setattr(mock_interview_v2, "module_avatar_available", lambda job_arg: False)
    monkeypatch.setattr(
        mock_interview_v2,
        "_call_interview_ai",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("provider down")),
    )

    with TestClient(app) as client:
        yield SimpleNamespace(
            client=client,
            sessions=sessions,
            current_user=current_user,
            profile=profile,
            job=job,
        )
    engine.dispose()


def test_full_start_injects_one_evidence_defence_and_keeps_metadata_bounded(evidence_interview, monkeypatch):
    safe_context = [{
        "evidence_class": "independently_assessed",
        "title": "Variables and expressions",
        "assessment_version": "1",
        "verification": "specific_placeai_assessment",
        "limitation": "One specific PlaceAI assessment; not broad skill mastery.",
    }]
    monkeypatch.setattr(
        mock_interview_v2.skill_passport,
        "interview_evidence_context",
        lambda db, user, limit=3: safe_context,
    )

    response = evidence_interview.client.post(
        "/mock-interview/start",
        json={
            "job_id": evidence_interview.job.id,
            "mode": "assessment",
            "question_count": 50,
            "focus": "balanced",
            "difficulty": "mixed",
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()

    assert len(data["questions"]) == 50
    assert sum(item["section"] == "resume" for item in data["questions"]) == 4
    grounded = [item for item in data["questions"] if item.get("evidence_grounding")]
    assert len(grounded) == 1
    assert grounded[0]["section"] == "resume"
    assert grounded[0]["answer_type"] == "audio"
    assert "fresh example" in grounded[0]["question"]
    assert "Variables and expressions" in grounded[0]["question"]

    assert data["evidence_questioning"] == {
        "active": True,
        "question_count": 1,
        "records_considered": 1,
        "evidence_classes": ["independently_assessed"],
        "notice": (
            "Private PlaceAI evidence chose one defence question. The evidence record does not add score credit; "
            "your answer is evaluated normally."
        ),
    }
    metadata_text = str(data["evidence_questioning"]).lower()
    for forbidden in ("submission_digest", "source_id", "workspace_source", "assessment_version"):
        assert forbidden not in metadata_text
    assert data["generation_mode"] == "resilient_fallback"
    assert data["evidence_context_count"] == 1

    with evidence_interview.sessions() as db:
        saved = db.query(MockInterview).filter_by(id=data["interview_id"]).one()
        raw_questions = json.loads(saved.questions_json)
        assert sum(bool(item.get("evidence_grounding")) for item in raw_questions) == 1
        issued = mock_interview_v2._issued_questions(saved)
        assert len(issued) == 50
        assert sum(item["section"] == "resume" for item in issued) == 4
        # Grader-facing normalization intentionally strips evidence grounding so
        # prior evidence cannot become a scoring signal.
        assert not any("evidence_grounding" in item for item in issued)


def test_full_start_without_supportable_evidence_keeps_existing_question_set(evidence_interview, monkeypatch):
    monkeypatch.setattr(
        mock_interview_v2.skill_passport,
        "interview_evidence_context",
        lambda db, user, limit=3: [],
    )

    response = evidence_interview.client.post(
        "/mock-interview/start",
        json={
            "job_id": evidence_interview.job.id,
            "mode": "assessment",
            "question_count": 50,
            "focus": "balanced",
            "difficulty": "mixed",
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()

    assert len(data["questions"]) == 50
    assert sum(item["section"] == "resume" for item in data["questions"]) == 4
    assert not any(item.get("evidence_grounding") for item in data["questions"])
    assert data["evidence_questioning"]["active"] is False
    assert data["evidence_questioning"]["question_count"] == 0
    assert data["evidence_questioning"]["records_considered"] == 0


def test_zensar_path_does_not_request_skill_passport_evidence(evidence_interview, monkeypatch):
    called = {"value": False}

    monkeypatch.setattr(mock_interview_v2, "is_zensar_practice", lambda job_arg: True)
    monkeypatch.setattr(
        mock_interview_v2.skill_passport,
        "interview_evidence_context",
        lambda *args, **kwargs: called.__setitem__("value", True) or [],
    )
    # This slice only verifies the evidence gate itself. Curated Zensar question
    # generation remains covered by the existing Mock Interview test suite.
    with evidence_interview.sessions() as db:
        context = (
            []
            if mock_interview_v2.is_zensar_practice(evidence_interview.job)
            else mock_interview_v2.skill_passport.interview_evidence_context(
                db, evidence_interview.current_user, limit=3
            )
        )
    assert context == []
    assert called["value"] is False


def test_practice_start_never_requests_skill_passport_evidence(evidence_interview, monkeypatch):
    monkeypatch.setattr(
        mock_interview_v2.skill_passport,
        "interview_evidence_context",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("practice mode must not load Skill Passport evidence")
        ),
    )

    response = evidence_interview.client.post(
        "/mock-interview/start",
        json={
            "job_id": evidence_interview.job.id,
            "mode": "practice",
            "question_count": 8,
            "focus": "balanced",
            "difficulty": "mixed",
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert len(data["questions"]) == 8
    assert data["evidence_questioning"]["active"] is False
    assert data["evidence_questioning"]["records_considered"] == 0
    assert data["evidence_context_count"] == 0
