from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Application, Job, RecruiterProfile, Resume, StudentProfile, User, UserRole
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
        ("DATABASE_URL", "sqlite:///./placeai.db", "placeai-demo.db"),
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


def test_demo_seeder_builds_100_isolated_candidates_and_individual_pdfs(monkeypatch, tmp_path):
    _configure_demo_env(monkeypatch)
    demo_engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    demo_sessions = sessionmaker(autoflush=False, autocommit=False, bind=demo_engine)
    upload_root = tmp_path / "demo-resumes"

    def fake_save_file(_db, *, category, original_filename, mime_type, data, local_path):
        assert category == "demo_resume"
        assert mime_type == "application/pdf"
        path = Path(local_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return str(path)

    monkeypatch.setattr(seed_placeai_demo, "engine", demo_engine)
    monkeypatch.setattr(seed_placeai_demo, "SessionLocal", demo_sessions)
    monkeypatch.setattr(seed_placeai_demo, "get_settings", lambda: SimpleNamespace(upload_dir=upload_root))
    monkeypatch.setattr(seed_placeai_demo, "save_file", fake_save_file)
    try:
        seed_placeai_demo.seed_demo()
        db = demo_sessions()
        try:
            assert db.query(Job).filter(Job.title == seed_placeai_demo.DEMO_JOB_TITLE).count() == 1
            assert db.query(Application).count() == 100
            assert db.query(Resume).count() == 100
            assert db.query(StudentProfile).count() == 100
            assert db.query(User).filter(User.role == UserRole.student, User.is_active.is_(False)).count() == 100
            recruiter = db.query(User).filter(User.email == seed_placeai_demo.DEMO_RECRUITER_EMAIL).one()
            assert recruiter.is_active is True
            profile = db.query(RecruiterProfile).filter(RecruiterProfile.user_id == recruiter.id).one()
            assert profile.company_name == "PlaceAI Demo Company"
            resumes = db.query(Resume).order_by(Resume.original_filename).all()
            assert len({resume.filepath for resume in resumes}) == 100
            assert all(Path(resume.filepath).read_bytes().startswith(b"%PDF") for resume in resumes)
            assert all(resume.ai_parsed_data and resume.ai_parsed_data.get("projects") for resume in resumes)
        finally:
            db.close()
    finally:
        demo_engine.dispose()
