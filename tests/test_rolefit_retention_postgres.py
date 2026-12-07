"""Retention deletes only ended snapshots and is not a general runtime delete grant."""
import os
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from test_rolefit_standalone_migration import _migration


def test_rolefit_retention_bound_cascade_permissions_and_idempotence():
    url = os.getenv("TEST_POSTGRES_URL")
    if not url:
        pytest.skip("Dedicated PostgreSQL test service required")
    admin = create_engine(url, isolation_level="AUTOCOMMIT")
    database = "rolefit_test_" + uuid4().hex
    with admin.connect() as conn:
        conn.exec_driver_sql(f"CREATE DATABASE {database} TEMPLATE template0")
    engine = create_engine(make_url(url).set(database=database))
    try:
        with engine.begin() as conn:
            for role in ("anon", "authenticated", "placeai_render_runtime"):
                if not conn.execute(text("SELECT 1 FROM pg_roles WHERE rolname=:r"), {"r": role}).scalar():
                    conn.exec_driver_sql(f"CREATE ROLE {role} NOLOGIN")
            conn.exec_driver_sql("""
                CREATE TABLE public.rolefit_consent_events (
                    id integer PRIMARY KEY, role_revision_id integer, student_id integer,
                    event_number integer, expires_at timestamp
                );
                CREATE TABLE public.rolefit_consent_invalidations (
                    consent_event_id integer PRIMARY KEY REFERENCES public.rolefit_consent_events(id)
                );
                CREATE TABLE public.rolefit_candidate_matches (
                    id integer PRIMARY KEY, created_at timestamp NOT NULL,
                    consent_event_id integer NOT NULL REFERENCES public.rolefit_consent_events(id)
                );
                CREATE TABLE public.rolefit_shortlist_events (
                    id integer PRIMARY KEY REFERENCES public.rolefit_candidate_matches(id) ON DELETE CASCADE
                );
                INSERT INTO public.rolefit_consent_events
                SELECT n, 1, n, 1, timezone('UTC', now()) - interval '1 minute'
                FROM generate_series(1, 253) n;
                INSERT INTO public.rolefit_consent_events VALUES
                    (254,1,254,1,timezone('UTC', now()) + interval '1 day'),
                    (255,1,255,1,timezone('UTC', now()) + interval '1 day'),
                    (256,1,256,1,timezone('UTC', now()) + interval '1 day'),
                    (257,1,254,2,NULL);
                INSERT INTO public.rolefit_consent_invalidations VALUES (255);
                INSERT INTO public.rolefit_candidate_matches
                SELECT n, timezone('UTC', now()), n FROM generate_series(1, 256) n;
                INSERT INTO public.rolefit_shortlist_events SELECT id FROM public.rolefit_candidate_matches;
                ALTER TABLE public.rolefit_candidate_matches ENABLE ROW LEVEL SECURITY;
                GRANT SELECT,INSERT ON public.rolefit_candidate_matches TO placeai_render_runtime;
            """)
            migration = _migration("20261207_rolefit_0005")
            with Operations.context(MigrationContext.configure(conn)):
                migration.upgrade()
                fn = "public.placeai_rolefit_purge_ended_shares(boolean)"
                for role in ("anon", "authenticated"):
                    assert conn.execute(text("SELECT has_function_privilege(:r,:fn,'EXECUTE')"),
                                        {"r": role, "fn": fn}).scalar_one() is False
                assert conn.exec_driver_sql("SELECT has_table_privilege('placeai_render_runtime',"
                                            "'public.rolefit_candidate_matches','DELETE')").scalar_one() is False
                conn.exec_driver_sql("SET LOCAL ROLE placeai_render_runtime")
                sweep = "SELECT public.placeai_rolefit_purge_ended_shares"
                assert conn.exec_driver_sql(f"{sweep}(true)").scalar_one() == 250
                assert conn.exec_driver_sql(f"{sweep}(null)").scalar_one() == 0
                assert conn.exec_driver_sql(f"{sweep}(false)").scalar_one() == 250
                assert conn.exec_driver_sql(f"{sweep}(false)").scalar_one() == 5
                assert conn.exec_driver_sql(f"{sweep}(false)").scalar_one() == 0
                conn.exec_driver_sql("RESET ROLE")
                for tbl in ("rolefit_candidate_matches", "rolefit_shortlist_events"):
                    assert conn.exec_driver_sql(f"SELECT id FROM public.{tbl}").scalars().all() == [256]
                assert conn.exec_driver_sql("SELECT count(*) FROM public.rolefit_consent_events").scalar_one() == 257
                assert conn.exec_driver_sql("SELECT count(*) FROM public.rolefit_consent_invalidations").scalar_one() == 1
                migration.downgrade()
    finally:
        engine.dispose()
        with admin.connect() as conn:
            conn.exec_driver_sql(f"DROP DATABASE {database}")
        admin.dispose()
