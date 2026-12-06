"""Verify current private Lab, Builder planning and Virtual Company Alembic revisions."""
from __future__ import annotations

import os
import sys

from sqlalchemy import create_engine, inspect, text


URL = os.environ["MIGRATION_TEST_DATABASE_URL"]
STATE = sys.argv[1] if len(sys.argv) > 1 else "head"


def assert_runtime_security(
    conn,
    table: str,
    allowed_privileges=("SELECT", "INSERT", "UPDATE", "DELETE"),
) -> None:
    enabled = conn.execute(
        text("SELECT relrowsecurity FROM pg_class WHERE oid=to_regclass(:table)"),
        {"table": f"public.{table}"},
    ).scalar_one()
    assert enabled is True, table

    policy = conn.execute(
        text(
            "SELECT 1 FROM pg_policies "
            "WHERE schemaname='public' AND tablename=:table "
            "AND policyname='placeai_backend_runtime' AND 'placeai_render_runtime'=ANY(roles)"
        ),
        {"table": table},
    ).scalar()
    assert policy == 1, table

    allowed_set = set(allowed_privileges)
    for role in ("placeai_render_runtime", "service_role"):
        for privilege in ("SELECT", "INSERT", "UPDATE", "DELETE"):
            allowed = conn.execute(
                text("SELECT has_table_privilege(:role, :table, :privilege)"),
                {"role": role, "table": f"public.{table}", "privilege": privilege},
            ).scalar_one()
            assert allowed is (privilege in allowed_set), (table, role, privilege, allowed)

    for role in ("anon", "authenticated"):
        for privilege in ("SELECT", "INSERT", "UPDATE", "DELETE"):
            allowed = conn.execute(
                text("SELECT has_table_privilege(:role, :table, :privilege)"),
                {"role": role, "table": f"public.{table}", "privilege": privilege},
            ).scalar_one()
            assert allowed is False, (table, role, privilege)


