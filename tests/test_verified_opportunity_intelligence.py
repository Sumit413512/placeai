import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.app import app, runtime_readiness_errors
from app.database import Base, get_db
from app.dependencies import require_institution_admin, require_platform_admin, require_student
from app.models import Organization, OrganizationType, StudentProfile, User, UserRole
from app.opportunity_verification import assess_opportunity, student_match


NOW = datetime(2026, 11, 29, 12, 0, 0)


def valid_payload(**updates):
    payload = {
        "company_name": "Acme Engineering",
        "company_domain": "acme.example",
        "title": "Java Developer Intern",
        "description": "Build and test reliable Java services with the engineering team.",
        "requirements": "Java, SQL, Git",
        "apply_instructions": "Apply on the official careers page.",
        "apply_url": "https://acme.example/careers/java-intern",
        "official_company_url": "https://acme.example",
        "official_careers_match": True,
        "collection_method": "approved_feed",
        "posted_at": NOW - timedelta(days=2),
        "expires_at": NOW + timedelta(days=14),
        "source_status": "open",
    }
    payload.update(updates)
    return payload


def test_fresh_official_listing_enters_human_review():
    result = assess_opportunity(valid_payload(), source_permission="approved", source_type="employer",
                                trust_tier=4, now=NOW)
    assert result.review_status == "needs_review"
    assert result.risk_score == 0
    assert result.verification_score >= 90


def test_upfront_fee_is_hard_rejected():
    result = assess_opportunity(valid_payload(description="Pay registration fee of INR 499 before interview."),
                                source_permission="approved", source_type="partner", now=NOW)
    assert result.review_status == "auto_rejected"
    assert "UPFRONT_PAYMENT_REQUEST" in result.risk_flags
    assert result.risk_score == 100


def test_stale_closed_and_shortened_listings_are_rejected():
    result = assess_opportunity(valid_payload(posted_at=NOW - timedelta(days=31), source_status="closed",
                                               apply_url="https://bit.ly/not-safe"),
                                source_permission="approved", source_type="government", now=NOW)
    assert result.review_status == "auto_rejected"
    assert {"LISTING_OLDER_THAN_30_DAYS", "SOURCE_MARKED_CLOSED", "SHORTENED_APPLICATION_URL"} <= set(result.risk_flags)


def test_social_source_requires_partner_api_or_human_submission():
    blocked = assess_opportunity(valid_payload(collection_method="approved_feed"), source_permission="approved",
                                 source_type="social", now=NOW)
    allowed = assess_opportunity(valid_payload(collection_method="human_submitted"), source_permission="approved",
                                 source_type="social", now=NOW)
    assert blocked.review_status == "auto_rejected"
    assert "UNAUTHORISED_SOCIAL_AUTOMATION" in blocked.risk_flags
    assert allowed.review_status == "needs_review"


def test_third_and_fourth_year_targeting_and_resume_match():
    opportunity = SimpleNamespace(
        title="Java Developer Intern",
        required_skills_json=json.dumps(["Java", "SQL", "Git"]),
        eligible_years_json=json.dumps([3, 4]),
        eligible_degrees_json=json.dumps(["B.Tech"]),
        eligible_branches_json=json.dumps(["Computer Science"]),
    )
    third_year = SimpleNamespace(current_semester=5, degree="B.Tech", branch="Computer Science",
                                 skills=["Java", "Git"], desired_roles=["Java Developer"])
    second_year = SimpleNamespace(current_semester=3, degree="B.Tech", branch="Computer Science",
                                  skills=["Java"], desired_roles=["Developer"])
    match = student_match(opportunity, third_year)
    assert match["eligible"] is True
    assert match["match_score"] >= 70
    assert match["missing_skills"] == ["sql"]
    assert student_match(opportunity, second_year)["eligible"] is False


def test_institution_targeting_can_narrow_a_role():
    opportunity = SimpleNamespace(
        title="Graduate Engineer",
        required_skills_json="[]", eligible_years_json="[]", eligible_degrees_json="[]",
        eligible_branches_json="[]",
    )
    student = SimpleNamespace(current_semester=5, degree="B.Tech", branch="Mechanical Engineering",
                              skills=[], desired_roles=[])
    result = student_match(opportunity, student, targeting={"eligible_years": [4]})
    assert result["eligible"] is False
    assert "Open to study year(s): 4" in result["reasons"]


def test_source_registry_requires_approval_before_activation():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    db = session_factory()
    platform = User(id="platform-source-admin", email="source-admin@example.test", username="source-admin",
                    hashed_password="x", role=UserRole.platform_admin, email_verified=True)
    db.add(platform); db.commit()

    def database():
        yield db

    saved_readiness_errors = list(runtime_readiness_errors)
    runtime_readiness_errors.clear()
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[require_platform_admin] = lambda: platform
    client = TestClient(app)
    try:
        created = client.post("/opportunity-intelligence/admin/sources", json={
            "name": "Official employer careers",
            "source_type": "employer",
            "base_url": "https://employer.example/careers",
            "ingestion_mode": "approved_feed",
            "permission_status": "pending",
            "trust_tier": 3,
            "is_active": False,
        })
        assert created.status_code == 201, created.text
        source_id = created.json()["id"]

        blocked_activation = client.patch(
            f"/opportunity-intelligence/admin/sources/{source_id}",
            json={"is_active": True},
        )
        assert blocked_activation.status_code == 422

        approved = client.patch(
            f"/opportunity-intelligence/admin/sources/{source_id}",
            json={"permission_status": "approved"},
        )
        assert approved.status_code == 200, approved.text
        assert approved.json()["permission_status"] == "approved"
        assert approved.json()["is_active"] is False

        activated = client.patch(
            f"/opportunity-intelligence/admin/sources/{source_id}",
            json={"is_active": True},
        )
        assert activated.status_code == 200, activated.text
        assert activated.json()["is_active"] is True

        blocked = client.patch(
            f"/opportunity-intelligence/admin/sources/{source_id}",
            json={"permission_status": "blocked", "is_active": True},
        )
        assert blocked.status_code == 200, blocked.text
        assert blocked.json()["permission_status"] == "blocked"
        assert blocked.json()["is_active"] is False
    finally:
        app.dependency_overrides.clear()
        runtime_readiness_errors[:] = saved_readiness_errors
        db.close()


