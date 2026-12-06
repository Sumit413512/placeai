from datetime import date, timedelta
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
from app.lab_models import BuilderArchitectureDecisionRequirement, CodingAssessmentAttempt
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
        yield SimpleNamespace(client=client, owner=headers[0], other=headers[1], recruiter=headers[2], sessions=sessions)
    engine.dispose()


def test_role_and_release_gates(lab, monkeypatch):
    assert lab.client.get("/coding-lab/lessons").status_code == 401
    assert lab.client.get("/coding-lab/lessons", headers=lab.recruiter).status_code == 403
    assert lab.client.get("/builder-lab/projects", headers=lab.recruiter).status_code == 403
    assert lab.client.post("/coding-lab/assessments/python.variables.v1/start",
                           headers=lab.recruiter, json={"request_id":str(uuid4())}).status_code == 403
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
                 "hints_used": 1, "practice_status": "demonstrated",
                 "independent_assessment": {"available": True, "attempts": 0, "passed": False,
                                            "latest_passed_version": None, "evidence_mode": None}}
    progress = c.get("/coding-lab/progress", headers=h).json()
    assert progress["recommended_lesson_id"] == "python.loops.v1"
    assert c.get("/coding-lab/progress", headers=lab.other).json()["concepts"][key]["predictions"] == 0


def test_independent_assessment_is_practice_gated_private_versioned_and_idempotent(lab, monkeypatch):
    c, h = lab.client, lab.owner
    key = "python.variables.v1"

    blocked = c.post(f"/coding-lab/assessments/{key}/start", headers=h,
                     json={"request_id": str(uuid4())})
    assert blocked.status_code == 409

    c.post(f"/coding-lab/lessons/{key}/predict", headers=h,
           json={"request_id":str(uuid4()), "value":15})
    practice = "price = 7\nquantity = 4\ntotal = price * quantity\nprint(total)"
    assert c.post(f"/coding-lab/lessons/{key}/submit", headers=h,
                  json={"request_id":str(uuid4()), "source":practice}).json()["passed"]

    start_id = str(uuid4())
    started = c.post(f"/coding-lab/assessments/{key}/start", headers=h,
                     json={"request_id":start_id})
    assert started.status_code == 201, started.text
    attempt = started.json()
    assert attempt["state"] == "started"
    assert attempt["passed"] is None
    assert attempt["evidence_mode"] == "independent_platform_assessment"
    assert "external tools" in attempt["task"]["assistance_policy"].lower()
    assert "expected" not in attempt["task"] and "checks" not in attempt["task"]
    assert "variant_id" not in attempt and "variant_id" not in attempt["task"]
    lessons = c.get("/coding-lab/lessons", headers=h).json()["lessons"]
    assert all("hint" not in item for item in lessons)
    blocked_hint = c.post(f"/coding-lab/lessons/{key}/hint", headers=h,
                          json={"level":5, "request_id":str(uuid4())})
    assert blocked_hint.status_code == 409
    assert "disabled" in blocked_hint.json()["detail"].lower()
    other_hint = c.post("/coding-lab/lessons/python.loops.v1/hint", headers=h,
                        json={"level":1, "request_id":str(uuid4())})
    assert other_hint.status_code == 200
    assert c.post(f"/coding-lab/assessments/{key}/start", headers=h,
                  json={"request_id":start_id}).json()["id"] == attempt["id"]
    # A different request ID still resumes the one active assessment for this concept.
    assert c.post(f"/coding-lab/assessments/{key}/start", headers=h,
                  json={"request_id":str(uuid4())}).json()["id"] == attempt["id"]

    path = f"/coding-lab/assessments/attempt/{attempt['id']}"
    assert c.get(path, headers=lab.other).status_code == 404
    assert c.post(path+"/submit", headers=lab.other, json={"source":"value = 1"}).status_code == 404
    assert c.get(f"/coding-lab/assessments/active/{key}", headers=h).json()["attempt"]["id"] == attempt["id"]
    assert c.get(f"/coding-lab/assessments/active/{key}", headers=lab.other).json()["attempt"] is None

    starter = attempt["task"]["starter"]
    if "unit_price" in starter:
        source = "unit_price = 9\nunits = 6\namount = unit_price * units\nprint(amount)"
    elif "ticket_price" in starter:
        source = "ticket_price = 12\nticket_count = 5\ntotal = ticket_price * ticket_count\nprint(total)"
    else:
        assert "box_cost" in starter
        source = "box_cost = 8\nbox_count = 7\norder_total = box_cost * box_count\nprint(order_total)"
    submitted = c.post(path+"/submit", headers=h, json={"source":source})
    assert submitted.status_code == 200, submitted.text
    payload = submitted.json()
    assert payload["result"]["passed"]
    assert "checks" not in payload["result"]
    assert "not broad Python mastery" in payload["result"]["scope"]
    monkeypatch.setattr(
        coding_lab.coding_assessment, "evaluate",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("finalized evidence must not re-evaluate")),
    )
    replay = c.post(path+"/submit", headers=h, json={"source":source})
    assert replay.status_code == 200 and replay.json()["result"]["passed"]
    assert c.post(path+"/submit", headers=h, json={"source":source+"\nprint(0)"}).status_code == 409
    assert c.get(f"/coding-lab/assessments/active/{key}", headers=h).json()["attempt"] is None

    progress = c.get("/coding-lab/progress", headers=h).json()["concepts"][key]
    assert progress["independent_assessment"] == {
        "available": True, "attempts": 1, "passed": True,
        "latest_passed_version": "1", "evidence_mode": "independent_platform_assessment"
    }
    with lab.sessions() as db:
        row = db.get(CodingAssessmentAttempt, attempt["id"])
        assert row and row.passed and row.submission_digest
        assert not hasattr(row, "source")


