"""Owner-private Skill Passport over existing PlaceAI evidence sources."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_student
from app.models import User
from app.routers.coding_lab import require_labs
from app.routers.virtual_company import storage_ready as virtual_company_storage_ready
from app.skill_passport import build_passport


router = APIRouter(prefix="/skill-passport", tags=["Skill Passport"])


def require_skill_passport(
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> User:
    require_labs(user, db)
    if not virtual_company_storage_ready(db):
        raise HTTPException(503, "Skill Passport evidence is temporarily unavailable.")
    return user


@router.get("/status")
def status(user: User = Depends(require_skill_passport)):
    return {
        "enabled": True,
        "private": True,
        "public_sharing": False,
        "scoring": False,
    }


@router.get("")
def passport(
    user: User = Depends(require_skill_passport),
    db: Session = Depends(get_db),
):
    return build_passport(db, user)
