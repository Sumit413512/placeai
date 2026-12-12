"""Single bounded sweep of ended consent snapshots; no student details are logged."""
from __future__ import annotations

import logging
from threading import Event

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database import SessionLocal

logger = logging.getLogger("placeai.rolefit_retention")
SWEEP_INTERVAL_SECONDS = 300
IDLE_INTERVAL_SECONDS = 900


def sweep(*, dry_run: bool = True) -> int:
    with SessionLocal() as db, db.begin():
        if db.get_bind().dialect.name != "postgresql":
            raise RuntimeError("RoleFit retention requires PostgreSQL.")
        db.execute(text("SET LOCAL statement_timeout = '8s'"))
        db.execute(text("SET LOCAL lock_timeout = '2s'"))
        return db.execute(
            text("SELECT public.placeai_rolefit_purge_ended_shares(:dry_run)"),
            {"dry_run": dry_run},
        ).scalar_one()


def run(stop: Event) -> None:
    while not stop.is_set():
        interval = IDLE_INTERVAL_SECONDS
        try:
            removed = sweep(dry_run=False)
            if removed:
                logger.info("RoleFit retention removed %d ended-share snapshots", removed)
                interval = SWEEP_INTERVAL_SECONDS
        except (SQLAlchemyError, RuntimeError):
            # Avoid logging values, DSNs or bound arguments from driver errors.
            logger.error("RoleFit retention sweep failed; will retry")
        stop.wait(interval)
