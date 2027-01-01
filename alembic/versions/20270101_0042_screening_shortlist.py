"""Store a single admin-approved shortlist with its originating screening run."""

from alembic import op
import sqlalchemy as sa


revision = "20270101_0042"
down_revision = "20270101_0041"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    run_table = "candidate_ranking_runs"
    result_table = "candidate_ranking_results"
    inspector = sa.inspect(bind)
    run_columns = {column["name"] for column in inspector.get_columns(run_table)}
    result_columns = {column["name"] for column in inspector.get_columns(result_table)}
    if "shortlist_approved_at" not in run_columns:
        with op.batch_alter_table(run_table) as batch:
            batch.add_column(sa.Column("shortlist_approved_at", sa.DateTime(), nullable=True))
            batch.add_column(sa.Column("shortlist_approved_by_user_id", sa.String(), nullable=True))
            batch.create_foreign_key("fk_candidate_ranking_shortlist_approver", "users", ["shortlist_approved_by_user_id"], ["id"], ondelete="SET NULL")
            batch.create_index("ix_candidate_ranking_runs_shortlist_approved_by_user_id", ["shortlist_approved_by_user_id"])
            approved = sa.text("shortlist_approved_at IS NOT NULL")
            batch.create_index("uq_candidate_ranking_approved_shortlist_job", ["job_id"], unique=True, sqlite_where=approved, postgresql_where=approved)
    if "shortlist_position" not in result_columns:
        with op.batch_alter_table(result_table) as batch:
            batch.add_column(sa.Column("shortlist_position", sa.Integer(), nullable=True))
            batch.create_index("uq_candidate_ranking_shortlist_position", ["run_id", "shortlist_position"], unique=True)


def downgrade():
    # Keep recorded approvals and membership available if application code is rolled back.
    pass
