"""Authenticated Coding Lab foundation with fail-closed production rollout."""
import os
import hashlib
from uuid import UUID, uuid4
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from app.lab_models import CodingEvidence, BuilderProject, BuilderTask
from app.config import get_settings
from app.study_service import lock_owner
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import require_student
from app.models import User
from app.rate_limit import enforce_rate_limit
from app import coding_lab_engine as lab
from app.lab_access import approved_preview_branch

router = APIRouter(prefix="/coding-lab", tags=["Coding Lab"])


def enabled():
    settings = get_settings()
    if settings.is_production or os.getenv("VERCEL_ENV") == "production":
        return (settings.is_production and os.getenv("PLACEAI_LABS_ENABLED") == "1"
                and os.getenv("VERCEL_ENV") in {None, "production"}
                and settings.database_url.startswith("postgresql"))
    if os.getenv("VERCEL") or os.getenv("VERCEL_ENV"):
        return os.getenv("VERCEL_ENV") == "preview" and approved_preview_branch()
    return settings.environment in {"development", "test"} and os.getenv("PLACEAI_LABS_LOCAL_TEST") == "1"


def storage_ready(db):
    # No schema changes or credentials at request time. In production, require
    # actual PostgreSQL and readable columns on all three migrated tables.
    if not get_settings().is_production:
        return True
    try:
        if db.get_bind().dialect.name != "postgresql":
            return False
        for model in (CodingEvidence, BuilderProject, BuilderTask):
            db.execute(select(model).limit(0))
        return True
    except SQLAlchemyError:
        db.rollback()
        return False


def require_labs(user: User = Depends(require_student), db: Session = Depends(get_db)):
    if not enabled():
        raise HTTPException(404, "Learning labs are not enabled.")
    if not storage_ready(db):
        raise HTTPException(503, "Learning labs are temporarily unavailable.")


class CodeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: str = Field(min_length=1, max_length=1500)
    request_id: UUID = Field(default_factory=uuid4)


class Prediction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    value: int = Field(strict=True, ge=-1000000, le=1000000)
    request_id: UUID = Field(default_factory=uuid4)


class HintRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    level: int = Field(strict=True, ge=1, le=5)
    request_id: UUID = Field(default_factory=uuid4)


@router.get("/status")
def status(user: User = Depends(require_student), db: Session = Depends(get_db)):
    available = enabled() and storage_ready(db)
    if get_settings().is_production or get_settings().database_url.startswith("postgresql"):
        mode = "database" if available else "unavailable"
    else:
        mode = "temporary" if get_settings().running_on_vercel else "local_test"
    return {"enabled": available, "storage_mode": mode, "persistence": available and mode == "database"}


@router.get("/lessons", dependencies=[Depends(require_labs)])
def lessons(user: User = Depends(require_student)):
    return {"lessons": [lab.public_lesson(key) for key in lab.LESSONS]}


def limit(request, db, user):
    enforce_rate_limit(db, request, scope="coding_lab_preview", identifier=user.id,
                       limit=30, window_seconds=60, include_client_address=False)


def lesson_key(key):
    if key not in lab.LESSONS:
        raise HTTPException(404, "Lesson not found.")
    return key


@router.post("/run", dependencies=[Depends(require_labs)])
def run(body: CodeInput, request: Request, user: User = Depends(require_student), db: Session = Depends(get_db)):
    limit(request, db, user)
    try:
        return lab.execute(body.source)
    except lab.LabError as error:
        raise HTTPException(422, str(error)) from None


@router.post("/lessons/{key}/predict", dependencies=[Depends(require_labs)])
def predict(key: str, body: Prediction, request: Request, user: User = Depends(require_student), db: Session = Depends(get_db)):
    lesson_key(key)
    limit(request, db, user)
    actual = lab.execute(lab.LESSONS[key]["example"])["output"][-1]
    result = {"correct": actual == body.value, "actual": actual}
    save_evidence(db, user, key, "prediction", body.request_id, str(body.value), result["correct"])
    return result


