"""Enforce RoleFit least privilege even with broad PostgreSQL defaults."""
from alembic import op

revision = "20261208_rolefit_0006"
down_revision = "20261207_rolefit_0005"
branch_labels = None
depends_on = None

_APP_ROLES = ("service_role", "placeai_render_runtime")
_CLIENT_ROLES = ("anon", "authenticated")
_REVOKE = "PUBLIC, anon, authenticated, service_role, placeai_render_runtime"
_APPEND_ONLY = (
    "rolefit_role_revisions", "rolefit_match_runs", "rolefit_candidate_matches",
    "rolefit_consent_events", "rolefit_shortlist_events",
)
_READ_ONLY = "rolefit_consent_invalidations"
_TRIGGERS = (
    "rolefit_profile_access_changed()", "rolefit_application_withdrawn()",
    "rolefit_application_removed()", "rolefit_student_account_disabled()",
)
_RETENTION = "placeai_rolefit_purge_ended_shares(boolean)"


def upgrade():
    conn = op.get_bind()
    if conn.dialect.name == "sqlite":
        return  # Isolated application fixtures have no PostgreSQL roles.
    if conn.dialect.name != "postgresql":
        raise RuntimeError("RoleFit grants require PostgreSQL.")
    op.execute("SET LOCAL lock_timeout = '2s'")
    op.execute("SET LOCAL statement_timeout = '30s'")
    for table in (*_APPEND_ONLY, _READ_ONLY):
        op.execute(f"REVOKE ALL ON TABLE public.{table} FROM {_REVOKE}")
        grants = "SELECT" if table == _READ_ONLY else "SELECT, INSERT"
        op.execute(f"GRANT {grants} ON TABLE public.{table} TO service_role, placeai_render_runtime")
    for function in (*_TRIGGERS, _RETENTION):
        op.execute(f"REVOKE ALL ON FUNCTION public.{function} FROM {_REVOKE}")
    op.execute(f"GRANT EXECUTE ON FUNCTION public.{_RETENTION} TO placeai_render_runtime")

    # Direct revocations do not remove privileges inherited from other roles.
    # Refuse to finish if effective rights still exceed the release contract.
    privileges = ["SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER"]
    if conn.dialect.server_version_info >= (17,):
        privileges.append("MAINTAIN")
    table_matrix = []
    function_matrix = []
    for role in (*_APP_ROLES, *_CLIENT_ROLES):
        for table in (*_APPEND_ONLY, _READ_ONLY):
            allowed = ({"SELECT"} if table == _READ_ONLY else {"SELECT", "INSERT"}) if role in _APP_ROLES else set()
            for privilege in privileges:
                for grant_option in ("", " WITH GRANT OPTION"):
                    expected = privilege in allowed and not grant_option
                    table_matrix.append(f"('{role}', 'public.{table}', '{privilege}{grant_option}', {expected})")
        for function in (*_TRIGGERS, _RETENTION):
            for grant_option in ("", " WITH GRANT OPTION"):
                expected = role == "placeai_render_runtime" and function == _RETENTION and not grant_option
                function_matrix.append(f"('{role}', 'public.{function}', 'EXECUTE{grant_option}', {expected})")
    for acl_type, matrix in (("table", table_matrix), ("function", function_matrix)):
        mismatch = conn.exec_driver_sql(
            f"SELECT role_name, object_name, privilege FROM (VALUES {', '.join(matrix)}) "
            "AS required(role_name, object_name, privilege, expected) "
            f"WHERE has_{acl_type}_privilege(role_name, object_name, privilege) IS DISTINCT FROM expected LIMIT 1"
        ).first()
        if mismatch:
            raise RuntimeError(f"Unexpected effective RoleFit {acl_type} privilege: {tuple(mismatch)}")


def downgrade():
    # Never restore broad grants when moving between RoleFit schema versions.
    # Older table/function downgrades remove the objects when explicitly requested.
    pass
