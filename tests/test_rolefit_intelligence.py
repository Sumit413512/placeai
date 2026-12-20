from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.rolefit_consent import CONSENT_POLICY_VERSION, record_choice
from app.lab_models import CodingEvidence
from app.models import (
    Application,
    ApprovalStatus,
    DriveStatus,
    Job,
    Organization,
    OrganizationType,
    PlacementDrive,
    RecruiterProfile,
    StudentProfile,
    User,
    UserRole,
    utcnow,
)
from app.routers import rolefit
from app.rolefit_models import RoleFitCandidateMatch, RoleFitMatchRun, RoleFitRoleRevision
from app.utils import create_access_token
from test_rolefit_standalone_migration import _migration


@pytest.fixture
def rolefit_app(monkeypatch):
    monkeypatch.setenv("PLACEAI_ROLEFIT_ISOLATED_TEST", "1")
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with engine.begin() as db_conn:
        _migration("20261207_rolefit_0004")._install_sqlite(db_conn)

    @event.listens_for(engine, "before_cursor_execute")
    def assert_append_only(conn, cursor, statement, parameters, context, executemany):
        sql = statement.strip().lower()
        if sql.startswith(("update rolefit_", "delete from rolefit_")):
            raise AssertionError("RoleFit persistence must remain append-only")

    sessions = sessionmaker(bind=engine, expire_on_commit=False)

    with sessions() as db:
        institution = Organization(
            name="RoleFit Institute",
            slug=f"rolefit-{uuid4().hex[:8]}",
            organization_type=OrganizationType.institution,
            is_active=True,
        )
        db.add(institution)
        db.flush()

        recruiter_user = User(
            username=f"rolefit_recruiter_{uuid4().hex[:6]}",
            email=f"rolefit.recruiter.{uuid4().hex[:6]}@example.invalid",
            hashed_password="local-test",
            role=UserRole.recruiter,
            is_active=True,
            email_verified=True,
        )
        other_user = User(
            username=f"rolefit_other_{uuid4().hex[:6]}",
            email=f"rolefit.other.{uuid4().hex[:6]}@example.invalid",
            hashed_password="local-test",
            role=UserRole.recruiter,
            is_active=True,
            email_verified=True,
        )
        unverified_user = User(
            username=f"rolefit_unverified_{uuid4().hex[:6]}",
            email=f"rolefit.unverified.{uuid4().hex[:6]}@example.invalid",
            hashed_password="local-test",
            role=UserRole.recruiter,
            is_active=True,
            email_verified=True,
        )
        db.add_all([recruiter_user, other_user, unverified_user])
        db.flush()
        recruiter = RecruiterProfile(
            user_id=recruiter_user.id,
            full_name="Verified Recruiter",
            company_name="RoleFit Company",
            is_verified=True,
        )
        other_recruiter = RecruiterProfile(
            user_id=other_user.id,
            full_name="Other Recruiter",
            company_name="Other Company",
            is_verified=True,
        )
        unverified = RecruiterProfile(
            user_id=unverified_user.id,
            full_name="Unverified Recruiter",
            company_name="Pending Company",
            is_verified=False,
        )
        db.add_all([recruiter, other_recruiter, unverified])
        db.flush()

        students = []
        for index, (name, cgpa, opt_in) in enumerate([
            ("Practiced Python", 8.5, True),
            ("Self Reported Python", 8.0, True),
            ("Ineligible Python", 5.0, True),
            ("Opted Out Python", 9.0, False),
        ]):
            user = User(
                username=f"rolefit_student_{index}_{uuid4().hex[:5]}",
                email=f"rolefit.student.{index}.{uuid4().hex[:5]}@example.invalid",
                hashed_password="local-test",
                role=UserRole.student,
                is_active=True,
                email_verified=True,
                organization_id=institution.id,
            )
            db.add(user)
            db.flush()
            profile = StudentProfile(
                user_id=user.id,
                organization_id=institution.id,
                full_name=name,
                college=institution.name,
                degree="BTech",
                branch="CSE",
                graduation_year=2027,
                cgpa=cgpa,
                skills_json='["Python variables"]',
                placement_opt_in=opt_in,
                is_verified=True,
            )
            db.add(profile)
            db.flush()
            students.append((user, profile))

        assessed_user, assessed_profile = students[0]
        db.add(CodingEvidence(
            user_id=assessed_user.id,
            request_id=str(uuid4()),
            lesson_id="python.variables.v1",
            kind="challenge",
            correct=True,
            payload_digest="a" * 64,
        ))

        campus_job = Job(
            recruiter_id=recruiter.id,
            title="Python Backend Intern",
            description="Build and test backend services for a campus internship using Python.",
            visibility="campus",
            target_organization_id=institution.id,
            approval_status=ApprovalStatus.approved,
            is_active=True,
        )
        campus_job.required_skills = ["Python variables"]
        db.add(campus_job)
        db.flush()

        drive = PlacementDrive(
            organization_id=institution.id,
            job_id=campus_job.id,
            title="Python Backend Intern Drive",
            status=DriveStatus.open,
            min_cgpa=7.0,
            registration_deadline=utcnow() + timedelta(days=14),
        )
        db.add(drive)

        public_job = Job(
            recruiter_id=recruiter.id,
            title="Public Python Intern",
            description="Public applicant-only Python internship used for RoleFit authorization testing.",
            visibility="public",
            approval_status=ApprovalStatus.approved,
            is_active=True,
        )
        public_job.required_skills = ["Python variables"]
        db.add(public_job)
        db.flush()
        db.add(Application(student_id=assessed_profile.id, job_id=public_job.id))

        unverified_job = Job(
            recruiter_id=unverified.id,
            title="Pending Recruiter Role",
            description="Role owned by an unverified recruiter and unavailable to RoleFit.",
            visibility="public",
            approval_status=ApprovalStatus.approved,
            is_active=True,
        )
        unverified_job.required_skills = ["Python variables"]
        db.add(unverified_job)
        db.commit()

        data = SimpleNamespace(
            recruiter_user_id=recruiter_user.id,
            other_user_id=other_user.id,
            unverified_user_id=unverified_user.id,
            campus_job_id=campus_job.id,
            public_job_id=public_job.id,
            unverified_job_id=unverified_job.id,
            assessed_student_id=students[0][1].id,
            self_student_id=students[1][1].id,
            ineligible_student_id=students[2][1].id,
            opted_out_student_id=students[3][1].id,
        )
        users = [recruiter_user, other_user, unverified_user]
        data.headers = [
            {"Authorization": "Bearer " + create_access_token(user.email, user.auth_version or 1)}
            for user in users
        ]

    app = FastAPI()
    app.include_router(rolefit.router)

    def database():
        with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = database
    with TestClient(app) as client:
        data.client = client
        data.sessions = sessions
        yield data
    engine.dispose()