@router.post("/lessons/{key}/submit", dependencies=[Depends(require_labs)])
def submit(key: str, body: CodeInput, request: Request, user: User = Depends(require_student), db: Session = Depends(get_db)):
    lesson_key(key)
    limit(request, db, user)
    try:
        result = lab.assess(key, body.source)
        save_evidence(db, user, key, "challenge", body.request_id, body.source, result["passed"])
        return result
    except lab.LabError as error:
        raise HTTPException(422, str(error)) from None


@router.post("/lessons/{key}/hint", dependencies=[Depends(require_labs)])
def hint(key: str, body: HintRequest, request: Request, user: User = Depends(require_student), db: Session = Depends(get_db)):
    lesson_key(key)
    limit(request, db, user)
    guidance = lab.hint(key, body.level)
    save_evidence(db, user, key, "hint", body.request_id, f"level:{body.level}", False)
    return {"level": body.level, "guidance": guidance,
            "complete_solution": body.level == 5}



def save_evidence(db, user, key, kind, request_id, payload, correct):
    # No student source code is retained. This is practice evidence, not mastery.
    lock_owner(db, user)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    previous = db.query(CodingEvidence).filter_by(user_id=user.id, request_id=str(request_id)).first()
    if previous:
        if (previous.lesson_id, previous.kind, previous.payload_digest) != (key, kind, digest):
            raise HTTPException(409, "This practice request belongs to a different attempt.")
        return
    if db.query(CodingEvidence).filter_by(user_id=user.id).count() >= 2000:
        raise HTTPException(409, "Practice history limit reached.")
    db.add(CodingEvidence(user_id=user.id, request_id=str(request_id), lesson_id=key,
                          kind=kind, correct=correct, payload_digest=digest))
    db.commit()


def derive_practice_states(result, lessons):
    """Derive prerequisite-aware practice state without relying on lesson insertion order."""
    for item in result.values():
        if item["predictions"] or item["challenges"] or item["hints_used"]:
            item["practice_status"] = "practicing"

    candidates = {
        key for key, item in result.items()
        if key in lessons and item["correct_predictions"] >= 1 and item["passed_challenges"] >= 1
    }
    demonstrated = set()
    while True:
        unlocked = {
            key for key in candidates - demonstrated
            if set(lessons[key].get("prerequisites", [])).issubset(demonstrated)
        }
        if not unlocked:
            break
        demonstrated.update(unlocked)

    for key in demonstrated:
        result[key]["practice_status"] = "demonstrated"
    return demonstrated


@router.get("/progress", dependencies=[Depends(require_labs)])
def progress(user: User = Depends(require_student), db: Session = Depends(get_db)):
    rows = db.query(CodingEvidence).filter_by(user_id=user.id).order_by(CodingEvidence.created_at).all()
    result = {key: {"predictions": 0, "correct_predictions": 0, "challenges": 0,
                    "passed_challenges": 0, "hints_used": 0, "practice_status": "not_started"}
              for key in lab.LESSONS}
    unique = set()
    for row in rows:
        key = row.lesson_id
        signature = (key, row.kind, row.payload_digest, row.correct)
        if key not in result or signature in unique:
            continue
        unique.add(signature)
        if row.kind == "prediction":
            result[key]["predictions"] += 1
            result[key]["correct_predictions"] += 1 if row.correct else 0
        elif row.kind == "challenge":
            result[key]["challenges"] += 1
            result[key]["passed_challenges"] += 1 if row.correct else 0
        elif row.kind == "hint":
            result[key]["hints_used"] += 1
    demonstrated = derive_practice_states(result, lab.LESSONS)
    recommendation = next((key for key in lab.LESSONS
                           if result[key]["practice_status"] != "demonstrated"
                           and set(lab.LESSONS[key]["prerequisites"]).issubset(demonstrated)), None)
    return {"concepts": result, "basis": "unique server-checked practice; not full skill mastery",
            "recommended_lesson_id": recommendation,
            "recommendation_reason": "Next unmet concept whose prerequisites have demonstrated practice."
            if recommendation else "All available practice concepts have demonstrated evidence."}
