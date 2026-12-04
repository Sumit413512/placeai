"""Feature-gated private project/task vertical slice, not a team or pilot system."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import require_student
from app.models import User
from app.lab_models import BuilderProject, BuilderTask, CodingAssessmentAttempt, CodingEvidence
from app.routers.coding_lab import require_labs, lesson_key, limit
from app.study_service import lock_owner
from app.coding_lab_engine import public_lesson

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


def project_data(row):
    return {"id": row.id, "title": row.title, "problem": row.problem}


def task_data(row):
    return {"id": row.id, "title": row.title, "completed": row.completed,
            "concept_id": row.concept_id,
            "concept_title": public_lesson(row.concept_id)["title"] if row.concept_id else None}


def owned(db, user, project_id):
    row = db.query(BuilderProject).filter_by(id=project_id, owner_id=user.id).first()
    if row is None:
        raise HTTPException(404, "Project not found.")
    return row


@router.get("/projects")
def projects(user: User = Depends(require_student), db: Session = Depends(get_db)):
    rows = db.query(BuilderProject).filter_by(owner_id=user.id).order_by(BuilderProject.created_at.desc()).limit(20).all()
    return {"items": [project_data(row) for row in rows]}


@router.post("/projects", status_code=201)
def create(body: ProjectInput, request: Request, user: User = Depends(require_student), db: Session = Depends(get_db)):
    limit(request, db, user)
    lock_owner(db, user)
    row = db.query(BuilderProject).filter_by(owner_id=user.id, request_id=str(body.request_id)).first()
    if row:
        if (row.title, row.problem) != (body.title, body.problem):
            raise HTTPException(409, "Request already belongs to a different project.")
        return project_data(row)
    if db.query(BuilderProject).filter_by(owner_id=user.id).count() >= 20:
        raise HTTPException(409, "Project limit reached.")
    row = BuilderProject(owner_id=user.id, request_id=str(body.request_id), title=body.title, problem=body.problem)
    db.add(row)
    db.commit()
    db.refresh(row)
    return project_data(row)


@router.get("/projects/{project_id}")
def detail(project_id: str, user: User = Depends(require_student), db: Session = Depends(get_db)):
    row = owned(db, user, project_id)
    tasks = db.query(BuilderTask).filter_by(project_id=row.id).order_by(BuilderTask.created_at, BuilderTask.id).all()
    linked = sorted({task.concept_id for task in tasks if task.concept_id})
    passed = {concept for (concept,) in db.query(CodingEvidence.lesson_id).filter(
        CodingEvidence.user_id == user.id, CodingEvidence.kind == "challenge",
        CodingEvidence.correct.is_(True), CodingEvidence.lesson_id.in_(linked or [""])).distinct().all()}
    independently_assessed = {concept for (concept,) in db.query(CodingAssessmentAttempt.concept_id).filter(
        CodingAssessmentAttempt.user_id == user.id,
        CodingAssessmentAttempt.state == "submitted",
        CodingAssessmentAttempt.passed.is_(True),
        CodingAssessmentAttempt.concept_id.in_(linked or [""])).distinct().all()}
    return {**project_data(row), "tasks": [task_data(task) for task in tasks],
            "evidence": {"tasks_total": len(tasks),
                         "tasks_completed": sum(1 for task in tasks if task.completed),
                         "linked_concepts": linked,
                         "practiced_concepts": sorted(passed),
                         "independently_assessed_concepts": sorted(independently_assessed),
                         "basis": (
                             "Owner task records, server-checked Coding Lab practice, and "
                             "versioned independent assessment evidence."
                         )}}


@router.post("/projects/{project_id}/tasks", status_code=201)
def task(project_id: str, body: TaskInput, request: Request, user: User = Depends(require_student), db: Session = Depends(get_db)):
    limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, project_id)
    if body.concept_id is not None:
        lesson_key(body.concept_id)
    existing = db.query(BuilderTask).filter_by(project_id=row.id, request_id=str(body.request_id)).first()
    if existing:
        if (existing.title, existing.concept_id) != (body.title, body.concept_id):
            raise HTTPException(409, "Request already belongs to a different task.")
        return task_data(existing)
    if db.query(BuilderTask).filter_by(project_id=row.id).count() >= 100:
        raise HTTPException(409, "Task limit reached.")
    item = BuilderTask(project_id=row.id, request_id=str(body.request_id), title=body.title, concept_id=body.concept_id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return task_data(item)


@router.patch("/projects/{project_id}/tasks/{task_id}")
def update(project_id: str, task_id: str, body: TaskUpdate, request: Request,
           user: User = Depends(require_student), db: Session = Depends(get_db)):
    limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, project_id)
    item = db.query(BuilderTask).filter_by(project_id=row.id, id=task_id).first()
    if not item:
        raise HTTPException(404, "Task not found.")
    item.completed = body.completed
    db.commit()
    return task_data(item)
