"""Verify Virtual Company revision 0039 on isolated PostgreSQL."""
from __future__ import annotations

import os
import sys

from sqlalchemy import create_engine, inspect, text


URL = os.environ["MIGRATION_TEST_DATABASE_URL"]
STATE = sys.argv[1] if len(sys.argv) > 1 else "head"

engine = create_engine(URL, future=True)
with engine.connect() as conn:
    version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    inspector = inspect(conn)

    if STATE == "downgraded":
        assert version == "20261205_0038", version
        assert not inspector.has_table("virtual_company_actions")
        assert not inspector.has_table("virtual_company_sessions")
        assert inspector.has_table("coding_lab_assessment_attempts")
        print("PlaceAI Virtual Company migration verification: downgrade to 0038 OK")
        raise SystemExit(0)

    assert STATE == "head", STATE
    assert version == "20261205_0039", version

    expected = {
        "virtual_company_sessions": {
            "id", "user_id", "request_id", "scenario_id", "scenario_version", "role",
            "ticket_id", "state", "draft_source", "candidate_digest", "tests_passed",
            "root_cause_id", "started_at", "updated_at", "completed_at",
        },
        "virtual_company_actions": {
            "id", "session_id", "request_id", "action", "from_state", "to_state",
            "outcome", "payload_digest", "result_json", "created_at",
        },
    }
    for table, columns in expected.items():
        assert inspector.has_table(table)
        actual = {item["name"] for item in inspector.get_columns(table)}
        assert columns <= actual, (table, sorted(columns - actual))

        rls = conn.execute(
            text("SELECT relrowsecurity FROM pg_class WHERE oid=to_regclass(:table)"),
            {"table": f"public.{table}"},
        ).scalar_one()
        assert rls is True, table

        policy = conn.execute(text(
            "SELECT 1 FROM pg_policies "
            "WHERE schemaname='public' AND tablename=:table "
            "AND policyname='placeai_backend_runtime' "
            "AND 'placeai_render_runtime'=ANY(roles)"
        ), {"table": table}).scalar()
        assert policy == 1, table

        for role in ("placeai_render_runtime", "service_role"):
            for privilege in ("SELECT", "INSERT", "UPDATE", "DELETE"):
                allowed = conn.execute(
                    text("SELECT has_table_privilege(:role, :table, :privilege)"),
                    {"role": role, "table": f"public.{table}", "privilege": privilege},
                ).scalar_one()
                assert allowed is True, (table, role, privilege)

        for role in ("anon", "authenticated"):
            allowed = conn.execute(
                text("SELECT has_table_privilege(:role, :table, 'SELECT')"),
                {"role": role, "table": f"public.{table}"},
            ).scalar_one()
            assert allowed is False, (table, role)

    session_uniques = {
        item["name"] for item in inspector.get_unique_constraints("virtual_company_sessions")
    }
    assert "uq_virtual_company_session_request" in session_uniques
    session_indexes = {
        item["name"] for item in inspector.get_indexes("virtual_company_sessions")
    }
    assert {
        "ix_virtual_company_owner_state",
        "ix_virtual_company_owner_scenario",
    } <= session_indexes

    action_uniques = {
        item["name"] for item in inspector.get_unique_constraints("virtual_company_actions")
    }
    assert "uq_virtual_company_action_request" in action_uniques
    action_indexes = {
        item["name"] for item in inspector.get_indexes("virtual_company_actions")
    }
    assert "ix_virtual_company_action_session" in action_indexes

    session_fks = inspector.get_foreign_keys("virtual_company_sessions")
    assert any(
        item.get("referred_table") == "users"
        and item.get("constrained_columns") == ["user_id"]
        for item in session_fks
    ), session_fks

    action_fks = inspector.get_foreign_keys("virtual_company_actions")
    assert any(
        item.get("referred_table") == "virtual_company_sessions"
        and item.get("constrained_columns") == ["session_id"]
        for item in action_fks
    ), action_fks

print("PlaceAI Virtual Company migration verification: head 0039 OK")
