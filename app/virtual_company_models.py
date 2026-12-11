"""Owner-private state for clearly simulated Virtual Company workplace sessions."""
from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text
from app.database import Base
from app.models import generate_uuid, utcnow


class VirtualCompanySession(Base):
    __tablename__ = "virtual_company_sessions"
    __table_args__ = (
        UniqueConstraint("user_id", "request_id", name="uq_virtual_company_session_request"),
        CheckConstraint(
            "state IN ('onboarding','investigating','fixing','review','completed')",
            name="ck_virtual_company_session_state",
        ),
        CheckConstraint("attempt_count >= 0", name="ck_virtual_company_attempt_count"),
        Index("ix_virtual_company_owner_scenario", "user_id", "scenario_id", "state", "updated_at"),
        Index(
            "uq_virtual_company_active_scenario",
            "user_id",
            "scenario_id",
            unique=True,
            sqlite_where=text("state <> 'completed'"),
            postgresql_where=text("state <> 'completed'"),
        ),
    )

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    request_id = Column(String(36), nullable=False)
    scenario_id = Column(String(100), nullable=False)
    scenario_version = Column(String(20), nullable=False)
    state = Column(String(30), nullable=False, default="onboarding")
    workspace_source = Column(Text, nullable=False)
    attempt_count = Column(Integer, nullable=False, default=0)
    initial_submission_digest = Column(String(64))
    final_submission_digest = Column(String(64))
    started_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow)
    completed_at = Column(DateTime)


class VirtualCompanyEvent(Base):
    __tablename__ = "virtual_company_events"
    __table_args__ = (
        UniqueConstraint("session_id", "request_id", name="uq_virtual_company_event_request"),
        Index("ix_virtual_company_event_session", "session_id", "created_at"),
    )

    id = Column(String, primary_key=True, default=generate_uuid)
    session_id = Column(
        String,
        ForeignKey("virtual_company_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    request_id = Column(String(36), nullable=False)
    event_type = Column(String(40), nullable=False)
    outcome = Column(String(40), nullable=False)
    payload_digest = Column(String(64))
    created_at = Column(DateTime, nullable=False, default=utcnow)