def test_failed_independent_assessment_is_final_but_new_attempt_is_allowed(lab):
    c, h = lab.client, lab.owner
    key = "python.variables.v1"
    c.post(f"/coding-lab/lessons/{key}/predict", headers=h,
           json={"request_id":str(uuid4()), "value":15})
    practice = "price = 7\nquantity = 4\ntotal = price * quantity\nprint(total)"
    c.post(f"/coding-lab/lessons/{key}/submit", headers=h,
           json={"request_id":str(uuid4()), "source":practice})

    first = c.post(f"/coding-lab/assessments/{key}/start", headers=h,
                   json={"request_id":str(uuid4())}).json()
    starter = first["task"]["starter"]
    if "unit_price" in starter:
        wrong = "unit_price = 9\nunits = 6\namount = 54\nprint(amount)"
    elif "ticket_price" in starter:
        wrong = "ticket_price = 12\nticket_count = 5\ntotal = 60\nprint(total)"
    else:
        assert "box_cost" in starter
        wrong = "box_cost = 8\nbox_count = 7\norder_total = 56\nprint(order_total)"
    failed = c.post(f"/coding-lab/assessments/attempt/{first['id']}/submit", headers=h,
                    json={"source":wrong})
    assert failed.status_code == 200 and not failed.json()["result"]["passed"]
    assert "checks" not in failed.json()["result"]

    second = c.post(f"/coding-lab/assessments/{key}/start", headers=h,
                    json={"request_id":str(uuid4())})
    assert second.status_code == 201
    assert second.json()["id"] != first["id"]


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
                                  "independently_assessed_concepts":[],
                                  "basis":"Owner task records, server-checked Coding Lab practice, and versioned independent assessment evidence."}



