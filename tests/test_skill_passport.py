from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app import skill_passport as skill_passport_service
from app.lab_models import BuilderProject, BuilderTask, CodingAssessmentAttempt, CodingEvidence
from app.models import StudentProfile, User, UserRole, utcnow
from app.routers import coding_lab, skill_passport
from app.utils import create_access_token
from app.virtual_company_models import VirtualCompanySession


@pytest.fixture
def passport(monkeypatch):
    monkeypatch.setattr(coding_lab, "enabled", lambda: True)
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    with sessions() as db:
        users = [
            User(
                username=f"passport-{index}",
                email=f"passport-{index}@example.invalid",
                hashed_password="local-test",
                role=role,
                is_active=True,
                email_verified=True,
            )
            for index, role in enumerate(
                [UserRole.student, UserRole.student, UserRole.recruiter]
            )
        ]
        db.add_all(users)
        db.flush()
        db.add_all([
            StudentProfile(
                user_id=users[0].id,
                full_name="Passport Owner",
                degree="BTech",
                branch="CSE",
                skills_json='["Python","SQL","python"]',
            ),
            StudentProfile(
                user_id=users[1].id,
                full_name="Other Student",
                skills_json='["Java"]',
            ),
        ])
        db.commit()
        ids = [user.id for user in users]
        headers = [
            {"Authorization": "Bearer " + create_access_token(user.email, user.auth_version or 1)}
            for user in users
        ]

    app = FastAPI()
    app.include_router(skill_passport.router)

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
            owner_id=ids[0],
            other_id=ids[1],
            sessions=sessions,
        )
    engine.dispose()


def seed_full_owner_evidence(passport):
    with passport.sessions() as db:
        # Duplicate successful payloads with different request IDs still describe one
        # unique practice submission in the passport.
        db.add_all([
            CodingEvidence(
                user_id=passport.owner_id,
                request_id=str(uuid4()),
                lesson_id="python.variables.v1",
                kind="challenge",
                correct=True,
                payload_digest="a" * 64,
            ),
            CodingEvidence(
                user_id=passport.owner_id,
                request_id=str(uuid4()),
                lesson_id="python.variables.v1",
                kind="challenge",
                correct=True,
                payload_digest="a" * 64,
            ),
            CodingAssessmentAttempt(
                user_id=passport.owner_id,
                request_id=str(uuid4()),
                concept_id="python.variables.v1",
                assessment_id="python.variables.verify.v1",
                assessment_version="1",
                evaluator_version="variables-product-v1",
                variant_id="cart-total",
                state="submitted",
                passed=True,
                submission_digest="b" * 64,
                submitted_at=utcnow(),
            ),
            VirtualCompanySession(
                user_id=passport.owner_id,
                request_id=str(uuid4()),
                scenario_id="northstar.cart-service.cart-214",
                scenario_version="1",
                state="completed",
                workspace_source="unit_price = 25",
                attempt_count=2,
                initial_submission_digest="c" * 64,
                final_submission_digest="d" * 64,
                completed_at=utcnow(),
            ),
        ])
        project = BuilderProject(
            owner_id=passport.owner_id,
            request_id=str(uuid4()),
            title="Campus expense tracker",
            problem="Track spending with a small private PlaceAI project.",
        )
        db.add(project)
        db.flush()
        db.add(BuilderTask(
            project_id=project.id,
            request_id=str(uuid4()),
            title="Calculate total",
            concept_id="python.variables.v1",
            completed=True,
        ))
        # Other user's evidence must never appear in the owner's passport.
        db.add(CodingEvidence(
            user_id=passport.other_id,
            request_id=str(uuid4()),
            lesson_id="python.loops.v1",
            kind="challenge",
            correct=True,
            payload_digest="e" * 64,
        ))
        db.commit()


