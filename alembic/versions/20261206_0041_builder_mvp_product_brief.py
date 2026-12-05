"""Add revision-linked Builder Lab MVP product briefs."""
import sqlalchemy as sa
from alembic import op

revision = "20261206_0041"
down_revision = "20261206_0040"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "builder_lab_mvp_brief_revisions",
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
        sa.Column("user_outcome", sa.Text(), nullable=False),
        sa.Column("value_proposition", sa.Text(), nullable=False),
        sa.Column("must_have_json", sa.Text(), nullable=False),
        sa.Column("non_goals_json", sa.Text(), nullable=False),
        sa.Column("success_measure", sa.Text(), nullable=False),
        sa.Column("constraints_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("project_id", "request_id", name="uq_builder_mvp_brief_request"),
    )
    op.create_index(
        "ix_builder_mvp_brief_project_discovery",
        "builder_lab_mvp_brief_revisions",
        ["project_id", "discovery_revision_id", "created_at"],
    )

    if op.get_bind().dialect.name == "postgresql":
        table = "builder_lab_mvp_brief_revisions"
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


def downgrade():
    op.drop_table("builder_lab_mvp_brief_revisions")
