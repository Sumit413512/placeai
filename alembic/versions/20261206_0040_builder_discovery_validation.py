"""Add private Builder Lab discovery revisions and revision-linked validation evidence."""
import sqlalchemy as sa
from alembic import op

revision = "20261206_0040"
down_revision = "20261205_0039"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "builder_lab_discovery_revisions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(),
            sa.ForeignKey("builder_lab_projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("customer_segment", sa.String(240), nullable=False),
        sa.Column("current_alternative", sa.Text(), nullable=False),
        sa.Column("riskiest_assumption", sa.Text(), nullable=False),
        sa.Column("success_signal", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("project_id", "request_id", name="uq_builder_discovery_request"),
    )
    op.create_index(
        "ix_builder_discovery_project",
        "builder_lab_discovery_revisions",
        ["project_id", "created_at"],
    )

    op.create_table(
        "builder_lab_validation_records",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(),
            sa.ForeignKey("builder_lab_projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "discovery_revision_id",
            sa.String(),
            sa.ForeignKey("builder_lab_discovery_revisions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("method", sa.String(30), nullable=False),
        sa.Column("participant_type", sa.String(30), nullable=False),
        sa.Column("observed_on", sa.Date(), nullable=False),
        sa.Column("finding", sa.Text(), nullable=False),
        sa.Column("outcome", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("project_id", "request_id", name="uq_builder_validation_request"),
        sa.CheckConstraint(
            "method IN ('interview','observation','survey','usability_test')",
            name="ck_builder_validation_method",
        ),
        sa.CheckConstraint(
            "participant_type IN ('student','faculty','professional','business_owner','other')",
            name="ck_builder_validation_participant_type",
        ),
        sa.CheckConstraint(
            "outcome IN ('supports','mixed','challenges')",
            name="ck_builder_validation_outcome",
        ),
    )
    op.create_index(
        "ix_builder_validation_project_revision",
        "builder_lab_validation_records",
        ["project_id", "discovery_revision_id", "observed_on", "created_at"],
    )

    if op.get_bind().dialect.name == "postgresql":
        for table in ("builder_lab_discovery_revisions", "builder_lab_validation_records"):
            op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
            op.execute(f"REVOKE ALL ON public.{table} FROM PUBLIC, anon, authenticated")
            op.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON public.{table} "
                "TO service_role, placeai_render_runtime"
            )
            op.execute(
                f"CREATE POLICY placeai_backend_runtime ON public.{table} "
                "FOR ALL TO placeai_render_runtime USING (true) WITH CHECK (true)"
            )


def downgrade():
    op.drop_table("builder_lab_validation_records")
    op.drop_table("builder_lab_discovery_revisions")
