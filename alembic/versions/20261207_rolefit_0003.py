"""Add append-only human recruiter shortlist decisions."""
import sqlalchemy as sa
from alembic import op

revision = "20261207_rolefit_0003"
down_revision = "20261207_rolefit_0002"
branch_labels = None
depends_on = None


def upgrade():
    table = "rolefit_shortlist_events"
    op.create_table(
        table,
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("candidate_match_id", sa.String(), sa.ForeignKey("rolefit_candidate_matches.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_number", sa.Integer(), nullable=False),
        sa.Column("shortlisted", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("candidate_match_id", "event_number", name="uq_rolefit_shortlist_event_number"),
        sa.CheckConstraint("event_number >= 1", name="ck_rolefit_shortlist_positive_event"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON public.{table} FROM PUBLIC, anon, authenticated")
        op.execute(f"GRANT SELECT, INSERT ON public.{table} TO service_role, placeai_render_runtime")
        op.execute(
            f"CREATE POLICY placeai_backend_runtime ON public.{table} "
            "FOR ALL TO placeai_render_runtime USING (true) WITH CHECK (true)"
        )


def downgrade():
    op.drop_table("rolefit_shortlist_events")
