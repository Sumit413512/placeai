"""Add append-only Builder engineering evidence."""
import sqlalchemy as sa
from alembic import op

revision = "20261206_0043"
down_revision = "20261206_0042"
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

def upgrade():
    op.create_table(
        "builder_lab_engineering_artifacts",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("project_id", sa.String(), sa.ForeignKey("builder_lab_projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("artifact_type", sa.String(30), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("reference_url", sa.Text(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("task_id", sa.String(), sa.ForeignKey("builder_lab_tasks.id", ondelete="SET NULL")),
        sa.Column("requirement_revision_id", sa.String(), sa.ForeignKey("builder_lab_requirement_revisions.id", ondelete="SET NULL")),
        sa.Column("verification_state", sa.String(30), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("project_id", "request_id", name="uq_builder_engineering_artifact_request"),
        sa.CheckConstraint(
            "artifact_type IN ('repository','pull_request','test_run','deployment','security_review','documentation')",
            name="ck_builder_engineering_artifact_type",
        ),
        sa.CheckConstraint("verification_state = 'student_recorded'", name="ck_builder_engineering_artifact_verification"),
    )
    op.create_index(
        "ix_builder_engineering_artifact_project_type",
        "builder_lab_engineering_artifacts",
        ["project_id", "artifact_type", "created_at"],
    )
    if op.get_bind().dialect.name == "postgresql":
        _append_only_runtime("builder_lab_engineering_artifacts")

def downgrade():
    op.drop_table("builder_lab_engineering_artifacts")