def _blueprint(client, headers, job_id, request_id=None):
    request_id = request_id or str(uuid4())
    response = client.post(
        f"/recruiters/rolefit/jobs/{job_id}/blueprints",
        headers=headers,
        json={
            "request_id": request_id,
            "criteria": [
                {"label": "Python variables", "importance": "required", "weight": 10},
            ],
        },
    )
    assert response.status_code == 201, response.text
    return response, request_id


def _seed_consent(fixture, job_id, revision_id, student_ids=None, *, action="grant", scope_override=None):
    if student_ids is None:
        student_ids = [fixture.assessed_student_id, fixture.self_student_id, fixture.ineligible_student_id]
    with fixture.sessions() as db:
        campus = job_id == fixture.campus_job_id
        drive = db.query(PlacementDrive).filter_by(job_id=job_id).first() if campus else None
        scope = scope_override or (f"campus_drive:{drive.id}" if campus else "public_applicants")
        for student_id in student_ids:
            student = db.get(StudentProfile, student_id)
            record_choice(db, current_user_id=student.user_id, role_revision_id=revision_id,
                          placement_scope=scope, action=action,
                          submitted_policy_version=CONSENT_POLICY_VERSION)
        db.commit()


def test_rolefit_blueprint_is_confirmed_versioned_and_idempotent(rolefit_app):
    client, headers = rolefit_app.client, rolefit_app.headers[0]
    suggested = client.get(
        f"/recruiters/rolefit/jobs/{rolefit_app.campus_job_id}/suggested-blueprint",
        headers=headers,
    )
    assert suggested.status_code == 200, suggested.text
    assert suggested.json()["requires_recruiter_confirmation"] is True
    assert suggested.json()["criteria"] == [{
        "criterion_key": "python variables",
        "label": "Python variables",
        "importance": "required",
        "weight": 10,
    }]

    created, request_id = _blueprint(client, headers, rolefit_app.campus_job_id)
    body = created.json()
    assert body["revision_number"] == 1
    assert body["scoring_policy_version"] == "rolefit-v3-required-first"
    assert body["criteria"][0]["criterion_key"] == "python variables"

    replay = client.post(
        f"/recruiters/rolefit/jobs/{rolefit_app.campus_job_id}/blueprints",
        headers=headers,
        json={
            "request_id": request_id,
            "criteria": [{"label": "Python variables", "importance": "required", "weight": 10}],
        },
    )
    assert replay.status_code == 201
    assert replay.json()["id"] == body["id"]

    conflict = client.post(
        f"/recruiters/rolefit/jobs/{rolefit_app.campus_job_id}/blueprints",
        headers=headers,
        json={
            "request_id": request_id,
            "criteria": [{"label": "Python variables", "importance": "required", "weight": 11}],
        },
    )
    assert conflict.status_code == 409

    duplicate = client.post(
        f"/recruiters/rolefit/jobs/{rolefit_app.campus_job_id}/blueprints",
        headers=headers,
        json={
            "request_id": str(uuid4()),
            "criteria": [
                {"label": "Postgres", "importance": "required", "weight": 10},
                {"label": "PostgreSQL", "importance": "preferred", "weight": 5},
            ],
        },
    )
    assert duplicate.status_code == 422
    assert "Duplicate" in duplicate.json()["detail"]


