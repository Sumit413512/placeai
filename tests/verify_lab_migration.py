"""Verify the independent-assessment Alembic revision on isolated PostgreSQL."""
from __future__ import annotations

import os
import sys

from sqlalchemy import create_engine, inspect, text


URL = os.environ["MIGRATION_TEST_DATABASE_URL"]
STATE = sys.argv[1] if len(sys.argv) > 1 else "head"
EXPECTED_HEAD = os.environ.get("MIGRATION_EXPECTED_HEAD", "20261205_0038")

engine = create_engine(URL, future=True)
with engine.connect() as conn:
    version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()

    if STATE == "downgraded":
        assert version == "20261204_0037", version
        assert not inspect(conn).has_table("coding_lab_assessment_attempts")
        print("PlaceAI migration verification: downgrade to 0037 OK")
        raise SystemExit(0)

    assert STATE == "head", STATE
    assert version == EXPECTED_HEAD, version

    inspector = inspect(conn)
    assert inspector.has_table("coding_lab_assessment_attempts")

    columns = {item["name"] for item in inspector.get_columns("coding_lab_assessment_attempts")}
    expected_columns = {
        "id", "user_id", "request_id", "concept_id", "assessment_id",
        "assessment_version", "evaluator_version", "variant_id", "state",
        "passed", "submission_digest", "started_at", "submitted_at",
    }
    assert expected_columns <= columns, sorted(expected_columns - columns)

    uniques = {item["name"] for item in inspector.get_unique_constraints("coding_lab_assessment_attempts")}
    assert "uq_lab_assessment_request" in uniques

    indexes = {item["name"] for item in inspector.get_indexes("coding_lab_assessment_attempts")}
    assert {
        "ix_lab_assessment_owner_concept",
        "ix_lab_assessment_owner_state",
    } <= indexes

    foreign_keys = inspector.get_foreign_keys("coding_lab_assessment_attempts")
    assert any(
        item.get("referred_table") == "users"
        and item.get("constrained_columns") == ["user_id"]
        for item in foreign_keys
    ), foreign_keys

    rls = conn.execute(text(
        "SELECT relrowsecurity FROM pg_class "
        "WHERE oid='public.coding_lab_assessment_attempts'::regclass"
    )).scalar_one()
    assert rls is True

    policy = conn.execute(text(
        "SELECT 1 FROM pg_policies "
        "WHERE schemaname='public' AND tablename='coding_lab_assessment_attempts' "
        "AND policyname='placeai_backend_runtime' AND 'placeai_render_runtime'=ANY(roles)"
    )).scalar()
    assert policy == 1

    for role in ("placeai_render_runtime", "service_role"):
        for privilege in ("SELECT", "INSERT", "UPDATE", "DELETE"):
            allowed = conn.execute(
                text("SELECT has_table_privilege(:role, 'public.coding_lab_assessment_attempts', :privilege)"),
                {"role": role, "privilege": privilege},
            ).scalar_one()
            assert allowed is True, (role, privilege)

    for role in ("anon", "authenticated"):
        allowed = conn.execute(
            text("SELECT has_table_privilege(:role, 'public.coding_lab_assessment_attempts', 'SELECT')"),
            {"role": role},
        ).scalar_one()
        assert allowed is False, role

    for table in ("coding_lab_evidence", "builder_lab_projects", "builder_lab_tasks"):
        assert inspector.has_table(table)
        enabled = conn.execute(text(
            "SELECT relrowsecurity FROM pg_class WHERE oid=to_regclass(:table)"
        ), {"table": f"public.{table}"}).scalar_one()
        assert enabled is True, table

print(f"PlaceAI migration verification: head {EXPECTED_HEAD} OK")
