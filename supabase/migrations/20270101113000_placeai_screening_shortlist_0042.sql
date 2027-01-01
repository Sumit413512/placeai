-- An approval references a completed run and the specific applications reviewed by PlaceAI.
ALTER TABLE public.candidate_ranking_runs
    ADD COLUMN IF NOT EXISTS shortlist_approved_at timestamp without time zone,
    ADD COLUMN IF NOT EXISTS shortlist_approved_by_user_id varchar
        CONSTRAINT fk_candidate_ranking_shortlist_approver REFERENCES public.users(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS ix_candidate_ranking_runs_shortlist_approved_by_user_id
    ON public.candidate_ranking_runs (shortlist_approved_by_user_id);

CREATE UNIQUE INDEX IF NOT EXISTS uq_candidate_ranking_approved_shortlist_job
    ON public.candidate_ranking_runs (job_id) WHERE shortlist_approved_at IS NOT NULL;

ALTER TABLE public.candidate_ranking_results
    ADD COLUMN IF NOT EXISTS shortlist_position integer;

CREATE UNIQUE INDEX IF NOT EXISTS uq_candidate_ranking_shortlist_position
    ON public.candidate_ranking_results (run_id, shortlist_position);
