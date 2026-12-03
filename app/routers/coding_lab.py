"""Authenticated, preview-only Coding Lab foundation."""
import os
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import require_student
from app.models import User
from app.rate_limit import enforce_rate_limit
from app import coding_lab_engine as lab

router = APIRouter(prefix="/coding-lab", tags=["Coding Lab"])


def enabled():
    return os.getenv("VERCEL_ENV") == "preview" and os.getenv("VERCEL_GIT_COMMIT_REF") == "feat/coding-lab-foundation-20261204"


def require_preview():
    if not enabled():
        raise HTTPException(404, "Coding Lab is not enabled.")


class CodeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: str = Field(min_length=1, max_length=1500)


class Prediction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    value: int = Field(strict=True, ge=-1000000, le=1000000)


@router.get("/status")
def status(user: User = Depends(require_student)):
    return {"enabled": enabled(), "persistence": False}


@router.get("/lessons", dependencies=[Depends(require_preview)])
def lessons(user: User = Depends(require_student)):
    return {"lessons": [lab.public_lesson(key) for key in lab.LESSONS]}


def limit(request, db, user):
    enforce_rate_limit(db, request, scope="coding_lab_preview", identifier=user.id,
                       limit=30, window_seconds=60, include_client_address=False)


def lesson_key(key):
    if key not in lab.LESSONS:
        raise HTTPException(404, "Lesson not found.")
    return key


@router.post("/run", dependencies=[Depends(require_preview)])
def run(body: CodeInput, request: Request, user: User = Depends(require_student), db: Session = Depends(get_db)):
    limit(request, db, user)
    try:
        return lab.execute(body.source)
    except lab.LabError as error:
        raise HTTPException(422, str(error)) from None


@router.post("/lessons/{key}/predict", dependencies=[Depends(require_preview)])
def predict(key: str, body: Prediction, request: Request, user: User = Depends(require_student), db: Session = Depends(get_db)):
    lesson_key(key)
    limit(request, db, user)
    actual = lab.execute(lab.LESSONS[key]["example"])["output"][-1]
    return {"correct": actual == body.value, "actual": actual}


@router.post("/lessons/{key}/submit", dependencies=[Depends(require_preview)])
def submit(key: str, body: CodeInput, request: Request, user: User = Depends(require_student), db: Session = Depends(get_db)):
    lesson_key(key)
    limit(request, db, user)
    try:
        return lab.assess(key, body.source)
    except lab.LabError as error:
        raise HTTPException(422, str(error)) from None
