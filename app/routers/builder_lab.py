"""Private Builder Lab project, discovery, validation and task foundation."""
from datetime import date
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
