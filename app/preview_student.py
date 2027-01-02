"""Temporary preview fixture: never enabled in production or on PostgreSQL."""
import os
from sqlalchemy.orm import Session
from app.models import AccountProtection, StudentProfile, User, UserRole

EMAIL = "labs-preview-20261204@example.com"
USERNAME = "labs-preview-20261204"
USER_ID = "5ca6b421-3f0e-49f0-9e65-1d01cc4ad778"


def configured(settings, engine):
    digest = os.getenv("PLACEAI_PREVIEW_STUDENT_HASH", "")
    return bool(
        settings.running_on_vercel and settings.environment == "test"
        and os.getenv("VERCEL_ENV") == "preview"
        and os.getenv("VERCEL_GIT_COMMIT_REF") == "feat/coding-lab-foundation-20261204"
        and settings.database_url.startswith("sqlite:")
        and engine.dialect.name == "sqlite" and settings.auto_create_schema
        and digest.startswith("$argon2id$") and len(digest) < 500
    )


def seed_preview_student(settings, engine):
    if os.getenv("VERCEL_GIT_COMMIT_REF") == "demo/partnership-load-2000":
        from app.partnership_load_preview import seed
        seed(settings, engine)
        return
    if not configured(settings, engine):
        return
    digest = os.environ["PLACEAI_PREVIEW_STUDENT_HASH"]
    with Session(engine) as db:
        existing = db.query(User).filter_by(email=EMAIL).first()
        if existing:
            # Never overwrite an account or its authentication state.
            return
        user = User(id=USER_ID, email=EMAIL, username=USERNAME, hashed_password=digest,
                    role=UserRole.student, is_active=True, email_verified=True,
                    workspace_guide_pending=False)
        db.add(user)
        db.flush()
        db.add_all([AccountProtection(user_id=user.id, verification_required=False),
                    StudentProfile(user_id=user.id, full_name="Labs Preview Student")])
        db.commit()


def preview_student_ready(settings, engine):
    if os.getenv("VERCEL_GIT_COMMIT_REF") == "demo/partnership-load-2000":
        from app.partnership_load_preview import ready
        return ready(settings, engine)
    if not configured(settings, engine):
        return None
    with Session(engine) as db:
        user = db.get(User, USER_ID)
        return bool(user and user.email == EMAIL and user.role == UserRole.student
                    and user.is_active and user.email_verified
                    and user.hashed_password == os.environ["PLACEAI_PREVIEW_STUDENT_HASH"]
                    and db.get(AccountProtection, USER_ID)
                    and db.query(StudentProfile).filter_by(user_id=USER_ID).first())