def test_builder_discovery_validation_is_private_versioned_idempotent_and_truthful(lab):
    c, h = lab.client, lab.owner
    project = c.post(
        "/builder-lab/projects",
        headers=h,
        json={
            "request_id": str(uuid4()),
            "title": "Campus meal planning",
            "problem": "Students struggle to coordinate affordable group meals.",
        },
    ).json()
    path = f"/builder-lab/projects/{project['id']}"

    premature = {
        "request_id": str(uuid4()),
        "method": "interview",
        "participant_type": "student",
        "observed_on": date.today().isoformat(),
        "finding": "This should not be accepted before an assumption exists.",
        "outcome": "mixed",
    }
    assert c.post(path + "/validation-records", headers=h, json=premature).status_code == 409

    first = {
        "request_id": str(uuid4()),
        "customer_segment": "Students coordinating shared meals",
        "current_alternative": "Group chats and manual expense notes",
        "riskiest_assumption": "Students will change their planning workflow to reduce coordination effort",
        "success_signal": "A student completes a shared plan without returning to the group chat",
    }
    saved = c.post(path + "/discovery", headers=h, json=first)
    assert saved.status_code == 201, saved.text
    assert c.post(path + "/discovery", headers=h, json=first).json() == saved.json()
    assert c.post(
        path + "/discovery",
        headers=h,
        json={**first, "customer_segment": "Different segment"},
    ).status_code == 409
    assert c.post(path + "/discovery", headers=lab.other, json=first).status_code == 404

    second = {
        **first,
        "request_id": str(uuid4()),
        "riskiest_assumption": "Students will invite at least one peer into the shared plan",
        "success_signal": "One invited peer adds an item to the same plan",
    }
    second_saved = c.post(path + "/discovery", headers=h, json=second)
    assert second_saved.status_code == 201

    evidence = {
        "request_id": str(uuid4()),
        "method": "interview",
        "participant_type": "student",
        "observed_on": date.today().isoformat(),
        "finding": "The student wanted one shared list but did not want to expose personal payment details.",
        "outcome": "mixed",
    }
    recorded = c.post(path + "/validation-records", headers=h, json=evidence)
    assert recorded.status_code == 201, recorded.text
    assert recorded.json()["discovery_revision_id"] == second_saved.json()["id"]
    assert recorded.json()["tested_assumption"] == second["riskiest_assumption"]
    assert c.post(path + "/validation-records", headers=h, json=evidence).json() == recorded.json()
    assert c.post(
        path + "/validation-records",
        headers=h,
        json={**evidence, "finding": "Different finding"},
    ).status_code == 409
    assert c.post(path + "/validation-records", headers=lab.other, json=evidence).status_code == 404
    assert c.post(path + "/validation-records", headers=lab.recruiter, json=evidence).status_code == 403
    assert c.post(
        path + "/validation-records",
        headers=h,
        json={**evidence, "request_id": str(uuid4()), "method": "fabricated"},
    ).status_code == 422
    assert c.post(
        path + "/validation-records",
        headers=h,
        json={
            **evidence,
            "request_id": str(uuid4()),
            "observed_on": (date.today() + timedelta(days=1)).isoformat(),
        },
    ).status_code == 422

    before_revision = c.get(path, headers=h).json()
    assert before_revision["discovery"]["revision_count"] == 2
    summary = before_revision["validation"]["summary"]
    assert summary["state"] == "evidence_recorded"
    assert summary["record_count"] == 1
    assert summary["historical_record_count"] == 1
    assert summary["counts"] == {"supports": 0, "mixed": 1, "challenges": 0}
    assert "not independent market validation" in summary["message"].lower()
    assert "does not independently" in summary["basis"].lower()

    third = {
        **second,
        "request_id": str(uuid4()),
        "riskiest_assumption": "Students will invite a peer before creating a second plan",
        "success_signal": "A peer joins the first plan before a second plan is created",
    }
    assert c.post(path + "/discovery", headers=h, json=third).status_code == 201
    after_revision = c.get(path, headers=h).json()
    assert after_revision["discovery"]["revision_count"] == 3
    assert after_revision["discovery"]["current"]["riskiest_assumption"] == third["riskiest_assumption"]
    assert after_revision["validation"]["records"][0]["tested_assumption"] == second["riskiest_assumption"]
    reset = after_revision["validation"]["summary"]
    assert reset["state"] == "evidence_needed"
    assert reset["record_count"] == 0
    assert reset["historical_record_count"] == 1
    assert reset["counts"] == {"supports": 0, "mixed": 0, "challenges": 0}
    replay = c.post(path + "/validation-records", headers=h, json=evidence)
    assert replay.status_code == 201
    assert replay.json()["discovery_revision_id"] == second_saved.json()["id"]



