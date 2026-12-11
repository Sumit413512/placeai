from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import virtual_company_engine as simulation
from app.database import Base, get_db
from app.models import User, UserRole
from app.routers import coding_lab, virtual_company
from app.utils import create_access_token
from app.virtual_company_models import VirtualCompanySession


@pytest.fixture
def company(monkeypatch):
    monkeypatch.setattr(coding_lab, "enabled", lambda: True)
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    with sessions() as db:
        accounts = [
            User(
                username=f"virtual-company-{i}",
                email=f"virtual-company-{i}@example.invalid",
                hashed_password="local-test",
                role=role,
                is_active=True,
                email_verified=True,
            )
            for i, role in enumerate([UserRole.student, UserRole.student, UserRole.recruiter])
        ]
        db.add_all(accounts)
        db.commit()
        headers = [
            {"Authorization": "Bearer " + create_access_token(user.email, user.auth_version or 1)}
            for user in accounts
        ]

    app = FastAPI()
    app.include_router(virtual_company.router)

    def database():
        with sessions() as session:
            yield session

    app.dependency_overrides[get_db] = database
    with TestClient(app) as client:
        yield SimpleNamespace(
            client=client,
            owner=headers[0],
            other=headers[1],
            recruiter=headers[2],
            sessions=sessions,
        )
    engine.dispose()


def test_scenario_engine_reproduces_real_bug_and_rejects_spoofing():
    scenario = simulation.public_scenario()
    assert scenario["simulated"] is True
    assert scenario["ticket_id"] == "CART-214"
    assert "employment" in scenario["onboarding"].lower()
    for private_key in ("broken_source", "review_request", "evaluator_version"):
        assert private_key not in scenario

    reproduced = simulation.reproduce()
    assert reproduced["bug_reproduced"]
    assert reproduced["actual"] == 28
    assert reproduced["required"] == 75

    hardcoded = """unit_price = 25

def line_total(quantity):
    return 75

print(line_total(3))"""
    assert not simulation.evaluate_initial_patch(hardcoded)["passed"]

    fixed = """unit_price = 25

def line_total(quantity):
    return unit_price * quantity

print(line_total(3))"""
    initial = simulation.evaluate_initial_patch(fixed)
    assert initial["passed"]
    assert initial["review_request"]
    assert not simulation.evaluate_review_patch(fixed)["passed"]

    guarded = """unit_price = 25

def line_total(quantity):
    if quantity < 0:
        quantity = 0
    return unit_price * quantity

print(line_total(3))"""
    final = simulation.evaluate_review_patch(guarded)
    assert final["passed"]
    assert all(final["checks"].values())


