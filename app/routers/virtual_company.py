"""Private deterministic Virtual Company software-engineering simulation."""
from __future__ import annotations

import hashlib
import json
import os
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import coding_lab_engine as lab
from app import virtual_company_engine as simulation
from app.config import get_settings
from app.database import get_db
from app.dependencies import require_student
from app.lab_access import approved_preview_branch
from app.lab_models import VirtualCompanyAction, VirtualCompanySession
from app.models import User, utcnow
from app.rate_limit import enforce_rate_limit
from app.study_service import lock_owner


router = APIRouter(prefix="/virtual-company", tags=["Virtual Company"])


def enabled() -> bool:
    settings = get_settings()
    if settings.is_production or os.getenv("VERCEL_ENV") == "production":
        return (
            settings.is_production
            and os.getenv("PLACEAI_VIRTUAL_COMPANY_ENABLED") == "1"
            and os.getenv("VERCEL_ENV") in {None, "production"}
            and settings.database_url.startswith("postgresql")
        )
    if os.getenv("VERCEL") or os.getenv("VERCEL_ENV"):
        return os.getenv("VERCEL_ENV") == "preview" and approved_preview_branch()
    return (
        settings.environment in {"development", "test"}
        and os.getenv("PLACEAI_LABS_LOCAL_TEST") == "1"
    )


def storage_ready(db: Session) -> bool:
    if not get_settings().is_production:
        return True
    try:
        if db.get_bind().dialect.name != "postgresql":
            return False
        for model in (VirtualCompanySession, VirtualCompanyAction):
            db.execute(select(model).limit(0))
        return True
    except SQLAlchemyError:
        db.rollback()
        return False


