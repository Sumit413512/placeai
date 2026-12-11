"""Add private deterministic Virtual Company simulation records."""
import sqlalchemy as sa
from alembic import op

revision = "20261205_0039"
down_revision = "20261205_0038"
branch_labels = None
depends_on = None


TABLES = ("virtual_company_sessions", "virtual_company_actions")


def _protect(table):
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


def upgrade():
    op.create_table(
        "virtual_company_sessions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("scenario_id", sa.String(100), nullable=False),
        sa.Column("scenario_version", sa.String(20), nullable=False),
        sa.Column("role", sa.String(100), nullable=False),
        sa.Column("ticket_id", sa.String(60), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("draft_source", sa.Text()),
        sa.Column("candidate_digest", sa.String(64)),
        sa.Column("tests_passed", sa.Boolean()),
        sa.Column("root_cause_id", sa.String(80)),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime()),
        sa.UniqueConstraint("user_id", "request_id", name="uq_virtual_company_session_request"),
    )
    op.create_index(
        "ix_virtual_company_owner_state",
        "virtual_company_sessions",
        ["user_id", "state", "started_at"],
    )
    op.create_index(
        "ix_virtual_company_owner_scenario",
        "virtual_company_sessions",
        ["user_id", "scenario_id", "started_at"],
    )
    op.create_table(
        "virtual_company_actions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("session_id", sa.String(), sa.ForeignKey("virtual_company_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("request_id", sa.String(36), nullable=False),
        sa.Column("action", sa.String(40), nullable=False),
        sa.Column("from_state", sa.String(24), nullable=False),
        sa.Column("to_state", sa.String(24), nullable=False),
        sa.Column("outcome", sa.String(24), nullable=False),
        sa.Column("payload_digest", sa.String(64), nullable=False),
        sa.Column("result_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("session_id", "request_id", name="uq_virtual_company_action_request"),
    )
    op.create_index(
        "ix_virtual_company_action_session",
        "virtual_company_actions",
        ["session_id", "created_at"],
    )
    if op.get_bind().dialect.name == "postgresql":
        for table in TABLES:
            _protect(table)


def downgrade():
    op.drop_table("virtual_company_actions")
    op.drop_table("virtual_company_sessions")