def _start(client, headers):
    response = client.post(
        "/virtual-company/sessions",
        headers=headers,
        json={"request_id": str(uuid4()), "scenario_id": simulation.SCENARIO_ID},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_virtual_company_is_private_stateful_and_recoverable(company, monkeypatch):
    c, h = company.client, company.owner

    assert c.get("/virtual-company/scenario").status_code == 401
    assert c.get("/virtual-company/scenario", headers=company.recruiter).status_code == 403
    status = c.get("/virtual-company/status", headers=h)
    assert status.status_code == 200 and status.json()["enabled"] is True

    session = _start(c, h)
    session_id = session["id"]
    assert session["state"] == "onboarding"
    assert session["scenario"]["simulated"] is True
    assert session["workspace_source"] == simulation.BROKEN_SOURCE
    assert session["history"][-1]["event_type"] == "session_started"

    assert c.get(f"/virtual-company/sessions/{session_id}", headers=company.other).status_code == 404
    skipped = c.post(
        f"/virtual-company/sessions/{session_id}/reproduce",
        headers=h,
        json={"request_id": str(uuid4())},
    )
    assert skipped.status_code == 409

    onboarding_id = str(uuid4())
    acknowledged = c.post(
        f"/virtual-company/sessions/{session_id}/onboarding",
        headers=h,
        json={"request_id": onboarding_id},
    )
    assert acknowledged.status_code == 200
    assert acknowledged.json()["state"] == "investigating"
    assert c.post(
        f"/virtual-company/sessions/{session_id}/onboarding",
        headers=h,
        json={"request_id": onboarding_id},
    ).json()["state"] == "investigating"

    reproduce_id = str(uuid4())
    reproduced = c.post(
        f"/virtual-company/sessions/{session_id}/reproduce",
        headers=h,
        json={"request_id": reproduce_id},
    )
    assert reproduced.status_code == 200, reproduced.text
    assert reproduced.json()["session"]["state"] == "fixing"
    assert reproduced.json()["result"]["actual"] == 28
    assert reproduced.json()["result"]["required"] == 75

    active = c.get("/virtual-company/active", headers=h).json()["session"]
    assert active["id"] == session_id
    assert active["state"] == "fixing"

    assert c.post(
        f"/virtual-company/sessions/{session_id}/run",
        headers=h,
        json={"request_id": str(uuid4()), "source": "import os"},
    ).status_code == 422

    fixed = """unit_price = 25

def line_total(quantity):
    return unit_price * quantity

print(line_total(3))"""
    run_id = str(uuid4())
    run = c.post(
        f"/virtual-company/sessions/{session_id}/run",
        headers=h,
        json={"request_id": run_id, "source": fixed},
    )
    assert run.status_code == 200
    assert run.json()["result"]["output"][-1] == 75
    assert c.post(
        f"/virtual-company/sessions/{session_id}/run",
        headers=h,
        json={"request_id": run_id, "source": fixed + "\nprint(1)"},
    ).status_code == 409

    hardcoded = """unit_price = 25

def line_total(quantity):
    return 75

print(line_total(3))"""
    failed = c.post(
        f"/virtual-company/sessions/{session_id}/submit",
        headers=h,
        json={"request_id": str(uuid4()), "source": hardcoded},
    )
    assert failed.status_code == 200
    assert not failed.json()["result"]["passed"]
    assert "checks" not in failed.json()["result"]
    assert failed.json()["session"]["state"] == "fixing"

    initial_id = str(uuid4())
    initial = c.post(
        f"/virtual-company/sessions/{session_id}/submit",
        headers=h,
        json={"request_id": initial_id, "source": fixed},
    )
    assert initial.status_code == 200, initial.text
    assert initial.json()["result"]["passed"]
    assert "checks" not in initial.json()["result"]
    assert "negative quantities" in initial.json()["result"]["review_request"]
    assert initial.json()["session"]["state"] == "review"

    recovered = c.get(f"/virtual-company/sessions/{session_id}", headers=h).json()
    assert recovered["state"] == "review"
    assert "negative quantities" in recovered["review_request"]
    assert recovered["workspace_source"] == fixed
    assert recovered["attempt_count"] == 2

    review_fail = c.post(
        f"/virtual-company/sessions/{session_id}/submit",
        headers=h,
        json={"request_id": str(uuid4()), "source": fixed},
    )
    assert review_fail.status_code == 200
    assert not review_fail.json()["result"]["passed"]
    assert review_fail.json()["session"]["state"] == "review"

    guarded = """unit_price = 25

def line_total(quantity):
    if quantity < 0:
        quantity = 0
    return unit_price * quantity

print(line_total(3))"""
    final_id = str(uuid4())
    completed = c.post(
        f"/virtual-company/sessions/{session_id}/submit",
        headers=h,
        json={"request_id": final_id, "source": guarded},
    )
    assert completed.status_code == 200, completed.text
    payload = completed.json()
    assert payload["result"]["passed"]
    assert payload["session"]["state"] == "completed"
    evidence = payload["session"]["evidence"]
    assert evidence["mode"] == "simulated_workplace"
    assert evidence["scenario_version"] == "1"
    assert evidence["evaluator_version"] == "cart-214-v1"
    assert evidence["initial_patch_digest"] and len(evidence["initial_patch_digest"]) == 64
    assert evidence["final_patch_digest"] and len(evidence["final_patch_digest"]) == 64
    assert "not employment history" in evidence["claim"].lower()
    assert payload["session"]["attempt_count"] == 4

    monkeypatch.setattr(
        virtual_company.simulation,
        "evaluate_review_patch",
        lambda *_: (_ for _ in ()).throw(AssertionError("completed event must replay")),
    )
    replay = c.post(
        f"/virtual-company/sessions/{session_id}/submit",
        headers=h,
        json={"request_id": final_id, "source": guarded},
    )
    assert replay.status_code == 200
    assert replay.json()["result"]["passed"]
    assert replay.json()["session"]["state"] == "completed"
    assert c.post(
        f"/virtual-company/sessions/{session_id}/submit",
        headers=h,
        json={"request_id": final_id, "source": guarded + "\nprint(0)"},
    ).status_code == 409

    assert c.get("/virtual-company/active", headers=h).json()["session"] is None
    latest = c.get("/virtual-company/latest", headers=h).json()["session"]
    assert latest["id"] == session_id and latest["state"] == "completed"
    assert "not employment history" in latest["evidence"]["claim"].lower()
    new_session = _start(c, h)
    assert new_session["id"] != session_id
    assert new_session["state"] == "onboarding"

    with company.sessions() as db:
        row = db.get(VirtualCompanySession, session_id)
        assert row and row.state == "completed"
        assert row.initial_submission_digest
        assert row.final_submission_digest
        assert row.workspace_source == guarded


def test_same_start_request_is_idempotent_and_active_session_is_reused(company):
    c, h = company.client, company.owner
    request_id = str(uuid4())
    body = {"request_id": request_id, "scenario_id": simulation.SCENARIO_ID}
    first = c.post("/virtual-company/sessions", headers=h, json=body)
    second = c.post("/virtual-company/sessions", headers=h, json=body)
    assert first.status_code == 201 and second.status_code == 201
    assert first.json()["id"] == second.json()["id"]

    other_request = c.post(
        "/virtual-company/sessions",
        headers=h,
        json={"request_id": str(uuid4()), "scenario_id": simulation.SCENARIO_ID},
    )
    assert other_request.status_code == 201
    assert other_request.json()["id"] == first.json()["id"]

    assert c.post(
        "/virtual-company/sessions",
        headers=h,
        json={"request_id": str(uuid4()), "scenario_id": "unknown"},
    ).status_code == 404


def test_historical_virtual_company_version_remains_resolvable(monkeypatch):
    current = simulation.public_scenario(simulation.SCENARIO_ID, "1")
    assert current["version"] == "1"
    monkeypatch.setitem(
        simulation.CURRENT_SCENARIO_VERSIONS,
        simulation.SCENARIO_ID,
        "future",
    )
    with pytest.raises(simulation.ScenarioError):
        simulation.public_scenario(simulation.SCENARIO_ID)
    historical = simulation.public_scenario(simulation.SCENARIO_ID, "1")
    assert historical["version"] == "1"
    assert historical["ticket_id"] == "CART-214"


def test_active_session_database_constraint_allows_only_one_per_scenario(company):
    c, h = company.client, company.owner
    first = _start(c, h)
    with company.sessions() as db:
        from sqlalchemy.exc import IntegrityError
        from app.virtual_company_models import VirtualCompanySession

        duplicate = VirtualCompanySession(
            user_id=db.get(VirtualCompanySession, first["id"]).user_id,
            request_id=str(uuid4()),
            scenario_id=simulation.SCENARIO_ID,
            scenario_version="1",
            state="onboarding",
            workspace_source=simulation.BROKEN_SOURCE,
        )
        db.add(duplicate)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
