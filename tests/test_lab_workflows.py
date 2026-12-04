from types import SimpleNamespace
from uuid import uuid4
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, get_db
from app.models import User, UserRole
from app.utils import create_access_token
from app.routers import coding_lab, builder_lab


@pytest.fixture
def lab(monkeypatch):
    monkeypatch.setattr(coding_lab, "enabled", lambda: True)
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    with sessions() as db:
        accounts = [User(username=f"test-lab-{i}", email=f"lab-{i}@example.invalid", hashed_password="local-test",
                         role=role, is_active=True, email_verified=True)
                    for i, role in enumerate([UserRole.student, UserRole.student, UserRole.recruiter])]
        db.add_all(accounts)
        db.commit()
        headers = [{"Authorization": "Bearer " + create_access_token(u.email, u.auth_version or 1)} for u in accounts]
    app = FastAPI()
    app.include_router(coding_lab.router)
    app.include_router(builder_lab.router)
    def database():
        with sessions() as session:
            yield session
    app.dependency_overrides[get_db] = database
    with TestClient(app) as client:
        yield SimpleNamespace(client=client, owner=headers[0], other=headers[1], recruiter=headers[2])
    engine.dispose()


def test_role_and_release_gates(lab, monkeypatch):
    assert lab.client.get("/coding-lab/lessons").status_code == 401
    assert lab.client.get("/coding-lab/lessons", headers=lab.recruiter).status_code == 403
    assert lab.client.get("/builder-lab/projects", headers=lab.recruiter).status_code == 403
    monkeypatch.setattr(coding_lab, "enabled", lambda: False)
    assert lab.client.get("/coding-lab/lessons", headers=lab.owner).status_code == 404
    assert lab.client.get("/builder-lab/projects", headers=lab.owner).status_code == 404


def test_prediction_challenge_idempotency_and_privacy(lab):
    c, h = lab.client, lab.owner
    key = "python.variables.v1"
    url = f"/coding-lab/lessons/{key}"
    request_id = str(uuid4())
    payload = {"request_id": request_id, "value": 15}
    for _ in range(2):
        r = c.post(url+"/predict", headers=h, json=payload)
        assert r.status_code == 200 and r.json()["correct"]
    assert c.post(url+"/predict", headers=h, json={**payload, "value": 5}).status_code == 409
    hint_request = str(uuid4())
    hint = c.post(url+"/hint", headers=h, json={"request_id":hint_request,"level":1})
    assert hint.status_code == 200 and hint.json()["level"] == 1
    assert not hint.json()["complete_solution"]
    assert c.post(url+"/hint", headers=h, json={"request_id":hint_request,"level":2}).status_code == 409
    source = "price = 7\nquantity = 4\ntotal = price * quantity\nprint(total)"
    assert c.post(url+"/submit", headers=h, json={"source": source}).json()["passed"]
    # A duplicate correct payload with a new request ID is still one unique challenge.
    assert c.post(url+"/submit", headers=h, json={"source": source}).json()["passed"]
    assert c.post("/coding-lab/run", headers=h, json={"source":"import os"}).status_code == 422
    assert c.post("/coding-lab/run", headers=h, json={"source":"for i in (1).bad(4):\n    print(i)"}).status_code == 422
    p = c.get("/coding-lab/progress", headers=h).json()["concepts"][key]
    assert p == {"predictions": 1, "correct_predictions": 1, "challenges": 1, "passed_challenges": 1,
                 "hints_used": 1, "practice_status": "demonstrated"}
    progress = c.get("/coding-lab/progress", headers=h).json()
    assert progress["recommended_lesson_id"] == "python.loops.v1"
    assert c.get("/coding-lab/progress", headers=lab.other).json()["concepts"][key]["predictions"] == 0


def test_function_lesson_is_served_checked_and_prerequisite_aware(lab):
    c, h = lab.client, lab.owner
    lessons = c.get("/coding-lab/lessons", headers=h).json()["lessons"]
    function = next(item for item in lessons if item["id"] == "python.functions.v1")
    assert function["title"] == "Functions and parameters"
    assert "expected" not in function and "required_events" not in function
    prediction = c.post("/coding-lab/lessons/python.functions.v1/predict", headers=h,
                        json={"request_id": str(uuid4()), "value": 12})
    assert prediction.status_code == 200 and prediction.json()["correct"]
    source = "def increase(score):\n    updated = score + 5\n    return updated\nresult = increase(10)\nprint(result)"
    checked = c.post("/coding-lab/lessons/python.functions.v1/submit", headers=h,
                     json={"request_id": str(uuid4()), "source": source})
    assert checked.status_code == 200 and checked.json()["passed"]
    progress = c.get("/coding-lab/progress", headers=h).json()["concepts"]["python.functions.v1"]
    assert progress["practice_status"] == "practicing"