def test_builder_mvp_brief_is_revision_linked_idempotent_and_stale_after_discovery_change(lab):
    c, h = lab.client, lab.owner
    project = c.post(
        "/builder-lab/projects",
        headers=h,
        json={
            "request_id": str(uuid4()),
            "title": "Campus coordination",
            "problem": "Students lose context while coordinating multi-person campus activities.",
        },
    ).json()
    path = f"/builder-lab/projects/{project['id']}"
    brief = {
        "request_id": str(uuid4()),
        "user_outcome": "A student can coordinate one shared activity without switching tools.",
        "value_proposition": "Keep the minimum shared plan and status in one private workspace.",
        "must_haves": ["Create a shared plan", "Track one shared total"],
        "non_goals": ["Payments", "Public social feed"],
        "success_measure": "One student completes the shared plan without returning to group chat.",
        "constraints": ["No participant contact details", "Mobile-first layout"],
    }
    assert c.post(path + "/mvp-briefs", headers=h, json=brief).status_code == 409

    first_discovery = {
        "request_id": str(uuid4()),
        "customer_segment": "Students organizing campus activities",
        "current_alternative": "Group chat plus spreadsheet",
        "riskiest_assumption": "Students will switch when coordination becomes repetitive",
        "success_signal": "One shared plan is completed without returning to group chat",
    }
    first_saved = c.post(path + "/discovery", headers=h, json=first_discovery)
    assert first_saved.status_code == 201
    pending = c.get(path, headers=h).json()["mvp_brief"]
    assert pending["state"] == "validation_required"
    assert pending["can_create"] is False
    assert c.post(path + "/mvp-briefs", headers=h, json=brief).status_code == 409
    first_validation = {
        "request_id": str(uuid4()),
        "method": "interview",
        "participant_type": "student",
        "observed_on": date.today().isoformat(),
        "finding": "The student wanted a shared plan but would not expose participant contact details.",
        "outcome": "mixed",
    }
    assert c.post(path + "/validation-records", headers=h, json=first_validation).status_code == 201
    ready = c.get(path, headers=h).json()["mvp_brief"]
    assert ready["state"] == "brief_needed"
    assert ready["can_create"] is True

    saved = c.post(path + "/mvp-briefs", headers=h, json=brief)
    assert saved.status_code == 201, saved.text
    first_brief = saved.json()
    assert first_brief["discovery_revision_id"] == first_saved.json()["id"]
    assert first_brief["source_assumption"] == first_discovery["riskiest_assumption"]
    assert c.post(path + "/mvp-briefs", headers=h, json=brief).json() == first_brief
    assert c.post(
        path + "/mvp-briefs",
        headers=h,
        json={**brief, "user_outcome": "Different outcome"},
    ).status_code == 409
    assert c.post(path + "/mvp-briefs", headers=lab.other, json=brief).status_code == 404
    assert c.post(path + "/mvp-briefs", headers=lab.recruiter, json=brief).status_code == 403
    assert c.post(
        path + "/mvp-briefs",
        headers=h,
        json={**brief, "request_id": str(uuid4()), "must_haves": [f"Feature {i}" for i in range(8)]},
    ).status_code == 422
    assert c.post(
        path + "/mvp-briefs",
        headers=h,
        json={**brief, "request_id": str(uuid4()), "must_haves": ["Duplicate", "duplicate"]},
    ).status_code == 422

    assert c.post(
        path + "/mvp-briefs",
        headers=h,
        json={
            **brief,
            "request_id": str(uuid4()),
            "discovery_revision_id": "client-controlled-provenance",
        },
    ).status_code == 422

    detail = c.get(path, headers=h).json()
    assert detail["mvp_brief"]["state"] == "brief_current"
    assert detail["mvp_brief"]["revision_count"] == 1
    assert detail["mvp_brief"]["current"]["id"] == first_brief["id"]
    assert "does not infer product-market fit" in detail["mvp_brief"]["basis"].lower()

    later_validation = {
        "request_id": str(uuid4()),
        "method": "observation",
        "participant_type": "student",
        "observed_on": date.today().isoformat(),
        "finding": "A later observation showed the shared-total step needs a clearer handoff.",
        "outcome": "challenges",
    }
    assert c.post(path + "/validation-records", headers=h, json=later_validation).status_code == 201
    review_needed = c.get(path, headers=h).json()["mvp_brief"]
    assert review_needed["state"] == "brief_review_after_new_evidence"
    assert review_needed["can_create"] is True
    reviewed_brief = {
        **brief,
        "request_id": str(uuid4()),
        "value_proposition": "Keep the shared plan and handoff status explicit in one private workspace.",
    }
    reviewed_saved = c.post(path + "/mvp-briefs", headers=h, json=reviewed_brief)
    assert reviewed_saved.status_code == 201
    assert c.get(path, headers=h).json()["mvp_brief"]["state"] == "brief_current"

    second_discovery = {
        **first_discovery,
        "request_id": str(uuid4()),
        "riskiest_assumption": "Students will invite a peer before creating a second plan",
        "success_signal": "One peer joins the first plan before a second plan is created",
    }
    second_saved = c.post(path + "/discovery", headers=h, json=second_discovery)
    assert second_saved.status_code == 201

    stale = c.get(path, headers=h).json()["mvp_brief"]
    assert stale["state"] == "brief_stale_after_discovery_change"
    assert stale["current"] is None
    assert stale["latest"]["id"] == reviewed_saved.json()["id"]
    assert stale["latest"]["source_assumption"] == first_discovery["riskiest_assumption"]

    replay = c.post(path + "/mvp-briefs", headers=h, json=brief)
    assert replay.status_code == 201
    assert replay.json()["discovery_revision_id"] == first_saved.json()["id"]

    second_brief = {
        **brief,
        "request_id": str(uuid4()),
        "user_outcome": "A student invites one peer into the first shared activity plan.",
        "success_measure": "A peer joins and changes one plan item before a second plan is created.",
    }
    assert c.post(path + "/mvp-briefs", headers=h, json=second_brief).status_code == 409
    second_validation = {
        "request_id": str(uuid4()),
        "method": "observation",
        "participant_type": "student",
        "observed_on": date.today().isoformat(),
        "finding": "A student invited a peer after the shared-plan purpose was made explicit.",
        "outcome": "supports",
    }
    assert c.post(path + "/validation-records", headers=h, json=second_validation).status_code == 201
    refreshed = c.post(path + "/mvp-briefs", headers=h, json=second_brief)
    assert refreshed.status_code == 201
    assert refreshed.json()["discovery_revision_id"] == second_saved.json()["id"]
    current = c.get(path, headers=h).json()["mvp_brief"]
    assert current["state"] == "brief_current"
    assert current["revision_count"] == 3
    assert current["current"]["source_assumption"] == second_discovery["riskiest_assumption"]
    assert len(current["history"]) == 2
    assert current["current"]["id"] not in {item["id"] for item in current["history"]}
    assert {item["id"] for item in current["history"]} == {
        first_brief["id"],
        reviewed_saved.json()["id"],
    }



