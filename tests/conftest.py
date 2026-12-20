"""Give each pytest process an isolated default SQLite database.

Explicit PostgreSQL URLs and TEST_POSTGRES_URL are deliberately left untouched.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest


_configured_database_url = os.environ.get("DATABASE_URL", "").strip()
_uses_persistent_default_sqlite = _configured_database_url in {
    "",
    "sqlite:///./placeai.db",
    "sqlite:///placeai.db",
}

_test_database_directory: tempfile.TemporaryDirectory[str] | None = None
if _uses_persistent_default_sqlite:
    _test_database_directory = tempfile.TemporaryDirectory(prefix="placeai-pytest-")
    _test_database_path = Path(_test_database_directory.name) / "placeai-test.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{_test_database_path}"


def pytest_sessionfinish(session, exitstatus):
    """Dispose the application engine before removing this run's temporary database."""
    if _test_database_directory is None:
        return
    try:
        from app.database import engine

        engine.dispose()
    finally:
        _test_database_directory.cleanup()
