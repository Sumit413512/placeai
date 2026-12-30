-- Privileged Supabase migration for Alembic revision 20261230_0039.
-- App requests use placeai_render_runtime; public API roles receive no table privileges.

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
