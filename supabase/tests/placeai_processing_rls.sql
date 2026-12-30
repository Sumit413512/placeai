-- Verify queue and candidate-ranking tables remain private to the server runtime.
-- Requires pgTAP in the target database; run in SQL Editor or psql. The transaction rolls back.
BEGIN;
SELECT plan(56);

-- processing_jobs: RLS and the service runtime grant/policy.
SELECT ok(
  (SELECT relrowsecurity FROM pg_class WHERE oid = 'public.processing_jobs'::regclass),
  'processing_jobs has row-level security enabled'
);
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.processing_jobs', 'SELECT'), 'runtime can select processing_jobs');
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.processing_jobs', 'INSERT'), 'runtime can insert processing_jobs');
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.processing_jobs', 'UPDATE'), 'runtime can update processing_jobs');
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.processing_jobs', 'DELETE'), 'runtime can delete processing_jobs');
SELECT ok(NOT has_table_privilege('anon', 'public.processing_jobs', 'SELECT'), 'anon cannot select processing_jobs');
SELECT ok(NOT has_table_privilege('anon', 'public.processing_jobs', 'INSERT'), 'anon cannot insert processing_jobs');
SELECT ok(NOT has_table_privilege('anon', 'public.processing_jobs', 'UPDATE'), 'anon cannot update processing_jobs');
SELECT ok(NOT has_table_privilege('anon', 'public.processing_jobs', 'DELETE'), 'anon cannot delete processing_jobs');
SELECT ok(NOT has_table_privilege('authenticated', 'public.processing_jobs', 'SELECT'), 'authenticated cannot select processing_jobs');
SELECT ok(NOT has_table_privilege('authenticated', 'public.processing_jobs', 'INSERT'), 'authenticated cannot insert processing_jobs');
SELECT ok(NOT has_table_privilege('authenticated', 'public.processing_jobs', 'UPDATE'), 'authenticated cannot update processing_jobs');
SELECT ok(NOT has_table_privilege('authenticated', 'public.processing_jobs', 'DELETE'), 'authenticated cannot delete processing_jobs');
SELECT ok(
  EXISTS (
    SELECT 1 FROM pg_policies
    WHERE schemaname = 'public'
      AND tablename = 'processing_jobs'
      AND policyname = 'placeai_processing_jobs_runtime'
      AND cmd = 'ALL'
      AND 'placeai_render_runtime' = ANY(roles)
      AND COALESCE(qual, '') = 'true'
      AND COALESCE(with_check, '') = 'true'
  ),
  'processing_jobs has the restricted runtime policy'
);

-- processing_queue_control: RLS and the service runtime grant/policy.
SELECT ok(
  (SELECT relrowsecurity FROM pg_class WHERE oid = 'public.processing_queue_control'::regclass),
  'processing_queue_control has row-level security enabled'
);
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.processing_queue_control', 'SELECT'), 'runtime can select processing_queue_control');
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.processing_queue_control', 'INSERT'), 'runtime can insert processing_queue_control');
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.processing_queue_control', 'UPDATE'), 'runtime can update processing_queue_control');
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.processing_queue_control', 'DELETE'), 'runtime can delete processing_queue_control');
SELECT ok(NOT has_table_privilege('anon', 'public.processing_queue_control', 'SELECT'), 'anon cannot select processing_queue_control');
SELECT ok(NOT has_table_privilege('anon', 'public.processing_queue_control', 'INSERT'), 'anon cannot insert processing_queue_control');
SELECT ok(NOT has_table_privilege('anon', 'public.processing_queue_control', 'UPDATE'), 'anon cannot update processing_queue_control');
SELECT ok(NOT has_table_privilege('anon', 'public.processing_queue_control', 'DELETE'), 'anon cannot delete processing_queue_control');
SELECT ok(NOT has_table_privilege('authenticated', 'public.processing_queue_control', 'SELECT'), 'authenticated cannot select processing_queue_control');
SELECT ok(NOT has_table_privilege('authenticated', 'public.processing_queue_control', 'INSERT'), 'authenticated cannot insert processing_queue_control');
SELECT ok(NOT has_table_privilege('authenticated', 'public.processing_queue_control', 'UPDATE'), 'authenticated cannot update processing_queue_control');
SELECT ok(NOT has_table_privilege('authenticated', 'public.processing_queue_control', 'DELETE'), 'authenticated cannot delete processing_queue_control');
SELECT ok(
  EXISTS (
    SELECT 1 FROM pg_policies
    WHERE schemaname = 'public'
      AND tablename = 'processing_queue_control'
      AND policyname = 'placeai_processing_queue_runtime'
      AND cmd = 'ALL'
      AND 'placeai_render_runtime' = ANY(roles)
      AND COALESCE(qual, '') = 'true'
      AND COALESCE(with_check, '') = 'true'
  ),
  'processing_queue_control has the restricted runtime policy'
);