def test_private_passport_preserves_evidence_classes_and_provenance(passport):
    seed_full_owner_evidence(passport)
    response = passport.client.get("/skill-passport", headers=passport.owner)
    assert response.status_code == 200, response.text
    data = response.json()

    assert data["version"] == "placeai-skill-passport-1"
    assert data["public_sharing"] is False
    assert data["student"] == {"name": "Passport Owner", "degree": "BTech", "branch": "CSE"}
    assert data["counts"] == {
        "independently_assessed": 1,
        "simulated_workplace": 1,
        "practice_observed": 1,
        "project_contribution": 1,
        "self_reported": 2,
    }
    assert data["record_counts"] == data["counts"]

    by_class = {}
    for item in data["items"]:
        by_class.setdefault(item["evidence_class"], []).append(item)

    python_claim = next(item for item in by_class["self_reported"] if item["title"] == "Python")
    assert "self-reported" in python_claim["limitations"][0].lower()
    assert python_claim["source"] == {"type": "student_profile"}

    practice = by_class["practice_observed"][0]
    assert practice["source"]["concept_id"] == "python.variables.v1"
    assert practice["source"]["unique_successful_submissions"] == 1
    assert "not an independent assessment" in practice["limitations"][0]

    assessed = by_class["independently_assessed"][0]
    assert assessed["source"]["assessment_id"] == "python.variables.verify.v1"
    assert assessed["source"]["assessment_version"] == "1"
    assert assessed["source"]["evaluator_version"] == "variables-product-v1"
    assert assessed["source"]["submission_digest"] == "b" * 64
    assert assessed["source"]["source_status"] == "available"
    assert "not broad Python mastery" in assessed["limitations"][0]

    simulation = by_class["simulated_workplace"][0]
    assert simulation["source"]["scenario_version"] == "1"
    assert simulation["source"]["evaluator_version"] == "cart-214-v1"
    assert simulation["source"]["ticket_id"] == "CART-214"
    assert simulation["source"]["initial_patch_digest"] == "c" * 64
    assert simulation["source"]["final_patch_digest"] == "d" * 64
    assert "not employment history" in simulation["limitations"][0]

    contribution = by_class["project_contribution"][0]
    assert contribution["source"]["project_title"] == "Campus expense tracker"
    assert contribution["source"]["concept_id"] == "python.variables.v1"
    assert contribution["source"]["task_created_at"]
    assert "recorded_at" not in contribution["source"]
    assert "not independent skill verification" in contribution["limitations"][0]
    assert "creation time" in contribution["limitations"][1]

    serialized = response.text.lower()
    assert '"mastery_score"' not in serialized
    assert '"employability_score"' not in serialized
    assert '"verified":true' not in serialized


def test_passport_is_owner_private_and_student_only(passport):
    seed_full_owner_evidence(passport)

    assert passport.client.get("/skill-passport").status_code == 401
    assert passport.client.get("/skill-passport", headers=passport.recruiter).status_code == 403

    other = passport.client.get("/skill-passport", headers=passport.other)
    assert other.status_code == 200
    data = other.json()
    assert data["student"]["name"] == "Other Student"
    assert data["counts"]["independently_assessed"] == 0
    assert data["counts"]["simulated_workplace"] == 0
    assert data["counts"]["project_contribution"] == 0
    assert data["counts"]["practice_observed"] == 1
    assert all("Campus expense tracker" not in item.get("claim", "") for item in data["items"])


def test_passport_status_is_private_non_scoring(passport):
    response = passport.client.get("/skill-passport/status", headers=passport.owner)
    assert response.status_code == 200
    assert response.json() == {
        "enabled": True,
        "private": True,
        "public_sharing": False,
        "scoring": False,
    }


def test_historical_unresolvable_simulation_fails_narrowly(passport):
    with passport.sessions() as db:
        db.add(VirtualCompanySession(
            user_id=passport.owner_id,
            request_id=str(uuid4()),
            scenario_id="northstar.cart-service.cart-214",
            scenario_version="missing-history",
            state="completed",
            workspace_source="historic",
            attempt_count=1,
            completed_at=utcnow(),
        ))
        db.commit()

    response = passport.client.get("/skill-passport", headers=passport.owner)
    assert response.status_code == 200
    item = next(
        item for item in response.json()["items"]
        if item["evidence_class"] == "simulated_workplace"
    )
    assert item["source"]["source_status"] == "unavailable"
    assert "definition is unavailable" in item["claim"]
    assert "not employment history" in item["limitations"][1]
    data = response.json()
    assert data["counts"]["simulated_workplace"] == 0
    assert data["record_counts"]["simulated_workplace"] == 1


