from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.lab_models import VirtualCompanyAction
from app.models import User, UserRole
from app.routers import virtual_company
from app.utils import create_access_token


@pytest.fixture
def company(monkeypatch):
    monkeypatch.setattr(virtual_company, "enabled", lambda: True)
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
                username=f"virtual-company-{index}",
                email=f"virtual-company-{index}@example.invalid",
                hashed_password="local-test",
                role=role,
                is_active=True,
                email_verified=True,
            )
            for index, role in enumerate(
                [UserRole.student, UserRole.student, UserRole.recruiter]
            )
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


def start_session(company):
    response = company.client.post(
        "/virtual-company/sessions",
        headers=company.owner,
        json={"request_id": str(uuid4()), "scenario_id": "software.checkout-bug.v1"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_virtual_company_is_private_and_scenario_does_not_leak_hidden_rules(company):
    c = company.client
    assert c.get("/virtual-company/scenarios").status_code == 401
    assert c.get("/virtual-company/scenarios", headers=company.recruiter).status_code == 403
    scenarios = c.get("/virtual-company/scenarios", headers=company.owner)
    assert scenarios.status_code == 200
    item = scenarios.json()["items"][0]
    assert item["scenario_id"] == "software.checkout-bug.v1"
    assert "hidden_tests" not in item
    assert "correct_root_cause" not in item
    assert "not employment" in item["simulation_notice"].lower()


def test_virtual_company_state_machine_is_owner_scoped_idempotent_and_recoverable(company):
    c, h = company.client, company.owner
    session = start_session(company)
    session_id = session["id"]
    assert session["state"] == "onboarding"
    assert "draft_source" not in session
    assert "bug_report" not in session["scenario"]
    assert "buggy_source" not in session["scenario"]
    assert "root_cause_options" not in session["scenario"]
    assert session["evidence"]["evidence_mode"] == "simulated_professional_experience"
    assert "not employment" in session["evidence"]["claim_limit"].lower()
    assert c.get(f"/virtual-company/sessions/{session_id}", headers=company.other).status_code == 404

    onboard_id = str(uuid4())
    onboard_payload = {"request_id": onboard_id}
    onboard = c.post(
        f"/virtual-company/sessions/{session_id}/onboard",
        headers=h,
        json=onboard_payload,
    )
    assert onboard.status_code == 200
    assert onboard.json()["session"]["state"] == "reproducing"
    assert c.post(
        f"/virtual-company/sessions/{session_id}/onboard",
        headers=h,
        json=onboard_payload,
    ).json() == onboard.json()

    reproduction = c.post(
        f"/virtual-company/sessions/{session_id}/reproduce",
        headers=h,
        json={"request_id": str(uuid4())},
    )
    assert reproduction.status_code == 200
    assert reproduction.json()["session"]["state"] == "implementing"
    assert reproduction.json()["reproduction"]["actual"] == 130
    assert reproduction.json()["reproduction"]["expected"] == 110
    implementation = c.get(f"/virtual-company/sessions/{session_id}", headers=h).json()
    assert implementation["draft_source"].endswith("print(price)")
    assert implementation["scenario"]["bug_report"]["reported_expected"] == 110
    assert "root_cause_options" not in implementation["scenario"]

    correct_source = (
        "def checkout(total):\n"
        "    discount = 10\n"
        "    final = total - discount\n"
        "    return final\n"
        "price = checkout(120)\n"
        "print(price)"
    )
    saved = c.post(
        f"/virtual-company/sessions/{session_id}/draft",
        headers=h,
        json={"request_id": str(uuid4()), "source": correct_source},
    )
    assert saved.status_code == 200
    recovered = c.get(f"/virtual-company/sessions/{session_id}", headers=h).json()
    assert recovered["draft_source"] == correct_source
    assert recovered["state"] == "implementing"

    run = c.post(
        f"/virtual-company/sessions/{session_id}/run",
        headers=h,
        json={"source": correct_source},
    )
    assert run.status_code == 200 and run.json()["output"][-1] == 110

    hardcoded = (
        "def checkout(total):\n"
        "    return 110\n"
        "price = checkout(120)\n"
        "print(price)"
    )
    failed = c.post(
        f"/virtual-company/sessions/{session_id}/submit",
        headers=h,
        json={"request_id": str(uuid4()), "source": hardcoded},
    )
    assert failed.status_code == 200
    assert not failed.json()["evaluation"]["passed"]
    assert failed.json()["session"]["state"] == "implementing"
    assert failed.json()["evaluation"]["hidden_tests"] == {"total": 2, "passed": 0}

    submit_id = str(uuid4())
    submitted = c.post(
        f"/virtual-company/sessions/{session_id}/submit",
        headers=h,
        json={"request_id": submit_id, "source": correct_source},
    )
    assert submitted.status_code == 200, submitted.text
    submitted_payload = submitted.json()
    assert submitted_payload["evaluation"]["passed"]
    assert submitted_payload["evaluation"]["hidden_tests"] == {"total": 2, "passed": 2}
    assert "source_digest" not in submitted_payload["evaluation"]
    assert submitted_payload["session"]["state"] == "review"
    assert "draft_source" not in submitted_payload["session"]
    assert submitted_payload["session"]["evidence"]["tests_passed"]
    review_detail = c.get(f"/virtual-company/sessions/{session_id}", headers=h).json()
    assert review_detail["draft_source"] == correct_source
    assert {item["id"] for item in review_detail["scenario"]["root_cause_options"]} == {
        "added_discount", "wrong_parameter", "missing_output"
    }

    replay = c.post(
        f"/virtual-company/sessions/{session_id}/submit",
        headers=h,
        json={"request_id": submit_id, "source": correct_source},
    )
    assert replay.status_code == 200
    assert replay.json() == submitted_payload

    wrong_review = c.post(
        f"/virtual-company/sessions/{session_id}/review",
        headers=h,
        json={"request_id": str(uuid4()), "root_cause_id": "missing_output"},
    )
    assert wrong_review.status_code == 200
    assert not wrong_review.json()["review"]["correct"]
    assert wrong_review.json()["session"]["state"] == "review"

    review_id = str(uuid4())
    completed = c.post(
        f"/virtual-company/sessions/{session_id}/review",
        headers=h,
        json={"request_id": review_id, "root_cause_id": "added_discount"},
    )
    assert completed.status_code == 200
    complete_payload = completed.json()
    assert complete_payload["review"]["correct"]
    assert complete_payload["session"]["state"] == "completed"
    assert complete_payload["session"]["evidence"]["completed"]
    assert complete_payload["session"]["evidence"]["root_cause_confirmed"]
    assert c.post(
        f"/virtual-company/sessions/{session_id}/review",
        headers=h,
        json={"request_id": review_id, "root_cause_id": "added_discount"},
    ).json() == complete_payload

    detail = c.get(f"/virtual-company/sessions/{session_id}", headers=h).json()
    with company.sessions() as db:
        audit_rows = db.query(VirtualCompanyAction).filter_by(session_id=session_id).all()
        assert audit_rows
        assert all(correct_source not in row.result_json for row in audit_rows)
        assert all("final = total - discount" not in row.result_json for row in audit_rows)
    actions = [(item["action"], item["outcome"]) for item in detail["timeline"]]
    assert ("onboard", "passed") in actions
    assert ("reproduce", "passed") in actions
    assert ("save_draft", "saved") in actions
    assert ("submit_fix", "failed") in actions
    assert ("submit_fix", "passed") in actions
    assert ("review", "failed") in actions
    assert ("review", "passed") in actions


def test_start_resumes_active_session_and_new_session_after_completion(company):
    c, h = company.client, company.owner
    first = start_session(company)
    resumed = c.post(
        "/virtual-company/sessions",
        headers=h,
        json={"request_id": str(uuid4()), "scenario_id": "software.checkout-bug.v1"},
    )
    assert resumed.status_code == 201
    assert resumed.json()["id"] == first["id"]


def test_virtual_company_rejects_wrong_state_and_unsafe_code(company):
    c, h = company.client, company.owner
    session = start_session(company)
    path = f"/virtual-company/sessions/{session['id']}"
    assert c.post(
        path + "/reproduce", headers=h, json={"request_id": str(uuid4())}
    ).status_code == 409
    c.post(path + "/onboard", headers=h, json={"request_id": str(uuid4())})
    c.post(path + "/reproduce", headers=h, json={"request_id": str(uuid4())})
    assert c.post(
        path + "/run", headers=h, json={"source": "import os"}
    ).status_code == 422
