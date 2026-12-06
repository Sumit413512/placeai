"""Private Builder Lab discovery, validation, MVP planning and task foundation."""
from datetime import date
import json
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator
from sqlalchemy.orm import Session

from app.coding_lab_engine import public_lesson
from app.database import get_db
from app.dependencies import require_student
from app.lab_models import (
    BuilderDiscoveryRevision,
    BuilderMvpBriefRevision,
    BuilderProject,
    BuilderTask,
    BuilderValidationRecord,
    CodingAssessmentAttempt,
    CodingEvidence,
)
from app.models import User
from app.routers.coding_lab import lesson_key, limit, require_labs
from app.study_service import lock_owner

router = APIRouter(prefix="/builder-lab", tags=["Builder Lab"], dependencies=[Depends(require_labs)])


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ProjectInput(Input):
    request_id: UUID
    title: str = Field(min_length=3, max_length=120)
    problem: str = Field(min_length=10, max_length=2000)


class TaskInput(Input):
    request_id: UUID
    title: str = Field(min_length=2, max_length=160)
    concept_id: str | None = Field(default=None, max_length=80)


class TaskUpdate(Input):
    completed: StrictBool


class DiscoveryInput(Input):
    request_id: UUID
    customer_segment: str = Field(min_length=3, max_length=240)
    current_alternative: str = Field(min_length=3, max_length=1200)
    riskiest_assumption: str = Field(min_length=5, max_length=1200)
    success_signal: str = Field(min_length=5, max_length=1200)


class ValidationInput(Input):
    request_id: UUID
    method: Literal["interview", "observation", "survey", "usability_test"]
    participant_type: Literal["student", "faculty", "professional", "business_owner", "other"]
    observed_on: date
    finding: str = Field(min_length=5, max_length=1600)
    outcome: Literal["supports", "mixed", "challenges"]

    @field_validator("observed_on")
    @classmethod
    def observed_not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("Validation evidence cannot be dated in the future.")
        return value


class MvpBriefInput(Input):
    request_id: UUID
    user_outcome: str = Field(min_length=5, max_length=1200)
    value_proposition: str = Field(min_length=5, max_length=1200)
    must_haves: list[str] = Field(min_length=1, max_length=7)
    non_goals: list[str] = Field(default_factory=list, max_length=7)
    success_measure: str = Field(min_length=5, max_length=1200)
    constraints: list[str] = Field(default_factory=list, max_length=7)

    @field_validator("must_haves", "non_goals", "constraints")
    @classmethod
    def bounded_unique_items(cls, values: list[str]) -> list[str]:
        cleaned = []
        seen = set()
        for item in values:
            if not isinstance(item, str):
                raise ValueError("List items must be text.")
            value = item.strip()
            if len(value) < 2 or len(value) > 240:
                raise ValueError("Each list item must be between 2 and 240 characters.")
            folded = value.casefold()
            if folded in seen:
                raise ValueError("Duplicate list items are not allowed.")
            seen.add(folded)
            cleaned.append(value)
        return cleaned


def project_data(row):
    return {"id": row.id, "title": row.title, "problem": row.problem}


def task_data(row):
    return {
        "id": row.id,
        "title": row.title,
        "completed": row.completed,
        "concept_id": row.concept_id,
        "concept_title": public_lesson(row.concept_id)["title"] if row.concept_id else None,
    }


