"""Smoke the RoleFit metadata upgrade/rollback without unpublished Lab tables."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import Column, MetaData, String, Table, create_engine, inspect


def _migration(name):
    revision_file = Path(__file__).resolve().parents[1] / f"alembic/versions/{name}.py"
    spec = spec_from_file_location(name, revision_file)
    migration = module_from_spec(spec)
    spec.loader.exec_module(migration)
    return migration


def test_rolefit_upgrade_and_rollback_only_uses_live_fk_targets():
    migration = _migration("20261207_rolefit_0001")
    consent = _migration("20261207_rolefit_0002")
    shortlist = _migration("20261207_rolefit_0003")
    invalidation = _migration("20261207_rolefit_0004")
    retention = _migration("20261207_rolefit_0005")
    access_grants = _migration("20261208_rolefit_0006")
    assert access_grants.down_revision == retention.revision
    assert retention.down_revision == invalidation.revision
    assert invalidation.down_revision == shortlist.revision
    assert shortlist.down_revision == consent.revision
    assert migration.down_revision == "20261204_0037"
    assert consent.down_revision == migration.revision

    engine = create_engine("sqlite://")
    schema = MetaData()
    base_fk_targets = {"jobs", "recruiter_profiles", "student_profiles"}
    baseline = base_fk_targets | {"applications", "users"}
    for name in sorted(baseline):
        Table(name, schema, Column("id", String, primary_key=True))
    rolefit = {"rolefit_role_revisions", "rolefit_match_runs", "rolefit_candidate_matches"}

    with engine.begin() as conn:
        conn.exec_driver_sql("PRAGMA foreign_keys = ON")
        schema.create_all(conn)
        ctx = MigrationContext.configure(conn)
        with Operations.context(ctx):
            migration.upgrade()
            assert set(inspect(conn).get_table_names()) == baseline | rolefit
            targets = {
                fk["referred_table"]
                for name in rolefit
                for fk in inspect(conn).get_foreign_keys(name)
            }
            assert targets == base_fk_targets | {"rolefit_role_revisions", "rolefit_match_runs"}
            consent.upgrade()
            assert set(inspect(conn).get_table_names()) == baseline | rolefit | {"rolefit_consent_events"}
            shortlist.upgrade()
            assert "rolefit_shortlist_events" in inspect(conn).get_table_names()
            invalidation.upgrade()
            assert "rolefit_consent_invalidations" in inspect(conn).get_table_names()
            retention.upgrade()
            access_grants.upgrade()
            access_grants.downgrade()
            retention.downgrade()
            invalidation.downgrade()
            assert "rolefit_consent_invalidations" not in inspect(conn).get_table_names()
            shortlist.downgrade()
            assert "rolefit_shortlist_events" not in inspect(conn).get_table_names()
            consent.downgrade()
            assert set(inspect(conn).get_table_names()) == baseline | rolefit
            migration.downgrade()
            assert set(inspect(conn).get_table_names()) == baseline
            migration.upgrade()
            consent.upgrade()
            assert set(inspect(conn).get_table_names()) == baseline | rolefit | {"rolefit_consent_events"}