-- candidate_ranking_runs: recruiter ranking snapshots remain server-private.
SELECT ok(
  (SELECT relrowsecurity FROM pg_class WHERE oid = 'public.candidate_ranking_runs'::regclass),
  'candidate_ranking_runs has row-level security enabled'
);
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.candidate_ranking_runs', 'SELECT'), 'runtime can select candidate_ranking_runs');
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.candidate_ranking_runs', 'INSERT'), 'runtime can insert candidate_ranking_runs');
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.candidate_ranking_runs', 'UPDATE'), 'runtime can update candidate_ranking_runs');
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.candidate_ranking_runs', 'DELETE'), 'runtime can delete candidate_ranking_runs');
SELECT ok(NOT has_table_privilege('anon', 'public.candidate_ranking_runs', 'SELECT'), 'anon cannot select candidate_ranking_runs');
SELECT ok(NOT has_table_privilege('anon', 'public.candidate_ranking_runs', 'INSERT'), 'anon cannot insert candidate_ranking_runs');
SELECT ok(NOT has_table_privilege('anon', 'public.candidate_ranking_runs', 'UPDATE'), 'anon cannot update candidate_ranking_runs');
SELECT ok(NOT has_table_privilege('anon', 'public.candidate_ranking_runs', 'DELETE'), 'anon cannot delete candidate_ranking_runs');
SELECT ok(NOT has_table_privilege('authenticated', 'public.candidate_ranking_runs', 'SELECT'), 'authenticated cannot select candidate_ranking_runs');
SELECT ok(NOT has_table_privilege('authenticated', 'public.candidate_ranking_runs', 'INSERT'), 'authenticated cannot insert candidate_ranking_runs');
SELECT ok(NOT has_table_privilege('authenticated', 'public.candidate_ranking_runs', 'UPDATE'), 'authenticated cannot update candidate_ranking_runs');
SELECT ok(NOT has_table_privilege('authenticated', 'public.candidate_ranking_runs', 'DELETE'), 'authenticated cannot delete candidate_ranking_runs');
SELECT ok(
  EXISTS (
    SELECT 1 FROM pg_policies
    WHERE schemaname = 'public'
      AND tablename = 'candidate_ranking_runs'
      AND policyname = 'placeai_candidate_ranking_runs_runtime'
      AND cmd = 'ALL'
      AND 'placeai_render_runtime' = ANY(roles)
      AND COALESCE(qual, '') = 'true'
      AND COALESCE(with_check, '') = 'true'
  ),
  'candidate_ranking_runs has the restricted runtime policy'
);

-- candidate_ranking_results: scored applicant details remain server-private.
SELECT ok(
  (SELECT relrowsecurity FROM pg_class WHERE oid = 'public.candidate_ranking_results'::regclass),
  'candidate_ranking_results has row-level security enabled'
);
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.candidate_ranking_results', 'SELECT'), 'runtime can select candidate_ranking_results');
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.candidate_ranking_results', 'INSERT'), 'runtime can insert candidate_ranking_results');
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.candidate_ranking_results', 'UPDATE'), 'runtime can update candidate_ranking_results');
SELECT ok(has_table_privilege('placeai_render_runtime', 'public.candidate_ranking_results', 'DELETE'), 'runtime can delete candidate_ranking_results');
SELECT ok(NOT has_table_privilege('anon', 'public.candidate_ranking_results', 'SELECT'), 'anon cannot select candidate_ranking_results');
SELECT ok(NOT has_table_privilege('anon', 'public.candidate_ranking_results', 'INSERT'), 'anon cannot insert candidate_ranking_results');
SELECT ok(NOT has_table_privilege('anon', 'public.candidate_ranking_results', 'UPDATE'), 'anon cannot update candidate_ranking_results');
SELECT ok(NOT has_table_privilege('anon', 'public.candidate_ranking_results', 'DELETE'), 'anon cannot delete candidate_ranking_results');
SELECT ok(NOT has_table_privilege('authenticated', 'public.candidate_ranking_results', 'SELECT'), 'authenticated cannot select candidate_ranking_results');
SELECT ok(NOT has_table_privilege('authenticated', 'public.candidate_ranking_results', 'INSERT'), 'authenticated cannot insert candidate_ranking_results');
SELECT ok(NOT has_table_privilege('authenticated', 'public.candidate_ranking_results', 'UPDATE'), 'authenticated cannot update candidate_ranking_results');
SELECT ok(NOT has_table_privilege('authenticated', 'public.candidate_ranking_results', 'DELETE'), 'authenticated cannot delete candidate_ranking_results');
SELECT ok(
  EXISTS (
    SELECT 1 FROM pg_policies
    WHERE schemaname = 'public'
      AND tablename = 'candidate_ranking_results'
      AND policyname = 'placeai_candidate_ranking_results_runtime'
      AND cmd = 'ALL'
      AND 'placeai_render_runtime' = ANY(roles)
      AND COALESCE(qual, '') = 'true'
      AND COALESCE(with_check, '') = 'true'
  ),
  'candidate_ranking_results has the restricted runtime policy'
);

SELECT * FROM finish();
ROLLBACK;
