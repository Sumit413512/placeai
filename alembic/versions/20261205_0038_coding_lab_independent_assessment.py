"""Add versioned owner-scoped Coding Lab independent assessment attempts."""
import sqlalchemy as sa
from alembic import op

revision = "20261205_0038"
down_revision = "20261204_0037"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "coding_lab_assessment_attempts",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("concept_id", sa.String(80), nullable=False),
        sa.Column("assessment_id", sa.String(100), nullable=False),
        sa.Column("assessment_version", sa.String(20), nullable=False),
        sa.Column("evaluator_version", sa.String(40), nullable=False),
        sa.Column("variant_id", sa.String(60), nullable=False),
        sa.Column("state", sa.String(20), nullable=False),
        sa.Column("passed", sa.Boolean()),
        sa.Column("submission_digest", sa.String(64)),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("submitted_at", sa.DateTime()),
        sa.UniqueConstraint("user_id", "request_id", name="uq_lab_assessment_request"),
    )
    op.create_index(
        "ix_lab_assessment_owner_concept",
        "coding_lab_assessment_attempts",
        ["user_id", "concept_id", "started_at"],
    )
    op.create_index(
        "ix_lab_assessment_owner_state",
        "coding_lab_assessment_attempts",
        ["user_id", "state", "started_at"],
    )
    if op.get_bind().dialect.name == "postgresql":
        table = "coding_lab_assessment_attempts"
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
    op.drop_table("coding_lab_assessment_attempts")
