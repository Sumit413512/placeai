"""Consent lifecycle for RoleFit, separate from recruiter access and retention."""
from datetime import datetime, timedelta
from typing import Literal

from sqlalchemy.orm import Session

from app.models import StudentProfile, utcnow
from app.rolefit_models import RoleFitConsentEvent, RoleFitConsentInvalidation

CONSENT_POLICY_VERSION = "rolefit-candidate-share-1"
MAX_CONSENT_AGE = timedelta(days=30)


def latest_choice(
    db: Session, *, student_id: str, role_revision_id: str,
) -> RoleFitConsentEvent | None:
    return (
        db.query(RoleFitConsentEvent)
        .filter(
            RoleFitConsentEvent.student_id == student_id,
            RoleFitConsentEvent.role_revision_id == role_revision_id,
        )
        .order_by(RoleFitConsentEvent.event_number.desc())
        .first()
    )


def active_grant_id(
    db: Session, *, student_id: str, role_revision_id: str,
    placement_scope: str, now: datetime | None = None,
) -> str | None:
    now = now if now is not None else utcnow()
    current = latest_choice(db, student_id=student_id, role_revision_id=role_revision_id)
    if (
        current is None or current.action != "grant"
        or current.policy_version != CONSENT_POLICY_VERSION
        or current.placement_scope != placement_scope
        or current.expires_at is None or not (current.created_at <= now < current.expires_at)
    ):
        return None
    if db.get(RoleFitConsentInvalidation, current.id) is not None:
        return None
    return current.id


def record_choice(
    db: Session, *, current_user_id: str, role_revision_id: str, placement_scope: str,
    action: Literal["grant", "withdraw"], submitted_policy_version: str,
    sharing_deadline: datetime | None = None, now: datetime | None = None,
) -> RoleFitConsentEvent | None:
    """Record a verified student's own choice; never grant on a recruiter's behalf.

    The caller must derive the revision and scope from the current approved role
    and verify placement membership/applicant status before granting. Withdrawal
    must stay available after placement closes or the student opts out. This
    function flushes without committing so callers control the transaction.
    """
    if action not in ("grant", "withdraw"):
        raise ValueError("Unsupported RoleFit sharing choice.")
    if action == "grant" and submitted_policy_version != CONSENT_POLICY_VERSION:
        raise ValueError("Review the current RoleFit sharing notice before opting in.")
    now = now if now is not None else utcnow()
    student = (
        db.query(StudentProfile).filter(StudentProfile.user_id == current_user_id)
        .with_for_update().first()
    )
    if student is None:
        raise PermissionError("Student profile required.")
    if action == "grant" and (not student.is_verified or not student.placement_opt_in):
        raise PermissionError("RoleFit requires a verified student with placement opt-in.")

    previous = latest_choice(db, student_id=student.id, role_revision_id=role_revision_id)
    if action == "withdraw":
        if previous is None or previous.action == "withdraw":
            return previous
        placement_scope = previous.placement_scope  # revoke the original grant, even after placement changes
        expires = None
    else:
        expires = now + MAX_CONSENT_AGE
        if sharing_deadline is not None:
            expires = min(expires, sharing_deadline)
        if expires <= now:
            raise ValueError("This role is no longer accepting sharing consent.")
        if previous and active_grant_id(
            db, student_id=student.id, role_revision_id=role_revision_id,
            placement_scope=placement_scope, now=now,
        ) and previous.expires_at <= expires:
            return previous   # repeated submission must not extend the sharing period

    event = RoleFitConsentEvent(
        role_revision_id=role_revision_id, student_id=student.id,
        event_number=previous.event_number + 1 if previous else 1,
        action=action, placement_scope=placement_scope, policy_version=CONSENT_POLICY_VERSION,
        created_at=now, expires_at=expires,
    )
    db.add(event)
    db.flush()
    return event
