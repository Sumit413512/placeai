"""Fail-closed runtime scope for the synthetic hosted RoleFit pilot."""
from __future__ import annotations

import os
from dataclasses import dataclass
from uuid import UUID

from fastapi import HTTPException

from app.config import get_settings


@dataclass(frozen=True)
class PilotScope:
    recruiters: frozenset[str]
    students: frozenset[str]
    jobs: frozenset[str]


def _ids(name: str) -> frozenset[str]:
    values = os.getenv(name, "").split(",")
    if not 1 <= len(values) <= 100:
        raise ValueError("Invalid scope")
    parsed = frozenset(str(UUID(value.strip())) for value in values)
    if len(parsed) != len(values):
        raise ValueError("Invalid scope")
    return parsed


def pilot_scope() -> PilotScope | None:
    """None means a local isolated fixture. Any other unrecognized runtime is disabled."""
    settings = get_settings()
    vercel = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))
    render = bool(os.getenv("RENDER"))
    if not (vercel or render or settings.is_production):
        if os.getenv("PLACEAI_ROLEFIT_ISOLATED_TEST") == "1":
            return None
    elif not (vercel and render):
        target = os.getenv("PLACEAI_ROLEFIT_HOSTED_PILOT")
        preview = vercel and os.getenv("VERCEL_ENV") == "preview" and not settings.is_production
        production = settings.is_production and (
            render or (vercel and os.getenv("VERCEL_ENV") == "production")
        )
        if ((preview and target == "preview") or (production and target == "production")) and (
            settings.database_url.startswith("postgresql+psycopg://") and not settings.auto_create_schema
        ):
            try:
                scope = PilotScope(
                    _ids("PLACEAI_ROLEFIT_PILOT_RECRUITERS"),
                    _ids("PLACEAI_ROLEFIT_PILOT_STUDENTS"),
                    _ids("PLACEAI_ROLEFIT_PILOT_JOBS"),
                )
                if scope.recruiters.isdisjoint(scope.students):
                    return scope
            except ValueError:
                pass
    raise HTTPException(404, "RoleFit is not enabled.")
