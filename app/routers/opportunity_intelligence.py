from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, HttpUrl, field_validator
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_institution_admin, require_platform_admin, require_student
from app.models import (
    OpportunityPublication, OpportunityReport, OpportunitySource, Organization, StudentProfile,
    User, VerifiedOpportunity, utcnow,
)
from app.opportunity_verification import MAX_LISTING_AGE_DAYS, assess_opportunity, student_match
from app.services import record_audit

router = APIRouter(prefix="/opportunity-intelligence", tags=["Verified Opportunity Intelligence"])


def _naive_utc(value: datetime | None) -> datetime | None:
    if value is None or value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


class SourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    source_type: Literal["government", "employer", "partner", "social", "institution"]
    base_url: HttpUrl
    ingestion_mode: Literal["manual", "partner_api", "rss", "approved_feed"] = "manual"
    permission_status: Literal["pending", "approved", "blocked"] = "pending"
    trust_tier: int = Field(default=1, ge=1, le=5)
    is_active: bool = False

    @field_validator("is_active")
    @classmethod
    def active_requires_review(cls, value: bool, info):
        if value and info.data.get("permission_status") != "approved":
            raise ValueError("A source must have approved permission before activation")
        return value


class SourceUpdate(BaseModel):
    ingestion_mode: Literal["manual", "partner_api", "rss", "approved_feed"] | None = None
    permission_status: Literal["pending", "approved", "blocked"] | None = None
    trust_tier: int | None = Field(default=None, ge=1, le=5)
    is_active: bool | None = None


class OpportunityIngest(BaseModel):
    source_id: str
    external_id: str = Field(min_length=1, max_length=240)
    canonical_url: HttpUrl
    apply_url: HttpUrl
    company_name: str = Field(min_length=2, max_length=250)
    company_domain: str | None = Field(default=None, max_length=240)
    official_company_url: HttpUrl | None = None
    official_careers_match: bool | None = None
    collection_method: Literal["approved_feed", "partner_api", "human_submitted"] = "approved_feed"
    title: str = Field(min_length=3, max_length=240)
    description: str = Field(min_length=20, max_length=30000)
    requirements: str = Field(default="", max_length=12000)
    apply_instructions: str = Field(default="", max_length=5000)
    location: str | None = Field(default=None, max_length=240)
    work_mode: str | None = Field(default=None, max_length=40)
    employment_type: str | None = Field(default=None, max_length=60)
    salary_range: str | None = Field(default=None, max_length=160)
    experience_required: str | None = Field(default=None, max_length=160)
    required_skills: list[str] = Field(default_factory=list, max_length=60)
    eligible_degrees: list[str] = Field(default_factory=list, max_length=30)
    eligible_branches: list[str] = Field(default_factory=list, max_length=40)
    eligible_years: list[int] = Field(default_factory=list, max_length=6)
    applicant_count: int | None = Field(default=None, ge=0)
    posted_at: datetime
    expires_at: datetime | None = None
    source_status: Literal["open", "published", "active", "closed", "expired"] = "open"
    evidence: dict = Field(default_factory=dict)

    @field_validator("eligible_years")
    @classmethod
    def valid_years(cls, values):
        if any(value not in {1, 2, 3, 4, 5} for value in values):
            raise ValueError("Eligible study years must be between 1 and 5")
        return sorted(set(values))


class ReviewDecision(BaseModel):
    decision: Literal["approved", "rejected"]
    note: str = Field(default="", max_length=2000)


class PublicationRequest(BaseModel):
    eligible_degrees: list[str] = Field(default_factory=list, max_length=30)
    eligible_branches: list[str] = Field(default_factory=list, max_length=40)
    eligible_years: list[int] = Field(default_factory=list, max_length=6)


class ReportCreate(BaseModel):
    reason: Literal["fee_request", "closed", "impersonation", "unsafe_link", "misleading", "other"]
    details: str = Field(default="", max_length=2000)


def _source_out(source: OpportunitySource) -> dict:
    return {key: getattr(source, key) for key in (
        "id", "name", "source_type", "base_url", "ingestion_mode", "permission_status",
        "trust_tier", "is_active", "last_synced_at", "created_at",
    )}


