"""Verify privileged Supabase RLS hardening before advancing Alembic."""

from alembic import op
import sqlalchemy as sa


revision = "20261225_0038"
down_revision = "20261204_0037"
branch_labels = None
depends_on = None


BACKEND_TABLES = (
    "opportunity_sources",
    "verified_opportunities",
    "opportunity_publications",
    "opportunity_reports",
)


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    failures = []
    for table in BACKEND_TABLES:
        row = bind.execute(
            sa.text(
                """
                SELECT
                    c.relrowsecurity AS rls_enabled,
                    EXISTS (
                        SELECT 1
                        FROM pg_policies p
                        WHERE p.schemaname = 'public'
                          AND p.tablename = :table_name
                          AND p.policyname = 'placeai_backend_runtime'
                          AND p.cmd = 'ALL'
                          AND 'placeai_render_runtime' = ANY(p.roles)
                          AND COALESCE(p.qual, '') = 'true'
                          AND COALESCE(p.with_check, '') = 'true'
                    ) AS backend_policy,
                    has_table_privilege(
                        'placeai_render_runtime',
                        format('public.%I', :table_name),
                        'SELECT'
                    ) AS runtime_select,
                    has_table_privilege(
                        'placeai_render_runtime',
                        format('public.%I', :table_name),
                        'INSERT'
                    ) AS runtime_insert,
                    has_table_privilege(
                        'placeai_render_runtime',
                        format('public.%I', :table_name),
                        'UPDATE'
                    ) AS runtime_update,
                    has_table_privilege(
                        'placeai_render_runtime',
                        format('public.%I', :table_name),
                        'DELETE'
                    ) AS runtime_delete,
                    NOT has_table_privilege(
                        'anon',
                        format('public.%I', :table_name),
                        'SELECT'
                    ) AS anon_select_blocked,
                    NOT has_table_privilege(
                        'authenticated',
                        format('public.%I', :table_name),
                        'SELECT'
                    ) AS authenticated_select_blocked
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public'
                  AND c.relname = :table_name
                """
            ),
            {"table_name": table},
        ).mappings().first()

        if (
            row is None
            or not row["rls_enabled"]
            or not row["backend_policy"]
            or not all(
                row[key]
                for key in (
                    "runtime_select",
                    "runtime_insert",
                    "runtime_update",
                    "runtime_delete",
                    "anon_select_blocked",
                    "authenticated_select_blocked",
                )
            )
        ):
            failures.append(f"public.{table}")

    private_stage = bind.execute(
        sa.text(
            """
            SELECT c.relrowsecurity AS rls_enabled
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'private'
              AND c.relname = 'media_replacement_stage'
            """
        )
    ).mappings().first()

    if private_stage is None or not private_stage["rls_enabled"]:
        failures.append("private.media_replacement_stage")

    if failures:
        raise RuntimeError(
            "Privileged Supabase RLS migration must be applied before Alembic "
            f"can advance. Unverified tables: {', '.join(failures)}"
        )


def downgrade():
    # Deliberately retain the security hardening during application rollbacks.
    # Disabling RLS requires a separate privileged database change and review.
    pass
