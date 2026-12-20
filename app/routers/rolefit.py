"""Recruiter-authorized RoleFit Intelligence APIs."""
from __future__ import annotations

import json
from datetime import timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session, aliased

from app import rolefit_engine
from app.rolefit_consent import (
    CONSENT_POLICY_VERSION, MAX_CONSENT_AGE, active_grant_id, latest_choice, record_choice,
)
from app import rolefit_evidence
from app.rolefit_pilot import pilot_scope
from app.database import get_db
from app.dependencies import require_recruiter, require_student
from app.models import (
    Application,
    ApplicationStatus,
    ApprovalStatus,
    DriveStatus,
    Job,
    PlacementDrive,
    RecruiterProfile,
    StudentProfile,
    User,
    utcnow,
)
from app.placement_access import deadline_has_passed, drive_is_available_to_student, job_is_available
from app.rolefit_models import (
    RoleFitCandidateMatch, RoleFitConsentEvent, RoleFitConsentInvalidation, RoleFitMatchRun, RoleFitRoleRevision, RoleFitShortlistEvent,
)
from app.services import evaluate_drive_eligibility


def require_rolefit():
    pilot_scope()


def _check_job_scope(job_id: str):
    scope = pilot_scope()
    if scope is not None and job_id not in scope.jobs:
        raise HTTPException(404, "Role not found.")


def _prevent_candidate_caching(response: Response) -> None:
    response.headers["Cache-Control"] = "private, no-store"


recruiter_router = APIRouter(
    prefix="/recruiters/rolefit", tags=["RoleFit Intelligence"],
    dependencies=[Depends(require_rolefit), Depends(_prevent_candidate_caching)],
)
MAX_CANDIDATES_PER_RUN = 1000


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class CriterionInput(Input):
    label: str = Field(min_length=2, max_length=120)
    importance: Literal["required", "preferred"] = "required"
    weight: int = Field(strict=True, ge=1, le=20)


class BlueprintInput(Input):
    request_id: UUID
    criteria: list[CriterionInput] = Field(min_length=1, max_length=20)


class RunInput(Input):
    request_id: UUID
    role_revision_id: str = Field(min_length=1, max_length=80)


def _profile(current_user: User, db: Session, *, lock: bool = False) -> RecruiterProfile:
    scope = pilot_scope()
    if scope is not None and current_user.id not in scope.recruiters:
        raise HTTPException(404, "RoleFit is not enabled.")
    query = db.query(RecruiterProfile).filter(RecruiterProfile.user_id == current_user.id)
    if lock:
        query = query.with_for_update()
    profile = query.first()
    if not profile:
        raise HTTPException(status_code=404, detail="Recruiter profile not found")
    if not profile.is_verified:
        raise HTTPException(
            status_code=403,
            detail="RoleFit requires a verified recruiter account.",
        )
    return profile


def _owned_job(profile: RecruiterProfile, job_id: str, db: Session, *, lock: bool = False) -> Job:
    _check_job_scope(job_id)
    query = db.query(Job).filter(Job.id == job_id, Job.recruiter_id == profile.id)
    if lock:
        query = query.with_for_update()
    job = query.first()
    if not job:
        raise HTTPException(status_code=404, detail="Role not found")
    return job


def _criteria(row: RoleFitRoleRevision) -> list[dict]:
    try:
        value = json.loads(row.criteria_json or "[]")
    except (TypeError, json.JSONDecodeError):
        value = []
    return value if isinstance(value, list) else []


def _required_evidence_score(criteria: list[dict]) -> float:
    """Rebuild the v3 required-evidence view from the immutable criterion snapshot."""
    required = [item for item in criteria if item.get("importance") == "required"]
    total = sum(int(item.get("weight") or 0) for item in required)
    if not total:
        return 100.0
    supported = sum(
        int(item.get("weight") or 0) * float(item.get("evidence_strength") or 0) / 100.0
        for item in required
    )
    return round(100.0 * supported / total, 2)


