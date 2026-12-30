-- Verify both durable processing tables remain private to the server runtime.
-- Run with: supabase test db
BEGIN;
SELECT plan(28);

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

SELECT * FROM finish();
ROLLBACK;