def _opportunity_out(item: VerifiedOpportunity, source: OpportunitySource, *, match: dict | None = None) -> dict:
    def load(value, fallback):
        try: return json.loads(value or "")
        except (TypeError, ValueError): return fallback
    result = {key: getattr(item, key) for key in (
        "id", "external_id", "canonical_url", "apply_url", "company_name", "company_domain", "title",
        "description", "location", "work_mode", "employment_type", "salary_range", "experience_required",
        "applicant_count", "posted_at", "expires_at", "source_status", "review_status", "risk_score",
        "verification_score", "reviewed_at", "created_at",
    )}
    result.update({
        "required_skills": load(item.required_skills_json, []),
        "eligible_degrees": load(item.eligible_degrees_json, []),
        "eligible_branches": load(item.eligible_branches_json, []),
        "eligible_years": load(item.eligible_years_json, []),
        "risk_flags": load(item.risk_flags_json, []),
        "evidence": load(item.evidence_json, {}),
        "source": {"id": source.id, "name": source.name, "type": source.source_type, "trust_tier": source.trust_tier},
        "freshness_days": max(0, (utcnow() - item.posted_at).days),
        "verification_label": "PlaceAI reviewed" if item.review_status == "approved" else "Under review",
        "verification_disclaimer": "PlaceAI checks available evidence and risk signals; students should never pay to apply.",
    })
    if match is not None: result["match"] = match
    return result


def _institution(current_user: User, db: Session) -> Organization:
    organization = db.query(Organization).filter(
        Organization.id == current_user.organization_id, Organization.is_active.is_(True)
    ).first()
    if not organization:
        raise HTTPException(403, "Account is not linked to an active institution")
    return organization


