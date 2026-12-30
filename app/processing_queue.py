"""Durable PostgreSQL-backed admission and lease management for background tasks.

The queue stores resource references and bounded task options only. Handlers fetch
sensitive source data under their normal authorization and retention rules.
"""
from __future__ import annotations

import json
import re
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import and_, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import ProcessingJob, ProcessingQueueControl, utcnow

DEFAULT_MAX_ATTEMPTS = 5
MAX_PAYLOAD_BYTES = 32_768
DEFAULT_LEASE_SECONDS = 180
MAX_BACKOFF_SECONDS = 900
_TASK_TYPE = re.compile(r"^[a-z][a-z0-9_]{1,79}$")
_IDEMPOTENCY_KEY = re.compile(r"^[A-Za-z0-9._:-]{1,200}$")
_ERROR_CODE = re.compile(r"^[A-Z0-9_]{1,80}$")


def enqueue(
    db: Session,
    *,
    task_type: str,
    idempotency_key: str,
    resource_id: str | None = None,
    owner_user_id: str | None = None,
    payload: dict | None = None,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
) -> ProcessingJob:
    """Add one durable task, returning the original row for duplicate submissions.

    This helper flushes but deliberately does not commit, allowing the caller to
    commit the resource change and its queue admission in one transaction.
    """
    if not isinstance(task_type, str) or not _TASK_TYPE.fullmatch(task_type):
        raise ValueError("Invalid processing task type")
    if not isinstance(idempotency_key, str) or not _IDEMPOTENCY_KEY.fullmatch(idempotency_key):
        raise ValueError("Invalid processing idempotency key")
    if resource_id is not None and (not isinstance(resource_id, str) or len(resource_id) > 80):
        raise ValueError("Invalid processing resource identifier")
    if not isinstance(max_attempts, int) or isinstance(max_attempts, bool) or not 1 <= max_attempts <= 12:
        raise ValueError("max_attempts must be between 1 and 12")
    if payload is None:
        payload = {}
    if not isinstance(payload, dict):
        raise ValueError("Processing payload must be a JSON object")
    try:
        payload_json = json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("Processing payload must contain finite JSON values") from exc
    if len(payload_json.encode("utf-8")) > MAX_PAYLOAD_BYTES:
        raise ValueError("Processing payload is too large; store resource references instead")

    existing = db.query(ProcessingJob).filter(
        ProcessingJob.task_type == task_type,
        ProcessingJob.idempotency_key == idempotency_key,
    ).one_or_none()
    if existing is not None:
        return existing

    job = ProcessingJob(
        task_type=task_type,
        idempotency_key=idempotency_key,
        resource_id=resource_id,
        owner_user_id=owner_user_id,
        payload_json=payload_json,
        max_attempts=max_attempts,
    )
    try:
        with db.begin_nested():
            db.add(job)
            db.flush()
    except IntegrityError:
        # A concurrent admission won the unique constraint. The SAVEPOINT keeps the
        # caller's transaction usable so we can return the winning row.
        existing = db.query(ProcessingJob).filter(
            ProcessingJob.task_type == task_type,
            ProcessingJob.idempotency_key == idempotency_key,
        ).one_or_none()
        if existing is None:
            raise
        return existing
    return job


def _control_for_update(db: Session) -> ProcessingQueueControl:
    control = (
        db.query(ProcessingQueueControl)
        .filter_by(id=1)
        .with_for_update()
        .one_or_none()
    )
    if control is not None:
        return control
    try:
        with db.begin_nested():
            db.add(ProcessingQueueControl(id=1))
            db.flush()
    except IntegrityError:
        # Another process may have restored the singleton control row first.
        pass
    return (
        db.query(ProcessingQueueControl)
        .filter_by(id=1)
        .with_for_update()
        .one()
    )


