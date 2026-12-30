"""Provision a durable, least-privilege processing queue."""
from alembic import op
import sqlalchemy as sa

revision = "20261230_0039"
down_revision = "20261225_0038"
branch_labels = None
depends_on = None

DDL = """
CREATE TABLE IF NOT EXISTS public.processing_jobs (
    id varchar PRIMARY KEY,
    task_type varchar(80) NOT NULL,
    idempotency_key varchar(200) NOT NULL,
    resource_id varchar(80),
    owner_user_id varchar REFERENCES public.users(id) ON DELETE SET NULL,
    payload_json text NOT NULL DEFAULT '{}',
    state varchar(20) NOT NULL DEFAULT 'queued',
    attempts integer NOT NULL DEFAULT 0,
    max_attempts integer NOT NULL DEFAULT 5,
    available_at timestamp NOT NULL DEFAULT timezone('utc', now()),
    lease_until timestamp,
    lease_token varchar(36),
    error_code varchar(80),
    created_at timestamp NOT NULL DEFAULT timezone('utc', now()),
    started_at timestamp,
    completed_at timestamp,
    updated_at timestamp NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT uq_processing_task_idempotency UNIQUE(task_type, idempotency_key)
);
CREATE INDEX IF NOT EXISTS ix_processing_jobs_queue ON public.processing_jobs(state, available_at, created_at);
CREATE INDEX IF NOT EXISTS ix_processing_jobs_lease ON public.processing_jobs(state, lease_until);
CREATE INDEX IF NOT EXISTS ix_processing_jobs_owner_created ON public.processing_jobs(owner_user_id, created_at);
CREATE TABLE IF NOT EXISTS public.processing_queue_control (
    id integer PRIMARY KEY,
    created_at timestamp NOT NULL DEFAULT timezone('utc', now())
);
INSERT INTO public.processing_queue_control(id) VALUES (1) ON CONFLICT (id) DO NOTHING;
ALTER TABLE public.processing_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.processing_queue_control ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.processing_jobs FROM PUBLIC, anon, authenticated;
REVOKE ALL ON public.processing_queue_control FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.processing_jobs TO service_role, placeai_render_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.processing_queue_control TO service_role, placeai_render_runtime;
DROP POLICY IF EXISTS placeai_processing_jobs_runtime ON public.processing_jobs;
CREATE POLICY placeai_processing_jobs_runtime ON public.processing_jobs
 FOR ALL TO placeai_render_runtime USING (true) WITH CHECK (true);
DROP POLICY IF EXISTS placeai_processing_queue_runtime ON public.processing_queue_control;
CREATE POLICY placeai_processing_queue_runtime ON public.processing_queue_control
 FOR ALL TO placeai_render_runtime USING (true) WITH CHECK (true);
"""


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        from app.models import ProcessingJob, ProcessingQueueControl
        ProcessingJob.__table__.create(bind, checkfirst=True)
        ProcessingQueueControl.__table__.create(bind, checkfirst=True)
        return

    is_runtime = bind.execute(sa.text("SELECT current_user")).scalar() == "placeai_render_runtime"
    if not is_runtime:
        for statement in DDL.split(";"):
            if statement.strip():
                bind.execute(sa.text(statement))

    checks = bind.execute(sa.text("""
        SELECT c.relname,
               c.relrowsecurity,
               has_table_privilege('placeai_render_runtime', c.oid, 'SELECT') AS can_select,
               has_table_privilege('placeai_render_runtime', c.oid, 'INSERT') AS can_insert,
               has_table_privilege('placeai_render_runtime', c.oid, 'UPDATE') AS can_update,
               has_table_privilege('placeai_render_runtime', c.oid, 'DELETE') AS can_delete,
               NOT has_table_privilege('anon', c.oid, 'SELECT,INSERT,UPDATE,DELETE') AS anon_blocked,
               NOT has_table_privilege('authenticated', c.oid, 'SELECT,INSERT,UPDATE,DELETE') AS authenticated_blocked
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public'
          AND c.relname IN ('processing_jobs', 'processing_queue_control')
    """)).mappings().all()

    expected = {
        "processing_jobs": "placeai_processing_jobs_runtime",
        "processing_queue_control": "placeai_processing_queue_runtime",
    }
    by_name = {row["relname"]: row for row in checks}
    for table, policy in expected.items():
        row = by_name.get(table)
        policy_exists = bind.execute(sa.text("""
            SELECT EXISTS (
                SELECT 1 FROM pg_policies
                WHERE schemaname = 'public'
                  AND tablename = :table
                  AND policyname = :policy
                  AND cmd = 'ALL'
                  AND 'placeai_render_runtime' = ANY(roles)
                  AND COALESCE(qual, '') = 'true'
                  AND COALESCE(with_check, '') = 'true'
            )
        """), {"table": table, "policy": policy}).scalar()
        if (
            row is None
            or not row["relrowsecurity"]
            or not all(row[key] for key in (
                "can_select", "can_insert", "can_update", "can_delete",
                "anon_blocked", "authenticated_blocked",
            ))
            or not policy_exists
        ):
            raise RuntimeError(f"PROCESSING_QUEUE_PRIVATE_ACCESS_NOT_PROVISIONED:{table}")


def downgrade():
    # Keep queued job history and operational evidence on application rollback.
    pass
