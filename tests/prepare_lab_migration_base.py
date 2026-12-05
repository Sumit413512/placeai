"""Prepare the minimum isolated PostgreSQL schema for Lab migration boundary testing.

This intentionally does not replay the historical baseline migration because revision 0001
calls current Base.metadata.create_all(), which is not a stable historical schema snapshot.
The production-relevant boundary for this slice is 0036 -> 0037 -> 0038.
"""
from __future__ import annotations

import os

from sqlalchemy import create_engine

from app.models import Organization, User


url = os.environ["MIGRATION_TEST_DATABASE_URL"]
engine = create_engine(url, future=True)

with engine.begin() as conn:
    Organization.__table__.create(conn, checkfirst=True)
    User.__table__.create(conn, checkfirst=True)

print("PlaceAI migration base: users/organizations prepared for 0036 boundary")