def test_historical_assessment_definition_and_provenance_fail_narrowly(passport):
    with passport.sessions() as db:
        db.add_all([
            CodingAssessmentAttempt(
                user_id=passport.owner_id,
                request_id=str(uuid4()),
                concept_id="python.variables.v1",
                assessment_id="python.variables.verify.v1",
                assessment_version="missing-history",
                evaluator_version="variables-product-v1",
                variant_id="cart-total",
                state="submitted",
                passed=True,
                submission_digest="1" * 64,
                submitted_at=utcnow(),
            ),
            CodingAssessmentAttempt(
                user_id=passport.owner_id,
                request_id=str(uuid4()),
                concept_id="python.variables.v1",
                assessment_id="python.variables.verify.v1",
                assessment_version="1",
                evaluator_version="unexpected-evaluator",
                variant_id="cart-total",
                state="submitted",
                passed=True,
                submission_digest="2" * 64,
                submitted_at=utcnow(),
            ),
        ])
        db.commit()

    data = passport.client.get("/skill-passport", headers=passport.owner).json()
    items = [item for item in data["items"] if item["evidence_class"] == "independently_assessed"]
    statuses = {item["source"]["source_status"] for item in items}
    assert statuses == {"unavailable", "provenance_mismatch"}
    assert data["counts"]["independently_assessed"] == 0
    assert data["record_counts"]["independently_assessed"] == 2
    assert any("definition is unavailable" in item["claim"] for item in items)
    assert any("does not match" in item["claim"] for item in items)
    # Neither degraded historical record may unlock a stronger simulated-application recommendation.
    assert all(item["type"] != "simulated_application" for item in data["recommendations"])


def test_unresolvable_historical_practice_stays_visible_but_not_supportable(passport):
    with passport.sessions() as db:
        db.add(CodingEvidence(
            user_id=passport.owner_id,
            request_id=str(uuid4()),
            lesson_id="python.removed.v1",
            kind="challenge",
            correct=True,
            payload_digest="9" * 64,
        ))
        db.commit()

    data = passport.client.get("/skill-passport", headers=passport.owner).json()
    item = next(
        item for item in data["items"]
        if item["evidence_class"] == "practice_observed"
        and item["source"]["concept_id"] == "python.removed.v1"
    )
    assert item["source"]["source_status"] == "unavailable"
    assert "lesson definition is unavailable" in item["claim"]
    assert data["counts"]["practice_observed"] == 0
    assert data["record_counts"]["practice_observed"] == 1
    assert all(
        recommendation.get("concept_id") != "python.removed.v1"
        for recommendation in data["recommendations"]
    )


def test_null_profile_skills_do_not_break_private_passport(passport):
    with passport.sessions() as db:
        profile = db.query(StudentProfile).filter_by(user_id=passport.owner_id).one()
        profile.skills_json = None
        db.commit()
    response = passport.client.get("/skill-passport", headers=passport.owner)
    assert response.status_code == 200
    assert response.json()["counts"]["self_reported"] == 0


def test_recommendations_only_follow_implemented_evidence_paths(passport):
    # Python is self-reported but no practice exists yet.
    first = passport.client.get("/skill-passport", headers=passport.owner).json()
    assert first["recommendations"][0]["type"] == "practice"
    assert first["recommendations"][0]["concept_id"] == "python.variables.v1"

    with passport.sessions() as db:
        db.add(CodingEvidence(
            user_id=passport.owner_id,
            request_id=str(uuid4()),
            lesson_id="python.variables.v1",
            kind="challenge",
            correct=True,
            payload_digest="f" * 64,
        ))
        db.commit()
    second = passport.client.get("/skill-passport", headers=passport.owner).json()
    verify = next(item for item in second["recommendations"] if item["type"] == "independent_assessment")
    assert verify["concept_id"] == "python.variables.v1"


