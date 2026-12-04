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
        db.add_all(accounts); db.commit()
        headers = [{"Authorization": "Bearer " + create_access_token(u.email, u.auth_version or 1)} for u in accounts]
    app = FastAPI()
    app.include_router(coding_lab.router); app.include_router(builder_lab.router)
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
    source = "price = 7\nquantity = 4\ntotal = price * quantity\nprint(total)"
    assert c.post(url+"/submit", headers=h, json={"source": source}).json()["passed"]
    assert c.post("/coding-lab/run", headers=h, json={"source":"import os"}).status_code == 422
    assert c.post("/coding-lab/run", headers=h, json={"source":"for i in (1).bad(4):\n    print(i)"}).status_code == 422
    p = c.get("/coding-lab/progress", headers=h).json()["concepts"][key]
    assert p == {"predictions": 1, "correct_predictions": 1, "challenges": 1, "passed_challenges": 1}
    assert c.get("/coding-lab/progress", headers=lab.other).json()["concepts"][key]["predictions"] == 0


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
    assert c.get(path, headers=h).json()["tasks"][0]["completed"]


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


def test_unready_production_schema_is_fail_closed(lab, monkeypatch):
    monkeypatch.setattr(coding_lab, "storage_ready", lambda db: False)
    status = lab.client.get("/coding-lab/status", headers=lab.owner)
    assert status.status_code == 200 and not status.json()["enabled"]
    assert not status.json()["persistence"]
    assert lab.client.get("/coding-lab/lessons", headers=lab.owner).status_code == 503
    assert lab.client.get("/builder-lab/projects", headers=lab.owner).status_code == 503
