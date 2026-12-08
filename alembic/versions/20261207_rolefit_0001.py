"""Add versioned RoleFit role blueprints and immutable match runs."""
import sqlalchemy as sa
from alembic import op

revision = "20261207_rolefit_0001"
down_revision = "20261204_0037"
branch_labels = None
depends_on = None


def _append_only_runtime(table):
    op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"REVOKE ALL ON public.{table} FROM PUBLIC, anon, authenticated")
    op.execute(f"GRANT SELECT, INSERT ON public.{table} TO service_role, placeai_render_runtime")
    op.execute(
        f"CREATE POLICY placeai_backend_runtime ON public.{table} "
        "FOR ALL TO placeai_render_runtime USING (true) WITH CHECK (true)"
    )


def _score_check(column, name):
    return sa.CheckConstraint(
        f"{column} IS NULL OR ({column} >= 0 AND {column} <= 100)",
        name=name,
    )


def upgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute("SET LOCAL lock_timeout = '2s'")
        op.execute("SET LOCAL statement_timeout = '30s'")
    op.create_table(
        "rolefit_role_revisions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("job_id", sa.String(), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recruiter_id", sa.String(), sa.ForeignKey("recruiter_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("revision_number", sa.Integer(), nullable=False),
        sa.Column("scoring_policy_version", sa.String(40), nullable=False),
        sa.Column("criteria_json", sa.Text(), nullable=False),
        sa.Column("criteria_digest", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("job_id", "request_id", name="uq_rolefit_role_request"),
        sa.UniqueConstraint("job_id", "revision_number", name="uq_rolefit_role_revision_number"),
        sa.CheckConstraint("revision_number >= 1", name="ck_rolefit_role_revision_number"),
    )
    op.create_index("ix_rolefit_role_job_created", "rolefit_role_revisions", ["job_id", "created_at"])

    op.create_table(
        "rolefit_match_runs",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("role_revision_id", sa.String(), sa.ForeignKey("rolefit_role_revisions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_id", sa.String(), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recruiter_id", sa.String(), sa.ForeignKey("recruiter_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("candidate_scope", sa.String(160), nullable=False),
        sa.Column("scoring_policy_version", sa.String(40), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("recruiter_id", "request_id", name="uq_rolefit_run_request"),
    )
    op.create_index("ix_rolefit_run_job_created", "rolefit_match_runs", ["job_id", "created_at"])
    op.create_index("ix_rolefit_run_role_revision", "rolefit_match_runs", ["role_revision_id", "created_at"])

    op.create_table(
        "rolefit_candidate_matches",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("run_id", sa.String(), sa.ForeignKey("rolefit_match_runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("student_id", sa.String(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("eligible", sa.Boolean(), nullable=False),
        sa.Column("all_required_met", sa.Boolean(), nullable=False),
        sa.Column("rank_index", sa.Integer(), nullable=True),
        sa.Column("coverage_score", sa.Float(), nullable=True),
        sa.Column("evidence_adjusted_score", sa.Float(), nullable=True),
        sa.Column("evidence_confidence_score", sa.Float(), nullable=True),
        sa.Column("required_coverage_score", sa.Float(), nullable=True),
        sa.Column("rolefit_score", sa.Float(), nullable=True),
        sa.Column("eligibility_json", sa.Text(), nullable=False),
        sa.Column("criteria_json", sa.Text(), nullable=False),
        sa.Column("evidence_snapshot_digest", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("run_id", "student_id", name="uq_rolefit_candidate_run_student"),
        _score_check("coverage_score", "ck_rolefit_candidate_coverage_score"),
        _score_check("evidence_adjusted_score", "ck_rolefit_candidate_evidence_adjusted_score"),
        _score_check("evidence_confidence_score", "ck_rolefit_candidate_evidence_confidence_score"),
        _score_check("required_coverage_score", "ck_rolefit_candidate_required_coverage_score"),
        _score_check("rolefit_score", "ck_rolefit_candidate_rolefit_score"),
    )
    op.create_index("ix_rolefit_candidate_run_rank", "rolefit_candidate_matches", ["run_id", "rank_index"])
    op.create_index("ix_rolefit_candidate_student_created", "rolefit_candidate_matches", ["student_id", "created_at"])

    if op.get_bind().dialect.name == "postgresql":
        for table in (
            "rolefit_role_revisions",
            "rolefit_match_runs",
            "rolefit_candidate_matches",
        ):
            _append_only_runtime(table)


def downgrade():
    op.drop_table("rolefit_candidate_matches")
    op.drop_table("rolefit_match_runs")
    op.drop_table("rolefit_role_revisions")
