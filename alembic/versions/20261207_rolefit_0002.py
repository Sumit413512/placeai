"""Record append-only per-role candidate sharing choices."""
import sqlalchemy as sa
from alembic import op

revision = "20261207_rolefit_0002"
down_revision = "20261207_rolefit_0001"
branch_labels = None
depends_on = None


def upgrade():
    table = "rolefit_consent_events"
    op.create_table(
        table,
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("role_revision_id", sa.String(), sa.ForeignKey("rolefit_role_revisions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("student_id", sa.String(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_number", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(12), nullable=False),
        sa.Column("placement_scope", sa.String(160), nullable=False),
        sa.Column("policy_version", sa.String(40), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("role_revision_id", "student_id", "event_number", name="uq_rolefit_consent_event_number"),
        sa.CheckConstraint("event_number >= 1", name="ck_rolefit_consent_positive_event"),
        sa.CheckConstraint(
            "(action = 'grant' AND expires_at IS NOT NULL AND expires_at > created_at) OR "
            "(action = 'withdraw' AND expires_at IS NULL)",
            name="ck_rolefit_consent_event_shape",
        ),
    )
    # Standalone 0001 has never run on any live system; no legacy match rows
    # are authorized to be copied into the consent-bound release.
    with op.batch_alter_table("rolefit_candidate_matches") as batch:
        batch.add_column(sa.Column("consent_event_id", sa.String(), nullable=False))
        batch.create_foreign_key("fk_rolefit_match_consent_event", table, ["consent_event_id"], ["id"], ondelete="CASCADE")
        batch.create_index("ix_rolefit_candidate_matches_consent_event_id", ["consent_event_id"])

    if op.get_bind().dialect.name == "postgresql":
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON public.{table} FROM PUBLIC, anon, authenticated")
        op.execute(f"GRANT SELECT, INSERT ON public.{table} TO service_role, placeai_render_runtime")
        op.execute(
            f"CREATE POLICY placeai_backend_runtime ON public.{table} "
            "FOR ALL TO placeai_render_runtime USING (true) WITH CHECK (true)"
        )


def downgrade():
    with op.batch_alter_table("rolefit_candidate_matches") as batch:
        batch.drop_index("ix_rolefit_candidate_matches_consent_event_id")
        batch.drop_constraint("fk_rolefit_match_consent_event", type_="foreignkey")
        batch.drop_column("consent_event_id")
    op.drop_table("rolefit_consent_events")
