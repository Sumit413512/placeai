"""First owner-private, stateful PlaceAI Virtual Company software-engineering slice."""
from __future__ import annotations

import hashlib
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import require_student
from app.models import User, utcnow
from app.rate_limit import enforce_rate_limit
from app.routers.coding_lab import require_labs
from app.study_service import lock_owner
from app.virtual_company_models import VirtualCompanyEvent, VirtualCompanySession
from app import virtual_company_engine as simulation


router = APIRouter(prefix="/virtual-company", tags=["Virtual Company"])


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SessionStart(Input):
    request_id: UUID = Field(default_factory=uuid4)
    scenario_id: str = Field(default=simulation.SCENARIO_ID, max_length=100)


class Action(Input):
    request_id: UUID = Field(default_factory=uuid4)


class SourceAction(Action):
    source: str = Field(min_length=1, max_length=simulation.MAX_WORKSPACE_SOURCE)


def storage_ready(db: Session) -> bool:
    if not get_settings().is_production:
        return True
    try:
        if db.get_bind().dialect.name != "postgresql":
            return False
        for model in (VirtualCompanySession, VirtualCompanyEvent):
            db.execute(select(model).limit(0))
        return True
    except SQLAlchemyError:
        db.rollback()
        return False


def require_virtual_company(
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> User:
    require_labs(user, db)
    if not storage_ready(db):
        raise HTTPException(503, "Virtual Company is temporarily unavailable.")
    return user


def rate_limit(request: Request, db: Session, user: User) -> None:
    enforce_rate_limit(
        db,
        request,
        scope="virtual_company_preview",
        identifier=user.id,
        limit=40,
        window_seconds=60,
        include_client_address=False,
    )


def digest(source: str) -> str:
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def owned(db: Session, user: User, session_id: str) -> VirtualCompanySession:
    row = db.query(VirtualCompanySession).filter_by(id=session_id, user_id=user.id).first()
    if row is None:
        raise HTTPException(404, "Virtual Company session not found.")
    return row


def event_for(
    db: Session,
    row: VirtualCompanySession,
    request_id: UUID,
    event_type: str,
    payload_digest: str | None = None,
) -> VirtualCompanyEvent | None:
    event = db.query(VirtualCompanyEvent).filter_by(
        session_id=row.id,
        request_id=str(request_id),
    ).first()
    if event is None:
        return None
    if event.event_type != event_type:
        raise HTTPException(409, "This request ID already belongs to a different simulation action.")
    if payload_digest is not None and event.payload_digest != payload_digest:
        raise HTTPException(409, "This request ID already belongs to different workspace content.")
    return event


def record_event(
    db: Session,
    row: VirtualCompanySession,
    request_id: UUID,
    event_type: str,
    outcome: str,
    payload_digest: str | None = None,
) -> VirtualCompanyEvent:
    if db.query(VirtualCompanyEvent).filter_by(session_id=row.id).count() >= 200:
        raise HTTPException(409, "Simulation event limit reached.")
    item = VirtualCompanyEvent(
        session_id=row.id,
        request_id=str(request_id),
        event_type=event_type,
        outcome=outcome,
        payload_digest=payload_digest,
    )
    db.add(item)
    return item


def session_data(db: Session, row: VirtualCompanySession) -> dict:
    events = db.query(VirtualCompanyEvent).filter_by(session_id=row.id).order_by(
        VirtualCompanyEvent.created_at,
        VirtualCompanyEvent.id,
    ).all()
    spec = simulation.definition(row.scenario_id, row.scenario_version)
    evidence = None
    if row.state == "completed":
        evidence = {
            "mode": "simulated_workplace",
            "scenario_id": row.scenario_id,
            "scenario_version": row.scenario_version,
            "evaluator_version": spec["evaluator_version"],
            "ticket_id": spec["ticket_id"],
            "initial_patch_digest": row.initial_submission_digest,
            "final_patch_digest": row.final_submission_digest,
            "completed_at": row.completed_at.isoformat() + "Z" if row.completed_at else None,
            "claim": (
                "This is verified PlaceAI simulated workplace practice. "
                "It is not employment history or an employer-issued credential."
            ),
        }
    return {
        "id": row.id,
        "scenario": simulation.public_scenario(row.scenario_id, row.scenario_version),
        "state": row.state,
        "workspace_source": row.workspace_source,
        "attempt_count": row.attempt_count,
        "started_at": row.started_at.isoformat() + "Z" if row.started_at else None,
        "updated_at": row.updated_at.isoformat() + "Z" if row.updated_at else None,
        "completed_at": row.completed_at.isoformat() + "Z" if row.completed_at else None,
        "evidence": evidence,
        "review_request": spec["review_request"] if row.state == "review" else None,
        "history": [
            {
                "event_type": item.event_type,
                "outcome": item.outcome,
                "created_at": item.created_at.isoformat() + "Z" if item.created_at else None,
            }
            for item in events
        ],
    }


def require_state(row: VirtualCompanySession, expected: str) -> None:
    if row.state != expected:
        raise HTTPException(
            409,
            f"Simulation action requires state '{expected}', current state is '{row.state}'.",
        )


@router.get("/status")
def status(
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    try:
        require_labs(user, db)
    except HTTPException:
        return {"enabled": False, "persistence": False}
    ready = storage_ready(db)
    return {"enabled": ready, "persistence": ready and db.get_bind().dialect.name == "postgresql"}


@router.get("/scenario")
def scenario(user: User = Depends(require_virtual_company)):
    return simulation.public_scenario()


@router.get("/active")
def active(
    user: User = Depends(require_virtual_company),
    db: Session = Depends(get_db),
):
    row = db.query(VirtualCompanySession).filter(
        VirtualCompanySession.user_id == user.id,
        VirtualCompanySession.scenario_id == simulation.SCENARIO_ID,
        VirtualCompanySession.state != "completed",
    ).order_by(VirtualCompanySession.updated_at.desc(), VirtualCompanySession.id.desc()).first()
    return {"session": session_data(db, row) if row else None}


@router.get("/latest")
def latest(
    user: User = Depends(require_virtual_company),
    db: Session = Depends(get_db),
):
    row = db.query(VirtualCompanySession).filter_by(user_id=user.id).order_by(
        VirtualCompanySession.updated_at.desc(),
        VirtualCompanySession.id.desc(),
    ).first()
    return {"session": session_data(db, row) if row else None}


@router.get("/sessions/{session_id}")
def detail(
    session_id: str,
    user: User = Depends(require_virtual_company),
    db: Session = Depends(get_db),
):
    return session_data(db, owned(db, user, session_id))


@router.post("/sessions", status_code=201)
def start(
    body: SessionStart,
    request: Request,
    user: User = Depends(require_virtual_company),
    db: Session = Depends(get_db),
):
    if body.scenario_id not in simulation.CURRENT_SCENARIO_VERSIONS:
        raise HTTPException(404, "Simulation scenario not found.")
    rate_limit(request, db, user)
    lock_owner(db, user)

    existing = db.query(VirtualCompanySession).filter_by(
        user_id=user.id,
        request_id=str(body.request_id),
    ).first()
    if existing:
        if existing.scenario_id != body.scenario_id:
            raise HTTPException(409, "This request ID belongs to a different simulation.")
        return session_data(db, existing)

    active_row = db.query(VirtualCompanySession).filter(
        VirtualCompanySession.user_id == user.id,
        VirtualCompanySession.scenario_id == body.scenario_id,
        VirtualCompanySession.state != "completed",
    ).order_by(VirtualCompanySession.updated_at.desc(), VirtualCompanySession.id.desc()).first()
    if active_row:
        return session_data(db, active_row)

    if db.query(VirtualCompanySession).filter_by(user_id=user.id).count() >= 20:
        raise HTTPException(409, "Virtual Company session limit reached.")

    spec = simulation.definition(body.scenario_id)
    row = VirtualCompanySession(
        user_id=user.id,
        request_id=str(body.request_id),
        scenario_id=body.scenario_id,
        scenario_version=spec["version"],
        state="onboarding",
        workspace_source=spec["broken_source"],
    )
    db.add(row)
    db.flush()
    record_event(
        db,
        row,
        body.request_id,
        "session_started",
        "onboarding",
    )
    db.commit()
    db.refresh(row)
    return session_data(db, row)


@router.post("/sessions/{session_id}/onboarding")
def acknowledge_onboarding(
    session_id: str,
    body: Action,
    request: Request,
    user: User = Depends(require_virtual_company),
    db: Session = Depends(get_db),
):
    rate_limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, session_id)
    previous = event_for(db, row, body.request_id, "onboarding_acknowledged")
    if previous:
        return session_data(db, row)
    require_state(row, "onboarding")
    row.state = "investigating"
    row.updated_at = utcnow()
    record_event(db, row, body.request_id, "onboarding_acknowledged", "investigating")
    db.commit()
    return session_data(db, row)


@router.post("/sessions/{session_id}/reproduce")
def reproduce(
    session_id: str,
    body: Action,
    request: Request,
    user: User = Depends(require_virtual_company),
    db: Session = Depends(get_db),
):
    rate_limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, session_id)
    previous = event_for(db, row, body.request_id, "bug_reproduced")
    result = simulation.reproduce(row.scenario_id, row.scenario_version)
    if previous:
        return {"session": session_data(db, row), "result": result}
    require_state(row, "investigating")
    if not result["bug_reproduced"]:
        raise HTTPException(500, "Simulation fixture no longer reproduces the ticket defect.")
    row.state = "fixing"
    row.workspace_source = simulation.definition(row.scenario_id, row.scenario_version)["broken_source"]
    row.updated_at = utcnow()
    record_event(db, row, body.request_id, "bug_reproduced", "fixing")
    db.commit()
    return {"session": session_data(db, row), "result": result}


