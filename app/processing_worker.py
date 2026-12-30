"""Persistent worker for PlaceAI's general-purpose background processing queue."""
from __future__ import annotations

import json
import logging
import signal
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Thread
from typing import Callable

from sqlalchemy.orm import sessionmaker

from app import processing_queue
from app.config import get_settings
from app.database import engine

LOGGER = logging.getLogger("placeai.processing")
Session = sessionmaker(bind=engine, expire_on_commit=False)
STOP = Event()
HANDLERS: dict[str, Callable] = {}


class ProcessingTaskError(Exception):
    def __init__(self, code: str, *, retryable: bool = True):
        super().__init__(code)
        self.code = code
        self.retryable = retryable


def register_handler(task_type: str, handler: Callable) -> None:
    """Register one trusted in-process task handler."""
    if not isinstance(task_type, str) or not task_type or len(task_type) > 80:
        raise ValueError("Invalid processing task type")
    if not callable(handler):
        raise TypeError("Processing handler must be callable")
    existing = HANDLERS.get(task_type)
    if existing is not None and existing is not handler:
        raise ValueError(f"Processing handler already registered: {task_type}")
    HANDLERS[task_type] = handler


def _process(item) -> None:
    job_id, task_type, resource_id, payload_json, token = item
    handler = HANDLERS.get(task_type)
    done = Event()

    def renew() -> None:
        while not done.wait(30):
            try:
                with Session() as db:
                    if not processing_queue.heartbeat(db, job_id, token):
                        return
            except Exception as error:
                LOGGER.warning("Processing heartbeat unavailable error_type=%s", type(error).__name__)

    heartbeat_thread = Thread(target=renew, daemon=True, name=f"processing-heartbeat-{job_id[:8]}")
    heartbeat_thread.start()
    complete = False
    retryable = True
    error_code = None
    try:
        if handler is None:
            raise ProcessingTaskError("PROCESSING_HANDLER_NOT_REGISTERED", retryable=False)
        payload = json.loads(payload_json or "{}")
        if not isinstance(payload, dict):
            raise ProcessingTaskError("PROCESSING_PAYLOAD_INVALID", retryable=False)
        with Session() as db:
            db.info["processing_lease"] = (job_id, token)
            handler(db, resource_id, payload)
        complete = True
    except ProcessingTaskError as error:
        error_code = error.code
        retryable = error.retryable
        LOGGER.warning("Processing task deferred error_code=%s", error.code)
    except Exception as error:
        error_code = "PROCESSING_HANDLER_ERROR"
        LOGGER.warning("Processing task failed error_type=%s", type(error).__name__)
    finally:
        done.set()
        heartbeat_thread.join(timeout=5)
        try:
            with Session() as db:
                processing_queue.finish(
                    db,
                    job_id,
                    token,
                    complete=complete,
                    error_code=error_code,
                    retryable=retryable,
                )
        except Exception as error:
            LOGGER.error("Processing task acknowledgement failed error_type=%s", type(error).__name__)


def run(stop: Event, max_workers: int | None = None) -> None:
    settings = get_settings()
    if not settings.processing_queue_enabled:
        raise RuntimeError("Enable the processing queue only after its migration and worker configuration")
    if engine.dialect.name != "postgresql":
        raise RuntimeError("The shared processing queue requires PostgreSQL")
    concurrency = max_workers or settings.processing_worker_concurrency
    if not 1 <= concurrency <= 8:
        raise ValueError("Processing worker concurrency must be between 1 and 8")

    # Built-in handlers are imported explicitly. Adding a task type requires a reviewed
    # handler module; database rows cannot select arbitrary Python modules or functions.
    from app.processing_tasks import register_builtin_handlers

    register_builtin_handlers()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        active = set()
        while not stop.is_set():
            active = {future for future in active if not future.done()}
            if len(active) < concurrency:
                try:
                    with Session() as db:
                        item = processing_queue.claim(db, max_concurrency=concurrency)
                    if item:
                        active.add(pool.submit(_process, item))
                        continue
                except Exception as error:
                    LOGGER.warning("Processing queue unavailable error_type=%s", type(error).__name__)
            stop.wait(1)


def main() -> None:
    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, lambda *_: STOP.set())
    run(STOP)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