def test_interview_evidence_context_is_bounded_supportable_and_non_sensitive(passport):
    seed_full_owner_evidence(passport)
    with passport.sessions() as db:
        owner = db.get(User, passport.owner_id)
        context = skill_passport_service.interview_evidence_context(db, owner, limit=3)
        other = db.get(User, passport.other_id)
        other_context = skill_passport_service.interview_evidence_context(db, other, limit=3)

    assert [item["evidence_class"] for item in context] == [
        "independently_assessed", "simulated_workplace", "project_contribution"
    ]
    assert context[0]["assessment_version"] == "1"
    assert context[0]["verification"] == "specific_placeai_assessment"
    assert context[1]["ticket_id"] == "CART-214"
    assert "Simulated" in context[1]["limitation"]
    assert context[2]["project_title"] == "Campus expense tracker"
    assert "not independent skill verification" in context[2]["limitation"]

    serialized = str(context).lower()
    for forbidden in ("source_id", "submission_digest", "initial_patch_digest", "final_patch_digest", "workspace_source"):
        assert forbidden not in serialized
    # The other student only has assisted practice in this fixture; practice alone is
    # intentionally not used for evidence-grounded interview defence.
    assert other_context == []


def test_interview_evidence_context_excludes_degraded_historical_assessment(passport):
    with passport.sessions() as db:
        db.add(CodingAssessmentAttempt(
            user_id=passport.owner_id,
            request_id=str(uuid4()),
            concept_id="python.variables.v1",
            assessment_id="python.variables.verify.v1",
            assessment_version="missing-history",
            evaluator_version="variables-product-v1",
            variant_id="cart-total",
            state="submitted",
            passed=True,
            submission_digest="f" * 64,
            submitted_at=utcnow(),
        ))
        db.commit()
        owner = db.get(User, passport.owner_id)
        assert skill_passport_service.interview_evidence_context(db, owner) == []


def test_resume_evidence_alignment_uses_only_explicit_supportable_tags(passport):
    seed_full_owner_evidence(passport)
    with passport.sessions() as db:
        project = BuilderProject(
            owner_id=passport.owner_id,
            request_id=str(uuid4()),
            title="Loop practice project",
            problem="Use a loop in a bounded student project.",
        )
        db.add(project)
        db.flush()
        db.add(BuilderTask(
            project_id=project.id,
            request_id=str(uuid4()),
            title="Add a running total loop",
            concept_id="python.loops.v1",
            completed=True,
        ))
        db.commit()

        owner = db.get(User, passport.owner_id)
        alignment = skill_passport_service.resume_evidence_alignment(
            db,
            owner,
            [
                {"label": "Python", "priority": "required"},
                {"label": "Variables", "priority": "required"},
                {"label": "Loops", "priority": "preferred"},
                {"label": "SQL", "priority": "required"},
                {"label": "FastAPI", "priority": "preferred"},
                {"label": "Cloud deployment", "priority": "preferred"},
            ],
            target_role="Backend intern",
        )
        other = db.get(User, passport.other_id)
        other_alignment = skill_passport_service.resume_evidence_alignment(
            db,
            other,
            [{"label": "Python", "priority": "required"}],
            target_role="Backend intern",
        )

    rows = {item["label"]: item for item in alignment["requirements"]}
    assert alignment["ats_score_effect"] == "none"
    assert rows["Python"]["status"] == "independent_or_simulated"
    assert rows["Variables"]["status"] == "independent_or_simulated"
    assert rows["Loops"]["status"] == "student_recorded_project"
    assert [item["evidence_class"] for item in rows["Loops"]["evidence"]] == ["project_contribution"]
    assert rows["SQL"]["status"] == "no_supportable_placeai_evidence"
    assert rows["FastAPI"]["status"] == "no_supportable_placeai_evidence"
    assert rows["Cloud deployment"]["status"] == "no_supportable_placeai_evidence"
    assert alignment["stronger_evidence_requirement_count"] == 2
    assert alignment["student_recorded_requirement_count"] == 1
    assert alignment["total_requirements"] == 6
    assert "does not add resume points" in alignment["note"]

    serialized = str(alignment).lower()
    for forbidden in (
        "source_id",
        "submission_digest",
        "initial_patch_digest",
        "final_patch_digest",
        "workspace_source",
        "evaluator_version",
    ):
        assert forbidden not in serialized

    # The other student only has assisted practice in the shared fixture.
    assert other_alignment["requirements"][0]["status"] == "no_supportable_placeai_evidence"
    assert other_alignment["stronger_evidence_requirement_count"] == 0


