"""Isolated PostgreSQL durability/constraint test. No production records."""
from datetime import date
import os
from uuid import uuid4
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.lab_models import (
    BuilderDiscoveryRevision,
    BuilderProject,
    BuilderTask,
    BuilderValidationRecord,
    CodingAssessmentAttempt,
    CodingEvidence,
)


def test_private_lab_records_persist_on_postgres():
    url = os.getenv("TEST_POSTGRES_URL")
    if not url:
        pytest.skip("Dedicated PostgreSQL test service is required")
    schema = "labs_test_" + uuid4().hex
    engine = create_engine(url)
    scoped = engine.execution_options(schema_translate_map={None: schema})
    try:
        with engine.begin() as db:
            db.execute(text(f'CREATE SCHEMA "{schema}"'))
            db.execute(text(f'CREATE TABLE "{schema}".users (id varchar PRIMARY KEY)'))
            db.execute(text(f'INSERT INTO "{schema}".users VALUES (\'student-a\'), (\'student-b\')'))
        with scoped.begin() as db:
            for model in (
                CodingEvidence,
                CodingAssessmentAttempt,
                BuilderProject,
                BuilderTask,
                BuilderDiscoveryRevision,
                BuilderValidationRecord,
            ):
                model.__table__.create(db)
        with Session(scoped) as db:
            evidence = CodingEvidence(user_id="student-a", request_id=str(uuid4()), lesson_id="python.variables.v1",
                kind="challenge", correct=True, payload_digest="a"*64)
            assessment = CodingAssessmentAttempt(
                user_id="student-a", request_id=str(uuid4()), concept_id="python.variables.v1",
                assessment_id="python.variables.verify.v1", assessment_version="1",
                evaluator_version="variables-product-v1", variant_id="cart-total",
                state="submitted", passed=True, submission_digest="b"*64,
            )
            project = BuilderProject(owner_id="student-a", request_id=str(uuid4()), title="Test project", problem="Isolated testing only")
            db.add_all([evidence, assessment, project])
            db.flush()
            project_id, evidence_id, assessment_id, request_id = project.id, evidence.id, assessment.id, evidence.request_id
            item = BuilderTask(project_id=project_id, request_id=str(uuid4()), title="Verify storage", concept_id="python.variables.v1")
            discovery = BuilderDiscoveryRevision(
                project_id=project_id,
                request_id=str(uuid4()),
                customer_segment="Student founders",
                current_alternative="Manual notes",
                riskiest_assumption="Students will record evidence before building",
                success_signal="One evidence record changes a documented decision",
            )
            db.add_all([item, discovery])
            db.flush()
            validation_request_id = str(uuid4())
            validation = BuilderValidationRecord(
                project_id=project_id,
                discovery_revision_id=discovery.id,
                request_id=validation_request_id,
                method="interview",
                participant_type="student",
                observed_on=date.today(),
                finding="A student asked for a smaller first test.",
                outcome="challenges",
            )
            db.add(validation)
            db.commit()
            task_id, discovery_id, validation_id = item.id, discovery.id, validation.id
        with Session(scoped) as db:
            assert db.get(CodingEvidence, evidence_id).correct
            assert db.get(CodingAssessmentAttempt, assessment_id).passed
            assert db.query(BuilderProject).filter_by(owner_id="student-b").count() == 0
            assert not db.get(BuilderTask, task_id).completed
            assert db.get(BuilderDiscoveryRevision, discovery_id).customer_segment == "Student founders"
            stored_validation = db.get(BuilderValidationRecord, validation_id)
            assert stored_validation.outcome == "challenges"
            assert stored_validation.discovery_revision_id == discovery_id
            db.get(BuilderTask, task_id).completed = True
            db.commit()
        with Session(scoped) as db:
            assert db.get(BuilderTask, task_id).completed
            db.add(CodingEvidence(user_id="student-a", request_id=request_id, lesson_id="python.variables.v1",
                                  kind="challenge", correct=True, payload_digest="a"*64))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()
            assert db.query(CodingEvidence).filter_by(user_id="student-a").count() == 1
            db.add(BuilderValidationRecord(
                project_id=project_id,
                discovery_revision_id=discovery_id,
                request_id=validation_request_id,
                method="interview",
                participant_type="student",
                observed_on=date.today(),
                finding="Duplicate retry",
                outcome="supports",
            ))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()
    finally:
        with engine.begin() as db:
            db.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        engine.dispose()