def test_rolefit_ranks_stronger_evidence_above_self_report_and_keeps_eligibility_separate(rolefit_app):
    client, headers = rolefit_app.client, rolefit_app.headers[0]
    blueprint, _ = _blueprint(client, headers, rolefit_app.campus_job_id)
    _seed_consent(rolefit_app, rolefit_app.campus_job_id, blueprint.json()["id"])
    run = client.post(
        f"/recruiters/rolefit/jobs/{rolefit_app.campus_job_id}/runs",
        headers=headers,
        json={"request_id": str(uuid4()), "role_revision_id": blueprint.json()["id"]},
    )
    assert run.status_code == 201, run.text
    data = run.json()
    assert data["candidate_scope"].startswith("campus_drive:")
    assert data["counts"] == {
        "considered": 3,
        "eligible": 2,
        "ranked": 2,
        "excluded_by_eligibility": 1,
    }

    ranked = [item for item in data["candidates"] if item["rank"] is not None]
    assert [item["student_id"] for item in ranked] == [
        rolefit_app.assessed_student_id,
        rolefit_app.self_student_id,
    ]
    assert ranked[0]["rolefit_score"] == 65.0
    assert ranked[0]["evidence_confidence_score"] == 65.0
    assert ranked[0]["criteria"][0]["evidence_class"] == "practice_observed"

    assert ranked[1]["coverage_score"] == 100.0
    assert ranked[1]["evidence_confidence_score"] == 30.0
    assert ranked[1]["rolefit_score"] == 30.0
    assert ranked[1]["criteria"][0]["evidence_class"] == "self_reported"
    assert "not independently verified" in ranked[1]["criteria"][0]["limitation"].lower()

    visible_ids = {item["student_id"] for item in data["candidates"]}
    assert rolefit_app.ineligible_student_id not in visible_ids
    assert rolefit_app.opted_out_student_id not in visible_ids
    assert any(
        "CGPA" in item["reason"] and item["count"] == 1
        for item in data["eligibility_exclusions"]
    )

    serialized = run.text.lower()
    for forbidden in (
        "gender", "religion", "caste", "race", "ethnicity", "sexual_orientation",
        "submission_digest", "workspace_source", "source_id",
    ):
        assert forbidden not in serialized


def test_rolefit_run_is_immutable_and_replay_returns_recorded_snapshot(rolefit_app):
    client, headers = rolefit_app.client, rolefit_app.headers[0]
    blueprint, _ = _blueprint(client, headers, rolefit_app.campus_job_id)
    _seed_consent(rolefit_app, rolefit_app.campus_job_id, blueprint.json()["id"])
    request_id = str(uuid4())
    payload = {"request_id": request_id, "role_revision_id": blueprint.json()["id"]}
    first = client.post(
        f"/recruiters/rolefit/jobs/{rolefit_app.campus_job_id}/runs",
        headers=headers,
        json=payload,
    )
    second = client.post(
        f"/recruiters/rolefit/jobs/{rolefit_app.campus_job_id}/runs",
        headers=headers,
        json=payload,
    )
    assert first.status_code == second.status_code == 201
    assert first.json() == second.json()

    with rolefit_app.sessions() as db:
        assert db.query(RoleFitRoleRevision).count() == 1
        assert db.query(RoleFitMatchRun).count() == 1
        assert db.query(RoleFitCandidateMatch).count() == 3