def test_resume_evidence_alignment_excludes_degraded_and_self_reported_only_records(passport):
    with passport.sessions() as db:
        db.add(CodingAssessmentAttempt(
            user_id=passport.owner_id,
            request_id=str(uuid4()),
            concept_id="python.variables.v1",
            assessment_id="python.variables.verify.v1",
            assessment_version="missing-history",
            evaluator_version="variables-product-v1",
            variant_id="cart-total",
            state="submitted",
            passed=True,
            submission_digest="7" * 64,
            submitted_at=utcnow(),
        ))
        db.commit()
        owner = db.get(User, passport.owner_id)
        alignment = skill_passport_service.resume_evidence_alignment(
            db,
            owner,
            [{"label": "Python", "priority": "required"}],
            target_role="Software engineer",
        )

    row = alignment["requirements"][0]
    assert row["status"] == "no_supportable_placeai_evidence"
    assert row["evidence"] == []
    assert alignment["stronger_evidence_requirement_count"] == 0


def test_roadmap_evidence_snapshot_is_bounded_supportable_and_non_scoring(passport):
    seed_full_owner_evidence(passport)
    with passport.sessions() as db:
        owner = db.get(User, passport.owner_id)
        snapshot = skill_passport_service.roadmap_evidence_snapshot(db, owner, limit=12)

    assert snapshot["version"] == "placeai-roadmap-evidence-1"
    assert snapshot["supportable_record_count"] == 4
    assert snapshot["counts"] == {
        "independently_assessed": 1,
        "simulated_workplace": 1,
        "practice_observed": 1,
        "project_contribution": 1,
    }
    assert "python" in snapshot["skill_tags"]
    classes = {item["evidence_class"] for item in snapshot["items"]}
    assert classes == {
        "independently_assessed",
        "simulated_workplace",
        "practice_observed",
        "project_contribution",
    }
    practice = next(item for item in snapshot["items"] if item["evidence_class"] == "practice_observed")
    assert "Assisted" in practice["limitation"]
    simulation = next(item for item in snapshot["items"] if item["evidence_class"] == "simulated_workplace")
    assert "not employment history" in simulation["limitation"]
    project = next(item for item in snapshot["items"] if item["evidence_class"] == "project_contribution")
    assert "not independent skill verification" in project["limitation"]

    serialized = str(snapshot).lower()
    for forbidden in (
        "source_id", "submission_digest", "initial_patch_digest", "final_patch_digest",
        "workspace_source", "evaluator_version", "mastery_score", "employability_score",
    ):
        assert forbidden not in serialized
    # Profile skills are self-reported input and must not be duplicated into the
    # server-owned roadmap evidence snapshot.
    assert "self_reported" not in classes
    assert "lack of placeai evidence does not mean" in snapshot["note"].lower()


def test_roadmap_evidence_snapshot_excludes_degraded_history(passport):
    with passport.sessions() as db:
        db.add(CodingAssessmentAttempt(
            user_id=passport.owner_id,
            request_id=str(uuid4()),
            concept_id="python.variables.v1",
            assessment_id="python.variables.verify.v1",
            assessment_version="missing-history",
            evaluator_version="variables-product-v1",
            variant_id="cart-total",
            state="submitted",
            passed=True,
            submission_digest="7" * 64,
            submitted_at=utcnow(),
        ))
        db.commit()
        owner = db.get(User, passport.owner_id)
        snapshot = skill_passport_service.roadmap_evidence_snapshot(db, owner)

    assert snapshot["supportable_record_count"] == 0
    assert snapshot["counts"]["independently_assessed"] == 0
    assert snapshot["items"] == []


def test_roadmap_evidence_snapshot_limit_is_hard_bounded(passport):
    seed_full_owner_evidence(passport)
    with passport.sessions() as db:
        owner = db.get(User, passport.owner_id)
        assert skill_passport_service.roadmap_evidence_snapshot(db, owner, limit=1)["supportable_record_count"] == 1
        assert skill_passport_service.roadmap_evidence_snapshot(db, owner, limit=0)["items"] == []
