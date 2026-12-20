"""Add owner-private stateful Virtual Company workplace simulation records."""
import sqlalchemy as sa
from alembic import op

revision = "20261205_0039"
down_revision = "20261205_0038"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "virtual_company_sessions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("scenario_id", sa.String(100), nullable=False),
        sa.Column("scenario_version", sa.String(20), nullable=False),
        sa.Column("state", sa.String(30), nullable=False),
        sa.Column("workspace_source", sa.Text(), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("initial_submission_digest", sa.String(64)),
        sa.Column("final_submission_digest", sa.String(64)),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime()),
        sa.UniqueConstraint("user_id", "request_id", name="uq_virtual_company_session_request"),
        sa.CheckConstraint(
            "state IN ('onboarding','investigating','fixing','review','completed')",
            name="ck_virtual_company_session_state",
        ),
        sa.CheckConstraint("attempt_count >= 0", name="ck_virtual_company_attempt_count"),
    )
    op.create_index(
        "ix_virtual_company_owner_scenario",
        "virtual_company_sessions",
        ["user_id", "scenario_id", "state", "updated_at"],
    )
    op.create_index(
        "uq_virtual_company_active_scenario",
        "virtual_company_sessions",
        ["user_id", "scenario_id"],
        unique=True,
        postgresql_where=sa.text("state <> 'completed'"),
        sqlite_where=sa.text("state <> 'completed'"),
    )

    op.create_table(
        "virtual_company_events",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column(
            "session_id",
            sa.String(),
            sa.ForeignKey("virtual_company_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("event_type", sa.String(40), nullable=False),
        sa.Column("outcome", sa.String(40), nullable=False),
        sa.Column("payload_digest", sa.String(64)),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("session_id", "request_id", name="uq_virtual_company_event_request"),
    )
    op.create_index(
        "ix_virtual_company_event_session",
        "virtual_company_events",
        ["session_id", "created_at"],
    )

    if op.get_bind().dialect.name == "postgresql":
        for table in ("virtual_company_sessions", "virtual_company_events"):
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
    op.drop_table("virtual_company_events")
    op.drop_table("virtual_company_sessions")
