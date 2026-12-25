"""Enable backend-only RLS for governed opportunity tables."""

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

    for table in BACKEND_TABLES:
        op.execute(sa.text(f'ALTER TABLE public."{table}" ENABLE ROW LEVEL SECURITY'))
        op.execute(sa.text(
            f'REVOKE ALL ON TABLE public."{table}" FROM PUBLIC, anon, authenticated'
        ))
        op.execute(sa.text(
            f'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public."{table}" '
            "TO service_role, placeai_render_runtime"
        ))
        op.execute(sa.text(
            f'DROP POLICY IF EXISTS placeai_backend_runtime ON public."{table}"'
        ))
        op.execute(sa.text(
            f'CREATE POLICY placeai_backend_runtime ON public."{table}" '
            "FOR ALL TO placeai_render_runtime USING (true) WITH CHECK (true)"
        ))

    # This staging table is confined to the private schema and intentionally has
    # no application-role grants or policies.
    op.execute(sa.text(
        "ALTER TABLE IF EXISTS private.media_replacement_stage ENABLE ROW LEVEL SECURITY"
    ))
    op.execute(sa.text(
        "REVOKE ALL ON TABLE private.media_replacement_stage FROM PUBLIC, anon, authenticated"
    ))


def downgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    op.execute(sa.text(
        "ALTER TABLE IF EXISTS private.media_replacement_stage DISABLE ROW LEVEL SECURITY"
    ))

    for table in reversed(BACKEND_TABLES):
        op.execute(sa.text(
            f'DROP POLICY IF EXISTS placeai_backend_runtime ON public."{table}"'
        ))
        op.execute(sa.text(
            f'ALTER TABLE public."{table}" DISABLE ROW LEVEL SECURITY'
        ))