def discovery_data(row):
    return {
        "id": row.id,
        "customer_segment": row.customer_segment,
        "current_alternative": row.current_alternative,
        "riskiest_assumption": row.riskiest_assumption,
        "success_signal": row.success_signal,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def validation_data(row, discovery=None):
    return {
        "id": row.id,
        "discovery_revision_id": row.discovery_revision_id,
        "tested_assumption": discovery.riskiest_assumption if discovery else None,
        "method": row.method,
        "participant_type": row.participant_type,
        "observed_on": row.observed_on.isoformat(),
        "finding": row.finding,
        "outcome": row.outcome,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def mvp_brief_data(row, discovery=None):
    return {
        "id": row.id,
        "discovery_revision_id": row.discovery_revision_id,
        "source_assumption": discovery.riskiest_assumption if discovery else None,
        "user_outcome": row.user_outcome,
        "value_proposition": row.value_proposition,
        "must_haves": json.loads(row.must_have_json),
        "non_goals": json.loads(row.non_goals_json),
        "success_measure": row.success_measure,
        "constraints": json.loads(row.constraints_json),
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def mvp_brief_state(discovery, briefs, current_validation_rows=None):
    current_validation_rows = current_validation_rows or []
    has_current_validation = bool(current_validation_rows)
    if discovery is None:
        return {
            "state": "discovery_required",
            "message": "Record a discovery brief before planning the MVP.",
            "next_action": "Define the current customer/problem assumption first.",
            "current": None,
            "latest": briefs[0] if briefs else None,
        }
    current = next(
        (item for item in briefs if item.discovery_revision_id == discovery.id),
        None,
    )
    if current is None and not briefs and not has_current_validation:
        return {
            "state": "validation_required",
            "message": "Record real-world validation evidence for the current assumption before planning the MVP.",
            "next_action": "Add one current interview, observation, survey response or usability-test finding.",
            "current": None,
            "latest": None,
        }
    if current is not None:
        newer_evidence = any(
            item.created_at and current.created_at and item.created_at > current.created_at
            for item in current_validation_rows
        )
        if newer_evidence:
            return {
                "state": "brief_review_after_new_evidence",
                "message": "New validation evidence was recorded after the current MVP brief.",
                "next_action": "Review the new finding and save a revised brief before expanding build scope.",
                "current": current,
                "latest": briefs[0] if briefs else current,
            }
        return {
            "state": "brief_current",
            "message": "The MVP brief is linked to the current discovery assumption and current evidence set.",
            "next_action": "Keep scope small and use the success measure to guide the next build/test cycle.",
            "current": current,
            "latest": briefs[0] if briefs else current,
        }
    if briefs:
        if has_current_validation:
            next_action = "Use the new evidence to review scope and save a new MVP brief before expanding build work."
        else:
            next_action = "Record validation evidence for the changed assumption, then revise the MVP brief."
        return {
            "state": "brief_stale_after_discovery_change",
            "message": "The latest MVP brief is based on an earlier discovery assumption.",
            "next_action": next_action,
            "current": None,
            "latest": briefs[0],
        }
    return {
        "state": "brief_needed",
        "message": "No MVP brief exists for the current discovery assumption.",
        "next_action": "Define the smallest testable outcome, must-haves, non-goals and success measure.",
        "current": None,
        "latest": None,
    }


def owned(db, user, project_id):
    row = db.query(BuilderProject).filter_by(id=project_id, owner_id=user.id).first()
    if row is None:
        raise HTTPException(404, "Project not found.")
    return row


def validation_summary(discovery, records, historical_record_count=0):
    counts = {"supports": 0, "mixed": 0, "challenges": 0}
    for row in records:
        counts[row.outcome] += 1
    if discovery is None:
        state = "discovery_missing"
        message = "Define the customer/problem assumption before collecting validation evidence."
        next_action = "Write the current alternative, riskiest assumption and an observable success signal."
    elif not records:
        state = "evidence_needed"
        message = "Current discovery revision has no evidence yet; do not assume demand."
        next_action = "Collect one real-world observation, interview, survey response or usability-test result."
    elif counts["challenges"]:
        state = "evidence_recorded"
        message = "Student-recorded evidence exists for this assumption; it is not independent market validation."
        next_action = "Revise the challenged assumption or run a focused follow-up test before increasing build scope."
    elif counts["mixed"]:
        state = "evidence_recorded"
        message = "Student-recorded evidence exists for this assumption; it is not independent market validation."
        next_action = "Clarify the mixed signal and run another test designed to distinguish competing explanations."
    else:
        state = "evidence_recorded"
        message = "Student-recorded evidence exists for this assumption; it is not independent market validation."
        next_action = "Seek disconfirming evidence before treating the assumption as stronger or increasing build scope."
    return {
        "state": state,
        "record_count": len(records),
        "historical_record_count": historical_record_count,
        "counts": counts,
        "message": message,
        "next_action": next_action,
        "basis": (
            "Student-recorded evidence linked to a specific discovery revision; PlaceAI does not independently "
            "verify participants, demand, market size or product-market fit."
        ),
    }


def latest_discovery(db, project_id):
    return db.query(BuilderDiscoveryRevision).filter_by(project_id=project_id).order_by(
        BuilderDiscoveryRevision.created_at.desc(),
        BuilderDiscoveryRevision.id.desc(),
    ).first()


@router.get("/projects")
def projects(user: User = Depends(require_student), db: Session = Depends(get_db)):
    rows = db.query(BuilderProject).filter_by(owner_id=user.id).order_by(
        BuilderProject.created_at.desc()
    ).limit(20).all()
    return {"items": [project_data(row) for row in rows]}


@router.post("/projects", status_code=201)
def create(
    body: ProjectInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    row = db.query(BuilderProject).filter_by(
        owner_id=user.id, request_id=str(body.request_id)
    ).first()
    if row:
        if (row.title, row.problem) != (body.title, body.problem):
            raise HTTPException(409, "Request already belongs to a different project.")
        return project_data(row)
    if db.query(BuilderProject).filter_by(owner_id=user.id).count() >= 20:
        raise HTTPException(409, "Project limit reached.")
    row = BuilderProject(
        owner_id=user.id,
        request_id=str(body.request_id),
        title=body.title,
        problem=body.problem,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return project_data(row)


@router.get("/projects/{project_id}")
def detail(
    project_id: str,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    row = owned(db, user, project_id)
    tasks = db.query(BuilderTask).filter_by(project_id=row.id).order_by(
        BuilderTask.created_at, BuilderTask.id
    ).all()
    linked = sorted({task.concept_id for task in tasks if task.concept_id})
    passed = {
        concept
        for (concept,) in db.query(CodingEvidence.lesson_id).filter(
            CodingEvidence.user_id == user.id,
            CodingEvidence.kind == "challenge",
            CodingEvidence.correct.is_(True),
            CodingEvidence.lesson_id.in_(linked or [""]),
        ).distinct().all()
    }
    independently_assessed = {
        concept
        for (concept,) in db.query(CodingAssessmentAttempt.concept_id).filter(
            CodingAssessmentAttempt.user_id == user.id,
            CodingAssessmentAttempt.state == "submitted",
            CodingAssessmentAttempt.passed.is_(True),
            CodingAssessmentAttempt.concept_id.in_(linked or [""]),
        ).distinct().all()
    }
    discovery_rows = db.query(BuilderDiscoveryRevision).filter_by(project_id=row.id).order_by(
        BuilderDiscoveryRevision.created_at.desc(),
        BuilderDiscoveryRevision.id.desc(),
    ).limit(25).all()
    discovery = discovery_rows[0] if discovery_rows else None
    discovery_by_id = {item.id: item for item in discovery_rows}

    validation_rows = db.query(BuilderValidationRecord).filter_by(project_id=row.id).order_by(
        BuilderValidationRecord.observed_on.desc(),
        BuilderValidationRecord.created_at.desc(),
        BuilderValidationRecord.id.desc(),
    ).limit(50).all()
    current_validation_rows = (
        [item for item in validation_rows if item.discovery_revision_id == discovery.id]
        if discovery else []
    )
    mvp_brief_rows = db.query(BuilderMvpBriefRevision).filter_by(project_id=row.id).order_by(
        BuilderMvpBriefRevision.created_at.desc(),
        BuilderMvpBriefRevision.id.desc(),
    ).limit(25).all()
    mvp_state = mvp_brief_state(
        discovery,
        mvp_brief_rows,
        current_validation_rows=current_validation_rows,
    )
    mvp_discovery_ids = {item.discovery_revision_id for item in mvp_brief_rows}
    for discovery_id in mvp_discovery_ids:
        if discovery_id not in discovery_by_id:
            historical_discovery = db.get(BuilderDiscoveryRevision, discovery_id)
            if historical_discovery is not None:
                discovery_by_id[discovery_id] = historical_discovery

    return {
        **project_data(row),
        "tasks": [task_data(task) for task in tasks],
        "evidence": {
            "tasks_total": len(tasks),
            "tasks_completed": sum(1 for task in tasks if task.completed),
            "linked_concepts": linked,
            "practiced_concepts": sorted(passed),
            "independently_assessed_concepts": sorted(independently_assessed),
            "basis": (
                "Owner task records, server-checked Coding Lab practice, and "
                "versioned independent assessment evidence."
            ),
        },
        "discovery": {
            "current": discovery_data(discovery) if discovery else None,
            "revision_count": len(discovery_rows),
            "basis": (
                "Append-only student-authored discovery revisions; "
                "PlaceAI does not invent customer evidence."
            ),
        },
        "validation": {
            "records": [
                validation_data(item, discovery_by_id.get(item.discovery_revision_id))
                for item in validation_rows[:20]
            ],
            "summary": validation_summary(
                discovery,
                current_validation_rows,
                historical_record_count=len(validation_rows),
            ),
        },
        "mvp_brief": {
            "state": mvp_state["state"],
            "message": mvp_state["message"],
            "next_action": mvp_state["next_action"],
            "revision_count": len(mvp_brief_rows),
            "can_create": bool(discovery and current_validation_rows),
            "current": (
                mvp_brief_data(
                    mvp_state["current"],
                    discovery_by_id.get(mvp_state["current"].discovery_revision_id),
                )
                if mvp_state["current"] is not None else None
            ),
            "latest": (
                mvp_brief_data(
                    mvp_state["latest"],
                    discovery_by_id.get(mvp_state["latest"].discovery_revision_id),
                )
                if mvp_state["latest"] is not None else None
            ),
            "history": [
                mvp_brief_data(item, discovery_by_id.get(item.discovery_revision_id))
                for item in [
                    row
                    for row in mvp_brief_rows
                    if mvp_state["current"] is None or row.id != mvp_state["current"].id
                ][:10]
            ],
            "basis": (
                "Student-authored planning revisions linked to discovery provenance; "
                "PlaceAI does not infer product-market fit, investor approval or market demand."
            ),
        },
    }


@router.post("/projects/{project_id}/discovery", status_code=201)
def add_discovery(
    project_id: str,
    body: DiscoveryInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    project = owned(db, user, project_id)
    request_id = str(body.request_id)
    existing = db.query(BuilderDiscoveryRevision).filter_by(
        project_id=project.id, request_id=request_id
    ).first()
    values = (
        body.customer_segment,
        body.current_alternative,
        body.riskiest_assumption,
        body.success_signal,
    )
    if existing:
        if (
            existing.customer_segment,
            existing.current_alternative,
            existing.riskiest_assumption,
            existing.success_signal,
        ) != values:
            raise HTTPException(409, "Request already belongs to a different discovery revision.")
        return discovery_data(existing)
    if db.query(BuilderDiscoveryRevision).filter_by(project_id=project.id).count() >= 25:
        raise HTTPException(409, "Discovery revision limit reached.")
    row = BuilderDiscoveryRevision(
        project_id=project.id,
        request_id=request_id,
        customer_segment=body.customer_segment,
        current_alternative=body.current_alternative,
        riskiest_assumption=body.riskiest_assumption,
        success_signal=body.success_signal,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return discovery_data(row)


@router.post("/projects/{project_id}/validation-records", status_code=201)
def add_validation(
    project_id: str,
    body: ValidationInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    project = owned(db, user, project_id)
    request_id = str(body.request_id)
    existing = db.query(BuilderValidationRecord).filter_by(
        project_id=project.id, request_id=request_id
    ).first()
    values = (
        body.method,
        body.participant_type,
        body.observed_on,
        body.finding,
        body.outcome,
    )
    if existing:
        if (
            existing.method,
            existing.participant_type,
            existing.observed_on,
            existing.finding,
            existing.outcome,
        ) != values:
            raise HTTPException(409, "Request already belongs to different validation evidence.")
        discovery = db.get(BuilderDiscoveryRevision, existing.discovery_revision_id)
        return validation_data(existing, discovery)

    discovery = latest_discovery(db, project.id)
    if discovery is None:
        raise HTTPException(409, "Record a discovery brief before validation evidence.")
    if db.query(BuilderValidationRecord).filter_by(project_id=project.id).count() >= 50:
        raise HTTPException(409, "Validation evidence limit reached.")
    row = BuilderValidationRecord(
        project_id=project.id,
        discovery_revision_id=discovery.id,
        request_id=request_id,
        method=body.method,
        participant_type=body.participant_type,
        observed_on=body.observed_on,
        finding=body.finding,
        outcome=body.outcome,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return validation_data(row, discovery)


@router.post("/projects/{project_id}/mvp-briefs", status_code=201)
def add_mvp_brief(
    project_id: str,
    body: MvpBriefInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    project = owned(db, user, project_id)
    request_id = str(body.request_id)
    existing = db.query(BuilderMvpBriefRevision).filter_by(
        project_id=project.id, request_id=request_id
    ).first()
    values = (
        body.user_outcome,
        body.value_proposition,
        body.must_haves,
        body.non_goals,
        body.success_measure,
        body.constraints,
    )
    if existing:
        existing_values = (
            existing.user_outcome,
            existing.value_proposition,
            json.loads(existing.must_have_json),
            json.loads(existing.non_goals_json),
            existing.success_measure,
            json.loads(existing.constraints_json),
        )
        if existing_values != values:
            raise HTTPException(409, "Request already belongs to a different MVP brief revision.")
        source = db.get(BuilderDiscoveryRevision, existing.discovery_revision_id)
        return mvp_brief_data(existing, source)

    discovery = latest_discovery(db, project.id)
    if discovery is None:
        raise HTTPException(409, "Record a discovery brief before an MVP brief.")
    has_validation = db.query(BuilderValidationRecord.id).filter_by(
        project_id=project.id,
        discovery_revision_id=discovery.id,
    ).first()
    if has_validation is None:
        raise HTTPException(
            409,
            "Record validation evidence for the current discovery assumption before an MVP brief.",
        )
    if db.query(BuilderMvpBriefRevision).filter_by(project_id=project.id).count() >= 25:
        raise HTTPException(409, "MVP brief revision limit reached.")

    row = BuilderMvpBriefRevision(
        project_id=project.id,
        discovery_revision_id=discovery.id,
        request_id=request_id,
        user_outcome=body.user_outcome,
        value_proposition=body.value_proposition,
        must_have_json=json.dumps(body.must_haves, ensure_ascii=False),
        non_goals_json=json.dumps(body.non_goals, ensure_ascii=False),
        success_measure=body.success_measure,
        constraints_json=json.dumps(body.constraints, ensure_ascii=False),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return mvp_brief_data(row, discovery)


@router.post("/projects/{project_id}/tasks", status_code=201)
def task(
    project_id: str,
    body: TaskInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, project_id)
    if body.concept_id is not None:
        lesson_key(body.concept_id)
    existing = db.query(BuilderTask).filter_by(
        project_id=row.id, request_id=str(body.request_id)
    ).first()
    if existing:
        if (existing.title, existing.concept_id) != (body.title, body.concept_id):
            raise HTTPException(409, "Request already belongs to a different task.")
        return task_data(existing)
    if db.query(BuilderTask).filter_by(project_id=row.id).count() >= 100:
        raise HTTPException(409, "Task limit reached.")
    item = BuilderTask(
        project_id=row.id,
        request_id=str(body.request_id),
        title=body.title,
        concept_id=body.concept_id,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return task_data(item)


@router.patch("/projects/{project_id}/tasks/{task_id}")
def update(
    project_id: str,
    task_id: str,
    body: TaskUpdate,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, project_id)
    item = db.query(BuilderTask).filter_by(project_id=row.id, id=task_id).first()
    if not item:
        raise HTTPException(404, "Task not found.")
    item.completed = body.completed
    db.commit()
    return task_data(item)
