"""Persistent, versioned RoleFit role definitions and match evidence."""
from __future__ import annotations

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)

from app.database import Base
from app.models import generate_uuid, utcnow


_SCORE_CHECKS = (
    CheckConstraint(
        "coverage_score IS NULL OR (coverage_score >= 0 AND coverage_score <= 100)",
        name="ck_rolefit_candidate_coverage_score",
    ),
    CheckConstraint(
        "evidence_adjusted_score IS NULL OR (evidence_adjusted_score >= 0 AND evidence_adjusted_score <= 100)",
        name="ck_rolefit_candidate_evidence_adjusted_score",
    ),
    CheckConstraint(
        "evidence_confidence_score IS NULL OR (evidence_confidence_score >= 0 AND evidence_confidence_score <= 100)",
        name="ck_rolefit_candidate_evidence_confidence_score",
    ),
    CheckConstraint(
        "required_coverage_score IS NULL OR (required_coverage_score >= 0 AND required_coverage_score <= 100)",
        name="ck_rolefit_candidate_required_coverage_score",
    ),
    CheckConstraint(
        "rolefit_score IS NULL OR (rolefit_score >= 0 AND rolefit_score <= 100)",
        name="ck_rolefit_candidate_rolefit_score",
    ),
)


class RoleFitRoleRevision(Base):
    __tablename__ = "rolefit_role_revisions"
    __table_args__ = (
        UniqueConstraint("job_id", "request_id", name="uq_rolefit_role_request"),
        UniqueConstraint("job_id", "revision_number", name="uq_rolefit_role_revision_number"),
        CheckConstraint("revision_number >= 1", name="ck_rolefit_role_revision_number"),
        Index("ix_rolefit_role_job_created", "job_id", "created_at"),
    )

    id = Column(String, primary_key=True, default=generate_uuid)
    job_id = Column(String, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    recruiter_id = Column(
        String,
        ForeignKey("recruiter_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    request_id = Column(String(36), nullable=False)
    revision_number = Column(Integer, nullable=False)
    scoring_policy_version = Column(String(40), nullable=False)
    criteria_json = Column(Text, nullable=False)
    criteria_digest = Column(String(64), nullable=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class RoleFitMatchRun(Base):
    __tablename__ = "rolefit_match_runs"
    __table_args__ = (
        UniqueConstraint("recruiter_id", "request_id", name="uq_rolefit_run_request"),
        Index("ix_rolefit_run_job_created", "job_id", "created_at"),
        Index("ix_rolefit_run_role_revision", "role_revision_id", "created_at"),
    )

    id = Column(String, primary_key=True, default=generate_uuid)
    role_revision_id = Column(
        String,
        ForeignKey("rolefit_role_revisions.id", ondelete="CASCADE"),
        nullable=False,
    )
    job_id = Column(String, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    recruiter_id = Column(
        String,
        ForeignKey("recruiter_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    request_id = Column(String(36), nullable=False)
    candidate_scope = Column(String(160), nullable=False)
    scoring_policy_version = Column(String(40), nullable=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class RoleFitCandidateMatch(Base):
    __tablename__ = "rolefit_candidate_matches"
    __table_args__ = (
        UniqueConstraint("run_id", "student_id", name="uq_rolefit_candidate_run_student"),
        Index("ix_rolefit_candidate_run_rank", "run_id", "rank_index"),
        Index("ix_rolefit_candidate_student_created", "student_id", "created_at"),
        *_SCORE_CHECKS,
    )

    id = Column(String, primary_key=True, default=generate_uuid)
    run_id = Column(
        String,
        ForeignKey("rolefit_match_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    student_id = Column(
        String,
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    eligible = Column(Boolean, nullable=False)
    all_required_met = Column(Boolean, nullable=False)
    rank_index = Column(Integer, nullable=True)
    coverage_score = Column(Float, nullable=True)
    evidence_adjusted_score = Column(Float, nullable=True)
    evidence_confidence_score = Column(Float, nullable=True)
    required_coverage_score = Column(Float, nullable=True)
    rolefit_score = Column(Float, nullable=True)
    eligibility_json = Column(Text, nullable=False)
    criteria_json = Column(Text, nullable=False)
    evidence_snapshot_digest = Column(String(64), nullable=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)
