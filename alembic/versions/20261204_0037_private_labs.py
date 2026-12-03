"""Add private practice evidence and owner-only Builder Lab records."""
import sqlalchemy as sa
from alembic import op

revision = "20261204_0037"
down_revision = "20261203_0036"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("coding_lab_evidence",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("lesson_id", sa.String(80), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("correct", sa.Boolean(), nullable=False),
        sa.Column("payload_digest", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("user_id", "request_id", name="uq_lab_evidence_request"))
    op.create_index("ix_lab_evidence_owner_lesson", "coding_lab_evidence", ["user_id", "lesson_id", "created_at"])
    op.create_table("builder_lab_projects",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("owner_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("problem", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("owner_id", "request_id", name="uq_builder_project_request"))
    op.create_index("ix_builder_project_owner", "builder_lab_projects", ["owner_id", "created_at"])
    op.create_table("builder_lab_tasks",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("project_id", sa.String(), sa.ForeignKey("builder_lab_projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("concept_id", sa.String(80)),
        sa.Column("completed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("project_id", "request_id", name="uq_builder_task_request"))
    op.create_index("ix_builder_task_project", "builder_lab_tasks", ["project_id", "created_at"])
    if op.get_bind().dialect.name == "postgresql":
        for table in ("coding_lab_evidence", "builder_lab_projects", "builder_lab_tasks"):
            op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
            op.execute(f"REVOKE ALL ON public.{table} FROM PUBLIC, anon, authenticated")
            op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON public.{table} TO service_role, placeai_render_runtime")
            op.execute(f"CREATE POLICY placeai_backend_runtime ON public.{table} FOR ALL TO placeai_render_runtime USING (true) WITH CHECK (true)")


def downgrade():
    op.drop_table("builder_lab_tasks")
    op.drop_table("builder_lab_projects")
    op.drop_table("coding_lab_evidence")