def _role_payload(row: RoleFitRoleRevision) -> dict:
    return {
        "id": row.id,
        "job_id": row.job_id,
        "revision_number": row.revision_number,
        "scoring_policy_version": row.scoring_policy_version,
        "criteria": _criteria(row),
        "criteria_digest": row.criteria_digest,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def _latest_role(job_id: str, recruiter_id: str, db: Session) -> RoleFitRoleRevision | None:
    return (
        db.query(RoleFitRoleRevision)
        .filter(
            RoleFitRoleRevision.job_id == job_id,
            RoleFitRoleRevision.recruiter_id == recruiter_id,
        )
        .order_by(RoleFitRoleRevision.revision_number.desc())
        .first()
    )


def _open_campus_drive(job: Job, db: Session) -> PlacementDrive:
    if (
        job.visibility != "campus"
        or not job.target_organization_id
        or not job_is_available(job)
    ):
        raise HTTPException(
            status_code=409,
            detail="Campus RoleFit requires an active, approved institution-targeted campus role.",
        )
    drives = (
        db.query(PlacementDrive)
        .filter(
            PlacementDrive.job_id == job.id,
            PlacementDrive.organization_id == job.target_organization_id,
            PlacementDrive.status == DriveStatus.open,
        )
        .order_by(PlacementDrive.created_at.desc())
        .all()
    )
    drive = next(
        (row for row in drives if not deadline_has_passed(row.registration_deadline)),
        None,
    )
    if not drive:
        raise HTTPException(
            status_code=409,
            detail="Campus RoleFit requires an open, non-expired institution placement drive.",
        )
    if drive.custom_eligibility_rules:
        raise HTTPException(409, "Custom eligibility rules require RoleFit policy review.")
    return drive


def _consented_pool(db: Session, revision_id: str, scope: str):
    event = RoleFitConsentEvent
    newer = aliased(RoleFitConsentEvent)
    overridden = db.query(newer.id).filter(
        newer.student_id == event.student_id,
        newer.role_revision_id == event.role_revision_id,
        newer.event_number > event.event_number,
    ).correlate(event).exists()
    now = utcnow()
    query = (
        db.query(StudentProfile, event.id)
        .join(event, event.student_id == StudentProfile.id)
        .outerjoin(RoleFitConsentInvalidation, RoleFitConsentInvalidation.consent_event_id == event.id)
        .join(User, User.id == StudentProfile.user_id)
        .filter(
            event.role_revision_id == revision_id,
            event.action == "grant",
            event.placement_scope == scope,
            event.policy_version == CONSENT_POLICY_VERSION,
            event.created_at <= now,
            event.expires_at > now,
            ~overridden,
            RoleFitConsentInvalidation.consent_event_id.is_(None),
            User.is_active.is_(True),
            StudentProfile.is_verified.is_(True),
            StudentProfile.placement_opt_in.is_(True),
        )
    )
    pilot = pilot_scope()
    return query if pilot is None else query.filter(User.id.in_(pilot.students))


def _candidate_scope(job: Job, db: Session, revision_id: str) -> tuple[str, list[tuple[StudentProfile, dict, str]]]:
    _check_job_scope(job.id)
    if not job_is_available(job):
        raise HTTPException(status_code=409, detail="RoleFit requires an active, approved role.")

    if job.visibility == "campus":
        drive = _open_campus_drive(job, db)
        scope = f"campus_drive:{drive.id}"
        query = _consented_pool(db, revision_id, scope).filter(
            StudentProfile.organization_id == job.target_organization_id,
        )
    elif job.visibility == "public":
        drive = None
        scope = "public_applicants"
        applied = db.query(Application.id).filter(
            Application.job_id == job.id,
            Application.student_id == StudentProfile.id,
            Application.status != ApplicationStatus.withdrawn,
        ).correlate(StudentProfile).exists()
        query = _consented_pool(db, revision_id, scope).filter(applied)
    else:
        raise HTTPException(status_code=409, detail="RoleFit does not support this role visibility.")

    rows = query.order_by(StudentProfile.id.asc()).limit(MAX_CANDIDATES_PER_RUN + 1).all()
    if len(rows) > MAX_CANDIDATES_PER_RUN:
        raise HTTPException(status_code=409, detail="Consenting candidate pool exceeds the RoleFit run limit.")
    return scope, [
        (student, evaluate_drive_eligibility(student, drive, db) if drive else {"eligible": True}, grant_id)
        for student, grant_id in rows
    ]


def _shortlist_flags(db: Session, candidate_match_ids: list[str]) -> dict[str, bool]:
    if not candidate_match_ids:
        return {}
    event = RoleFitShortlistEvent
    latest = (
        db.query(event.candidate_match_id, func.max(event.event_number).label("latest_number"))
        .filter(event.candidate_match_id.in_(candidate_match_ids))
        .group_by(event.candidate_match_id)
        .subquery()
    )
    return dict(
        db.query(event.candidate_match_id, event.shortlisted).join(
            latest, and_(event.candidate_match_id == latest.c.candidate_match_id,
                         event.event_number == latest.c.latest_number)
        ).all()
    )


def _run_payload(run: RoleFitMatchRun, db: Session) -> dict:
    role = db.query(RoleFitRoleRevision).filter(RoleFitRoleRevision.id == run.role_revision_id).first()
    job = db.query(Job).filter(Job.id == run.job_id).first()
    if not role or not job or role.job_id != job.id or role.recruiter_id != run.recruiter_id or job.recruiter_id != run.recruiter_id:
        raise HTTPException(404, "RoleFit run not found.")
    current_scope, current_candidates = _candidate_scope(job, db, role.id)
    if current_scope != run.candidate_scope:
        raise HTTPException(409, "The original candidate scope is no longer available.")
    current = {student.id: (student, eligibility, grant_id) for student, eligibility, grant_id in current_candidates}
    rows = db.query(RoleFitCandidateMatch).filter(
        RoleFitCandidateMatch.run_id == run.id,
        RoleFitCandidateMatch.consent_event_id.in_(item[2] for item in current.values()),
    ).all() if current else []

    def decode(raw: str, fallback):
        try:
            value = json.loads(raw or "")
        except (TypeError, json.JSONDecodeError):
            return fallback
        return value

    candidates = []
    visible_matches = {}
    exclusion_counts: dict[str, int] = {}
    eligible_count = 0
    excluded_count = 0
    for row in rows:
        if row.student_id not in current:
            continue
        student, current_eligibility, current_grant_id = current[row.student_id]
        if row.consent_event_id != current_grant_id:
            continue
        eligibility = decode(row.eligibility_json, {})
        if not row.eligible:
            excluded_count += 1
            reasons = eligibility.get("reasons") if isinstance(eligibility, dict) else []
            for reason in reasons or ["Did not meet deterministic eligibility rules."]:
                safe_reason = " ".join(str(reason or "").split())[:300]
                if safe_reason:
                    exclusion_counts[safe_reason] = exclusion_counts.get(safe_reason, 0) + 1
            continue

        if not current_eligibility.get("eligible"):
            continue
        eligible_count += 1
        visible_matches[row.student_id] = row.id
        candidates.append({
            "student_id": row.student_id,
            "full_name": student.full_name if student else "Candidate unavailable",
            "eligible": True,
            "all_required_met": row.all_required_met,
            "rank": row.rank_index,
            "coverage_score": row.coverage_score,
            "evidence_adjusted_score": row.evidence_adjusted_score,
            "evidence_confidence_score": row.evidence_confidence_score,
            "required_coverage_score": row.required_coverage_score,
            "required_evidence_score": _required_evidence_score(decode(row.criteria_json, [])),
            "rolefit_score": row.rolefit_score,
            "criteria": decode(row.criteria_json, []),
        })
    candidates.sort(key=lambda item: (
        item["rank"] if item["rank"] is not None else 10**9,
        item["student_id"],
    ))

    # Display only ranks among currently visible candidates. Stored audit
    # ordering stays immutable; gaps must not reveal withdrawn candidates.
    visible_rank = 0
    shortlist_flags = _shortlist_flags(db, list(visible_matches.values()))
    for item in candidates:
        item["shortlisted"] = shortlist_flags.get(visible_matches[item["student_id"]], False)
        if item["rank"] is not None:
            visible_rank += 1
            item["rank"] = visible_rank

    return {
        "id": run.id,
        "job": {
            "id": run.job_id,
            "title": job.title if job else "Role unavailable",
        },
        "role_revision": _role_payload(role) if role else None,
        "candidate_scope": run.candidate_scope,
        "scoring_policy_version": run.scoring_policy_version,
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "counts": {
            "considered": eligible_count + excluded_count,
            "eligible": eligible_count,
            "ranked": sum(1 for item in candidates if item["rank"] is not None),
            "excluded_by_eligibility": excluded_count,
        },
        "candidates": candidates,
        "eligibility_exclusions": [
            {"reason": reason, "count": count}
            for reason, count in sorted(exclusion_counts.items(), key=lambda item: (-item[1], item[0]))
        ],
        "limitations": [
            "RoleFit is decision support; the recruiter remains responsible for the hiring decision.",
            "Missing PlaceAI evidence does not prove a candidate lacks a skill.",
            "RoleFit v2 measures weighted evidence support using uncalibrated policy priors, not hiring probability.",
            "Protected or sensitive traits are not RoleFit ranking inputs.",
        ],
    }


@recruiter_router.get("/status")
def recruiter_status(current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    _profile(current_user, db)
    return {"enabled": True}


@recruiter_router.get("/jobs")
def recruiter_rolefit_jobs(current_user: User = Depends(require_recruiter), db: Session = Depends(get_db)):
    profile = _profile(current_user, db)
    query = db.query(Job).filter(
        Job.recruiter_id == profile.id, Job.is_active.is_(True), Job.approval_status == ApprovalStatus.approved,
        or_(Job.deadline.is_(None), Job.deadline > utcnow()),
    )
    scope = pilot_scope()
    if scope is not None:
        query = query.filter(Job.id.in_(scope.jobs))
    return [
        {"id": job.id, "title": job.title, "is_active": True, "approval_status": "approved"}
        for job in query.order_by(Job.created_at.desc(), Job.id).limit(100).all()
    ]


@recruiter_router.get("/jobs/{job_id}/suggested-blueprint")
def suggested_blueprint(
    job_id: str,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    profile = _profile(current_user, db)
    job = _owned_job(profile, job_id, db)
    rows = []
    seen = set()
    for skill in job.required_skills:
        key = rolefit_engine.canonical_skill(skill)
        if key not in rolefit_engine.APPROVED_SKILLS or key in seen:
            continue
        seen.add(key)
        rows.append({
            "criterion_key": key,
            "label": " ".join(str(skill).split())[:120],
            "importance": "required",
            "weight": 10,
        })
    return {
        "job_id": job.id,
        "job_title": job.title,
        "criteria": rows[:20],
        "source": "job.required_skills",
        "requires_recruiter_confirmation": True,
        "note": (
            "This is a deterministic draft from existing job skills. Confirm or edit every criterion "
            "before RoleFit scoring."
        ),
    }


@recruiter_router.post("/jobs/{job_id}/blueprints", status_code=status.HTTP_201_CREATED)
def create_blueprint(
    job_id: str,
    body: BlueprintInput,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    profile = _profile(current_user, db, lock=True)
    job = _owned_job(profile, job_id, db, lock=True)
    try:
        criteria = rolefit_engine.normalize_criteria(
            [item.model_dump() for item in body.criteria]
        )
    except rolefit_engine.RoleFitError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    digest = rolefit_engine.criteria_digest(criteria)
    request_id = str(body.request_id)

    existing = db.query(RoleFitRoleRevision).filter(
        RoleFitRoleRevision.job_id == job.id,
        RoleFitRoleRevision.request_id == request_id,
    ).first()
    if existing:
        if existing.criteria_digest != digest:
            raise HTTPException(
                status_code=409,
                detail="Request already belongs to a different RoleFit blueprint.",
            )
        return _role_payload(existing)

    revision_number = (
        db.query(func.max(RoleFitRoleRevision.revision_number))
        .filter(RoleFitRoleRevision.job_id == job.id)
        .scalar()
        or 0
    ) + 1
    row = RoleFitRoleRevision(
        job_id=job.id,
        recruiter_id=profile.id,
        request_id=request_id,
        revision_number=revision_number,
        scoring_policy_version=rolefit_engine.SCORING_POLICY_VERSION,
        criteria_json=json.dumps(criteria, ensure_ascii=False, sort_keys=True),
        criteria_digest=digest,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _role_payload(row)


@recruiter_router.get("/jobs/{job_id}/blueprints/latest")
def latest_blueprint(
    job_id: str,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    profile = _profile(current_user, db)
    _owned_job(profile, job_id, db)
    row = _latest_role(job_id, profile.id, db)
    if not row:
        raise HTTPException(status_code=404, detail="No confirmed RoleFit blueprint exists for this role.")
    return _role_payload(row)


@recruiter_router.post("/jobs/{job_id}/runs", status_code=status.HTTP_201_CREATED)
def run_rolefit(
    job_id: str,
    body: RunInput,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    profile = _profile(current_user, db, lock=True)
    job = _owned_job(profile, job_id, db)
    request_id = str(body.request_id)

    existing = db.query(RoleFitMatchRun).filter(
        RoleFitMatchRun.recruiter_id == profile.id,
        RoleFitMatchRun.request_id == request_id,
    ).first()
    if existing:
        if existing.job_id != job.id or existing.role_revision_id != body.role_revision_id:
            raise HTTPException(
                status_code=409,
                detail="Request already belongs to a different RoleFit run.",
            )
        return _run_payload(existing, db)

    role = db.query(RoleFitRoleRevision).filter(
        RoleFitRoleRevision.id == body.role_revision_id,
        RoleFitRoleRevision.job_id == job.id,
        RoleFitRoleRevision.recruiter_id == profile.id,
    ).first()
    if not role:
        raise HTTPException(status_code=404, detail="RoleFit blueprint revision not found.")
    if role.scoring_policy_version != rolefit_engine.SCORING_POLICY_VERSION:
        raise HTTPException(
            status_code=409,
            detail="This RoleFit blueprint uses an unsupported scoring policy version.",
        )

    criteria = _criteria(role)
    try:
        if rolefit_engine.criteria_digest(rolefit_engine.normalize_criteria(criteria)) != role.criteria_digest:
            raise rolefit_engine.RoleFitError("Blueprint integrity mismatch.")
    except rolefit_engine.RoleFitError as exc:
        raise HTTPException(409, "RoleFit blueprint integrity check failed.") from exc
    scope, candidates = _candidate_scope(job, db, role.id)
    run = RoleFitMatchRun(
        role_revision_id=role.id,
        job_id=job.id,
        recruiter_id=profile.id,
        request_id=request_id,
        candidate_scope=scope,
        scoring_policy_version=role.scoring_policy_version,
    )
    db.add(run)
    db.flush()

    eligible_scores: list[tuple[RoleFitCandidateMatch, dict]] = []
    excluded_rows: list[RoleFitCandidateMatch] = []
    for student, eligibility, grant_id in candidates:
        if not eligibility.get("eligible"):
            row = RoleFitCandidateMatch(
                run_id=run.id,
                student_id=student.id,
                consent_event_id=grant_id,
                eligible=False,
                all_required_met=False,
                rank_index=None,
                coverage_score=None,
                evidence_adjusted_score=None,
                evidence_confidence_score=None,
                required_coverage_score=None,
                rolefit_score=None,
                eligibility_json=json.dumps({"eligible": False, "reasons": [str(c.get("label", "Eligibility")) + " requirement not met" for c in eligibility.get("checks", []) if not c.get("passed")]}, ensure_ascii=False, sort_keys=True),
                criteria_json="[]",
                evidence_snapshot_digest=rolefit_engine.evidence_snapshot_digest([]),
            )
            excluded_rows.append(row)
            continue

        user = student.user or db.query(User).filter(User.id == student.user_id).first()
        if not user:
            continue
        snapshot = rolefit_evidence.rolefit_evidence_snapshot(db, user)
        score = rolefit_engine.score_candidate(criteria, snapshot["items"])
        score["student_id"] = student.id
        row = RoleFitCandidateMatch(
            run_id=run.id,
            student_id=student.id,
            consent_event_id=grant_id,
            eligible=True,
            all_required_met=score["all_required_met"],
            rank_index=None,
            coverage_score=score["coverage_score"],
            evidence_adjusted_score=score["evidence_adjusted_score"],
            evidence_confidence_score=score["evidence_confidence_score"],
            required_coverage_score=score["required_coverage_score"],
            rolefit_score=score["rolefit_score"],
            eligibility_json=json.dumps({"eligible": True}, sort_keys=True),
            criteria_json=json.dumps(score["criteria"], ensure_ascii=False, sort_keys=True),
            evidence_snapshot_digest=rolefit_engine.evidence_snapshot_digest(snapshot["items"]),
        )
        eligible_scores.append((row, score))

    eligible_scores.sort(key=lambda pair: rolefit_engine.ranking_key(pair[1]))
    for index, (row, _) in enumerate(eligible_scores, start=1):
        row.rank_index = index

    # All ranks must be assigned before INSERT: intervening evidence queries
    # can autoflush pending rows and would otherwise require forbidden UPDATEs.
    db.add_all(excluded_rows + [row for row, _ in eligible_scores])
    db.commit()
    db.refresh(run)
    return _run_payload(run, db)


@recruiter_router.get("/jobs/{job_id}/runs/latest")
def latest_run(
    job_id: str,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    profile = _profile(current_user, db)
    _owned_job(profile, job_id, db)
    row = (
        db.query(RoleFitMatchRun)
        .filter(
            RoleFitMatchRun.job_id == job_id,
            RoleFitMatchRun.recruiter_id == profile.id,
        )
        .order_by(RoleFitMatchRun.created_at.desc())
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="No RoleFit run exists for this role.")
    return _run_payload(row, db)


@recruiter_router.get("/runs/{run_id}")
def get_run(
    run_id: str,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
):
    profile = _profile(current_user, db)
    row = db.query(RoleFitMatchRun).filter(
        RoleFitMatchRun.id == run_id,
        RoleFitMatchRun.recruiter_id == profile.id,
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="RoleFit run not found.")
    return _run_payload(row, db)


class ShortlistChoice(Input):
    shortlisted: StrictBool


@recruiter_router.put("/runs/{run_id}/candidates/{student_id}/shortlist")
def record_shortlist(
    run_id: str, student_id: str, body: ShortlistChoice,
    current_user: User = Depends(require_recruiter), db: Session = Depends(get_db),
):
    profile = _profile(current_user, db, lock=True)
    run = db.query(RoleFitMatchRun).filter(
        RoleFitMatchRun.id == run_id, RoleFitMatchRun.recruiter_id == profile.id,
    ).first()
    if not run:
        raise HTTPException(404, "RoleFit run not found.")
    _check_job_scope(run.job_id)
    candidate = db.query(RoleFitCandidateMatch).filter(
        RoleFitCandidateMatch.run_id == run.id, RoleFitCandidateMatch.student_id == student_id,
        RoleFitCandidateMatch.eligible.is_(True),
    ).first()
    if not candidate or not any(
        item["student_id"] == student_id for item in _run_payload(run, db)["candidates"]
    ):
        raise HTTPException(404, "Candidate is no longer available for this shortlist.")
    last = db.query(RoleFitShortlistEvent).filter(
        RoleFitShortlistEvent.candidate_match_id == candidate.id,
    ).order_by(RoleFitShortlistEvent.event_number.desc()).first()
    if (last.shortlisted if last else False) != body.shortlisted:
        db.add(RoleFitShortlistEvent(
            candidate_match_id=candidate.id, event_number=last.event_number + 1 if last else 1,
            shortlisted=body.shortlisted,
        ))
        db.commit()
    return {"shortlisted": body.shortlisted}


student_router = APIRouter(
    prefix="/students/rolefit", tags=["RoleFit candidate sharing"],
    dependencies=[Depends(require_rolefit), Depends(_prevent_candidate_caching)],
)


class SharingChoice(Input):
    confirmation: StrictBool
    policy_version: str = Field(min_length=1, max_length=40)


def _student_profile(current_user: User, db: Session) -> StudentProfile:
    scope = pilot_scope()
    if scope is not None and current_user.id not in scope.students:
        raise HTTPException(404, "RoleFit is not enabled.")
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if profile is None:
        raise HTTPException(404, "Student profile not found.")
    return profile


def _as_utc_naive(value):
    return value.astimezone(timezone.utc).replace(tzinfo=None) if value.tzinfo else value


def _sharing_context(db: Session, student: StudentProfile, revision_id: str):
    not_found = HTTPException(404, "RoleFit sharing is not available for this role.")
    if not student.is_verified or not student.placement_opt_in:
        raise not_found
    row = (
        db.query(RoleFitRoleRevision, Job, RecruiterProfile)
        .join(Job, Job.id == RoleFitRoleRevision.job_id)
        .join(RecruiterProfile, RecruiterProfile.id == RoleFitRoleRevision.recruiter_id)
        .join(User, User.id == RecruiterProfile.user_id)
        .filter(RoleFitRoleRevision.id == revision_id, Job.recruiter_id == RecruiterProfile.id,
                RecruiterProfile.is_verified.is_(True), User.is_active.is_(True))
        .first()
    )
    if not row:
        raise not_found
    revision, job, recipient = row
    pilot = pilot_scope()
    if pilot is not None and (job.id not in pilot.jobs or recipient.user_id not in pilot.recruiters):
        raise not_found
    if not job_is_available(job):
        raise not_found
    deadline = _as_utc_naive(job.deadline) if job.deadline else None
    if job.visibility == "campus" and student.organization_id == job.target_organization_id:
        try:
            drive = _open_campus_drive(job, db)
        except HTTPException:
            raise not_found from None
        if not drive_is_available_to_student(drive, student):
            raise not_found
        scope = f"campus_drive:{drive.id}"
        if drive.registration_deadline:
            drive_deadline = _as_utc_naive(drive.registration_deadline)
            deadline = min(deadline, drive_deadline) if deadline else drive_deadline
    elif job.visibility == "public":
        application = db.query(Application.id).filter(
            Application.job_id == job.id, Application.student_id == student.id,
            Application.status != ApplicationStatus.withdrawn,
        ).first()
        if not application:
            raise not_found
        scope = "public_applicants"
    else:
        raise not_found
    return revision, job, recipient, scope, deadline


@student_router.get("/status")
def student_status(current_user: User = Depends(require_student), db: Session = Depends(get_db)):
    _student_profile(current_user, db)
    return {"enabled": True}


@student_router.get("/choices")
def student_sharing_choices(
    current_user: User = Depends(require_student), db: Session = Depends(get_db),
):
    student = _student_profile(current_user, db)
    now = utcnow()
    event = RoleFitConsentEvent
    latest_events = (
        db.query(event.role_revision_id, func.max(event.event_number).label("last_event"))
        .filter(event.student_id == student.id)
        .group_by(event.role_revision_id)
        .subquery()
    )
    outstanding = (
        db.query(event, Job.title, RecruiterProfile.company_name)
        .join(latest_events, and_(event.role_revision_id == latest_events.c.role_revision_id,
                                 event.event_number == latest_events.c.last_event))
        .join(RoleFitRoleRevision, RoleFitRoleRevision.id == event.role_revision_id)
        .join(Job, Job.id == RoleFitRoleRevision.job_id)
        .join(RecruiterProfile, RecruiterProfile.id == RoleFitRoleRevision.recruiter_id)
        .outerjoin(RoleFitConsentInvalidation, RoleFitConsentInvalidation.consent_event_id == event.id)
        .filter(event.student_id == student.id, event.action == "grant", event.expires_at > now,
                RoleFitConsentInvalidation.consent_event_id.is_(None))
        .order_by(event.created_at.desc(), event.id).limit(101).all()
    )
    available = []
    if student.is_verified and student.placement_opt_in:
        applied = db.query(Application.id).filter(
            Application.job_id == Job.id, Application.student_id == student.id,
            Application.status != ApplicationStatus.withdrawn,
        ).correlate(Job).exists()
        newer = aliased(RoleFitRoleRevision)
        superseded = db.query(newer.id).filter(
            newer.job_id == RoleFitRoleRevision.job_id,
            newer.recruiter_id == RoleFitRoleRevision.recruiter_id,
            newer.revision_number > RoleFitRoleRevision.revision_number,
        ).correlate(RoleFitRoleRevision).exists()
        query = (
            db.query(RoleFitRoleRevision.id)
            .join(Job, Job.id == RoleFitRoleRevision.job_id)
            .filter(
                Job.recruiter_id == RoleFitRoleRevision.recruiter_id, Job.is_active.is_(True),
                Job.approval_status == ApprovalStatus.approved,
                or_(Job.deadline.is_(None), Job.deadline > now), ~superseded,
                or_(
                    and_(Job.visibility == "campus", Job.target_organization_id == student.organization_id),
                    and_(Job.visibility == "public", applied),
                ),
            )
        )
        pilot = pilot_scope()
        if pilot is not None:
            query = query.filter(Job.id.in_(pilot.jobs))
        candidate_rows = query.order_by(Job.created_at.desc(), Job.id).limit(51).all()
        for (revision_id,) in candidate_rows[:50]:
            try:
                revision, job, recipient, _, _ = _sharing_context(db, student, revision_id)
            except HTTPException as exc:
                if exc.status_code != 404:
                    raise
                continue
            available.append({"role_revision_id": revision.id, "role_title": job.title, "company": recipient.company_name})
    else:
        candidate_rows = []
    return {
        "available": available,
        "outstanding": [
            {
                "role_revision_id": ev.role_revision_id, "role_title": title, "company": company,
                "expires_at_utc": ev.expires_at.isoformat() + "Z",
            }
            for ev, title, company in outstanding[:100]
        ],
        "has_more": len(outstanding) > 100 or len(candidate_rows) > 50,
    }


@student_router.get("/revisions/{revision_id}/sharing")
def sharing_notice(
    revision_id: str, current_user: User = Depends(require_student), db: Session = Depends(get_db),
):
    student = _student_profile(current_user, db)
    revision, job, recipient, scope, deadline = _sharing_context(db, student, revision_id)
    preview_expiry = utcnow() + MAX_CONSENT_AGE
    if deadline:
        preview_expiry = min(preview_expiry, deadline)
    grant = active_grant_id(db, student_id=student.id, role_revision_id=revision.id, placement_scope=scope)
    choice = latest_choice(db, student_id=student.id, role_revision_id=revision.id) if grant else None
    return {
        "role_revision_id": revision.id,
        "role_title": job.title,
        "recipient_company": recipient.company_name,
        "policy_version": CONSENT_POLICY_VERSION,
        "sharing": bool(grant and choice and choice.id == grant),
        "sharing_expires_at_utc": (choice.expires_at.isoformat() + "Z") if choice and choice.id == grant else None,
        "proposed_expires_at_utc": preview_expiry.isoformat() + "Z",
        "shared": [
            "Your name",
            "Relevant declared technical skills and eligible PlaceAI practice summaries",
            "Role-specific evidence scores and explanations",
        ],
        "purpose": "Help this recruiter review applicants for this role. RoleFit does not automatically reject applicants.",
        "choice": "Sharing is optional and separate from your application. You can stop sharing at any time.",
    }


@student_router.get("/jobs/{job_id}/sharing")
def sharing_notice_for_job(
    job_id: str, current_user: User = Depends(require_student), db: Session = Depends(get_db),
):
    _student_profile(current_user, db)
    _check_job_scope(job_id)
    job = db.get(Job, job_id)
    revision = _latest_role(job_id, job.recruiter_id, db) if job else None
    if not revision:
        raise HTTPException(404, "RoleFit sharing is not available for this role.")
    return sharing_notice(revision.id, current_user, db)


@student_router.put("/revisions/{revision_id}/sharing")
def grant_sharing(
    revision_id: str, body: SharingChoice, current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    if not body.confirmation:
        raise HTTPException(422, "Explicit confirmation is needed to share skills with this recruiter.")
    student = _student_profile(current_user, db)
    revision, job, _, scope, deadline = _sharing_context(db, student, revision_id)
    if scope == "public_applicants":
        application = db.query(Application.id).filter(
            Application.job_id == job.id, Application.student_id == student.id,
            Application.status != ApplicationStatus.withdrawn,
        ).with_for_update().first()
        if not application:
            raise HTTPException(404, "RoleFit sharing is not available for this role.")
    latest = _latest_role(job.id, job.recruiter_id, db)
    if latest is None or latest.id != revision.id:
        raise HTTPException(409, "This role changed. Review its latest sharing notice.")
    try:
        event = record_choice(
            db, current_user_id=current_user.id, role_revision_id=revision.id,
            placement_scope=scope, action="grant", submitted_policy_version=body.policy_version,
            sharing_deadline=deadline,
        )
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    expires_at = event.expires_at.isoformat() + "Z"
    db.commit()
    return {"sharing": True, "sharing_expires_at_utc": expires_at}


@student_router.delete("/revisions/{revision_id}/sharing")
def withdraw_sharing(
    revision_id: str, current_user: User = Depends(require_student), db: Session = Depends(get_db),
):
    # Do not require an open role, placement opt-in, or even a matching choice
    # to invoke withdrawal. This intentionally discloses no role details.
    student = _student_profile(current_user, db)
    prior = latest_choice(db, student_id=student.id, role_revision_id=revision_id)
    if prior:
        record_choice(
            db, current_user_id=current_user.id, role_revision_id=revision_id,
            placement_scope=prior.placement_scope, action="withdraw",
            submitted_policy_version=CONSENT_POLICY_VERSION,
        )
        db.commit()
    return {"sharing": False}


router = APIRouter()
router.include_router(recruiter_router)
router.include_router(student_router)
