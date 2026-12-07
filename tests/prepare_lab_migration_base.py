"""Prepare the minimum isolated PostgreSQL schema for Lab migration boundary testing.

This intentionally does not replay the historical baseline migration because revision 0001
calls current Base.metadata.create_all(), which is not a stable historical schema snapshot.
The test starts at revision 0036. Include the existing tables referenced by\nthe Lab and RoleFit migrations so PostgreSQL enforces the real foreign keys.
"""
from __future__ import annotations

import os

from sqlalchemy import create_engine

from app.models import Job, Organization, RecruiterProfile, StudentProfile, User


url = os.environ["MIGRATION_TEST_DATABASE_URL"]
engine = create_engine(url, future=True)

with engine.begin() as conn:
    for model in (Organization, User, RecruiterProfile, StudentProfile, Job):
        model.__table__.create(conn, checkfirst=True)

print("PlaceAI migration base: users, organizations, recruiters, students, and jobs prepared for 0036 boundary")
