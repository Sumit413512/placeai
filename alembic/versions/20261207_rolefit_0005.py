"""Bound deletion of RoleFit snapshots after sharing ends."""
from alembic import op

revision = "20261207_rolefit_0005"
down_revision = "20261207_rolefit_0004"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_bind().dialect.name == "sqlite":
        return  # The hosted retention runner only supports PostgreSQL.
    op.execute("""
        CREATE FUNCTION public.placeai_rolefit_purge_ended_shares(dry_run boolean)
        RETURNS integer
        LANGUAGE sql VOLATILE SECURITY DEFINER SET search_path = pg_catalog, pg_temp
        AS $rolefit$
        WITH ended AS MATERIALIZED (
            SELECT m.id
            FROM public.rolefit_candidate_matches m
            JOIN public.rolefit_consent_events c ON c.id = m.consent_event_id
            WHERE (
                c.expires_at <= timezone('UTC', CURRENT_TIMESTAMP)
                OR EXISTS (
                    SELECT 1 FROM public.rolefit_consent_invalidations i
                    WHERE i.consent_event_id = c.id
                )
                OR EXISTS (
                    SELECT 1 FROM public.rolefit_consent_events newer
                    WHERE newer.role_revision_id = c.role_revision_id
                      AND newer.student_id = c.student_id
                      AND newer.event_number > c.event_number
                )
            )
            ORDER BY m.created_at, m.id
            LIMIT 250
            FOR UPDATE OF m SKIP LOCKED
        ), deleted AS (
            DELETE FROM public.rolefit_candidate_matches m
            USING ended
            WHERE m.id = ended.id AND dry_run IS FALSE
            RETURNING 1
        )
        SELECT CASE WHEN dry_run IS TRUE THEN (SELECT count(*) FROM ended)
                    ELSE (SELECT count(*) FROM deleted) END::integer
        $rolefit$;
    """)
    op.execute("REVOKE ALL ON FUNCTION public.placeai_rolefit_purge_ended_shares(boolean) FROM PUBLIC, anon, authenticated")
    op.execute("GRANT EXECUTE ON FUNCTION public.placeai_rolefit_purge_ended_shares(boolean) TO placeai_render_runtime")


def downgrade():
    if op.get_bind().dialect.name != "sqlite":
        op.execute("DROP FUNCTION public.placeai_rolefit_purge_ended_shares(boolean)")
