-- Verify queue and candidate-ranking tables remain private to the server runtime.
-- Run after migrations through Supabase SQL Editor or psql. This block creates no objects.
DO $placeai_private_access$
DECLARE
    target RECORD;
    relation_oid REGCLASS;
    privilege_name TEXT;
    failures TEXT[] := ARRAY[]::TEXT[];
BEGIN
    FOR target IN
        SELECT * FROM (VALUES
            ('processing_jobs', 'placeai_processing_jobs_runtime'),
            ('processing_queue_control', 'placeai_processing_queue_runtime'),
            ('candidate_ranking_runs', 'placeai_candidate_ranking_runs_runtime'),
            ('candidate_ranking_results', 'placeai_candidate_ranking_results_runtime')
        ) AS expected(table_name, policy_name)
    LOOP
        relation_oid := to_regclass(format('public.%I', target.table_name));
        IF relation_oid IS NULL THEN
            failures := array_append(failures, target.table_name || ': table is missing');
            CONTINUE;
        END IF;

        IF NOT (SELECT relrowsecurity FROM pg_class WHERE oid = relation_oid) THEN
            failures := array_append(failures, target.table_name || ': RLS is disabled');
        END IF;

        FOREACH privilege_name IN ARRAY ARRAY['SELECT', 'INSERT', 'UPDATE', 'DELETE']
        LOOP
            IF NOT has_table_privilege('placeai_render_runtime', relation_oid, privilege_name) THEN
                failures := array_append(failures, target.table_name || ': runtime lacks ' || privilege_name);
            END IF;
            IF NOT has_table_privilege('service_role', relation_oid, privilege_name) THEN
                failures := array_append(failures, target.table_name || ': service_role lacks ' || privilege_name);
            END IF;
            IF has_table_privilege('anon', relation_oid, privilege_name) THEN
                failures := array_append(failures, target.table_name || ': anon has ' || privilege_name);
            END IF;
            IF has_table_privilege('authenticated', relation_oid, privilege_name) THEN
                failures := array_append(failures, target.table_name || ': authenticated has ' || privilege_name);
            END IF;
        END LOOP;

        IF EXISTS (
            SELECT 1
            FROM information_schema.table_privileges
            WHERE table_schema = 'public'
              AND table_name = target.table_name
              AND grantee = 'PUBLIC'
        ) THEN
            failures := array_append(failures, target.table_name || ': PUBLIC has a table grant');
        END IF;

        IF NOT EXISTS (
            SELECT 1
            FROM pg_policies
            WHERE schemaname = 'public'
              AND tablename = target.table_name
              AND policyname = target.policy_name
              AND cmd = 'ALL'
              AND 'placeai_render_runtime' = ANY(roles)
              AND COALESCE(qual, '') = 'true'
              AND COALESCE(with_check, '') = 'true'
        ) THEN
            failures := array_append(failures, target.table_name || ': restricted runtime policy is missing or altered');
        END IF;
    END LOOP;

    IF cardinality(failures) > 0 THEN
        RAISE EXCEPTION 'PlaceAI private-table access contract failed: %', array_to_string(failures, '; ');
    END IF;

    RAISE NOTICE 'PlaceAI private-table access contract passed for all four tables.';
END
$placeai_private_access$;