def test_public_rolefit_only_scores_existing_applicants(rolefit_app):
    client, headers = rolefit_app.client, rolefit_app.headers[0]
    blueprint, _ = _blueprint(client, headers, rolefit_app.public_job_id)
    _seed_consent(rolefit_app, rolefit_app.public_job_id, blueprint.json()["id"])
    run = client.post(
        f"/recruiters/rolefit/jobs/{rolefit_app.public_job_id}/runs",
        headers=headers,
        json={"request_id": str(uuid4()), "role_revision_id": blueprint.json()["id"]},
    )
    assert run.status_code == 201, run.text
    data = run.json()
    assert data["candidate_scope"] == "public_applicants"
    assert data["counts"]["considered"] == 1
    assert [item["student_id"] for item in data["candidates"]] == [
        rolefit_app.assessed_student_id
    ]


def test_rolefit_enforces_recruiter_verification_and_job_ownership(rolefit_app):
    client = rolefit_app.client
    unverified = client.get(
        f"/recruiters/rolefit/jobs/{rolefit_app.unverified_job_id}/suggested-blueprint",
        headers=rolefit_app.headers[2],
    )
    assert unverified.status_code == 403

    foreign = client.get(
        f"/recruiters/rolefit/jobs/{rolefit_app.campus_job_id}/suggested-blueprint",
        headers=rolefit_app.headers[1],
    )
    assert foreign.status_code == 404


def test_rolefit_missing_evidence_is_not_stated_as_missing_skill(rolefit_app):
    client, headers = rolefit_app.client, rolefit_app.headers[0]
    response = client.post(
        f"/recruiters/rolefit/jobs/{rolefit_app.campus_job_id}/blueprints",
        headers=headers,
        json={
            "request_id": str(uuid4()),
            "criteria": [{"label": "Docker", "importance": "preferred", "weight": 5}],
        },
    )
    assert response.status_code == 201
    _seed_consent(rolefit_app, rolefit_app.campus_job_id, response.json()["id"])
    run = client.post(
        f"/recruiters/rolefit/jobs/{rolefit_app.campus_job_id}/runs",
        headers=headers,
        json={"request_id": str(uuid4()), "role_revision_id": response.json()["id"]},
    )
    assert run.status_code == 201, run.text
    ranked = [item for item in run.json()["candidates"] if item["rank"] is not None]
    assert ranked
    assert all(item["criteria"][0]["matched"] is False for item in ranked)
    assert all(
        "does not prove the candidate lacks the skill" in item["criteria"][0]["limitation"]
        for item in ranked
    )
    assert all(item["criteria"][0]["evidence_status"] == "unknown" for item in ranked)
    assert all(item["criteria"][0]["evidence_proofs"] == [] for item in ranked)


