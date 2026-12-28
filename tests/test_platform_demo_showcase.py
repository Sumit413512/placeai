from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.dependencies import require_platform_admin
from app.models import User, UserRole
from app.routers import platform


@pytest.fixture
def platform_admin_client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine, tables=[User.__table__])
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    admin_db = sessions()
    admin = User(
        email="platform-admin@example.test",
        username="platform-admin",
        hashed_password="test-only",
        role=UserRole.platform_admin,
        is_active=True,
        email_verified=True,
    )
    admin_db.add(admin)
    admin_db.commit()

    def database():
        with sessions() as db:
            yield db

    app = FastAPI()
    app.include_router(platform.router)
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[require_platform_admin] = lambda: admin
    monkeypatch.setattr(platform, "record_audit", lambda *args, **kwargs: None)
    try:
        with TestClient(app) as client:
            yield client, sessions
    finally:
        app.dependency_overrides.clear()
        admin_db.close()
        engine.dispose()


def test_platform_admin_can_create_demo_workspace_and_get_a_one_time_password(
    platform_admin_client, monkeypatch
):
    client, _sessions = platform_admin_client
    captured = {}

    def fake_seed(db, **kwargs):
        captured.update(kwargs)
        return {
            "job_id": "demo-job-id",
            "total_candidates": 100,
            "new_candidates": 20,
            "already_existing": 0,
            "applications_created_or_updated": 20,
            "batch_start": 1,
            "batch_end": 20,
            "batch_size": 20,
            "is_complete": False,
        }

    monkeypatch.setattr(platform, "seed_showcase", fake_seed)
    response = client.post("/platform/demo-showcase/seed")

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total_candidates"] == 100
    assert payload["new_candidates"] == 100
    assert payload["recruiter_email"] == "showcase-recruiter@placeai.test"
    assert len(payload["temporary_password"]) >= 24
    assert captured["organization_slug"] == "placeai-demo-campus"
    assert captured["create_workspace"] is True
    assert captured["execute"] is True
    assert captured["recruiter_password"] == payload["temporary_password"]
    assert captured["start_number"] == 1
    assert captured["batch_size"] == 20
    assert payload["batch_count"] == 5
    assert "fictional" in payload["notice"]


def test_later_batch_requires_the_first_batch_to_create_demo_workspace(platform_admin_client, monkeypatch):
    client, _sessions = platform_admin_client
    called = []
    monkeypatch.setattr(platform, "seed_showcase", lambda *args, **kwargs: called.append(True))
    response = client.post("/platform/demo-showcase/seed?batch_number=2")
    assert response.status_code == 409
    assert called == []


def test_demo_refresh_rotates_password_even_when_recruiter_already_exists(
    platform_admin_client, monkeypatch
):
    client, sessions = platform_admin_client
    with sessions() as db:
        db.add(User(
            email="showcase-recruiter@placeai.test",
            username="showcase-recruiter",
            hashed_password="old-test-hash",
            role=UserRole.recruiter,
            is_active=True,
            email_verified=True,
        ))
        db.commit()

    captured = {}

    def fake_seed(db, **kwargs):
        captured.update(kwargs)
        return {
            "job_id": "demo-job-id",
            "total_candidates": 100,
            "new_candidates": 0,
            "already_existing": 100,
            "applications_created_or_updated": 100,
        }

    monkeypatch.setattr(platform, "seed_showcase", fake_seed)
    response = client.post("/platform/demo-showcase/seed")

    assert response.status_code == 200, response.text
    payload = response.json()
    assert len(payload["temporary_password"]) >= 24
    assert captured["recruiter_password"] == payload["temporary_password"]
    assert payload["already_existing"] == 100
