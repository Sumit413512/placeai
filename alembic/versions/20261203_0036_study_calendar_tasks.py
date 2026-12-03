"""Add private dated study tasks and bounded activity detail."""

import sqlalchemy as sa
from alembic import op

revision = "20261203_0036"
down_revision = "20261129_0035"
branch_labels = None
depends_on = None


def _protect(table):
    op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"REVOKE ALL ON public.{table} FROM PUBLIC, anon, authenticated")
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON public.{table} TO service_role, placeai_render_runtime")
    op.execute(f"CREATE POLICY placeai_backend_runtime ON public.{table} "
               "FOR ALL TO placeai_render_runtime USING (true) WITH CHECK (true)")


def upgrade():
    op.create_table(
        "study_tasks",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("completed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_study_task_owner_day", "study_tasks", ["user_id", "day", "created_at"])
    op.create_table(
        "study_activity_events",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(), nullable=False),
        sa.Column("kind", sa.String(24), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("detail", sa.String(240), nullable=False, server_default=""),
        sa.Column("resource_id", sa.String(100)),
        sa.Column("active_seconds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("event_id", sa.String(64), nullable=False),
        sa.UniqueConstraint("user_id", "event_id", name="uq_study_activity_event"),
    )
    op.create_index("ix_study_event_owner_day", "study_activity_events", ["user_id", "day", "occurred_at"])
    if op.get_bind().dialect.name == "postgresql":
        _protect("study_tasks")
        _protect("study_activity_events")


def downgrade():
    op.drop_table("study_activity_events")
    op.drop_table("study_tasks")
