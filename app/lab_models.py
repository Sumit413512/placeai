"""Private coding practice, independent assessment and single-owner builder records."""
from sqlalchemy import Boolean, CheckConstraint, Column, Date, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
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


class CodingAssessmentAttempt(Base):
    __tablename__ = "coding_lab_assessment_attempts"
    __table_args__ = (
        UniqueConstraint("user_id", "request_id", name="uq_lab_assessment_request"),
        Index("ix_lab_assessment_owner_concept", "user_id", "concept_id", "started_at"),
        Index("ix_lab_assessment_owner_state", "user_id", "state", "started_at"),
    )
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    request_id = Column(String(36), nullable=False)
    concept_id = Column(String(80), nullable=False)
    assessment_id = Column(String(100), nullable=False)
    assessment_version = Column(String(20), nullable=False)
    evaluator_version = Column(String(40), nullable=False)
    variant_id = Column(String(60), nullable=False)
    state = Column(String(20), nullable=False, default="started")
    passed = Column(Boolean)
    submission_digest = Column(String(64))
    started_at = Column(DateTime, nullable=False, default=utcnow)
    submitted_at = Column(DateTime)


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


class BuilderDiscoveryRevision(Base):
    __tablename__ = "builder_lab_discovery_revisions"
    __table_args__ = (
        UniqueConstraint("project_id", "request_id", name="uq_builder_discovery_request"),
        Index("ix_builder_discovery_project", "project_id", "created_at"),
    )

    id = Column(String, primary_key=True, default=generate_uuid)
    project_id = Column(String, ForeignKey("builder_lab_projects.id", ondelete="CASCADE"), nullable=False)
    request_id = Column(String(36), nullable=False)
    customer_segment = Column(String(240), nullable=False)
    current_alternative = Column(Text, nullable=False)
    riskiest_assumption = Column(Text, nullable=False)
    success_signal = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class BuilderValidationRecord(Base):
    __tablename__ = "builder_lab_validation_records"
    __table_args__ = (
        UniqueConstraint("project_id", "request_id", name="uq_builder_validation_request"),
        Index(
            "ix_builder_validation_project_revision",
            "project_id",
            "discovery_revision_id",
            "observed_on",
            "created_at",
        ),
        CheckConstraint(
            "method IN ('interview','observation','survey','usability_test')",
            name="ck_builder_validation_method",
        ),
        CheckConstraint(
            "participant_type IN ('student','faculty','professional','business_owner','other')",
            name="ck_builder_validation_participant_type",
        ),
        CheckConstraint(
            "outcome IN ('supports','mixed','challenges')",
            name="ck_builder_validation_outcome",
        ),
    )

    id = Column(String, primary_key=True, default=generate_uuid)
    project_id = Column(String, ForeignKey("builder_lab_projects.id", ondelete="CASCADE"), nullable=False)
    discovery_revision_id = Column(
        String,
        ForeignKey("builder_lab_discovery_revisions.id", ondelete="CASCADE"),
        nullable=False,
    )
    request_id = Column(String(36), nullable=False)
    method = Column(String(30), nullable=False)
    participant_type = Column(String(30), nullable=False)
    observed_on = Column(Date, nullable=False)
    finding = Column(Text, nullable=False)
    outcome = Column(String(20), nullable=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class BuilderMvpBriefRevision(Base):
    __tablename__ = "builder_lab_mvp_brief_revisions"
    __table_args__ = (
        UniqueConstraint("project_id", "request_id", name="uq_builder_mvp_brief_request"),
        Index(
            "ix_builder_mvp_brief_project_discovery",
            "project_id",
            "discovery_revision_id",
            "created_at",
        ),
    )

    id = Column(String, primary_key=True, default=generate_uuid)
    project_id = Column(String, ForeignKey("builder_lab_projects.id", ondelete="CASCADE"), nullable=False)
    discovery_revision_id = Column(
        String,
        ForeignKey("builder_lab_discovery_revisions.id", ondelete="CASCADE"),
        nullable=False,
    )
    request_id = Column(String(36), nullable=False)
    user_outcome = Column(Text, nullable=False)
    value_proposition = Column(Text, nullable=False)
    must_have_json = Column(Text, nullable=False)
    non_goals_json = Column(Text, nullable=False)
    success_measure = Column(Text, nullable=False)
    constraints_json = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)
