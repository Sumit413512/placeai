"""Add Builder requirements, architecture decisions and task traceability."""
import sqlalchemy as sa
from alembic import op

revision = "20261206_0042"
down_revision = "20261206_0041"
branch_labels = None
depends_on = None


def _append_only_runtime(table):
    op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"REVOKE ALL ON public.{table} FROM PUBLIC, anon, authenticated")
    op.execute(
        f"GRANT SELECT, INSERT ON public.{table} "
        "TO service_role, placeai_render_runtime"
    )
    op.execute(
        f"CREATE POLICY placeai_backend_runtime ON public.{table} "
        "FOR ALL TO placeai_render_runtime USING (true) WITH CHECK (true)"
    )


def upgrade():
    op.create_table(
        "builder_lab_requirement_revisions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(),
            sa.ForeignKey("builder_lab_projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "mvp_brief_revision_id",
            sa.String(),
            sa.ForeignKey("builder_lab_mvp_brief_revisions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("requirement_key", sa.String(32), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("source_must_have", sa.Text(), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("acceptance_criteria_json", sa.Text(), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("project_id", "request_id", name="uq_builder_requirement_request"),
        sa.CheckConstraint(
            "priority IN ('must','should','could')",
            name="ck_builder_requirement_priority",
        ),
    )
    op.create_index(
        "ix_builder_requirement_project_brief_key",
        "builder_lab_requirement_revisions",
        ["project_id", "mvp_brief_revision_id", "requirement_key", "created_at"],
    )

    op.create_table(
        "builder_lab_architecture_decision_revisions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(),
            sa.ForeignKey("builder_lab_projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "mvp_brief_revision_id",
            sa.String(),
            sa.ForeignKey("builder_lab_mvp_brief_revisions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("decision_key", sa.String(32), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("decision_type", sa.String(20), nullable=False),
        sa.Column("decision", sa.Text(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("alternatives_json", sa.Text(), nullable=False),
        sa.Column("risks_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("project_id", "request_id", name="uq_builder_architecture_request"),
        sa.CheckConstraint(
            "decision_type IN ('architecture','data','api','security')",
            name="ck_builder_architecture_type",
        ),
    )
    op.create_index(
        "ix_builder_architecture_project_brief_key",
        "builder_lab_architecture_decision_revisions",
        ["project_id", "mvp_brief_revision_id", "decision_key", "created_at"],
    )

    op.create_table(
        "builder_lab_architecture_decision_requirements",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column(
            "decision_revision_id",
            sa.String(),
            sa.ForeignKey("builder_lab_architecture_decision_revisions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "requirement_revision_id",
            sa.String(),
            sa.ForeignKey("builder_lab_requirement_revisions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "decision_revision_id",
            "requirement_revision_id",
            name="uq_builder_architecture_requirement_pair",
        ),
    )
    op.create_index(
        "ix_builder_architecture_requirement_decision",
        "builder_lab_architecture_decision_requirements",
        ["decision_revision_id", "requirement_revision_id"],
    )

    op.add_column(
        "builder_lab_tasks",
        sa.Column(
            "requirement_revision_id",
            sa.String(),
            sa.ForeignKey("builder_lab_requirement_revisions.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_builder_task_requirement_revision",
        "builder_lab_tasks",
        ["requirement_revision_id"],
    )

    if op.get_bind().dialect.name == "postgresql":
        for table in (
            "builder_lab_requirement_revisions",
            "builder_lab_architecture_decision_revisions",
            "builder_lab_architecture_decision_requirements",
        ):
            _append_only_runtime(table)


def downgrade():
    op.drop_index("ix_builder_task_requirement_revision", table_name="builder_lab_tasks")
    op.drop_column("builder_lab_tasks", "requirement_revision_id")
    op.drop_table("builder_lab_architecture_decision_requirements")
    op.drop_table("builder_lab_architecture_decision_revisions")
    op.drop_table("builder_lab_requirement_revisions")
