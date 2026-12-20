from __future__ import annotations

from datetime import timedelta

from fastapi import HTTPException
import pytest

from app.billing_models import StudentSubscription
from app.database import Base, SessionLocal, engine
from app.models import AuditEvent, Organization, StudentProfile, User, UserRole, generate_uuid, utcnow
from app.routers.career_roadmap import _record_generation_failure, _serialize
from app.roadmap_access import (
    CAREER_ROADMAP_FEATURE_CODE,
    CAREER_ROADMAP_ONE_TIME_PRICE_PAISE,
    ensure_roadmap_access,
    roadmap_access_status,
)
from app.roadmap_models import CareerRoadmap, StudentFeaturePurchase
from app.student_entitlements import student_access_status
from app.utils import get_hashed_password


def _student(kind: str):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    tag = generate_uuid()[:12]
    user = User(
        email=f"roadmap-{kind}-{tag}@placeai.example.com",
        username=f"roadmap_{kind}_{tag}",
        hashed_password=get_hashed_password("StudentPass123!"),
        role=UserRole.student,
        email_verified=True,
        is_active=True,
        created_at=utcnow(),
    )
    db.add(user)
    db.flush()
    profile = StudentProfile(user_id=user.id, full_name=f"Roadmap {kind}")
    db.add(profile)
    db.commit()
    db.refresh(user)
    db.refresh(profile)
    return db, user, profile


def test_free_trial_does_not_unlock_career_roadmap():
    db, user, _ = _student("trial")
    try:
        base = student_access_status(user, db)
        assert base["access_mode"] == "trial"
        assert base["premium_access"] is True

        roadmap = roadmap_access_status(user, db, base_access=base)
        assert roadmap["allowed"] is False
        assert roadmap["access_source"] == "locked"
        assert roadmap["price_inr"] == 20

        with pytest.raises(HTTPException) as exc:
            ensure_roadmap_access(user, db)
        assert exc.value.status_code == 402
        assert exc.value.detail["code"] == "CAREER_ROADMAP_ACCESS_REQUIRED"
    finally:
        db.close()


def test_paid_premium_student_gets_career_roadmap():
    db, user, profile = _student("premium")
    try:
        db.add(StudentSubscription(
            student_id=profile.id,
            plan_code="placeai_independent_monthly",
            status="active",
            amount_paise=29900,
            starts_at=utcnow(),
            expires_at=utcnow() + timedelta(days=30),
        ))
        db.commit()
        access = ensure_roadmap_access(user, db)
        assert access["allowed"] is True
        assert access["access_source"] == "premium"
    finally:
        db.close()


def test_institution_sponsored_student_gets_career_roadmap():
    db, user, profile = _student("campus")
    try:
        org = Organization(name=f"Roadmap College {generate_uuid()[:8]}", slug=f"roadmap-college-{generate_uuid()[:8]}", is_active=True)
        db.add(org)
        db.flush()
        user.organization_id = org.id
        profile.organization_id = org.id
        profile.is_verified = True
        db.commit()
        access = ensure_roadmap_access(user, db)
        assert access["allowed"] is True
        assert access["access_source"] == "institution"
    finally:
        db.close()


def test_roadmap_only_purchase_does_not_escalate_to_premium():
    db, user, profile = _student("feature")
    try:
        db.add(StudentFeaturePurchase(
            student_id=profile.id,
            feature_code=CAREER_ROADMAP_FEATURE_CODE,
            status="paid",
            provider="test",
            provider_payment_id=f"roadmap-test-{generate_uuid()}",
            amount_paise=CAREER_ROADMAP_ONE_TIME_PRICE_PAISE,
            purchased_at=utcnow(),
        ))
        db.commit()

        roadmap = ensure_roadmap_access(user, db)
        base = student_access_status(user, db)
        assert roadmap["allowed"] is True
        assert roadmap["access_source"] == "one_time_purchase"
        assert base["access_mode"] == "trial"
        assert base["plan_code"] == "placeai_independent_monthly"
    finally:
        db.close()