def test_real_adapter_consent_explanation_and_withdrawal_evidence_path(rolefit_app):
    """Exercise the real adapter and APIs without fabricated independent evidence."""
    from app.utils import create_access_token

    client, recruiter = rolefit_app.client, rolefit_app.headers[0]
    with rolefit_app.sessions() as db:
        assessed = db.get(StudentProfile, rolefit_app.assessed_student_id)
        preferred_only = db.get(StudentProfile, rolefit_app.self_student_id)
        assessed.skills = ["Python variables", "SQL"]
        preferred_only.skills = []
        db.query(CodingEvidence).filter_by(user_id=assessed.user_id).delete()
        for user_id in (assessed.user_id, preferred_only.user_id):
            db.add(CodingEvidence(
                user_id=user_id,
                request_id=str(uuid4()),
                lesson_id="python.loops.v1",
                kind="challenge",
                correct=True,
                payload_digest="b" * 64,
            ))
        student_headers = {
            profile.id: {
                "Authorization": "Bearer " + create_access_token(
                    profile.user.email, profile.user.auth_version or 1
                )
            }
            for profile in (assessed, preferred_only)
        }
        db.commit()

    blueprint = client.post(
        f"/recruiters/rolefit/jobs/{rolefit_app.campus_job_id}/blueprints",
        headers=recruiter,
        json={
            "request_id": str(uuid4()),
            "criteria": [
                {"label": "Python variables", "importance": "required", "weight": 5},
                {"label": "SQL", "importance": "required", "weight": 5},
                {"label": "Python loops", "importance": "preferred", "weight": 10},
            ],
        },
    )
    assert blueprint.status_code == 201, blueprint.text
    revision = blueprint.json()["id"]
    sharing = f"/students/rolefit/revisions/{revision}/sharing"
    consent = {"confirmation": True, "policy_version": CONSENT_POLICY_VERSION}
    for student_id in (rolefit_app.assessed_student_id, rolefit_app.self_student_id):
        granted = client.put(sharing, headers=student_headers[student_id], json=consent)
        assert granted.status_code == 200, granted.text
        assert granted.json()["sharing"] is True

    run = client.post(
        f"/recruiters/rolefit/jobs/{rolefit_app.campus_job_id}/runs",
        headers=recruiter,
        json={"request_id": str(uuid4()), "role_revision_id": revision},
    )
    assert run.status_code == 201, run.text
    explanation = client.get(
        f"/recruiters/rolefit/runs/{run.json()['id']}", headers=recruiter
    )
    assert explanation.status_code == 200, explanation.text
    candidates = {row["student_id"]: row for row in explanation.json()["candidates"]}

    assessed = candidates[rolefit_app.assessed_student_id]
    assert assessed["rank"] == 1
    assert assessed["all_required_met"] is False
    assert assessed["required_evidence_score"] == 30.0
    assert assessed["rolefit_score"] == 47.5
    by_key = {row["criterion_key"]: row for row in assessed["criteria"]}
    assert by_key["python variables"]["evidence_class"] == "self_reported"
    assert by_key["sql"]["evidence_class"] == "self_reported"
    assert by_key["python loops"]["evidence_class"] == "practice_observed"
    assert by_key["sql"]["evidence_titles"] == ["sql"]
    assert by_key["python loops"]["evidence_titles"] == ["PlaceAI practice: python loops"]

    # Every recruiter-visible proof remains criterion-bound and the real adapter
    # emits no independent assessment for claims or assisted lessons.
    for key, criterion in by_key.items():
        assert criterion["evidence_status"] == "supported"
        assert criterion["evidence_proofs"]
        assert {proof["criterion_key"] for proof in criterion["evidence_proofs"]} == {key}
        assert all(
            proof["evidence_class"] != "independently_assessed"
            for proof in criterion["evidence_proofs"]
        )

    preferred = candidates[rolefit_app.self_student_id]
    assert preferred["rank"] == 2
    assert preferred["rolefit_score"] == 32.5
    assert preferred["required_evidence_score"] == 0.0
    preferred_by_key = {row["criterion_key"]: row for row in preferred["criteria"]}
    assert preferred_by_key["python loops"]["evidence_class"] == "practice_observed"
    for key in ("python variables", "sql"):
        gap = preferred_by_key[key]
        assert gap["matched"] is False
        assert gap["evidence_status"] == "unknown"
        assert gap["evidence_proofs"] == []
        assert "does not prove the candidate lacks the skill" in gap["limitation"]

    withdrawn = client.delete(
        sharing, headers=student_headers[rolefit_app.assessed_student_id]
    )
    assert withdrawn.status_code == 200 and withdrawn.json() == {"sharing": False}
    after = client.get(f"/recruiters/rolefit/runs/{run.json()['id']}", headers=recruiter)
    assert after.status_code == 200
    assert rolefit_app.assessed_student_id not in {
        row["student_id"] for row in after.json()["candidates"]
    }


def test_same_title_different_skill_proofs_stay_bound_to_their_criterion():
    from app import rolefit_engine as engine

    result = engine.score_candidate(
        [
            {"label": "SQL", "importance": "required", "weight": 5},
            {"label": "Python loops", "importance": "preferred", "weight": 5},
        ],
        [
            {
                "title": "Shared assessment title",
                "skill_tags": ["SQL"],
                "evidence_class": "self_reported",
                "verification": "none",
                "limitation": "Claim only.",
            },
            {
                "title": "Shared assessment title",
                "skill_tags": ["Python loops"],
                "evidence_class": "practice_observed",
                "verification": "server_observed_practice",
                "limitation": "Assisted practice only.",
            },
        ],
    )
    by_key = {row["criterion_key"]: row for row in result["criteria"]}
    assert by_key["sql"]["evidence_proofs"] == [{
        "criterion_key": "sql",
        "title": "Shared assessment title",
        "evidence_class": "self_reported",
        "verification": "none",
        "limitation": "Claim only.",
    }]
    assert by_key["python loops"]["evidence_proofs"] == [{
        "criterion_key": "python loops",
        "title": "Shared assessment title",
        "evidence_class": "practice_observed",
        "verification": "server_observed_practice",
        "limitation": "Assisted practice only.",
    }]