def test_builder_requirements_architecture_and_task_traceability(lab):
    c, h = lab.client, lab.owner
    project = c.post(
        "/builder-lab/projects",
        headers=h,
        json={
            "request_id": str(uuid4()),
            "title": "Evidence-linked planning",
            "problem": "Student founders need to turn a validated assumption into explicit engineering decisions.",
        },
    ).json()
    path = f"/builder-lab/projects/{project['id']}"

    requirement = {
        "request_id": str(uuid4()),
        "source_must_have": "Create a shared plan",
        "title": "Create one shared plan",
        "description": "An organizer can create one private shared activity plan.",
        "acceptance_criteria": [
            "A valid plan is saved for the project",
            "The saved plan is visible after project refresh",
        ],
        "priority": "must",
    }
    assert c.post(path + "/requirements", headers=h, json=requirement).status_code == 409

    discovery = c.post(
        path + "/discovery",
        headers=h,
        json={
            "request_id": str(uuid4()),
            "customer_segment": "Student event organizers",
            "current_alternative": "Group chat and spreadsheet",
            "riskiest_assumption": "Organizers will replace repeated coordination messages with one shared plan",
            "success_signal": "One plan is completed without returning to group chat",
        },
    )
    assert discovery.status_code == 201
    validation = c.post(
        path + "/validation-records",
        headers=h,
        json={
            "request_id": str(uuid4()),
            "method": "interview",
            "participant_type": "student",
            "observed_on": date.today().isoformat(),
            "finding": "The student wanted one shared plan and explicit handoff status.",
            "outcome": "mixed",
        },
    )
    assert validation.status_code == 201
    brief_payload = {
        "request_id": str(uuid4()),
        "user_outcome": "An organizer completes one shared activity plan without switching tools.",
        "value_proposition": "Keep the minimum plan and handoff status in one private workspace.",
        "must_haves": ["Create a shared plan", "Track handoff status"],
        "non_goals": ["Payments"],
        "success_measure": "One organizer completes the plan without returning to group chat.",
        "constraints": ["No participant contact details"],
    }
    brief = c.post(path + "/mvp-briefs", headers=h, json=brief_payload)
    assert brief.status_code == 201, brief.text

    planning = c.get(path, headers=h).json()["engineering_planning"]
    assert planning["state"] == "requirements_needed"
    assert planning["can_edit"] is True

    saved = c.post(path + "/requirements", headers=h, json=requirement)
    assert saved.status_code == 201, saved.text
    first_requirement = saved.json()
    assert first_requirement["mvp_brief_revision_id"] == brief.json()["id"]
    assert first_requirement["source_must_have"] == "Create a shared plan"
    assert first_requirement["requirement_key"].startswith("REQ-")
    assert c.post(path + "/requirements", headers=h, json=requirement).json() == first_requirement
    assert c.post(
        path + "/requirements",
        headers=h,
        json={**requirement, "title": "Different requirement"},
    ).status_code == 409
    assert c.post(path + "/requirements", headers=lab.other, json=requirement).status_code == 404
    assert c.post(path + "/requirements", headers=lab.recruiter, json=requirement).status_code == 403
    assert c.post(
        path + "/requirements",
        headers=h,
        json={
            **requirement,
            "request_id": str(uuid4()),
            "mvp_brief_revision_id": "client-controlled-provenance",
        },
    ).status_code == 422
    assert c.post(
        path + "/requirements",
        headers=h,
        json={
            **requirement,
            "request_id": str(uuid4()),
            "acceptance_criteria": ["Duplicate", "duplicate"],
        },
    ).status_code == 422

    assert c.post(
        path + "/requirements",
        headers=h,
        json={
            **requirement,
            "request_id": str(uuid4()),
            "source_must_have": "Invented scope item",
        },
    ).status_code == 422

    detail = c.get(path, headers=h).json()
    assert detail["engineering_planning"]["state"] == "architecture_needed"
    assert detail["engineering_planning"]["requirements"]["current"][0]["id"] == first_requirement["id"]

    revised_requirement_payload = {
        **requirement,
        "request_id": str(uuid4()),
        "description": "An organizer can create one private plan with explicit handoff status.",
    }
    revised = c.post(
        path + f"/requirements/{first_requirement['requirement_key']}/revisions",
        headers=h,
        json=revised_requirement_payload,
    )
    assert revised.status_code == 201, revised.text
    second_requirement = revised.json()
    assert second_requirement["requirement_key"] == first_requirement["requirement_key"]
    detail = c.get(path, headers=h).json()["engineering_planning"]
    assert detail["requirements"]["current"][0]["id"] == second_requirement["id"]
    assert first_requirement["id"] in {item["id"] for item in detail["requirements"]["history"]}

    decision_payload = {
        "request_id": str(uuid4()),
        "decision_type": "architecture",
        "decision": "Use one server-owned project API and a private relational record for the first plan.",
        "rationale": "The first MVP needs explicit ownership and simple recoverable state.",
        "alternatives": ["Store only local browser state"],
        "risks": ["The server path adds request latency and persistence cost"],
        "requirement_revision_ids": [first_requirement["id"]],
    }
    assert c.post(path + "/architecture-decisions", headers=h, json=decision_payload).status_code == 409

    decision_payload = {
        **decision_payload,
        "request_id": str(uuid4()),
        "requirement_revision_ids": [second_requirement["id"]],
    }
    decision = c.post(path + "/architecture-decisions", headers=h, json=decision_payload)
    assert decision.status_code == 201, decision.text
    first_decision = decision.json()
    assert first_decision["decision_key"].startswith("ADR-")
    assert first_decision["requirements"][0]["id"] == second_requirement["id"]
    assert c.post(path + "/architecture-decisions", headers=h, json=decision_payload).json() == first_decision
    assert c.post(
        path + "/architecture-decisions",
        headers=h,
        json={**decision_payload, "decision": "Different decision"},
    ).status_code == 409
    assert c.post(
        path + "/architecture-decisions",
        headers=h,
        json={
            **decision_payload,
            "request_id": str(uuid4()),
            "mvp_brief_revision_id": "client-controlled-provenance",
        },
    ).status_code == 422
    assert c.post(path + "/architecture-decisions", headers=lab.other, json=decision_payload).status_code == 404
    assert c.post(path + "/architecture-decisions", headers=lab.recruiter, json=decision_payload).status_code == 403

    detail = c.get(path, headers=h).json()["engineering_planning"]
    assert detail["state"] == "planning_current"
    assert detail["architecture_decisions"]["current"][0]["id"] == first_decision["id"]
    assert "does not certify" in detail["basis"].lower()

    # Defense in depth: even deliberately corrupted stored association data must not
    # expose another student's requirement or make it part of this project's decision.
    other_project = c.post(
        "/builder-lab/projects",
        headers=lab.other,
        json={
            "request_id": str(uuid4()),
            "title": "Other private project",
            "problem": "This project belongs to the second student only.",
        },
    ).json()
    other_path = f"/builder-lab/projects/{other_project['id']}"
    assert c.post(
        other_path + "/discovery",
        headers=lab.other,
        json={
            "request_id": str(uuid4()),
            "customer_segment": "Other student group",
            "current_alternative": "Private notes",
            "riskiest_assumption": "The other group needs a separate private workflow",
            "success_signal": "One private workflow is completed",
        },
    ).status_code == 201
    assert c.post(
        other_path + "/validation-records",
        headers=lab.other,
        json={
            "request_id": str(uuid4()),
            "method": "observation",
            "participant_type": "student",
            "observed_on": date.today().isoformat(),
            "finding": "The other student's evidence must remain isolated.",
            "outcome": "supports",
        },
    ).status_code == 201
    assert c.post(
        other_path + "/mvp-briefs",
        headers=lab.other,
        json={
            "request_id": str(uuid4()),
            "user_outcome": "The other student keeps one private workflow.",
            "value_proposition": "Keep the other project isolated.",
            "must_haves": ["Other private scope"],
            "non_goals": ["Cross-project sharing"],
            "success_measure": "The other project remains private.",
            "constraints": ["No cross-project disclosure"],
        },
    ).status_code == 201
    other_requirement = c.post(
        other_path + "/requirements",
        headers=lab.other,
        json={
            "request_id": str(uuid4()),
            "source_must_have": "Other private scope",
            "title": "Foreign private requirement",
            "description": "This requirement must never appear in the owner's project response.",
            "acceptance_criteria": ["Only the other student can read it"],
            "priority": "must",
        },
    )
    assert other_requirement.status_code == 201, other_requirement.text
    with lab.sessions() as db:
        db.add(BuilderArchitectureDecisionRequirement(
            decision_revision_id=first_decision["id"],
            requirement_revision_id=other_requirement.json()["id"],
        ))
        db.commit()

    isolated = c.get(path, headers=h).json()["engineering_planning"]
    assert isolated["state"] == "planning_current"
    current_decision = isolated["architecture_decisions"]["current"][0]
    assert current_decision["id"] == first_decision["id"]
    assert {item["id"] for item in current_decision["requirements"]} == {second_requirement["id"]}
    assert "Foreign private requirement" not in str(isolated)

    task_payload = {
        "request_id": str(uuid4()),
        "title": "Implement private shared plan",
        "concept_id": "python.loops.v1",
        "requirement_revision_id": second_requirement["id"],
    }
    task = c.post(path + "/tasks", headers=h, json=task_payload)
    assert task.status_code == 201, task.text
    assert task.json()["requirement_revision_id"] == second_requirement["id"]
    assert task.json()["requirement_key"] == second_requirement["requirement_key"]
    assert task.json()["requirement_title"] == second_requirement["title"]

    later_requirement = c.post(
        path + f"/requirements/{first_requirement['requirement_key']}/revisions",
        headers=h,
        json={
            **revised_requirement_payload,
            "request_id": str(uuid4()),
            "description": "A newer requirement revision after the decision was recorded.",
        },
    )
    assert later_requirement.status_code == 201
    after_requirement_revision = c.get(path, headers=h).json()["engineering_planning"]
    assert after_requirement_revision["state"] == "architecture_needed"
    assert after_requirement_revision["architecture_decisions"]["current"] == []
    assert first_decision["id"] in {
        item["id"] for item in after_requirement_revision["architecture_decisions"]["history"]
    }
    # Retry remains stable even when its requirement is historical and even if corrupt
    # cross-project association rows exist in storage; foreign links are ignored.
    replay = c.post(path + "/architecture-decisions", headers=h, json=decision_payload)
    assert replay.status_code == 201, replay.text
    assert replay.json() == first_decision

    new_brief = c.post(
        path + "/mvp-briefs",
        headers=h,
        json={
            **brief_payload,
            "request_id": str(uuid4()),
            "value_proposition": "Keep the first plan, handoff and scope boundary explicit.",
        },
    )
    assert new_brief.status_code == 201
    stale = c.get(path, headers=h).json()["engineering_planning"]
    assert stale["state"] == "planning_stale_after_mvp_change"
    assert stale["requirements"]["current"] == []
    assert stale["architecture_decisions"]["current"] == []

    carried_requirement = c.post(
        path + f"/requirements/{first_requirement['requirement_key']}/revisions",
        headers=h,
        json={
            **revised_requirement_payload,
            "request_id": str(uuid4()),
            "description": "Current requirement reviewed against the revised MVP brief.",
        },
    )
    assert carried_requirement.status_code == 201
    assert carried_requirement.json()["mvp_brief_revision_id"] == new_brief.json()["id"]
    assert c.get(path, headers=h).json()["engineering_planning"]["state"] == "architecture_needed"

    carried_decision = c.post(
        path + f"/architecture-decisions/{first_decision['decision_key']}/revisions",
        headers=h,
        json={
            **decision_payload,
            "request_id": str(uuid4()),
            "rationale": "Re-reviewed against the revised MVP brief and current requirement.",
            "requirement_revision_ids": [carried_requirement.json()["id"]],
        },
    )
    assert carried_decision.status_code == 201, carried_decision.text
    final = c.get(path, headers=h).json()
    assert final["engineering_planning"]["state"] == "planning_current"
    assert final["engineering_planning"]["requirements"]["current"][0]["id"] == carried_requirement.json()["id"]
    assert final["engineering_planning"]["architecture_decisions"]["current"][0]["id"] == carried_decision.json()["id"]
    old_task = next(item for item in final["tasks"] if item["id"] == task.json()["id"])
    assert old_task["requirement_revision_id"] == second_requirement["id"]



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
    monkeypatch.setenv("VERCEL_GIT_COMMIT_REF", "feat/builder-discovery-validation-20261206")
    assert coding_lab.enabled()
    monkeypatch.setenv("VERCEL_GIT_COMMIT_REF", "feat/builder-mvp-product-brief-20261206")
    assert coding_lab.enabled()
    monkeypatch.setenv("VERCEL_GIT_COMMIT_REF", "feat/builder-requirements-architecture-20261206")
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



