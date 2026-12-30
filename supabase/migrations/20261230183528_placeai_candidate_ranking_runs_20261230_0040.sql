-- Privileged Supabase migration for Alembic revision 20261230_0040.
-- Candidate ranking snapshots/results are private backend state.

CREATE TABLE IF NOT EXISTS public.candidate_ranking_runs (
    id varchar PRIMARY KEY,
    job_id varchar NOT NULL REFERENCES public.jobs(id) ON DELETE CASCADE,
    recruiter_id varchar NOT NULL REFERENCES public.recruiter_profiles(id) ON DELETE CASCADE,
    requested_by_user_id varchar REFERENCES public.users(id) ON DELETE SET NULL,
    processing_job_id varchar REFERENCES public.processing_jobs(id) ON DELETE SET NULL,
    applicant_snapshot_json text NOT NULL,
    status varchar(20) NOT NULL DEFAULT 'queued',
    total_applicants integer NOT NULL DEFAULT 0,
    processed_applicants integer NOT NULL DEFAULT 0,
    scored_applicants integer NOT NULL DEFAULT 0,
    next_offset integer NOT NULL DEFAULT 0,
    batch_size integer NOT NULL DEFAULT 100,
    prompt_version varchar(40) NOT NULL DEFAULT 'candidate-ranking-v1',
    provider_name varchar(40),
    model_name varchar(120),
    error_code varchar(80),
    created_at timestamp NOT NULL DEFAULT timezone('utc', now()),
    started_at timestamp,
    completed_at timestamp,
    updated_at timestamp NOT NULL DEFAULT timezone('utc', now())
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_candidate_ranking_active_job ON public.candidate_ranking_runs(job_id)
    WHERE status IN ('queued', 'running', 'retrying');
CREATE INDEX IF NOT EXISTS ix_candidate_ranking_recruiter_created ON public.candidate_ranking_runs(recruiter_id, created_at);
CREATE INDEX IF NOT EXISTS ix_candidate_ranking_processing_job ON public.candidate_ranking_runs(processing_job_id);

CREATE TABLE IF NOT EXISTS public.candidate_ranking_results (
    id varchar PRIMARY KEY,
    run_id varchar NOT NULL REFERENCES public.candidate_ranking_runs(id) ON DELETE CASCADE,
    application_id varchar NOT NULL REFERENCES public.applications(id) ON DELETE CASCADE,
    snapshot_position integer NOT NULL,
    score double precision NOT NULL,
    reasoning text NOT NULL,
    created_at timestamp NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT uq_candidate_ranking_result_application UNIQUE(run_id, application_id),
    CONSTRAINT uq_candidate_ranking_result_position UNIQUE(run_id, snapshot_position)
);
CREATE INDEX IF NOT EXISTS ix_candidate_ranking_results_run ON public.candidate_ranking_results(run_id, snapshot_position);

ALTER TABLE public.candidate_ranking_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.candidate_ranking_results ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.candidate_ranking_runs FROM PUBLIC, anon, authenticated;
REVOKE ALL ON public.candidate_ranking_results FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.candidate_ranking_runs TO service_role, placeai_render_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.candidate_ranking_results TO service_role, placeai_render_runtime;

DROP POLICY IF EXISTS placeai_candidate_ranking_runs_runtime ON public.candidate_ranking_runs;
CREATE POLICY placeai_candidate_ranking_runs_runtime ON public.candidate_ranking_runs
    FOR ALL TO placeai_render_runtime USING (true) WITH CHECK (true);
DROP POLICY IF EXISTS placeai_candidate_ranking_results_runtime ON public.candidate_ranking_results;
CREATE POLICY placeai_candidate_ranking_results_runtime ON public.candidate_ranking_results
    FOR ALL TO placeai_render_runtime USING (true) WITH CHECK (true);