def test_rolefit_weighted_evidence_and_taxonomy():
    from app import rolefit_engine as engine
    criteria = [{"label": "Python variables", "weight": 3, "importance": "required"},
                {"label": "SQL", "weight": 1, "importance": "preferred"}]
    evidence = [{"evidence_class": "independently_assessed", "title": "Variables", "skill_tags": ["python variables"]},
                {"evidence_class": "self_reported", "title": "SQL", "skill_tags": ["SQL"]}]
    score = engine.score_candidate(criteria, evidence)
    assert score["coverage_score"] == 100
    assert score["rolefit_score"] == 82.5
    assert score["all_required_met"] is True
    assert score["required_evidence_score"] == 100.0
    assert engine.score_candidate([{"label": "Python", "weight": 1}], evidence)["rolefit_score"] == 0
    assert engine.score_candidate(criteria, evidence + evidence)["rolefit_score"] == 82.5
    for label in ("Gender", "Religion", "Caste", "College prestige"):
        with pytest.raises(engine.RoleFitError):
            engine.normalize_criteria([{"label": label, "weight": 1}])
    with pytest.raises(engine.RoleFitError):
        engine.normalize_criteria([{"label": "Python", "weight": 1.5}])


def test_required_evidence_ranks_before_preferred_only_score():
    from app import rolefit_engine as engine
    blueprint = [
        {"label": "SQL", "importance": "required", "weight": 4},
        {"label": "Docker", "importance": "preferred", "weight": 6},
    ]
    required = engine.score_candidate(blueprint, [{
        "title": "Reviewed joins exercise", "skill_tags": ["SQL"],
        "evidence_class": "independently_assessed", "verification": "server_assessed",
        "limitation": "A bounded SQL assessment.",
    }])
    preferred = engine.score_candidate(blueprint, [{
        "title": "Reviewed container exercise", "skill_tags": ["Docker"],
        "evidence_class": "independently_assessed", "verification": "server_assessed",
        "limitation": "A bounded Docker assessment.",
    }])
    assert required["rolefit_score"] == 40.0
    assert preferred["rolefit_score"] == 60.0
    assert required["required_evidence_score"] == 100.0
    assert preferred["required_evidence_score"] == 0.0
    assert engine.ranking_key(required) < engine.ranking_key(preferred)


def test_historical_run_hides_revoked_candidate(rolefit_app):
    c, h = rolefit_app.client, rolefit_app.headers[0]
    job = rolefit_app.campus_job_id
    blueprint, _ = _blueprint(c, h, job)
    _seed_consent(rolefit_app, job, blueprint.json()["id"])
    run = c.post(f"/recruiters/rolefit/jobs/{job}/runs", headers=h, json={
        "request_id": str(uuid4()), "role_revision_id": blueprint.json()["id"]})
    assert run.status_code == 201, run.text
    with rolefit_app.sessions() as db:
        student = db.get(StudentProfile, rolefit_app.assessed_student_id)
        student.placement_opt_in = False
        db.commit()
    read = c.get(f"/recruiters/rolefit/runs/{run.json()['id']}", headers=h)
    assert read.status_code == 200, read.text
    assert rolefit_app.assessed_student_id not in read.text
    assert read.json()["counts"]["eligible"] == 1
    assert [item["rank"] for item in read.json()["candidates"]] == [1]