def test_social_source_cannot_switch_to_unapproved_automated_collection():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    db = session_factory()
    platform = User(id="platform-social-admin", email="social-admin@example.test", username="social-admin",
                    hashed_password="x", role=UserRole.platform_admin, email_verified=True)
    db.add(platform); db.commit()

    def database():
        yield db

    saved_readiness_errors = list(runtime_readiness_errors)
    runtime_readiness_errors.clear()
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[require_platform_admin] = lambda: platform
    client = TestClient(app)
    try:
        created = client.post("/opportunity-intelligence/admin/sources", json={
            "name": "Human-submitted job board posts",
            "source_type": "social",
            "base_url": "https://jobs.example",
            "ingestion_mode": "manual",
            "permission_status": "pending",
            "trust_tier": 1,
            "is_active": False,
        })
        assert created.status_code == 201, created.text
        source_id = created.json()["id"]
        disallowed = client.patch(
            f"/opportunity-intelligence/admin/sources/{source_id}",
            json={"ingestion_mode": "rss"},
        )
        assert disallowed.status_code == 422
    finally:
        app.dependency_overrides.clear()
        runtime_readiness_errors[:] = saved_readiness_errors
        db.close()


def test_admin_to_institution_to_eligible_student_workflow():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    db = session_factory()
    organization = Organization(name="Demo Institute", slug="demo-institute", organization_type=OrganizationType.institution)
    platform = User(id="platform", email="platform@example.test", username="platform", hashed_password="x",
                    role=UserRole.platform_admin, email_verified=True)
    institution = User(id="institution", email="tpo@example.test", username="tpo", hashed_password="x",
                       role=UserRole.institution_admin, organization=organization, email_verified=True)
    student = User(id="student", email="student@example.test", username="student", hashed_password="x",
                   role=UserRole.student, organization=organization, email_verified=True)
    profile = StudentProfile(user=student, institution=organization, degree="B.Tech", branch="Computer Science",
                             current_semester=5, placement_opt_in=True)
    profile.skills = ["Java", "Git"]
    profile.desired_roles = ["Java Developer"]
    db.add_all([organization, platform, institution, student, profile]); db.commit()

    def database():
        yield db

    saved_readiness_errors = list(runtime_readiness_errors)
    runtime_readiness_errors.clear()
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[require_platform_admin] = lambda: platform
    client = TestClient(app)
    try:
        source = client.post("/opportunity-intelligence/admin/sources", json={
            "name": "Acme approved careers feed", "source_type": "employer",
            "base_url": "https://acme.example/careers", "ingestion_mode": "approved_feed",
            "permission_status": "approved", "trust_tier": 4, "is_active": True,
        })
        assert source.status_code == 201, source.text
        ingested = client.post("/opportunity-intelligence/admin/ingest", json={
            "source_id": source.json()["id"], "external_id": "JAVA-2026-11",
            "canonical_url": "https://acme.example/careers/java-intern",
            "apply_url": "https://acme.example/careers/java-intern/apply",
            "company_name": "Acme Engineering", "company_domain": "acme.example",
            "official_company_url": "https://acme.example", "official_careers_match": True,
            "title": "Java Developer Intern", "description": "Build reliable Java services with our engineering team.",
            "requirements": "Java, SQL and Git", "required_skills": ["Java", "SQL", "Git"],
            "eligible_degrees": ["B.Tech"], "eligible_branches": ["Computer Science"],
            "eligible_years": [3, 4], "posted_at": datetime.now(timezone.utc).isoformat(), "source_status": "open",
        })
        assert ingested.status_code == 201, ingested.text
        opportunity_id = ingested.json()["id"]
        approved = client.patch(f"/opportunity-intelligence/admin/{opportunity_id}/review",
                                json={"decision": "approved", "note": "Official career page confirmed."})
        assert approved.status_code == 200, approved.text

        app.dependency_overrides.pop(require_platform_admin)
        app.dependency_overrides[require_institution_admin] = lambda: institution
        pool = client.get("/opportunity-intelligence/institution/pool")
        assert pool.status_code == 200 and pool.json()[0]["institution_published"] is False
        published = client.post(f"/opportunity-intelligence/institution/{opportunity_id}/publish", json={
            "eligible_degrees": ["B.Tech"], "eligible_branches": ["Computer Science"], "eligible_years": [3, 4],
        })
        assert published.status_code == 200, published.text

        app.dependency_overrides.pop(require_institution_admin)
        app.dependency_overrides[require_student] = lambda: student
        visible = client.get("/opportunity-intelligence/student")
        assert visible.status_code == 200, visible.text
        assert visible.json()[0]["match"]["eligible"] is True
        assert visible.json()[0]["verification_label"] == "PlaceAI reviewed"
    finally:
        app.dependency_overrides.clear()
        runtime_readiness_errors[:] = saved_readiness_errors
        db.close()