def test_builder_engineering_evidence_is_append_only_private_and_explicitly_unverified(lab):
    c, h = lab.client, lab.owner
    project = c.post(
        "/builder-lab/projects",
        headers=h,
        json={
            "request_id": str(uuid4()),
            "title": "Engineering evidence trail",
            "problem": "Student founders need an honest record of code, tests and deployment references.",
        },
    ).json()
    path = f"/builder-lab/projects/{project['id']}"

    assert c.post(
        path + "/discovery",
        headers=h,
        json={
            "request_id": str(uuid4()),
            "customer_segment": "Student project teams",
            "current_alternative": "Scattered repository and deployment links",
            "riskiest_assumption": "Teams need one evidence trail tied to the current build plan",
            "success_signal": "One implementation reference can be traced back to a current requirement",
        },
    ).status_code == 201
    assert c.post(
        path + "/validation-records",
        headers=h,
        json={
            "request_id": str(uuid4()),
            "method": "observation",
            "participant_type": "student",
            "observed_on": date.today().isoformat(),
            "finding": "A student had repository and test links but no structured project evidence trail.",
            "outcome": "supports",
        },
    ).status_code == 201
    brief = c.post(
        path + "/mvp-briefs",
        headers=h,
        json={
            "request_id": str(uuid4()),
            "user_outcome": "A student traces one build artifact to the product requirement it supports.",
            "value_proposition": "Keep implementation evidence beside the current product plan.",
            "must_haves": ["Record engineering evidence"],
            "non_goals": ["Claim provider verification"],
            "success_measure": "One HTTPS engineering reference is linked to a current requirement.",
            "constraints": ["Do not claim an external result was independently verified"],
        },
    )
    assert brief.status_code == 201, brief.text
    requirement = c.post(
        path + "/requirements",
        headers=h,
        json={
            "request_id": str(uuid4()),
            "source_must_have": "Record engineering evidence",
            "title": "Attach one implementation reference",
            "description": "The project records one HTTPS engineering reference with explicit evidence meaning.",
            "acceptance_criteria": [
                "The reference survives project refresh",
                "The record remains labelled student-recorded",
            ],
            "priority": "must",
        },
    )
    assert requirement.status_code == 201, requirement.text
    requirement = requirement.json()
    task = c.post(
        path + "/tasks",
        headers=h,
        json={
            "request_id": str(uuid4()),
            "title": "Implement evidence capture",
            "concept_id": None,
            "requirement_revision_id": requirement["id"],
        },
    )
    assert task.status_code == 201, task.text
    task = task.json()

    payload = {
        "request_id": str(uuid4()),
        "artifact_type": "repository",
        "title": "Project repository",
        "reference_url": "https://github.com/example/student-project",
        "summary": "Source reference for the implementation linked to the current requirement.",
        "task_id": task["id"],
        "requirement_revision_id": requirement["id"],
    }
    saved = c.post(path + "/engineering-artifacts", headers=h, json=payload)
    assert saved.status_code == 201, saved.text
    item = saved.json()
    assert item["verification_state"] == "student_recorded"
    assert item["task_id"] == task["id"]
    assert item["requirement_revision_id"] == requirement["id"]
    assert item["requirement_key"] == requirement["requirement_key"]
    assert c.post(path + "/engineering-artifacts", headers=h, json=payload).json() == item
    assert c.post(
        path + "/engineering-artifacts",
        headers=h,
        json={**payload, "title": "Conflicting replay"},
    ).status_code == 409
    assert c.post(
        path + "/engineering-artifacts",
        headers=h,
        json={
            **payload,
            "request_id": str(uuid4()),
            "reference_url": "http://example.com/not-https",
        },
    ).status_code == 422
    assert c.post(path + "/engineering-artifacts", headers=lab.other, json=payload).status_code == 404
    assert c.post(path + "/engineering-artifacts", headers=lab.recruiter, json=payload).status_code == 403

    detail = c.get(path, headers=h).json()
    evidence = detail["engineering_evidence"]
    assert evidence["record_count"] == 1
    assert evidence["verified_count"] == 0
    assert evidence["counts"]["repository"] == 1
    assert evidence["items"][0]["id"] == item["id"]
    assert "not independently verified" in evidence["basis"].lower()