engine = create_engine(URL, future=True)
with engine.connect() as conn:
    version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    inspector = inspect(conn)

    if STATE == "engineering_downgraded":
        assert version == "20261206_0043", version
        assert inspector.has_table("builder_lab_requirement_revisions")
        assert inspector.has_table("builder_lab_architecture_decision_revisions")
        assert not inspector.has_table("builder_lab_engineering_artifacts")
        print("PlaceAI migration verification: Builder engineering evidence downgrade to 0042 OK")
        raise SystemExit(0)

    if STATE == "planning_downgraded":
        assert version == "20261206_0041", version
        assert inspector.has_table("builder_lab_mvp_brief_revisions")
        assert not inspector.has_table("builder_lab_requirement_revisions")
        assert not inspector.has_table("builder_lab_architecture_decision_revisions")
        assert not inspector.has_table("builder_lab_architecture_decision_requirements")
        task_columns = {item["name"] for item in inspector.get_columns("builder_lab_tasks")}
        assert "requirement_revision_id" not in task_columns
        print("PlaceAI migration verification: Builder planning downgrade to 0041 OK")
        raise SystemExit(0)

    if STATE == "brief_downgraded":
        assert version == "20261206_0040", version
        assert inspector.has_table("builder_lab_discovery_revisions")
        assert inspector.has_table("builder_lab_validation_records")
        assert not inspector.has_table("builder_lab_mvp_brief_revisions")
        print("PlaceAI migration verification: MVP brief downgrade to 0040 OK")
        raise SystemExit(0)

    if STATE == "builder_downgraded":
        assert version == "20261205_0039", version
        assert inspector.has_table("virtual_company_sessions")
        assert inspector.has_table("virtual_company_events")
        assert not inspector.has_table("builder_lab_discovery_revisions")
        assert not inspector.has_table("builder_lab_validation_records")
        print("PlaceAI migration verification: Builder discovery downgrade to 0039 OK")
        raise SystemExit(0)

    if STATE == "downgraded":
        assert version == "20261205_0038", version
        assert inspector.has_table("coding_lab_assessment_attempts")
        assert not inspector.has_table("virtual_company_sessions")
        assert not inspector.has_table("virtual_company_events")
        print("PlaceAI migration verification: downgrade to 0038 OK")
        raise SystemExit(0)

    assert STATE == "head", STATE
    assert version == "20261206_0042", version

    # Existing independent-assessment boundary remains intact.
    assert inspector.has_table("coding_lab_assessment_attempts")
    assessment_columns = {
        item["name"] for item in inspector.get_columns("coding_lab_assessment_attempts")
    }
    expected_assessment = {
        "id", "user_id", "request_id", "concept_id", "assessment_id",
        "assessment_version", "evaluator_version", "variant_id", "state",
        "passed", "submission_digest", "started_at", "submitted_at",
    }
    assert expected_assessment <= assessment_columns
    assessment_uniques = {
        item["name"] for item in inspector.get_unique_constraints("coding_lab_assessment_attempts")
    }
    assert "uq_lab_assessment_request" in assessment_uniques
    assessment_indexes = {
        item["name"] for item in inspector.get_indexes("coding_lab_assessment_attempts")
    }
    assert {"ix_lab_assessment_owner_concept", "ix_lab_assessment_owner_state"} <= assessment_indexes
    assert_runtime_security(conn, "coding_lab_assessment_attempts")

    # New Virtual Company state/event persistence.
    assert inspector.has_table("virtual_company_sessions")
    session_columns = {
        item["name"] for item in inspector.get_columns("virtual_company_sessions")
    }
    expected_session = {
        "id", "user_id", "request_id", "scenario_id", "scenario_version", "state",
        "workspace_source", "attempt_count", "initial_submission_digest",
        "final_submission_digest", "started_at", "updated_at", "completed_at",
    }
    assert expected_session <= session_columns, sorted(expected_session - session_columns)

    session_uniques = {
        item["name"] for item in inspector.get_unique_constraints("virtual_company_sessions")
    }
    assert "uq_virtual_company_session_request" in session_uniques
    raw_session_indexes = inspector.get_indexes("virtual_company_sessions")
    session_indexes = {item["name"] for item in raw_session_indexes}
    assert "ix_virtual_company_owner_scenario" in session_indexes
    assert "uq_virtual_company_active_scenario" in session_indexes
    active_index = next(
        item for item in raw_session_indexes
        if item["name"] == "uq_virtual_company_active_scenario"
    )
    assert active_index.get("unique") is True
    session_checks = {
        item["name"] for item in inspector.get_check_constraints("virtual_company_sessions")
    }
    assert {
        "ck_virtual_company_session_state",
        "ck_virtual_company_attempt_count",
    } <= session_checks
    session_fks = inspector.get_foreign_keys("virtual_company_sessions")
    assert any(
        item.get("referred_table") == "users"
        and item.get("constrained_columns") == ["user_id"]
        for item in session_fks
    ), session_fks
    assert_runtime_security(conn, "virtual_company_sessions")

    assert inspector.has_table("virtual_company_events")
    event_columns = {item["name"] for item in inspector.get_columns("virtual_company_events")}
    expected_event = {
        "id", "session_id", "request_id", "event_type", "outcome", "payload_digest", "created_at",
    }
    assert expected_event <= event_columns, sorted(expected_event - event_columns)
    event_uniques = {
        item["name"] for item in inspector.get_unique_constraints("virtual_company_events")
    }
    assert "uq_virtual_company_event_request" in event_uniques
    event_indexes = {item["name"] for item in inspector.get_indexes("virtual_company_events")}
    assert "ix_virtual_company_event_session" in event_indexes
    event_fks = inspector.get_foreign_keys("virtual_company_events")
    assert any(
        item.get("referred_table") == "virtual_company_sessions"
        and item.get("constrained_columns") == ["session_id"]
        for item in event_fks
    ), event_fks
    assert_runtime_security(conn, "virtual_company_events")

    for table in ("coding_lab_evidence", "builder_lab_projects", "builder_lab_tasks"):
        assert inspector.has_table(table)
        assert_runtime_security(conn, table)

    assert inspector.has_table("builder_lab_discovery_revisions")
    discovery_columns = {
        item["name"] for item in inspector.get_columns("builder_lab_discovery_revisions")
    }
    assert {
        "id", "project_id", "request_id", "customer_segment", "current_alternative",
        "riskiest_assumption", "success_signal", "created_at",
    } <= discovery_columns
    discovery_uniques = {
        item["name"] for item in inspector.get_unique_constraints("builder_lab_discovery_revisions")
    }
    assert "uq_builder_discovery_request" in discovery_uniques
    discovery_indexes = {
        item["name"] for item in inspector.get_indexes("builder_lab_discovery_revisions")
    }
    assert "ix_builder_discovery_project" in discovery_indexes
    discovery_fks = inspector.get_foreign_keys("builder_lab_discovery_revisions")
    assert any(
        item.get("referred_table") == "builder_lab_projects"
        and item.get("constrained_columns") == ["project_id"]
        for item in discovery_fks
    ), discovery_fks
    assert_runtime_security(conn, "builder_lab_discovery_revisions")

    assert inspector.has_table("builder_lab_validation_records")
    validation_columns = {
        item["name"] for item in inspector.get_columns("builder_lab_validation_records")
    }
    assert {
        "id", "project_id", "discovery_revision_id", "request_id", "method",
        "participant_type", "observed_on", "finding", "outcome", "created_at",
    } <= validation_columns
    validation_uniques = {
        item["name"] for item in inspector.get_unique_constraints("builder_lab_validation_records")
    }
    assert "uq_builder_validation_request" in validation_uniques
    validation_indexes = {
        item["name"] for item in inspector.get_indexes("builder_lab_validation_records")
    }
    assert "ix_builder_validation_project_revision" in validation_indexes
    validation_checks = {
        item["name"] for item in inspector.get_check_constraints("builder_lab_validation_records")
    }
    assert {
        "ck_builder_validation_method",
        "ck_builder_validation_participant_type",
        "ck_builder_validation_outcome",
    } <= validation_checks
    validation_fks = inspector.get_foreign_keys("builder_lab_validation_records")
    assert any(
        item.get("referred_table") == "builder_lab_projects"
        and item.get("constrained_columns") == ["project_id"]
        for item in validation_fks
    ), validation_fks
    assert any(
        item.get("referred_table") == "builder_lab_discovery_revisions"
        and item.get("constrained_columns") == ["discovery_revision_id"]
        for item in validation_fks
    ), validation_fks
    assert_runtime_security(conn, "builder_lab_validation_records")

    assert inspector.has_table("builder_lab_mvp_brief_revisions")
    brief_columns = {
        item["name"] for item in inspector.get_columns("builder_lab_mvp_brief_revisions")
    }
    assert {
        "id", "project_id", "discovery_revision_id", "request_id", "user_outcome",
        "value_proposition", "must_have_json", "non_goals_json", "success_measure",
        "constraints_json", "created_at",
    } <= brief_columns
    brief_uniques = {
        item["name"] for item in inspector.get_unique_constraints("builder_lab_mvp_brief_revisions")
    }
    assert "uq_builder_mvp_brief_request" in brief_uniques
    brief_indexes = {
        item["name"] for item in inspector.get_indexes("builder_lab_mvp_brief_revisions")
    }
    assert "ix_builder_mvp_brief_project_discovery" in brief_indexes
    brief_fks = inspector.get_foreign_keys("builder_lab_mvp_brief_revisions")
    assert any(
        item.get("referred_table") == "builder_lab_projects"
        and item.get("constrained_columns") == ["project_id"]
        for item in brief_fks
    ), brief_fks
    assert any(
        item.get("referred_table") == "builder_lab_discovery_revisions"
        and item.get("constrained_columns") == ["discovery_revision_id"]
        for item in brief_fks
    ), brief_fks
    assert_runtime_security(
        conn,
        "builder_lab_mvp_brief_revisions",
        allowed_privileges=("SELECT", "INSERT"),
    )

    assert inspector.has_table("builder_lab_requirement_revisions")
    requirement_columns = {
        item["name"] for item in inspector.get_columns("builder_lab_requirement_revisions")
    }
    assert {
        "id", "project_id", "mvp_brief_revision_id", "requirement_key", "request_id",
        "source_must_have", "title", "description", "acceptance_criteria_json", "priority", "created_at",
    } <= requirement_columns
    requirement_uniques = {
        item["name"] for item in inspector.get_unique_constraints("builder_lab_requirement_revisions")
    }
    assert "uq_builder_requirement_request" in requirement_uniques
    requirement_indexes = {
        item["name"] for item in inspector.get_indexes("builder_lab_requirement_revisions")
    }
    assert "ix_builder_requirement_project_brief_key" in requirement_indexes
    requirement_checks = {
        item["name"] for item in inspector.get_check_constraints("builder_lab_requirement_revisions")
    }
    assert "ck_builder_requirement_priority" in requirement_checks
    requirement_fks = inspector.get_foreign_keys("builder_lab_requirement_revisions")
    assert any(
        item.get("referred_table") == "builder_lab_projects"
        and item.get("constrained_columns") == ["project_id"]
        for item in requirement_fks
    ), requirement_fks
    assert any(
        item.get("referred_table") == "builder_lab_mvp_brief_revisions"
        and item.get("constrained_columns") == ["mvp_brief_revision_id"]
        for item in requirement_fks
    ), requirement_fks
    assert_runtime_security(
        conn,
        "builder_lab_requirement_revisions",
        allowed_privileges=("SELECT", "INSERT"),
    )

    assert inspector.has_table("builder_lab_architecture_decision_revisions")
    architecture_columns = {
        item["name"] for item in inspector.get_columns("builder_lab_architecture_decision_revisions")
    }
    assert {
        "id", "project_id", "mvp_brief_revision_id", "decision_key", "request_id",
        "decision_type", "decision", "rationale", "alternatives_json", "risks_json", "created_at",
    } <= architecture_columns
    architecture_uniques = {
        item["name"] for item in inspector.get_unique_constraints("builder_lab_architecture_decision_revisions")
    }
    assert "uq_builder_architecture_request" in architecture_uniques
    architecture_indexes = {
        item["name"] for item in inspector.get_indexes("builder_lab_architecture_decision_revisions")
    }
    assert "ix_builder_architecture_project_brief_key" in architecture_indexes
    architecture_checks = {
        item["name"] for item in inspector.get_check_constraints("builder_lab_architecture_decision_revisions")
    }
    assert "ck_builder_architecture_type" in architecture_checks
    architecture_fks = inspector.get_foreign_keys("builder_lab_architecture_decision_revisions")
    assert any(
        item.get("referred_table") == "builder_lab_projects"
        and item.get("constrained_columns") == ["project_id"]
        for item in architecture_fks
    ), architecture_fks
    assert any(
        item.get("referred_table") == "builder_lab_mvp_brief_revisions"
        and item.get("constrained_columns") == ["mvp_brief_revision_id"]
        for item in architecture_fks
    ), architecture_fks
    assert_runtime_security(
        conn,
        "builder_lab_architecture_decision_revisions",
        allowed_privileges=("SELECT", "INSERT"),
    )

    assert inspector.has_table("builder_lab_architecture_decision_requirements")
    link_columns = {
        item["name"] for item in inspector.get_columns("builder_lab_architecture_decision_requirements")
    }
    assert {"id", "decision_revision_id", "requirement_revision_id", "created_at"} <= link_columns
    link_uniques = {
        item["name"] for item in inspector.get_unique_constraints("builder_lab_architecture_decision_requirements")
    }
    assert "uq_builder_architecture_requirement_pair" in link_uniques
    link_indexes = {
        item["name"] for item in inspector.get_indexes("builder_lab_architecture_decision_requirements")
    }
    assert "ix_builder_architecture_requirement_decision" in link_indexes
    link_fks = inspector.get_foreign_keys("builder_lab_architecture_decision_requirements")
    assert any(
        item.get("referred_table") == "builder_lab_architecture_decision_revisions"
        and item.get("constrained_columns") == ["decision_revision_id"]
        for item in link_fks
    ), link_fks
    assert any(
        item.get("referred_table") == "builder_lab_requirement_revisions"
        and item.get("constrained_columns") == ["requirement_revision_id"]
        for item in link_fks
    ), link_fks
    assert_runtime_security(
        conn,
        "builder_lab_architecture_decision_requirements",
        allowed_privileges=("SELECT", "INSERT"),
    )

    assert inspector.has_table("builder_lab_engineering_artifacts")
    artifact_columns = {
        item["name"] for item in inspector.get_columns("builder_lab_engineering_artifacts")
    }
    assert {
        "id", "project_id", "request_id", "artifact_type", "title", "reference_url",
        "summary", "task_id", "requirement_revision_id", "verification_state", "created_at",
    } <= artifact_columns
    artifact_uniques = {
        item["name"] for item in inspector.get_unique_constraints("builder_lab_engineering_artifacts")
    }
    assert "uq_builder_engineering_artifact_request" in artifact_uniques
    artifact_indexes = {
        item["name"] for item in inspector.get_indexes("builder_lab_engineering_artifacts")
    }
    assert "ix_builder_engineering_artifact_project_type" in artifact_indexes
    artifact_checks = {
        item["name"] for item in inspector.get_check_constraints("builder_lab_engineering_artifacts")
    }
    assert {
        "ck_builder_engineering_artifact_type",
        "ck_builder_engineering_artifact_verification",
    } <= artifact_checks
    artifact_fks = inspector.get_foreign_keys("builder_lab_engineering_artifacts")
    assert any(
        item.get("referred_table") == "builder_lab_projects"
        and item.get("constrained_columns") == ["project_id"]
        for item in artifact_fks
    ), artifact_fks
    assert any(
        item.get("referred_table") == "builder_lab_tasks"
        and item.get("constrained_columns") == ["task_id"]
        for item in artifact_fks
    ), artifact_fks
    assert any(
        item.get("referred_table") == "builder_lab_requirement_revisions"
        and item.get("constrained_columns") == ["requirement_revision_id"]
        for item in artifact_fks
    ), artifact_fks
    assert_runtime_security(
        conn,
        "builder_lab_engineering_artifacts",
        allowed_privileges=("SELECT", "INSERT"),
    )

    task_columns = {item["name"] for item in inspector.get_columns("builder_lab_tasks")}
    assert "requirement_revision_id" in task_columns
    task_indexes = {item["name"] for item in inspector.get_indexes("builder_lab_tasks")}
    assert "ix_builder_task_requirement_revision" in task_indexes
    task_fks = inspector.get_foreign_keys("builder_lab_tasks")
    assert any(
        item.get("referred_table") == "builder_lab_requirement_revisions"
        and item.get("constrained_columns") == ["requirement_revision_id"]
        for item in task_fks
    ), task_fks

print("PlaceAI migration verification: head 0042 OK")