def claim(
    db: Session,
    *,
    max_concurrency: int = 1,
    lease_seconds: int = DEFAULT_LEASE_SECONDS,
):
    """Atomically claim one eligible task, serializing global concurrency admission."""
    if not 1 <= max_concurrency <= 64:
        raise ValueError("max_concurrency must be between 1 and 64")
    if not 30 <= lease_seconds <= 1800:
        raise ValueError("lease_seconds must be between 30 and 1800")

    now = utcnow()
    _control_for_update(db)
    active = (
        db.query(ProcessingJob)
        .filter(
            ProcessingJob.state == "running",
            ProcessingJob.lease_until.isnot(None),
            ProcessingJob.lease_until > now,
        )
        .count()
    )
    if active >= max_concurrency:
        db.commit()
        return None

    eligible = or_(
        ProcessingJob.state.in_(("queued", "retrying")),
        and_(
            ProcessingJob.state == "running",
            or_(ProcessingJob.lease_until.is_(None), ProcessingJob.lease_until <= now),
        ),
    )
    job = (
        db.query(ProcessingJob)
        .filter(ProcessingJob.available_at <= now, eligible)
        .order_by(ProcessingJob.available_at, ProcessingJob.created_at, ProcessingJob.id)
        .with_for_update(skip_locked=True)
        .first()
    )
    if job is None:
        db.commit()
        return None

    if job.attempts >= job.max_attempts:
        job.state = "failed"
        job.error_code = "PROCESSING_RETRY_LIMIT"
        job.lease_until = None
        job.lease_token = None
        job.completed_at = now
        job.updated_at = now
        db.commit()
        return None

    job.state = "running"
    job.attempts += 1
    job.lease_token = str(uuid4())
    job.lease_until = now + timedelta(seconds=lease_seconds)
    job.started_at = job.started_at or now
    job.updated_at = now
    result = (job.id, job.task_type, job.resource_id, job.payload_json, job.lease_token)
    db.commit()
    return result


def heartbeat(
    db: Session,
    job_id: str,
    token: str,
    *,
    lease_seconds: int = DEFAULT_LEASE_SECONDS,
) -> bool:
    if not 30 <= lease_seconds <= 1800:
        raise ValueError("lease_seconds must be between 30 and 1800")
    now = utcnow()
    updated = (
        db.query(ProcessingJob)
        .filter(
            ProcessingJob.id == job_id,
            ProcessingJob.state == "running",
            ProcessingJob.lease_token == token,
            ProcessingJob.lease_until > now,
        )
        .update(
            {"lease_until": now + timedelta(seconds=lease_seconds), "updated_at": now},
            synchronize_session=False,
        )
    )
    db.commit()
    return bool(updated)


def assert_lease(db: Session) -> None:
    """Fence stale workers before any handler persists externally visible results."""
    identity = db.info.get("processing_lease")
    if not identity:
        return
    job_id, token = identity
    job = (
        db.query(ProcessingJob)
        .filter(ProcessingJob.id == job_id)
        .with_for_update()
        .populate_existing()
        .one_or_none()
    )
    if (
        job is None
        or job.state != "running"
        or job.lease_token != token
        or job.lease_until is None
        or job.lease_until <= utcnow()
    ):
        raise RuntimeError("Processing task lease expired")


def finish(
    db: Session,
    job_id: str,
    token: str,
    *,
    complete: bool,
    error_code: str | None = None,
    retryable: bool = True,
) -> bool:
    """Acknowledge only the current lease token; retry transient failures with backoff."""
    now = utcnow()
    job = (
        db.query(ProcessingJob)
        .filter(ProcessingJob.id == job_id)
        .with_for_update()
        .populate_existing()
        .one_or_none()
    )
    if (
        job is None
        or job.state != "running"
        or job.lease_token != token
        or job.lease_until is None
        or job.lease_until <= now
    ):
        db.rollback()
        return False

    if complete:
        job.state = "complete"
        job.error_code = None
        job.completed_at = now
    else:
        code = error_code if isinstance(error_code, str) and _ERROR_CODE.fullmatch(error_code) else "PROCESSING_TEMPORARILY_UNAVAILABLE"
        terminal = not retryable or job.attempts >= job.max_attempts
        job.state = "failed" if terminal else "retrying"
        job.error_code = code
        if terminal:
            job.completed_at = now
        else:
            delay = min(MAX_BACKOFF_SECONDS, 15 * (2 ** max(0, job.attempts - 1)))
            job.available_at = now + timedelta(seconds=delay)

    job.lease_until = None
    job.lease_token = None
    job.updated_at = now
    db.commit()
    return True
