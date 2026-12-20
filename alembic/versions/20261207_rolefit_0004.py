"""Prevent old RoleFit data from reviving after eligibility changes."""
import sqlalchemy as sa
from alembic import op

revision = "20261207_rolefit_0004"
down_revision = "20261207_rolefit_0003"
branch_labels = None
depends_on = None

# These triggers only write grant IDs, not profile fields, scores or reasons.
_TRIGGERS = (
    ("rolefit_profile_access_changed", "student_profiles", "UPDATE OF placement_opt_in, is_verified, organization_id",
     "(OLD.placement_opt_in AND NOT NEW.placement_opt_in) OR (OLD.is_verified AND NOT NEW.is_verified) OR OLD.organization_id IS NOT NEW.organization_id",
     "SELECT c.id FROM rolefit_consent_events c WHERE c.student_id = OLD.id AND c.action = 'grant'"),
    ("rolefit_application_withdrawn", "applications", "UPDATE OF status, student_id, job_id",
     "(NEW.status = 'withdrawn' AND OLD.status IS NOT NEW.status) OR OLD.student_id IS NOT NEW.student_id OR OLD.job_id IS NOT NEW.job_id",
     "SELECT c.id FROM rolefit_consent_events c JOIN rolefit_role_revisions r ON r.id = c.role_revision_id WHERE c.student_id = OLD.student_id AND r.job_id = OLD.job_id AND c.action = 'grant'"),
    ("rolefit_application_removed", "applications", "DELETE", "",
     "SELECT c.id FROM rolefit_consent_events c JOIN rolefit_role_revisions r ON r.id = c.role_revision_id WHERE c.student_id = OLD.student_id AND r.job_id = OLD.job_id AND c.action = 'grant'"),
    ("rolefit_student_account_disabled", "users", "UPDATE OF is_active",
     "OLD.is_active AND NOT NEW.is_active",
     "SELECT c.id FROM rolefit_consent_events c JOIN student_profiles s ON s.id = c.student_id WHERE s.user_id = OLD.id AND c.action = 'grant'"),
)


def _install_sqlite(conn):
    for name, table, event, predicate, select in _TRIGGERS:
        when = f"WHEN ({predicate})" if predicate else ""
        conn.exec_driver_sql(
            f"CREATE TRIGGER {name} AFTER {event} ON {table} {when} BEGIN "
            f"INSERT OR IGNORE INTO rolefit_consent_invalidations(consent_event_id) {select}; END"
        )


def _install_postgres(conn):
    for name, table, event, predicate, select in _TRIGGERS:
        pg_select = (select.replace("FROM rolefit_consent_events", "FROM public.rolefit_consent_events")
                    .replace("JOIN rolefit_role_revisions", "JOIN public.rolefit_role_revisions")
                    .replace("JOIN student_profiles", "JOIN public.student_profiles"))
        pg_predicate = predicate.replace(" IS NOT ", " IS DISTINCT FROM ")
        when = f"IF ({pg_predicate}) IS NOT TRUE THEN RETURN NULL; END IF;" if predicate else ""
        conn.exec_driver_sql(f"""
            CREATE FUNCTION public.{name}() RETURNS trigger
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
            AS $rolefit$
            BEGIN
                {when}
                INSERT INTO public.rolefit_consent_invalidations(consent_event_id)
                {pg_select}
                ON CONFLICT (consent_event_id) DO NOTHING;
                RETURN NULL;
            END;
            $rolefit$
        """)
        conn.exec_driver_sql(f"CREATE TRIGGER {name} AFTER {event} ON public.{table} FOR EACH ROW EXECUTE FUNCTION public.{name}()")
        conn.exec_driver_sql(f"REVOKE ALL ON FUNCTION public.{name}() FROM PUBLIC, anon, authenticated")


def upgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute("SET LOCAL lock_timeout = '2s'")
        op.execute("SET LOCAL statement_timeout = '30s'")
    table = "rolefit_consent_invalidations"
    op.create_table(
        table, sa.Column("consent_event_id", sa.String(), sa.ForeignKey("rolefit_consent_events.id", ondelete="CASCADE"), primary_key=True),
    )
    conn = op.get_bind()
    if conn.dialect.name == "sqlite":
        _install_sqlite(conn)
    elif conn.dialect.name == "postgresql":
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON public.{table} FROM PUBLIC, anon, authenticated")
        op.execute(f"GRANT SELECT ON public.{table} TO service_role, placeai_render_runtime")
        op.execute(f"CREATE POLICY placeai_backend_runtime ON public.{table} FOR SELECT TO placeai_render_runtime USING (true)")
        _install_postgres(conn)
    else:
        raise RuntimeError("RoleFit consent invalidation requires PostgreSQL or the isolated SQLite test backend.")


def downgrade():
    dialect = op.get_bind().dialect.name
    for name, table, *_ in reversed(_TRIGGERS):
        if dialect == "postgresql":
            op.execute(f"DROP TRIGGER {name} ON public.{table}")
            op.execute(f"DROP FUNCTION public.{name}()")
        else:
            op.execute(f"DROP TRIGGER {name}")
    op.drop_table("rolefit_consent_invalidations")
