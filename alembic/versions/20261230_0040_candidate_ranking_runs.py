"""Create private, versioned AI candidate ranking runs and validated results."""
from alembic import op
import sqlalchemy as sa

revision = "20261230_0040"
down_revision = "20261230_0039"
branch_labels = None
depends_on = None

DDL = """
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
"""


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        from app.models import CandidateRankingResult, CandidateRankingRun
        CandidateRankingRun.__table__.create(bind, checkfirst=True)
        CandidateRankingResult.__table__.create(bind, checkfirst=True)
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
        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public'
          AND c.relname IN ('candidate_ranking_runs', 'candidate_ranking_results')
    """)).mappings().all()
    expected = {
        "candidate_ranking_runs": "placeai_candidate_ranking_runs_runtime",
        "candidate_ranking_results": "placeai_candidate_ranking_results_runtime",
    }
    by_name = {row["relname"]: row for row in checks}
    for table, policy in expected.items():
        row = by_name.get(table)
        policy_exists = bind.execute(sa.text("""
            SELECT EXISTS (
                SELECT 1 FROM pg_policies
                WHERE schemaname = 'public' AND tablename = :table
                  AND policyname = :policy AND cmd = 'ALL'
                  AND 'placeai_render_runtime' = ANY(roles)
                  AND COALESCE(qual, '') = 'true'
                  AND COALESCE(with_check, '') = 'true'
            )
        """), {"table": table, "policy": policy}).scalar()
        if (
            row is None or not row["relrowsecurity"]
            or not all(row[key] for key in (
                "can_select", "can_insert", "can_update", "can_delete",
                "anon_blocked", "authenticated_blocked",
            ))
            or not policy_exists
        ):
            raise RuntimeError(f"CANDIDATE_RANKING_PRIVATE_ACCESS_NOT_PROVISIONED:{table}")


def downgrade():
    # Preserve ranking evidence and completed run history on rollback.
    pass