def test_failed_roadmap_generation_records_safe_audit_metadata():
    db, user, profile = _student("failure-audit")
    try:
        org = Organization(
            name=f"Roadmap Audit College {generate_uuid()[:8]}",
            slug=f"roadmap-audit-{generate_uuid()[:8]}",
            is_active=True,
        )
        db.add(org)
        db.flush()
        user.organization_id = org.id
        profile.organization_id = org.id
        profile.is_verified = True
        db.commit()

        _record_generation_failure(
            db,
            current_user=user,
            profile=profile,
            access_source="institution",
            market_region="India",
            error_code="CURRENT_MARKET_PROVIDER_AUTH",
            status_code=503,
            primary_code="CURRENT_MARKET_PROVIDER_AUTH",
            fallback_code="CURRENT_MARKET_FALLBACK_REJECTED",
            gateway_code="CURRENT_MARKET_GATEWAY_BUDGET",
            gateway_diagnostics={
                "gateway_http_status": 402,
                "gateway_error_type": "quota_for_entity_exceeded",
                "gateway_credential_source": "runtime_oidc",
                "response": "sensitive provider response",
                "token": "secret-token",
            },
        )

        event = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.actor_user_id == user.id,
                AuditEvent.action == "career_roadmap.generation_failed",
            )
            .order_by(AuditEvent.created_at.desc())
            .first()
        )
        assert event is not None
        assert event.details == {
            "stage": "market_research",
            "error_code": "CURRENT_MARKET_PROVIDER_AUTH",
            "status_code": 503,
            "market_region": "India",
            "access_source": "institution",
            "primary_code": "CURRENT_MARKET_PROVIDER_AUTH",
            "fallback_code": "CURRENT_MARKET_FALLBACK_REJECTED",
            "gateway_code": "CURRENT_MARKET_GATEWAY_BUDGET",
            "gateway_http_status": 402,
            "gateway_error_type": "quota_for_entity_exceeded",
            "gateway_credential_source": "runtime_oidc",
        }
        assert "prompt" not in event.details
        assert "response" not in event.details
        assert "api_key" not in event.details
    finally:
        db.close()


def test_roadmap_provider_label_distinguishes_grounded_fallbacks():
    source = open("app/routers/career_roadmap.py", encoding="utf-8").read()
    assert '"vercel_ai_gateway"' in source
    assert '"gemini" if str(model).lower().startswith("gemini") else "openai"' in source
    assert 'removeprefix("gateway:")' in source


@pytest.fixture(autouse=True)
def segmented_policy_compatibility(monkeypatch):
    """Keep coverage of the optional future segmented policy, explicitly disabled today."""
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "student_unified_access", False)


def test_saved_roadmap_serializes_generation_time_evidence_snapshot_separately():
    snapshot = {
        "version": "placeai-roadmap-evidence-1",
        "records": [{
            "evidence_class": "independently_assessed",
            "title": "Variables and expressions",
            "tags": ["python", "variables"],
            "verification": "specific_placeai_assessment",
            "limitation": "Specific assessment evidence; not broad skill mastery.",
        }],
        "supportable_tags": ["python", "variables"],
        "record_count": 1,
        "scoring": False,
    }
    row = CareerRoadmap(
        student_id="student-1",
        title="Backend roadmap",
        target_role="Backend Engineer",
        market_region="India",
        ai_provider="test",
        ai_model="test",
    )
    row.request_input = {
        "target_roles": ["Backend Engineer"],
        "target_fields": [],
        "interests": ["backend"],
        "current_skills": ["Python", "SQL"],
        "market_region": "India",
        "hours_per_week": 10,
    }
    row.market_snapshot = {"region": "India", "in_demand_skills": ["Python", "SQL"]}
    row.roadmap = {
        "title": "Backend roadmap",
        "estimated_days": 60,
        "weekly_hours": 10,
        "phases": [],
        "disclaimer": "Guidance only.",
        "_placeai_evidence_snapshot": snapshot,
    }
    row.sources = [{"title": "Source", "url": "https://example.com"}]

    payload = _serialize(row)
    assert payload["input"]["current_skills"] == ["Python", "SQL"]
    assert payload["evidence_snapshot"] == snapshot
    assert "_placeai_evidence_snapshot" not in payload["roadmap"]

    # Serialization must reflect the stored generation-time snapshot rather than
    # recomputing from whatever evidence the student may earn later.
    later_evidence = {"supportable_tags": ["python", "sql"], "record_count": 2}
    assert payload["evidence_snapshot"] != later_evidence
    assert payload["evidence_snapshot"]["supportable_tags"] == ["python", "variables"]


def test_old_saved_roadmap_without_evidence_snapshot_remains_readable():
    row = CareerRoadmap(
        student_id="student-old",
        title="Legacy roadmap",
        market_region="India",
    )
    row.request_input = {"current_skills": ["Python"]}
    row.market_snapshot = {"region": "India"}
    row.roadmap = {
        "title": "Legacy roadmap",
        "estimated_days": 90,
        "weekly_hours": 8,
        "phases": [],
        "disclaimer": "Guidance only.",
    }
    row.sources = []

    payload = _serialize(row)
    assert payload["evidence_snapshot"] is None
    assert payload["roadmap"]["title"] == "Legacy roadmap"
    assert payload["input"]["current_skills"] == ["Python"]