def test_recruiter_reads_only_current_exact_grants_and_cannot_revive_old_runs(rolefit_app, monkeypatch):
    client, headers = rolefit_app.client, rolefit_app.headers[0]
    job = rolefit_app.campus_job_id
    blueprint, _ = _blueprint(client, headers, job)
    revision = blueprint.json()["id"]
    alternate, _ = _blueprint(client, headers, job)
    target = rolefit_app.assessed_student_id
    _seed_consent(rolefit_app, job, alternate.json()["id"], [target])
    _seed_consent(rolefit_app, job, revision, [rolefit_app.self_student_id], scope_override="campus_drive:wrong")
    original = rolefit.rolefit_evidence.rolefit_evidence_snapshot
    observed = []

    def observe(db, user):
        observed.append(user.student_profile.id)
        return original(db, user)

    monkeypatch.setattr(rolefit.rolefit_evidence, "rolefit_evidence_snapshot", observe)

    def run():
        response = client.post(f"/recruiters/rolefit/jobs/{job}/runs", headers=headers,
                               json={"request_id": str(uuid4()), "role_revision_id": revision})
        assert response.status_code == 201, response.text
        assert response.headers["cache-control"] == "private, no-store"
        return response.json()

    def read(run_id):
        response = client.get(f"/recruiters/rolefit/runs/{run_id}", headers=headers)
        assert response.status_code == 200, response.text
        assert response.headers["cache-control"] == "private, no-store"
        return response.json()["candidates"]

    assert run()["candidates"] == []
    assert observed == []  # Don't even read evidence for wrong scopes.
    _seed_consent(rolefit_app, job, revision, [target])
    historical = run()
    assert [row["student_id"] for row in historical["candidates"]] == [target]
    assert observed == [target]
    _seed_consent(rolefit_app, job, revision, [target], action="withdraw")
    assert read(historical["id"]) == []
    _seed_consent(rolefit_app, job, revision, [target])
    assert read(historical["id"]) == []  # Re-consenting does not revive past results.
    assert [row["student_id"] for row in run()["candidates"]] == [target]


def test_hosted_rolefit_gate_fails_closed(monkeypatch):
    from fastapi import HTTPException
    monkeypatch.setenv("PLACEAI_ROLEFIT_ISOLATED_TEST", "1")
    monkeypatch.setenv("VERCEL_ENV", "preview")
    with pytest.raises(HTTPException) as error:
        rolefit.require_rolefit()
    assert error.value.status_code == 404


def test_shortlist_is_manual_idempotent_private_and_consent_bound(rolefit_app):
    from app.rolefit_models import RoleFitShortlistEvent

    c, owner, outsider = rolefit_app.client, *rolefit_app.headers[:2]
    job = rolefit_app.public_job_id
    blueprint, _ = _blueprint(c, owner, job)
    rev = blueprint.json()["id"]
    student = rolefit_app.assessed_student_id
    _seed_consent(rolefit_app, job, rev, [student])

    def make_run():
        result = c.post(f"/recruiters/rolefit/jobs/{job}/runs", headers=owner,
                        json={"request_id": str(uuid4()), "role_revision_id": rev})
        assert result.status_code == 201, result.text
        return result.json()

    result = make_run()
    assert [r["shortlisted"] for r in result["candidates"]] == [False]
    path = f"/recruiters/rolefit/runs/{result['id']}/candidates/{student}/shortlist"
    assert c.put(path, headers=outsider, json={"shortlisted": True}).status_code == 404
    assert c.put(path, headers=owner, json={"shortlisted": "true"}).status_code == 422
    assert c.put(path, headers=owner, json={"shortlisted": True}).json() == {"shortlisted": True}
    assert c.put(path, headers=owner, json={"shortlisted": True}).json() == {"shortlisted": True}
    with rolefit_app.sessions() as db:
        assert db.query(RoleFitShortlistEvent).count() == 1
        assert db.query(Application).filter_by(job_id=job, student_id=student).one().status.value != "shortlisted"
    assert c.get(f"/recruiters/rolefit/runs/{result['id']}", headers=owner).json()["candidates"][0]["shortlisted"] is True
    assert c.put(path, headers=owner, json={"shortlisted": False}).json() == {"shortlisted": False}
    assert c.put(path, headers=owner, json={"shortlisted": True}).json() == {"shortlisted": True}
    _seed_consent(rolefit_app, job, rev, [student], action="withdraw")
    assert c.put(path, headers=owner, json={"shortlisted": False}).status_code == 404
    _seed_consent(rolefit_app, job, rev, [student])
    old = c.get(f"/recruiters/rolefit/runs/{result['id']}", headers=owner)
    assert old.json()["candidates"] == []
    assert [r["shortlisted"] for r in make_run()["candidates"]] == [False]
