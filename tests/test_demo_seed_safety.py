from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import seed_placeai_demo


def _configure_demo_env(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("PLACEAI_DEMO_MODE", "true")
    monkeypatch.setenv("DEMO_SEED_CONFIRMATION", "PLACEAI_DEMO_ONLY")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{seed_placeai_demo.DEMO_DATABASE_PATH}")
    monkeypatch.setenv("UPLOAD_DIR", str(seed_placeai_demo.DEMO_UPLOAD_PATH))
    monkeypatch.setenv("DEMO_RECRUITER_PASSWORD", "strong-demo-password-12345")
    monkeypatch.setattr(
        seed_placeai_demo,
        "get_settings",
        lambda: SimpleNamespace(
            environment="test",
            running_on_vercel=False,
            upload_dir=seed_placeai_demo.DEMO_UPLOAD_PATH,
        ),
    )


def test_demo_seeder_requires_explicit_confirmation(monkeypatch):
    _configure_demo_env(monkeypatch)
    with pytest.raises(SystemExit, match="pass --confirm-demo-environment"):
        seed_placeai_demo.validate_demo_environment(False)


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [
        ("ENVIRONMENT", "production", "dedicated ENVIRONMENT=test"),
        ("PLACEAI_DEMO_MODE", "false", "dedicated ENVIRONMENT=test"),
        ("DATABASE_URL", "postgresql://example.invalid/db", "SQLite"),
        ("DATABASE_URL", "sqlite:////tmp/placeai.db", "placeai-demo.db"),
        ("UPLOAD_DIR", "/tmp/placeai-uploads", "UPLOAD_DIR"),
        ("DEMO_SEED_CONFIRMATION", "wrong", "DEMO_SEED_CONFIRMATION"),
    ],
)
def test_demo_seeder_refuses_non_demo_targets(monkeypatch, name, value, message):
    _configure_demo_env(monkeypatch)
    monkeypatch.setenv(name, value)
    with pytest.raises(SystemExit, match=message):
        seed_placeai_demo.validate_demo_environment(True)


def test_demo_seeder_accepts_only_the_dedicated_ephemeral_sqlite_target(monkeypatch):
    _configure_demo_env(monkeypatch)
    seed_placeai_demo.validate_demo_environment(True)
