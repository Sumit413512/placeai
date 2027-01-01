from types import SimpleNamespace

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app import hiring_delivery
from app.database import Base
from app.models import Application, ApplicationStatus, ApprovalStatus, Job, ProcessingJob, RecruiterProfile, StudentProfile, User, UserRole


def test_report_queue_uses_recipient_references_and_ignores_unverified_students(monkeypatch):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(hiring_delivery, "report_delivery_available", lambda _job: True)
    try:
        with Session(engine) as db:
            recruiter = User(email="employer@example.test", username="employer", hashed_password="test",
                             role=UserRole.recruiter, is_active=True, email_verified=True)
            verified = User(email="verified@example.test", username="verified", hashed_password="test",
                            role=UserRole.student, is_active=True, email_verified=True)
            unverified = User(email="unverified@example.test", username="unverified", hashed_password="test",
                              role=UserRole.student, is_active=True, email_verified=False)
            db.add_all([recruiter, verified, unverified])
            db.flush()
            company = RecruiterProfile(user_id=recruiter.id, is_verified=True)
            candidate = StudentProfile(user_id=verified.id)
            other = StudentProfile(user_id=unverified.id)
            db.add_all([company, candidate, other])
            db.flush()
            job = Job(title="Internship", description="Build a test feature", recruiter_id=company.id,
                      visibility="public", approval_status=ApprovalStatus.approved, is_active=True)
            db.add(job)
            db.flush()
            application = Application(job_id=job.id, student_id=candidate.id, status=ApplicationStatus.shortlisted)
            db.add_all([application, Application(job_id=job.id, student_id=other.id, status=ApplicationStatus.rejected)])
            db.commit()

            assert hiring_delivery.queue_shortlist_email(db, job, recruiter)["state"] == "queued"
            assert hiring_delivery.queue_shortlist_email(db, job, recruiter)["state"] == "queued"
            assert hiring_delivery.queue_student_report_emails(db, job)["queued"] == 0
            application.status = ApplicationStatus.rejected
            db.commit()
            assert hiring_delivery.queue_student_report_emails(db, job)["queued"] == 1
            assert hiring_delivery.queue_student_report_emails(db, job)["queued"] == 0

            tasks = list(db.scalars(select(ProcessingJob).order_by(ProcessingJob.created_at)))
            assert [task.owner_user_id for task in tasks] == [recruiter.id, verified.id]
            assert all("example.test" not in task.payload_json for task in tasks)
            user, report_job, view = hiring_delivery._delivery_details(
                db, application.id, {"kind": "skill_evidence", "recipient_user_id": verified.id},
            )
            assert (user.id, report_job.id, view) == (verified.id, job.id, "hiring_skill_evidence")
    finally:
        engine.dispose()


def test_only_approved_https_training_link_is_shown(monkeypatch):
    settings = SimpleNamespace(role_training_resources='{"job":{"title":"Partner training","url":"https://example.test/training"}}')
    monkeypatch.setattr(hiring_delivery, "get_settings", lambda: settings)
    assert hiring_delivery.approved_training_resource("job") == {
        "title": "Partner training", "url": "https://example.test/training",
    }
    assert hiring_delivery.approved_training_resource("other") is None
    settings.role_training_resources = '{"job":{"title":"Unsafe","url":"https://example.test/?candidate=123"}}'
    assert hiring_delivery.approved_training_resource("job") is None
