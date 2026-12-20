"""RoleFit evidence backed only by already-live PlaceAI tables."""
from sqlalchemy.orm import Session

from app.lab_models import CodingEvidence
from app.models import StudentProfile, User
from app.rolefit_engine import APPROVED_SKILLS, canonical_skill


_PRACTICE_TAGS = {
    "python.variables.v1": "python variables",
    "python.loops.v1": "python loops",
}


def rolefit_evidence_snapshot(db: Session, user: User) -> dict:
    """Use narrow, server-observed evidence and opt-in profile claims.

    The caller is responsible for purpose-specific access checks before reading.
    Do not import Skill Passport or query draft assessment/simulation/Builder
    tables. Do not expose raw submissions, IDs, profile text, or private titles.
    """
    profile = user.student_profile or db.query(StudentProfile).filter_by(user_id=user.id).first()
    observed = db.query(CodingEvidence.lesson_id).filter(
        CodingEvidence.user_id == user.id,
        CodingEvidence.kind == "challenge",
        CodingEvidence.correct.is_(True),
        CodingEvidence.lesson_id.in_(_PRACTICE_TAGS),
    ).distinct().all()
    records = [
        {
            "evidence_class": "practice_observed",
            "title": f"PlaceAI practice: {tag}",
            "skill_tags": [tag],
            "verification": "server_observed_practice",
            "limitation": "Assisted practice on a specific concept, not an independent assessment.",
        }
        for tag in sorted(_PRACTICE_TAGS[lesson] for (lesson,) in observed)
    ]
    declared = {canonical_skill(raw) for raw in (profile.skills or [])} if profile else set()
    records.extend(
        {
            "evidence_class": "self_reported",
            "title": tag,
            "skill_tags": [tag],
            "verification": "none",
            "limitation": "Self-reported skill; PlaceAI has not independently verified this claim.",
        }
        for tag in sorted(declared & APPROVED_SKILLS)
    )
    return {"version": "placeai-rolefit-baseline-evidence-1", "items": records}