@router.post("/sessions/{session_id}/run")
def run_workspace(
    session_id: str,
    body: SourceAction,
    request: Request,
    user: User = Depends(require_virtual_company),
    db: Session = Depends(get_db),
):
    rate_limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, session_id)
    if row.state not in {"fixing", "review"}:
        raise HTTPException(409, "Code can be run only while fixing or responding to review.")
    payload_digest = digest(body.source)
    previous = event_for(db, row, body.request_id, "workspace_run", payload_digest)
    try:
        result = simulation.run(body.source)
    except simulation.lab.LabError as error:
        raise HTTPException(422, str(error)) from None
    if previous:
        return {"session": session_data(db, row), "result": result}
    row.workspace_source = body.source
    row.updated_at = utcnow()
    record_event(db, row, body.request_id, "workspace_run", "executed", payload_digest)
    db.commit()
    return {"session": session_data(db, row), "result": result}


@router.post("/sessions/{session_id}/submit")
def submit_patch(
    session_id: str,
    body: SourceAction,
    request: Request,
    user: User = Depends(require_virtual_company),
    db: Session = Depends(get_db),
):
    rate_limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, session_id)
    payload_digest = digest(body.source)
    previous = event_for(db, row, body.request_id, "patch_submitted", payload_digest)
    if previous:
        return {
            "session": session_data(db, row),
            "result": simulation.replay_result(
                previous.outcome, row.scenario_id, row.scenario_version
            ),
        }

    if row.state == "fixing":
        evaluator = simulation.evaluate_initial_patch
        passed_outcome, failed_outcome = "initial_passed", "initial_failed"
    elif row.state == "review":
        evaluator = simulation.evaluate_review_patch
        passed_outcome, failed_outcome = "review_passed", "review_failed"
    else:
        raise HTTPException(409, "Patch submission is not available in the current simulation state.")

    try:
        evaluation = evaluator(body.source, row.scenario_id, row.scenario_version)
    except simulation.lab.LabError as error:
        raise HTTPException(422, str(error)) from None

    row.attempt_count += 1
    row.workspace_source = body.source
    row.updated_at = utcnow()
    if evaluation["passed"] and row.state == "fixing":
        row.initial_submission_digest = payload_digest
        row.state = "review"
    elif evaluation["passed"] and row.state == "review":
        row.final_submission_digest = payload_digest
        row.state = "completed"
        row.completed_at = utcnow()

    outcome = passed_outcome if evaluation["passed"] else failed_outcome
    record_event(db, row, body.request_id, "patch_submitted", outcome, payload_digest)
    db.commit()
    return {
        "session": session_data(db, row),
        "result": simulation.public_result(evaluation),
    }