@router.get("/admin/sources")
def list_sources(current_user: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    return [_source_out(source) for source in db.query(OpportunitySource).order_by(OpportunitySource.name).all()]


@router.post("/admin/sources", status_code=201)
def create_source(payload: SourceCreate, current_user: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    if payload.source_type == "social" and payload.ingestion_mode not in {"manual", "partner_api"}:
        raise HTTPException(422, "Social sources require human submission or an approved partner API")
    source = OpportunitySource(**payload.model_dump(mode="json"))
    source.base_url = str(payload.base_url)
    db.add(source); db.flush()
    record_audit(db, current_user, "opportunity.source.created", entity_type="opportunity_source", entity_id=source.id,
                 metadata={"name": source.name, "permission_status": source.permission_status})
    db.commit(); db.refresh(source)
    return _source_out(source)


@router.patch("/admin/sources/{source_id}")
def update_source(source_id: str, payload: SourceUpdate, current_user: User = Depends(require_platform_admin),
                  db: Session = Depends(get_db)):
    source = db.get(OpportunitySource, source_id)
    if not source:
        raise HTTPException(404, "Opportunity source not found")

    next_mode = payload.ingestion_mode or source.ingestion_mode
    next_permission = payload.permission_status or source.permission_status
    next_active = source.is_active if payload.is_active is None else payload.is_active
    if source.source_type == "social" and next_mode not in {"manual", "partner_api"}:
        raise HTTPException(422, "Social sources require human submission or an approved partner API")
    if next_permission == "blocked":
        next_active = False
    elif next_active and next_permission != "approved":
        raise HTTPException(422, "A source must have approved permission before activation")

    changes = payload.model_dump(exclude_none=True)
    if "ingestion_mode" in changes:
        source.ingestion_mode = next_mode
    if "permission_status" in changes:
        source.permission_status = next_permission
    if "trust_tier" in changes:
        source.trust_tier = payload.trust_tier
    source.is_active = next_active

    record_audit(
        db, current_user, "opportunity.source.updated", entity_type="opportunity_source", entity_id=source.id,
        metadata={
            "permission_status": source.permission_status,
            "ingestion_mode": source.ingestion_mode,
            "trust_tier": source.trust_tier,
            "is_active": source.is_active,
        },
    )
    db.commit(); db.refresh(source)
    return _source_out(source)


@router.post("/admin/ingest", status_code=201)
def ingest(payload: OpportunityIngest, current_user: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    source = db.get(OpportunitySource, payload.source_id)
    if not source or not source.is_active:
        raise HTTPException(422, "Source is missing or inactive")
    data = payload.model_dump()
    data["posted_at"], data["expires_at"] = _naive_utc(payload.posted_at), _naive_utc(payload.expires_at)
    assessment = assess_opportunity(data, source_permission=source.permission_status,
                                    source_type=source.source_type, trust_tier=source.trust_tier)
    item = db.query(VerifiedOpportunity).filter(
        VerifiedOpportunity.source_id == source.id, VerifiedOpportunity.external_id == payload.external_id
    ).first() or db.query(VerifiedOpportunity).filter(
        VerifiedOpportunity.fingerprint == assessment.fingerprint
    ).first() or VerifiedOpportunity(source_id=source.id, external_id=payload.external_id,
                                     fingerprint=assessment.fingerprint)
    item.fingerprint = assessment.fingerprint
    for key in ("canonical_url", "apply_url", "company_name", "company_domain", "title", "description", "location",
                "work_mode", "employment_type", "salary_range", "experience_required", "applicant_count",
                "posted_at", "expires_at", "source_status"):
        value = data.get(key)
        if key in {"canonical_url", "apply_url"}: value = str(value)
        setattr(item, key, value)
    item.required_skills_json = json.dumps(payload.required_skills)
    item.eligible_degrees_json = json.dumps(payload.eligible_degrees)
    item.eligible_branches_json = json.dumps(payload.eligible_branches)
    item.eligible_years_json = json.dumps(payload.eligible_years)
    item.review_status = assessment.review_status
    item.risk_score, item.verification_score = assessment.risk_score, assessment.verification_score
    item.risk_flags_json = json.dumps(assessment.risk_flags)
    item.evidence_json = json.dumps({**payload.evidence, "fingerprint": assessment.fingerprint,
                                     "official_company_url": str(payload.official_company_url or "")})
    item.raw_payload_json = json.dumps(payload.model_dump(mode="json"), default=str)
    db.add(item); source.last_synced_at = utcnow(); db.flush()
    record_audit(db, current_user, "opportunity.ingested", entity_type="verified_opportunity", entity_id=item.id,
                 metadata={"source": source.name, "review_status": item.review_status, "risk_flags": assessment.risk_flags})
    db.commit(); db.refresh(item)
    return _opportunity_out(item, source)


@router.get("/admin/queue")
def admin_queue(status: str | None = Query(default=None), current_user: User = Depends(require_platform_admin),
                db: Session = Depends(get_db)):
    query = db.query(VerifiedOpportunity, OpportunitySource).join(OpportunitySource)
    if status: query = query.filter(VerifiedOpportunity.review_status == status)
    return [_opportunity_out(item, source) for item, source in query.order_by(VerifiedOpportunity.created_at.desc()).all()]


@router.patch("/admin/{opportunity_id}/review")
def review(opportunity_id: str, payload: ReviewDecision, current_user: User = Depends(require_platform_admin),
           db: Session = Depends(get_db)):
    item = db.get(VerifiedOpportunity, opportunity_id)
    if not item: raise HTTPException(404, "Opportunity not found")
    if payload.decision == "approved" and (item.review_status == "auto_rejected" or item.risk_score >= 70):
        raise HTTPException(409, "High-risk or automatically rejected listings cannot be approved without correcting and re-ingesting the evidence")
    item.review_status, item.reviewed_by_user_id, item.reviewed_at = payload.decision, current_user.id, utcnow()
    evidence = json.loads(item.evidence_json or "{}")
    evidence["review_note"] = payload.note
    item.evidence_json = json.dumps(evidence)
    record_audit(db, current_user, f"opportunity.review.{payload.decision}", entity_type="verified_opportunity",
                 entity_id=item.id, metadata={"risk_score": item.risk_score})
    db.commit()
    return {"id": item.id, "review_status": item.review_status}


@router.get("/institution/pool")
def institution_pool(current_user: User = Depends(require_institution_admin), db: Session = Depends(get_db)):
    organization = _institution(current_user, db)
    rows = db.query(VerifiedOpportunity, OpportunitySource).join(OpportunitySource).filter(
        VerifiedOpportunity.review_status == "approved", VerifiedOpportunity.source_status.in_(("open", "active", "published"))
    ).order_by(VerifiedOpportunity.posted_at.desc()).all()
    publications = {row.opportunity_id: row for row in db.query(OpportunityPublication).filter(
        OpportunityPublication.organization_id == organization.id
    ).all()}
    output = []
    for item, source in rows:
        value = _opportunity_out(item, source)
        value["institution_published"] = bool(publications.get(item.id) and publications[item.id].is_published)
        output.append(value)
    return output


@router.post("/institution/{opportunity_id}/publish")
def publish(opportunity_id: str, payload: PublicationRequest, current_user: User = Depends(require_institution_admin),
            db: Session = Depends(get_db)):
    organization = _institution(current_user, db)
    item = db.get(VerifiedOpportunity, opportunity_id)
    if not item or item.review_status != "approved" or item.source_status not in {"open", "active", "published"}:
        raise HTTPException(404, "Approved active opportunity not found")
    publication = db.query(OpportunityPublication).filter(
        OpportunityPublication.opportunity_id == item.id,
        OpportunityPublication.organization_id == organization.id,
    ).first() or OpportunityPublication(opportunity_id=item.id, organization_id=organization.id,
                                       published_by_user_id=current_user.id)
    publication.is_published = True
    publication.targeting_json = json.dumps(payload.model_dump())
    db.add(publication)
    record_audit(db, current_user, "opportunity.institution.published", entity_type="verified_opportunity",
                 entity_id=item.id, metadata={"organization_id": organization.id, "targeting": payload.model_dump()})
    db.commit()
    return {"published": True, "opportunity_id": item.id}


@router.delete("/institution/{opportunity_id}/publish")
def unpublish(opportunity_id: str, current_user: User = Depends(require_institution_admin), db: Session = Depends(get_db)):
    organization = _institution(current_user, db)
    publication = db.query(OpportunityPublication).filter(
        OpportunityPublication.opportunity_id == opportunity_id,
        OpportunityPublication.organization_id == organization.id,
    ).first()
    if not publication: raise HTTPException(404, "Institution publication not found")
    publication.is_published = False
    record_audit(db, current_user, "opportunity.institution.unpublished", entity_type="verified_opportunity",
                 entity_id=opportunity_id, metadata={"organization_id": organization.id})
    db.commit()
    return {"published": False, "opportunity_id": opportunity_id}


def _student_rows(current_user: User, db: Session):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile or not profile.organization_id or not profile.placement_opt_in:
        return profile, []
    rows = db.query(VerifiedOpportunity, OpportunitySource, OpportunityPublication).join(OpportunitySource).join(
        OpportunityPublication, OpportunityPublication.opportunity_id == VerifiedOpportunity.id
    ).filter(
        OpportunityPublication.organization_id == profile.organization_id,
        OpportunityPublication.is_published.is_(True), VerifiedOpportunity.review_status == "approved",
        VerifiedOpportunity.source_status.in_(("open", "active", "published")),
        VerifiedOpportunity.posted_at >= utcnow() - timedelta(days=MAX_LISTING_AGE_DAYS),
    ).order_by(VerifiedOpportunity.posted_at.desc()).all()
    return profile, rows


@router.get("/student")
def student_opportunities(current_user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile, rows = _student_rows(current_user, db)
    if not profile: return []
    output = []
    for item, source, publication in rows:
        try: targeting = json.loads(publication.targeting_json or "{}")
        except (TypeError, ValueError): targeting = {}
        match = student_match(item, profile, targeting=targeting)
        if match["eligible"]: output.append(_opportunity_out(item, source, match=match))
    return output


@router.get("/student/{opportunity_id}")
def student_opportunity(opportunity_id: str, current_user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile, rows = _student_rows(current_user, db)
    for item, source, publication in rows:
        if item.id == opportunity_id:
            try: targeting = json.loads(publication.targeting_json or "{}")
            except (TypeError, ValueError): targeting = {}
            match = student_match(item, profile, targeting=targeting)
            if match["eligible"]: return _opportunity_out(item, source, match=match)
    raise HTTPException(404, "Opportunity is unavailable, closed, or outside your eligibility")


@router.post("/student/{opportunity_id}/report", status_code=201)
def report(opportunity_id: str, payload: ReportCreate, current_user: User = Depends(require_student),
           db: Session = Depends(get_db)):
    student_opportunity(opportunity_id, current_user, db)
    existing = db.query(OpportunityReport).filter(
        OpportunityReport.opportunity_id == opportunity_id, OpportunityReport.reporter_user_id == current_user.id
    ).first()
    if existing: raise HTTPException(409, "You already reported this opportunity")
    item = OpportunityReport(opportunity_id=opportunity_id, reporter_user_id=current_user.id,
                             reason=payload.reason, details=payload.details)
    db.add(item)
    record_audit(db, current_user, "opportunity.student.reported", entity_type="verified_opportunity",
                 entity_id=opportunity_id, metadata={"reason": payload.reason})
    db.commit()
    return {"reported": True}
