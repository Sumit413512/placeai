"""Recruiter-authorized RoleFit Intelligence APIs."""
from __future__ import annotations

import json
import os
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import rolefit_engine
from app import skill_passport
from app.database import get_db
from app.dependencies import require_recruiter
from app.models import (
    Application,
    ApplicationStatus,
    DriveStatus,
    Job,
    PlacementDrive,
    RecruiterProfile,
    StudentProfile,
    User,
)
from app.placement_access import deadline_has_passed, job_is_available
from app.rolefit_models import RoleFitCandidateMatch, RoleFitMatchRun, RoleFitRoleRevision
from app.services import evaluate_drive_eligibility


def require_isolated_rolefit():
    # Until explicit per-role sharing consent and pilot authorization exist,
    # never expose candidate evidence in hosted environments.
    if os.getenv("PLACEAI_ROLEFIT_ISOLATED_TEST") != "1" or os.getenv("VERCEL") or os.getenv("VERCEL_ENV"):
        raise HTTPException(404, "RoleFit is not enabled.")
    from app.config import get_settings
    if get_settings().is_production:
        raise HTTPException(404, "RoleFit is not enabled.")


router = APIRouter(prefix="/recruiters/rolefit", tags=["RoleFit Intelligence"], dependencies=[Depends(require_isolated_rolefit)])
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


def _candidate_scope(job: Job, db: Session) -> tuple[str, list[tuple[StudentProfile, dict]]]:
    if not job_is_available(job):
        raise HTTPException(status_code=409, detail="RoleFit requires an active, approved role.")

    if job.visibility == "campus":
        drive = _open_campus_drive(job, db)
        query = db.query(StudentProfile).filter(
            StudentProfile.organization_id == job.target_organization_id,
            StudentProfile.is_verified.is_(True),
            StudentProfile.placement_opt_in.is_(True),
        )
        count = query.count()
        if count > MAX_CANDIDATES_PER_RUN:
            raise HTTPException(
                status_code=409,
                detail="Candidate pool exceeds the current bounded RoleFit run limit.",
            )
        rows = query.order_by(StudentProfile.id.asc()).all()
        return (
            f"campus_drive:{drive.id}",
            [(student, evaluate_drive_eligibility(student, drive, db)) for student in rows],
        )

    if job.visibility == "public":
        query = (
            db.query(StudentProfile)
            .join(Application, Application.student_id == StudentProfile.id)
            .filter(
                Application.job_id == job.id,
                Application.status != ApplicationStatus.withdrawn,
                StudentProfile.placement_opt_in.is_(True),
            )
        )
        count = query.count()
        if count > MAX_CANDIDATES_PER_RUN:
            raise HTTPException(
                status_code=409,
                detail="Applicant pool exceeds the current bounded RoleFit run limit.",
            )
        rows = query.order_by(StudentProfile.id.asc()).all()
        eligibility = {
            "eligible": True,
            "checks": [],
            "reasons": [],
            "summary": "Candidate applied to this public role and remains placement-opted-in.",
        }
        return "public_applicants", [(student, eligibility) for student in rows]

    raise HTTPException(status_code=409, detail="RoleFit does not support this role visibility.")


def _run_payload(run: RoleFitMatchRun, db: Session) -> dict:
    role = db.query(RoleFitRoleRevision).filter(RoleFitRoleRevision.id == run.role_revision_id).first()
    job = db.query(Job).filter(Job.id == run.job_id).first()
    if not job or job.recruiter_id != run.recruiter_id:
        raise HTTPException(404, "RoleFit run not found.")
    current_scope, current_candidates = _candidate_scope(job, db)
    if current_scope != run.candidate_scope:
        raise HTTPException(409, "The original candidate scope is no longer available.")
    current = {student.id: (student, eligibility) for student, eligibility in current_candidates}
    rows = db.query(RoleFitCandidateMatch).filter(RoleFitCandidateMatch.run_id == run.id).all()

    def decode(raw: str, fallback):
        try:
            value = json.loads(raw or "")
        except (TypeError, json.JSONDecodeError):
            return fallback
        return value

    candidates = []
    exclusion_counts: dict[str, int] = {}
    eligible_count = 0
    excluded_count = 0
    for row in rows:
        if row.student_id not in current:
            continue
        student, current_eligibility = current[row.student_id]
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
            "rolefit_score": row.rolefit_score,
            "criteria": decode(row.criteria_json, []),
        })
    candidates.sort(key=lambda item: (
        item["rank"] if item["rank"] is not None else 10**9,
        item["student_id"],
    ))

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


@router.get("/jobs/{job_id}/suggested-blueprint")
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


@router.post("/jobs/{job_id}/blueprints", status_code=status.HTTP_201_CREATED)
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


@router.get("/jobs/{job_id}/blueprints/latest")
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


@router.post("/jobs/{job_id}/runs", status_code=status.HTTP_201_CREATED)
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
    scope, candidates = _candidate_scope(job, db)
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
    for student, eligibility in candidates:
        if not eligibility.get("eligible"):
            row = RoleFitCandidateMatch(
                run_id=run.id,
                student_id=student.id,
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
        snapshot = skill_passport.rolefit_evidence_snapshot(db, user)
        score = rolefit_engine.score_candidate(criteria, snapshot["items"])
        score["student_id"] = student.id
        row = RoleFitCandidateMatch(
            run_id=run.id,
            student_id=student.id,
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


@router.get("/jobs/{job_id}/runs/latest")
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


@router.get("/runs/{run_id}")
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
