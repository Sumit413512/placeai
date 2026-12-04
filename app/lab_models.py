"""Private coding practice and single-owner builder project records."""
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from app.database import Base
from app.models import generate_uuid, utcnow


class CodingEvidence(Base):
    __tablename__ = "coding_lab_evidence"
    __table_args__ = (UniqueConstraint("user_id", "request_id", name="uq_lab_evidence_request"),
                     Index("ix_lab_evidence_owner_lesson", "user_id", "lesson_id", "created_at"))
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    request_id = Column(String(36), nullable=False)
    lesson_id = Column(String(80), nullable=False)
    kind = Column(String(20), nullable=False)
    correct = Column(Boolean, nullable=False)
    payload_digest = Column(String(64), nullable=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class BuilderProject(Base):
    __tablename__ = "builder_lab_projects"
    __table_args__ = (UniqueConstraint("owner_id", "request_id", name="uq_builder_project_request"),
                     Index("ix_builder_project_owner", "owner_id", "created_at"))
    id = Column(String, primary_key=True, default=generate_uuid)
    owner_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    request_id = Column(String(36), nullable=False)
    title = Column(String(120), nullable=False)
    problem = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class BuilderTask(Base):
    __tablename__ = "builder_lab_tasks"
    __table_args__ = (UniqueConstraint("project_id", "request_id", name="uq_builder_task_request"),
                     Index("ix_builder_task_project", "project_id", "created_at"))
    id = Column(String, primary_key=True, default=generate_uuid)
    project_id = Column(String, ForeignKey("builder_lab_projects.id", ondelete="CASCADE"), nullable=False)
    request_id = Column(String(36), nullable=False)
    title = Column(String(160), nullable=False)
    concept_id = Column(String(80))
    completed = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)
