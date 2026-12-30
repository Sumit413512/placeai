from datetime import timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import processing_queue as queue
from app.database import Base
from app.models import ProcessingJob, ProcessingQueueControl, User, UserRole, utcnow


@pytest.fixture
def processing_context():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    db = sessions()
    user = User(
        email="queue-owner@example.test",
        username="queue-owner",
        hashed_password="test-only",
        role=UserRole.recruiter,
        is_active=True,
    )
    db.add(user)
    db.commit()
    try:
        yield db, user
    finally:
        db.close()
        engine.dispose()


def test_enqueue_is_durable_and_idempotent(processing_context):
    db, user = processing_context
    first = queue.enqueue(
        db,
        task_type="candidate_ranking",
        idempotency_key="run-123",
        resource_id="run-123",
        owner_user_id=user.id,
        payload={"batch_size": 100},
    )
    db.commit()
    duplicate = queue.enqueue(
        db,
        task_type="candidate_ranking",
        idempotency_key="run-123",
        resource_id="other-resource",
        owner_user_id=user.id,
        payload={"batch_size": 25},
    )
    assert duplicate.id == first.id
    assert duplicate.resource_id == "run-123"
    assert duplicate.payload_json == '{"batch_size":100}'
    assert db.query(ProcessingJob).count() == 1


def test_claim_serializes_global_concurrency_and_fences_heartbeat(processing_context):
    db, user = processing_context
    queue.enqueue(
        db,
        task_type="candidate_ranking",
        idempotency_key="run-a",
        owner_user_id=user.id,
        payload={"run": "a"},
    )
    queue.enqueue(
        db,
        task_type="candidate_ranking",
        idempotency_key="run-b",
        owner_user_id=user.id,
        payload={"run": "b"},
    )
    db.commit()

    first = queue.claim(db, max_concurrency=1)
    assert first and first[1] == "candidate_ranking"
    job = db.get(ProcessingJob, first[0])
    assert job.state == "running" and job.attempts == 1
    assert queue.claim(db, max_concurrency=1) is None

    previous_lease = job.lease_until
    assert queue.heartbeat(db, job.id, first[4])
    db.refresh(job)
    assert job.lease_until >= previous_lease
    db.info["processing_lease"] = (job.id, first[4])
    queue.assert_lease(db)
    assert queue.finish(db, job.id, first[4], complete=True) is True
    db.refresh(job)
    assert job.state == "complete" and job.lease_token is None


def test_expired_lease_cannot_heartbeat_or_acknowledge(processing_context):
    db, user = processing_context
    job = queue.enqueue(
        db,
        task_type="candidate_ranking",
        idempotency_key="run-expired",
        owner_user_id=user.id,
    )
    db.commit()
    old = queue.claim(db)
    assert old
    job = db.get(ProcessingJob, job.id)
    job.lease_until = utcnow() - timedelta(seconds=1)
    db.commit()

    assert queue.heartbeat(db, job.id, old[4]) is False
    assert queue.finish(db, job.id, old[4], complete=True) is False
    new = queue.claim(db)
    assert new and new[4] != old[4]
    db.info["processing_lease"] = (job.id, old[4])
    with pytest.raises(RuntimeError, match="lease expired"):
        queue.assert_lease(db)
    db.rollback()
    assert queue.finish(db, job.id, old[4], complete=True) is False
    assert queue.finish(db, job.id, new[4], complete=True) is True


def test_retry_budget_is_bounded_and_terminal_error_is_explicit(processing_context):
    db, user = processing_context
    job = queue.enqueue(
        db,
        task_type="candidate_ranking",
        idempotency_key="run-retry",
        owner_user_id=user.id,
        max_attempts=2,
    )
    db.commit()

    first = queue.claim(db)
    assert first
    assert queue.finish(db, job.id, first[4], complete=False, error_code="AI_PROVIDER_UNAVAILABLE")
    db.refresh(job)
    assert job.state == "retrying"
    assert job.attempts == 1
    assert job.error_code == "AI_PROVIDER_UNAVAILABLE"

    job.available_at = utcnow() - timedelta(seconds=1)
    db.commit()
    second = queue.claim(db)
    assert second
    assert queue.finish(db, job.id, second[4], complete=False, error_code="AI_PROVIDER_UNAVAILABLE")
    db.refresh(job)
    assert job.state == "failed"
    assert job.attempts == 2
    assert job.error_code == "AI_PROVIDER_UNAVAILABLE"
    assert job.completed_at is not None
    assert queue.claim(db) is None


@pytest.mark.parametrize(
    "kwargs",
    [
        {"task_type": "Invalid Type", "idempotency_key": "ok"},
        {"task_type": "candidate_ranking", "idempotency_key": "../bad"},
        {"task_type": "candidate_ranking", "idempotency_key": "ok", "payload": ["raw", "data"]},
        {"task_type": "candidate_ranking", "idempotency_key": "ok", "payload": {"large": "x" * 33000}},
        {"task_type": "candidate_ranking", "idempotency_key": "ok", "max_attempts": 100},
    ],
)
def test_enqueue_rejects_unsafe_or_unbounded_input(processing_context, kwargs):
    db, _user = processing_context
    with pytest.raises(ValueError):
        queue.enqueue(db, **kwargs)
