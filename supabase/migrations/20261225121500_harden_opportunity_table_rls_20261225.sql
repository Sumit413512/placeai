-- Apply through Supabase's privileged migration connection.
-- Application requests continue to use the least-privilege placeai_render_runtime role.

ALTER TABLE public.opportunity_sources ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.opportunity_sources FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.opportunity_sources
    TO service_role, placeai_render_runtime;
DROP POLICY IF EXISTS placeai_backend_runtime ON public.opportunity_sources;
CREATE POLICY placeai_backend_runtime ON public.opportunity_sources
    FOR ALL TO placeai_render_runtime
    USING (true)
    WITH CHECK (true);

ALTER TABLE public.verified_opportunities ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.verified_opportunities FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.verified_opportunities
    TO service_role, placeai_render_runtime;
DROP POLICY IF EXISTS placeai_backend_runtime ON public.verified_opportunities;
CREATE POLICY placeai_backend_runtime ON public.verified_opportunities
    FOR ALL TO placeai_render_runtime
    USING (true)
    WITH CHECK (true);

ALTER TABLE public.opportunity_publications ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.opportunity_publications FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.opportunity_publications
    TO service_role, placeai_render_runtime;
DROP POLICY IF EXISTS placeai_backend_runtime ON public.opportunity_publications;
CREATE POLICY placeai_backend_runtime ON public.opportunity_publications
    FOR ALL TO placeai_render_runtime
    USING (true)
    WITH CHECK (true);

ALTER TABLE public.opportunity_reports ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.opportunity_reports FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.opportunity_reports
    TO service_role, placeai_render_runtime;
DROP POLICY IF EXISTS placeai_backend_runtime ON public.opportunity_reports;
CREATE POLICY placeai_backend_runtime ON public.opportunity_reports
    FOR ALL TO placeai_render_runtime
    USING (true)
    WITH CHECK (true);

-- The staging table stays private and is deliberately not granted to app roles.
ALTER TABLE private.media_replacement_stage ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE private.media_replacement_stage FROM PUBLIC, anon, authenticated;