def require_virtual_company(
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    if not enabled():
        raise HTTPException(404, "Virtual Company is not enabled.")
    if not storage_ready(db):
        raise HTTPException(503, "Virtual Company is temporarily unavailable.")


def limit(request: Request, db: Session, user: User) -> None:
    enforce_rate_limit(
        db,
        request,
        scope="virtual_company_preview",
        identifier=user.id,
        limit=40,
        window_seconds=60,
        include_client_address=False,
    )


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class StartInput(Input):
    request_id: UUID = Field(default_factory=uuid4)
    scenario_id: str = Field(default="software.checkout-bug.v1", max_length=100)


class ActionInput(Input):
    request_id: UUID = Field(default_factory=uuid4)


class SourceInput(Input):
    source: str = Field(min_length=1, max_length=1500)


class SourceMutation(SourceInput):
    request_id: UUID = Field(default_factory=uuid4)


class ReviewInput(ActionInput):
    root_cause_id: str = Field(min_length=2, max_length=80)


def _scenario(key: str, state: str = "onboarding") -> dict:
    try:
        return simulation.public_scenario(key, state)
    except KeyError:
        raise HTTPException(404, "Simulation scenario not found.") from None


def _digest(value) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")) if not isinstance(value, str) else value
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _session_evidence(row: VirtualCompanySession) -> dict:
    return {
        "evidence_mode": "simulated_professional_experience",
        "scenario_id": row.scenario_id,
        "scenario_version": row.scenario_version,
        "tests_passed": row.tests_passed is True,
        "root_cause_confirmed": bool(row.root_cause_id),
        "completed": row.state == "completed",
        "candidate_digest": row.candidate_digest,
        "claim_limit": (
            "This is evidence from a PlaceAI simulation. It is not employment history "
            "and does not prove experience at a real employer."
        ),
    }


def session_data(row: VirtualCompanySession, *, include_draft: bool = True) -> dict:
    data = {
        "id": row.id,
        "scenario": _scenario(row.scenario_id, row.state),
        "role": row.role,
        "ticket_id": row.ticket_id,
        "state": row.state,
        "started_at": row.started_at.isoformat() + "Z" if row.started_at else None,
        "updated_at": row.updated_at.isoformat() + "Z" if row.updated_at else None,
        "completed_at": row.completed_at.isoformat() + "Z" if row.completed_at else None,
        "evidence": _session_evidence(row),
    }
    if include_draft and row.state in {"implementing", "review", "completed"}:
        data["draft_source"] = row.draft_source
    return data


def owned(db: Session, user: User, session_id: str) -> VirtualCompanySession:
    row = db.query(VirtualCompanySession).filter_by(id=session_id, user_id=user.id).first()
    if row is None:
        raise HTTPException(404, "Simulation session not found.")
    return row


def _prior_action(
    db: Session,
    row: VirtualCompanySession,
    request_id: UUID,
    action: str,
    payload_digest: str,
):
    existing = db.query(VirtualCompanyAction).filter_by(
        session_id=row.id, request_id=str(request_id)
    ).first()
    if existing is None:
        return None
    if existing.action != action or existing.payload_digest != payload_digest:
        raise HTTPException(409, "This request ID already belongs to a different simulation action.")
    return json.loads(existing.result_json)


def _record_action(
    db: Session,
    row: VirtualCompanySession,
    *,
    request_id: UUID,
    action: str,
    from_state: str,
    to_state: str,
    outcome: str,
    payload_digest: str,
    result: dict,
):
    if db.query(VirtualCompanyAction).filter_by(session_id=row.id).count() >= 200:
        raise HTTPException(409, "Simulation action limit reached.")
    db.add(
        VirtualCompanyAction(
            session_id=row.id,
            request_id=str(request_id),
            action=action,
            from_state=from_state,
            to_state=to_state,
            outcome=outcome,
            payload_digest=payload_digest,
            result_json=json.dumps(result, sort_keys=True, separators=(",", ":")),
        )
    )


def _transition_result(row: VirtualCompanySession, message: str, **extra) -> dict:
    return {"session": session_data(row, include_draft=False), "message": message, **extra}


@router.get("/status")
def status(user: User = Depends(require_student), db: Session = Depends(get_db)):
    available = enabled() and storage_ready(db)
    if get_settings().is_production or get_settings().database_url.startswith("postgresql"):
        mode = "database" if available else "unavailable"
    else:
        mode = "temporary" if get_settings().running_on_vercel else "local_test"
    return {
        "enabled": available,
        "storage_mode": mode,
        "persistence": available and mode == "database",
        "simulation": True,
    }


@router.get("/scenarios", dependencies=[Depends(require_virtual_company)])
def scenarios(user: User = Depends(require_student)):
    return {"items": [simulation.catalog_scenario(key) for key in simulation.SCENARIOS]}


@router.get("/sessions", dependencies=[Depends(require_virtual_company)])
def sessions(user: User = Depends(require_student), db: Session = Depends(get_db)):
    rows = (
        db.query(VirtualCompanySession)
        .filter_by(user_id=user.id)
        .order_by(VirtualCompanySession.started_at.desc(), VirtualCompanySession.id.desc())
        .limit(20)
        .all()
    )
    return {"items": [session_data(row, include_draft=False) for row in rows]}


@router.post("/sessions", status_code=201, dependencies=[Depends(require_virtual_company)])
def start(
    body: StartInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    try:
        spec = simulation.scenario(body.scenario_id)
    except KeyError:
        raise HTTPException(404, "Simulation scenario not found.") from None
    lock_owner(db, user)
    existing = db.query(VirtualCompanySession).filter_by(
        user_id=user.id, request_id=str(body.request_id)
    ).first()
    if existing:
        if existing.scenario_id != body.scenario_id:
            raise HTTPException(409, "This request ID belongs to a different simulation.")
        return session_data(existing)

    active = (
        db.query(VirtualCompanySession)
        .filter(
            VirtualCompanySession.user_id == user.id,
            VirtualCompanySession.scenario_id == body.scenario_id,
            VirtualCompanySession.state != "completed",
        )
        .order_by(VirtualCompanySession.started_at.desc(), VirtualCompanySession.id.desc())
        .first()
    )
    if active:
        return session_data(active)
    if db.query(VirtualCompanySession).filter_by(user_id=user.id).count() >= 20:
        raise HTTPException(409, "Simulation session limit reached.")

    row = VirtualCompanySession(
        user_id=user.id,
        request_id=str(body.request_id),
        scenario_id=spec["scenario_id"],
        scenario_version=spec["version"],
        role=spec["role"],
        ticket_id=spec["ticket_id"],
        state="onboarding",
        draft_source=spec["buggy_source"],
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return session_data(row)


@router.get("/sessions/{session_id}", dependencies=[Depends(require_virtual_company)])
def detail(
    session_id: str,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    row = owned(db, user, session_id)
    actions = (
        db.query(VirtualCompanyAction)
        .filter_by(session_id=row.id)
        .order_by(VirtualCompanyAction.created_at, VirtualCompanyAction.id)
        .all()
    )
    return {
        **session_data(row),
        "timeline": [
            {
                "action": item.action,
                "from_state": item.from_state,
                "to_state": item.to_state,
                "outcome": item.outcome,
                "created_at": item.created_at.isoformat() + "Z",
            }
            for item in actions
        ],
    }


@router.post("/sessions/{session_id}/onboard", dependencies=[Depends(require_virtual_company)])
def onboard(
    session_id: str,
    body: ActionInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, session_id)
    digest = _digest({"action": "onboard"})
    replay = _prior_action(db, row, body.request_id, "onboard", digest)
    if replay is not None:
        return replay
    if row.state != "onboarding":
        raise HTTPException(409, "Onboarding is already complete for this simulation.")

    before = row.state
    row.state = "reproducing"
    row.updated_at = utcnow()
    result = _transition_result(
        row,
        "Onboarding complete. Reproduce the reported defect before editing the implementation.",
    )
    _record_action(
        db, row, request_id=body.request_id, action="onboard", from_state=before,
        to_state=row.state, outcome="passed", payload_digest=digest, result=result,
    )
    db.commit()
    return result


@router.post("/sessions/{session_id}/reproduce", dependencies=[Depends(require_virtual_company)])
def reproduce(
    session_id: str,
    body: ActionInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, session_id)
    digest = _digest({"action": "reproduce", "scenario": row.scenario_id})
    replay = _prior_action(db, row, body.request_id, "reproduce", digest)
    if replay is not None:
        return replay
    if row.state != "reproducing":
        raise HTTPException(409, "The simulation is not at the reproduction stage.")

    reproduced = simulation.reproduce(row.scenario_id)
    if not reproduced["reproduced"]:
        raise HTTPException(500, "The server-owned simulation defect could not be reproduced.")

    before = row.state
    row.state = "implementing"
    row.updated_at = utcnow()
    result = _transition_result(
        row,
        reproduced["message"],
        reproduction=reproduced,
    )
    _record_action(
        db, row, request_id=body.request_id, action="reproduce", from_state=before,
        to_state=row.state, outcome="passed", payload_digest=digest, result=result,
    )
    db.commit()
    return result


@router.post("/sessions/{session_id}/run", dependencies=[Depends(require_virtual_company)])
def run_candidate(
    session_id: str,
    body: SourceInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    row = owned(db, user, session_id)
    if row.state != "implementing":
        raise HTTPException(409, "Code execution is available only while implementing the fix.")
    try:
        return simulation.run_candidate(body.source)
    except lab.LabError as error:
        raise HTTPException(422, str(error)) from None


@router.post("/sessions/{session_id}/draft", dependencies=[Depends(require_virtual_company)])
def save_draft(
    session_id: str,
    body: SourceMutation,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, session_id)
    digest = _digest(body.source)
    replay = _prior_action(db, row, body.request_id, "save_draft", digest)
    if replay is not None:
        return replay
    if row.state != "implementing":
        raise HTTPException(409, "The code draft can be changed only while implementing the fix.")

    before = row.state
    row.draft_source = body.source
    row.updated_at = utcnow()
    result = _transition_result(row, "Draft saved.")
    _record_action(
        db, row, request_id=body.request_id, action="save_draft", from_state=before,
        to_state=row.state, outcome="saved", payload_digest=digest, result=result,
    )
    db.commit()
    return result


@router.post("/sessions/{session_id}/submit", dependencies=[Depends(require_virtual_company)])
def submit_fix(
    session_id: str,
    body: SourceMutation,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, session_id)
    digest = _digest(body.source)
    replay = _prior_action(db, row, body.request_id, "submit_fix", digest)
    if replay is not None:
        return replay
    if row.state != "implementing":
        raise HTTPException(409, "The simulation is not accepting a code fix at this stage.")

    try:
        evaluation = simulation.evaluate_fix(row.scenario_id, body.source)
    except lab.LabError as error:
        raise HTTPException(422, str(error)) from None

    before = row.state
    row.draft_source = body.source
    row.updated_at = utcnow()
    if evaluation["passed"]:
        row.state = "review"
        row.candidate_digest = evaluation["source_digest"]
        row.tests_passed = True
        outcome = "passed"
    else:
        row.tests_passed = False
        outcome = "failed"

    public_evaluation = {
        key: value for key, value in evaluation.items() if key != "source_digest"
    }
    result = _transition_result(
        row,
        evaluation["message"],
        evaluation=public_evaluation,
    )
    _record_action(
        db, row, request_id=body.request_id, action="submit_fix", from_state=before,
        to_state=row.state, outcome=outcome, payload_digest=digest, result=result,
    )
    db.commit()
    return result


@router.post("/sessions/{session_id}/review", dependencies=[Depends(require_virtual_company)])
def review(
    session_id: str,
    body: ReviewInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, session_id)
    digest = _digest({"root_cause_id": body.root_cause_id})
    replay = _prior_action(db, row, body.request_id, "review", digest)
    if replay is not None:
        return replay
    if row.state != "review":
        raise HTTPException(409, "The simulation is not at the code-review stage.")

    allowed = {item["id"] for item in simulation.review_options(row.scenario_id)}
    if body.root_cause_id not in allowed:
        raise HTTPException(422, "Choose one of the server-provided review options.")
    reviewed = simulation.evaluate_review(row.scenario_id, body.root_cause_id)

    before = row.state
    row.updated_at = utcnow()
    if reviewed["correct"]:
        row.state = "completed"
        row.root_cause_id = body.root_cause_id
        row.completed_at = utcnow()
        outcome = "passed"
    else:
        outcome = "failed"

    result = _transition_result(
        row,
        reviewed["message"],
        review={"correct": reviewed["correct"]},
    )
    _record_action(
        db, row, request_id=body.request_id, action="review", from_state=before,
        to_state=row.state, outcome=outcome, payload_digest=digest, result=result,
    )
    db.commit()
    return result