def test_builder_project_task_and_owner_isolation(lab):
    c, h = lab.client, lab.owner
    body = {"request_id": str(uuid4()), "title":"Campus tracker", "problem":"Students need to track assignments."}
    r = c.post("/builder-lab/projects", headers=h, json=body)
    assert r.status_code == 201, r.text
    project = r.json()
    assert c.post("/builder-lab/projects", headers=h, json=body).json() == project
    path = "/builder-lab/projects/" + project["id"]
    task = {"request_id": str(uuid4()), "title":"Calculate totals", "concept_id":"python.loops.v1"}
    r = c.post(path+"/tasks", headers=h, json=task)
    assert r.status_code == 201, r.text
    item = r.json()
    assert c.post(path+"/tasks", headers=h, json=task).json() == item
    assert c.post(path+"/tasks", headers=h, json={**task,"title":"Different"}).status_code == 409
    assert c.get(path, headers=lab.other).status_code == 404
    assert c.get("/builder-lab/projects", headers=lab.other).json() == {"items":[]}
    assert c.post(path+"/tasks", headers=lab.other, json=task).status_code == 404
    update_path = path+"/tasks/"+item["id"]
    assert c.patch(update_path, headers=lab.other, json={"completed":True}).status_code == 404
    assert c.patch(update_path, headers=h, json={"completed":"true"}).status_code == 422
    assert c.patch(update_path, headers=h, json={"completed":True}).json()["completed"]
    detail = c.get(path, headers=h).json()
    assert detail["tasks"][0]["completed"]
    assert detail["evidence"] == {"tasks_total":1, "tasks_completed":1,
                                  "linked_concepts":["python.loops.v1"], "practiced_concepts":[],
                                  "basis":"Owner task records and server-checked Coding Lab challenge evidence."}


def test_production_gate_requires_explicit_opt_in_and_postgres(monkeypatch):
    settings = SimpleNamespace(is_production=True, database_url="postgresql+psycopg://unused")
    monkeypatch.setattr(coding_lab, "get_settings", lambda: settings)
    monkeypatch.setenv("VERCEL_ENV", "production")
    monkeypatch.delenv("PLACEAI_LABS_ENABLED", raising=False)
    assert not coding_lab.enabled()
    monkeypatch.setenv("PLACEAI_LABS_ENABLED", "1")
    assert coding_lab.enabled()
    settings.database_url = "sqlite://"
    assert not coding_lab.enabled()
    settings.database_url = "postgresql+psycopg://unused"
    monkeypatch.setenv("VERCEL_ENV", "preview")
    assert not coding_lab.enabled()


def test_review_preview_branch_is_explicitly_scoped(monkeypatch):
    settings = SimpleNamespace(is_production=False, environment="production", running_on_vercel=True,
                               database_url="sqlite://")
    monkeypatch.setattr(coding_lab, "get_settings", lambda: settings)
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_ENV", "preview")
    monkeypatch.setenv("VERCEL_GIT_COMMIT_REF", "feat/placeai-labs-evidence-slice-20261204")
    assert coding_lab.enabled()
    monkeypatch.setenv("VERCEL_GIT_COMMIT_REF", "feat/placeai-labs-unreviewed")
    assert not coding_lab.enabled()
    monkeypatch.setenv("VERCEL_GIT_COMMIT_REF", "unreviewed-feature")
    assert not coding_lab.enabled()


def test_practice_state_derivation_does_not_depend_on_lesson_order():
    lessons = {
        "advanced": {"prerequisites": ["foundation"]},
        "foundation": {"prerequisites": []},
    }
    result = {
        key: {"predictions": 1, "correct_predictions": 1, "challenges": 1,
              "passed_challenges": 1, "hints_used": 0, "practice_status": "not_started"}
        for key in lessons
    }
    demonstrated = coding_lab.derive_practice_states(result, lessons)
    assert demonstrated == {"foundation", "advanced"}
    assert result["foundation"]["practice_status"] == "demonstrated"
    assert result["advanced"]["practice_status"] == "demonstrated"


def test_unready_production_schema_is_fail_closed(lab, monkeypatch):
    monkeypatch.setattr(coding_lab, "storage_ready", lambda db: False)
    status = lab.client.get("/coding-lab/status", headers=lab.owner)
    assert status.status_code == 200 and not status.json()["enabled"]
    assert not status.json()["persistence"]
    assert lab.client.get("/coding-lab/lessons", headers=lab.owner).status_code == 503
    assert lab.client.get("/builder-lab/projects", headers=lab.owner).status_code == 503
