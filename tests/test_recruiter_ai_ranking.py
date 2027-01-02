from __future__ import annotations

import json
import re
from datetime import date, timedelta
from io import BytesIO

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pypdf import PdfReader
from reportlab.pdfgen import canvas
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.dependencies import get_current_user, require_recruiter
from app.models import Application, Job, RecruiterProfile, Resume, StudentProfile, User, UserRole
from app.routers import ai as ai_router
from app.routers import jobs, platform_screening, students


@pytest.fixture
def ranking_context(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    db = sessions()

    recruiter_user = User(
        email="recruiter@example.test",
        username="ranking-recruiter",
        hashed_password="test-only",
        role=UserRole.recruiter,
        is_active=True,
    )
    db.add(recruiter_user)
    db.flush()
    recruiter = RecruiterProfile(
        user_id=recruiter_user.id,
        company_name="Northstar Hiring",
        is_verified=True,
    )
    db.add(recruiter)
    db.flush()
    job = Job(
        recruiter_id=recruiter.id,
        title="Backend Engineer",
        description="Build Python APIs. Requires Python, SQL and production API experience.",
        required_skills_json='["Python", "SQL"]',
        preferred_roles_json='["Backend Developer"]',
        experience_required="Relevant API experience",
    )
    db.add(job)
    db.flush()

    applications = []
    for index, (name, email, skills) in enumerate([
        ("Asha Rao", "asha.personal@example.test", ["Python", "SQL"]),
        ("Rohan Shah", "rohan.personal@example.test", ["Java", "Spring"]),
    ], start=1):
        user = User(
            email=email,
            username=f"candidate-{index}",
            hashed_password="test-only",
            role=UserRole.student,
            is_active=True,
        )
        db.add(user)
        db.flush()
        student = StudentProfile(
            user_id=user.id,
            full_name=name,
            college=f"Prestige College {index}",
            degree="B.Tech",
            branch="Computer Science",
            graduation_year=2026,
            cgpa=8.4 + index / 10,
            phone=f"987654321{index}",
        )
        student.skills = skills
        student.desired_roles = ["Backend Developer"]
        student.resume = Resume(
            original_filename="resume.pdf",
            filepath=f"resume-{index}.pdf",
        )
        student.resume.ai_parsed_data = {
            "summary": f"{name} contact {email} phone {student.phone}; private resume summary must not be sent",
            "skills": skills,
            "certifications": ["AWS Cloud Practitioner"],
            "experience": [{
                "company": "Private Employer",
                "role": "Backend Intern",
                "duration": "6 months",
                "description": f"Contact {email}; detailed free text is excluded",
            }],
        }
        student.resume.is_parsed = True
        db.add(student)
        db.flush()
        application = Application(
            student_id=student.id,
            job_id=job.id,
            cover_note=f"Private cover note from {name} with {email}",
            ai_match_score=0,
            ai_match_reasoning="previous score",
        )
        db.add(application)
        db.flush()
        applications.append(application)

    db.commit()
    job_id = job.id
    application_ids = [row.id for row in applications]
    student_ids = [row.student_id for row in applications]
    ordered_applications = (
        db.query(Application)
        .filter(Application.job_id == job_id)
        .order_by(Application.applied_at.desc(), Application.id.asc())
        .all()
    )
    expected_top_student_id = ordered_applications[1].student_id

    def database():
        with sessions() as session:
            yield session

    app = FastAPI()
    app.include_router(ai_router.router)
    app.include_router(jobs.router)
    app.include_router(students.router)
    app.include_router(platform_screening.router, prefix="/platform")
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[require_recruiter] = lambda: recruiter_user
    app.dependency_overrides[ai_router.recruiter_ai_guard] = lambda: None

    provider = {"response": None, "prompt": None}

    def fake_call_gemini(_client, prompt):
        provider["prompt"] = prompt
        if provider["response"] is not None:
            return provider["response"]
        candidate_payload = prompt.split("Candidates:\n", 1)[1]
        candidate_rows = json.loads(candidate_payload)
        refs = [row["candidate_ref"] for row in candidate_rows]
        if len(refs) == 2:
            rows = [
                {"candidate_ref": refs[0], "score": 61, "reasoning": "Some evidence; important gaps remain."},
                {"candidate_ref": refs[1], "score": 91, "reasoning": "Strong role-related skills and experience evidence."},
            ]
        else:
            rows = [
                {
                    "candidate_ref": ref,
                    "score": 75,
                    "reasoning": "Role-related evidence is available; confirm details during human review.",
                }
                for ref in refs
            ]
        return json.dumps(rows)

    monkeypatch.setattr(ai_router, "call_gemini", fake_call_gemini)

    with TestClient(app) as client:
        yield {
            "client": client,
            "provider": provider,
            "job_id": job_id,
            "application_ids": application_ids,
            "student_ids": student_ids,
            "expected_top_student_id": expected_top_student_id,
            "recruiter_user": recruiter_user,
            "sessions": sessions,
        }

    app.dependency_overrides.clear()
    db.close()
    engine.dispose()


@pytest.mark.parametrize("version", ["v1", "v2", "v3"])
def test_partnership_screening_stays_private_until_admin_review(ranking_context, monkeypatch, version):
    from app import processing_queue, ranking_tasks
    from app.models import CandidateRankingRun
    from app.partnership_screening import CONTEXT_EVIDENCE_VERSION, EVIDENCE_VERSION, VERSION

    expected_version = {"v1": VERSION, "v2": EVIDENCE_VERSION, "v3": CONTEXT_EVIDENCE_VERSION}[version]

    client = ranking_context["client"]
    job_id = ranking_context["job_id"]
    path = f"/platform/screening/jobs/{job_id}"
    rubric = {"target_count": 1, "skills": ["Python"], "projects": ["REST API | REST APIs"]}
    assert client.get(path).status_code == 401
    client.app.dependency_overrides[get_current_user] = lambda: ranking_context["recruiter_user"]
    assert client.post(f"{path}/runs", json=rubric).status_code == 403
    monkeypatch.setattr(ai_router.settings, "processing_queue_enabled", True)
    monkeypatch.setattr(ai_router.settings, "screening_evidence_v2_enabled", version != "v1")
    monkeypatch.setattr(ai_router.settings, "screening_evidence_v3_enabled", version == "v3")
    monkeypatch.setattr(platform_screening, "BATCH_SIZE", 1)
    with ranking_context["sessions"]() as db:
        job = db.get(Job, job_id)
        job.partnership_hiring = True
        job.recruiter.agreement_reference = "synthetic-agreement"
        job.recruiter.agreement_signed_on = date(2026, 1, 1)
        admin = User(email="admin@example.test", username="screening-admin", hashed_password="test-only", role=UserRole.platform_admin)
        db.add(admin)
        db.flush()
        admin_id = admin.id
        db.commit()

    assert client.post(f"/ai/rank-candidates/{job_id}").status_code == 403
    assert client.post(f"/ai/rank-candidates/{job_id}/runs").status_code == 403
    client.app.dependency_overrides[get_current_user] = lambda: User(id=admin_id, role=UserRole.platform_admin)
    assert client.get(path).json()["latest_run"] is None
    start = client.post(f"{path}/runs", json=rubric)
    assert start.status_code == 202, start.text
    run_id = start.json()["id"]
    with ranking_context["sessions"]() as db:
        run = db.get(CandidateRankingRun, run_id)
        assert json.loads(run.applicant_snapshot_json)["evidence_version"] == expected_version
        if version == "v1":
            # An in-flight run from the previous release has no version field.
            snapshot = json.loads(run.applicant_snapshot_json)
            snapshot.pop("evidence_version")
            run.applicant_snapshot_json = json.dumps(snapshot)
            db.commit()
    # Reconfiguring the feature cannot change subsequent batches of this run.
    monkeypatch.setattr(ai_router.settings, "screening_evidence_v2_enabled", version == "v1")
    monkeypatch.setattr(ai_router.settings, "screening_evidence_v3_enabled", version != "v3")
    assert client.post(f"{path}/runs", json=rubric).json()["id"] == run_id
    assert client.post(f"{path}/runs", json={**rubric, "target_count": 2}).status_code == 409
    assert client.get(f"/ai/ranking-runs/{run_id}").status_code == 404

    pdf = BytesIO()
    writer = canvas.Canvas(pdf)
    statement = {
        "v1": "Built REST APIs using Python and tested the endpoints.",
        "v2": "Implemented resource-oriented HTTP endpoints using Python.",
        "v3": "Implemented Python JSON endpoints with resource URLs, stateless requests and standard HTTP verbs.",
    }[version]
    for line, value in enumerate(["Asha Rao | asha.personal@example.test", "Projects", statement]):
        writer.drawString(40, 760 - line * 22, value)
    writer.save()
    monkeypatch.setattr(ranking_tasks, "read_file_bytes", lambda _db, key: pdf.getvalue() if key == "resume-1.pdf" else None)

    def provider_must_not_run(*_args, **_kwargs):
        pytest.fail("Partnership screening sent a request to an external model")

    monkeypatch.setattr(ranking_tasks, "call_ai_text", provider_must_not_run)
    for offset in range(2):
        with ranking_context["sessions"]() as db:
            claim = processing_queue.claim(db, max_concurrency=1)
            db.info["processing_lease"] = (claim[0], claim[4])
            ranking_tasks.handle_candidate_ranking_batch(db, run_id, {"offset": offset, "batch_size": 1})
            assert processing_queue.finish(db, claim[0], claim[4], complete=True)
        result_response = client.get(f"{path}/runs/{run_id}")
        assert result_response.headers["cache-control"] == "private, no-store"
        if offset == 0:
            assert result_response.json()["items"] == []

    result = result_response.json()
    assert all(row["evidence_version"] == expected_version for row in result["items"])
    assert result["processed_applicants"] == 2
    assert result["scored_applicants"] == 1
    assert result["review_boundary"] == 100
    top, unreadable = result["items"]
    assert top["score"] == 100
    assert unreadable["score"] is None
    assert "Asha Rao" not in result_response.text
    assert "personal@example.test" not in result_response.text
    report_path = f"{path}/runs/{run_id}/reports/{top['application_id']}.pdf"
    report = client.get(report_path)
    assert report.status_code == 200 and report.content.startswith(b"%PDF")
    assert client.get(f"{path}/runs/{run_id}/reports/unknown.pdf").status_code == 404
    with ranking_context["sessions"]() as db:
        run = db.get(CandidateRankingRun, run_id)
        assert run.provider_name is None
        assert {db.get(Application, key).ai_match_reasoning for key in ranking_context["application_ids"]} == {"previous score"}
        top_app = db.get(Application, top["application_id"])
        top_app.student.user.email_verified = True
        other_app = db.get(Application, unreadable["application_id"])
        other_app.status = other_app.status.__class__.withdrawn
        db.commit()

    export_path = f"/jobs/{job_id}/applicants/export.pdf?bucket=shortlisted"
    recruiter_screening_path = f"/jobs/{job_id}/screening"
    approval_path = f"{path}/runs/{run_id}/approve-shortlist"
    status_path = f"/jobs/{job_id}/applicants/{top['application_id']}/status"
    assert client.get(export_path).status_code == 409
    assert client.get(recruiter_screening_path).json()["applicants"] == []
    assert client.get(f"/jobs/{job_id}/applicants").json() == []
    assert client.patch(status_path, json={"status": "interview"}).status_code == 403
    assert client.post(approval_path, json={"application_ids": [unreadable["application_id"]]}).status_code == 409
    approval = {"application_ids": [top["application_id"]]}
    published = client.post(approval_path, json=approval)
    assert published.status_code == 200, published.text
    assert published.json()["shortlist_approved_at"]
    assert client.post(approval_path, json=approval).json() == published.json()
    assert client.post(approval_path, json={"application_ids": ["other-job-application"]}).status_code == 409
    export = client.get(export_path)
    assert export.status_code == 200, export.text
    assert export.headers["cache-control"] == "private, no-store"
    contents = "\n".join(page.extract_text() for page in PdfReader(BytesIO(export.content)).pages)
    assert "asha.personal@example.test" in contents
    assert "Rohan Shah" not in contents
    released = client.get(recruiter_screening_path).json()
    assert released["approved_shortlist_count"] == 1
    assert [application["id"] for application in released["applicants"]] == [top["application_id"]]
    assert client.patch(status_path, json={"status": "interview"}).status_code == 200
    assert client.get(path).json()["latest_run"]["shortlist_approved_at"]
    assert client.post(f"{path}/runs", json=rubric).status_code == 409
    from app import hiring_delivery
    from app.models import ApplicationStatus

    with ranking_context["sessions"]() as db:
        owner = db.get(Application, top["application_id"]).student.user
        owner_id = owner.id
        other = db.get(Application, unreadable["application_id"])
        other.status = ApplicationStatus.applied
        other.student.user.email_verified = True
        other_id = other.student.user.id
        db.commit()
    student_url = f"/students/applications/{unreadable['application_id']}/screening-report.pdf"
    client.app.dependency_overrides[get_current_user] = lambda: User(id=owner_id, role=UserRole.student)
    assert client.get(student_url).status_code == 404
    owner_pdf = client.get(f"/students/applications/{top['application_id']}/screening-report.pdf")
    assert owner_pdf.status_code == 200
    assert "shortlisted for the next stage" in "\n".join(page.extract_text() for page in PdfReader(BytesIO(owner_pdf.content)).pages)
    client.app.dependency_overrides[get_current_user] = lambda: User(id=other_id, role=UserRole.student)
    monkeypatch.setattr(ai_router.settings, "role_training_resources", json.dumps({job_id: {"title": "Optional practice course", "url": "https://training.example.test/backend"}}))
    feedback_pdf = client.get(student_url)
    assert feedback_pdf.headers["cache-control"] == "private, no-store"
    feedback_text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(feedback_pdf.content)).pages)
    assert "Build evidence for your next application" in feedback_text
    assert "Optional practice course" in feedback_text
    assert client.get("/students/applications").json()[0]["screening_feedback_available"] is True

    emails_path = f"{path}/runs/{run_id}/feedback-emails"
    assert client.post(emails_path).status_code == 403
    client.app.dependency_overrides[get_current_user] = lambda: User(id=admin_id, role=UserRole.platform_admin)
    monkeypatch.setattr(ai_router.settings, "hiring_report_email_enabled", True)
    monkeypatch.setattr(hiring_delivery, "transactional_email_configured", lambda _settings: True)
    monkeypatch.setattr(hiring_delivery, "BATCH_LIMIT", 1)
    assert client.post(emails_path).status_code == 202
    assert client.post(emails_path).status_code == 202
    deliveries = []
    monkeypatch.setattr(hiring_delivery, "send_transactional_email", lambda _settings, **email: (deliveries.append(email) or "sent", None))
    with ranking_context["sessions"]() as db:
        handlers = {
            hiring_delivery.DISPATCH_TASK: hiring_delivery.dispatch_feedback_emails,
            hiring_delivery.TASK: hiring_delivery.deliver_report_email,
        }
        for _ in range(4):
            claim = processing_queue.claim(db, max_concurrency=1)
            db.info["processing_lease"] = (claim[0], claim[4])
            handlers[claim[1]](db, claim[2], json.loads(claim[3]))
            assert processing_queue.finish(db, claim[0], claim[4], complete=True)
        assert processing_queue.claim(db, max_concurrency=1) is None
    assert {email["recipient"] for email in deliveries} == {"asha.personal@example.test", "rohan.personal@example.test"}
    assert all("hiring_screening_report=" in email["body"] and "attachments" not in email for email in deliveries)
    assert [email["recipient"] for email in deliveries if "https://training.example.test/backend" in email["body"]] == ["rohan.personal@example.test"]
    client.app.dependency_overrides[get_current_user] = lambda: ranking_context["recruiter_user"]
    assert client.get(report_path).status_code == 403
    assert client.post(approval_path, json=approval).status_code == 403


def test_ai_candidate_ranking_uses_pseudonyms_and_job_related_evidence(ranking_context):
    response = ranking_context["client"].post(
        f"/ai/rank-candidates/{ranking_context['job_id']}"
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert [row["ai_match_score"] for row in payload["ranked_candidates"]] == [91, 61]
    assert payload["total_applicants"] == 2
    assert payload["ranked_applicants"] == 2
    assert payload["truncated"] is False
    assert "email" not in payload["ranked_candidates"][0]
    assert payload["ranked_candidates"][0]["ai_match_reasoning"].startswith("Strong role-related")
    assert payload["ranked_candidates"][0]["student_id"] == ranking_context["expected_top_student_id"]

    prompt = ranking_context["provider"]["prompt"]
    forbidden = [
        "Asha Rao",
        "Rohan Shah",
        "asha.personal@example.test",
        "rohan.personal@example.test",
        "Prestige College",
        "Private cover note",
        "private resume summary must not be sent",
        "987654321",
        *ranking_context["application_ids"],
        *ranking_context["student_ids"],
    ]
    for value in forbidden:
        assert value not in prompt

    assert '"candidate_ref": "candidate_1"' in prompt
    assert '"self_reported_skills"' in prompt
    assert '"resume_extracted_certifications"' in prompt
    assert "college prestige" in prompt.lower()
    assert "protected traits" in prompt.lower()

    with ranking_context["sessions"]() as db:
        saved = [
            db.get(Application, application_id)
            for application_id in ranking_context["application_ids"]
        ]
        assert sorted(row.ai_match_score for row in saved) == [61, 91]
        assert all(row.ai_match_reasoning != "previous score" for row in saved)


@pytest.mark.parametrize(
    "model_rows",
    [
        [{"candidate_ref": "candidate_1", "score": 90, "reasoning": "Partial response."}],
        [
            {"candidate_ref": "candidate_1", "score": 90, "reasoning": "First result."},
            {"candidate_ref": "candidate_1", "score": 80, "reasoning": "Duplicate result."},
        ],
        [
            {"candidate_ref": "candidate_1", "score": 90, "reasoning": "Valid."},
            {"candidate_ref": "unknown_candidate", "score": 80, "reasoning": "Unknown."},
        ],
        [
            {"candidate_ref": "candidate_1", "score": 90, "reasoning": ""},
            {"candidate_ref": "candidate_2", "score": 80, "reasoning": "Valid."},
        ],
    ],
)
def test_ai_candidate_ranking_fails_closed_on_incomplete_duplicate_or_unknown_refs(
    ranking_context,
    model_rows,
):
    ranking_context["provider"]["response"] = json.dumps(model_rows)
    response = ranking_context["client"].post(
        f"/ai/rank-candidates/{ranking_context['job_id']}"
    )

    assert response.status_code == 502, response.text
    with ranking_context["sessions"]() as db:
        saved = [
            db.get(Application, application_id)
            for application_id in ranking_context["application_ids"]
        ]
        assert [row.ai_match_score for row in saved] == [0, 0]
        assert all(row.ai_match_reasoning == "previous score" for row in saved)



def test_ai_candidate_ranking_clears_stale_scores_outside_recent_100(ranking_context):
    """A successful capped run invalidates AI-only scores on older excluded applications."""
    with ranking_context["sessions"]() as db:
        oldest = (
            db.query(Application)
            .filter(Application.job_id == ranking_context["job_id"])
            .order_by(Application.applied_at.asc(), Application.id.asc())
            .first()
        )
        newest_time = oldest.applied_at + timedelta(days=1)
        extra_ids = []
        for index in range(100):
            user = User(
                email=f"extra-candidate-{index}@example.test",
                username=f"extra-candidate-{index}",
                hashed_password="test-only",
                role=UserRole.student,
                is_active=True,
            )
            db.add(user)
            db.flush()
            student = StudentProfile(
                user_id=user.id,
                full_name=f"Extra Candidate {index}",
                college="Northstar Institute",
                degree="B.Tech",
                branch="Computer Science",
                graduation_year=2026,
                cgpa=8.0,
            )
            student.skills = ["Python", "SQL"]
            student.desired_roles = ["Backend Developer"]
            db.add(student)
            db.flush()
            application = Application(
                student_id=student.id,
                job_id=ranking_context["job_id"],
                ai_match_score=88.0,
                ai_match_reasoning="stale score from an earlier run",
                applied_at=newest_time + timedelta(seconds=index),
            )
            db.add(application)
            db.flush()
            extra_ids.append(application.id)
        db.commit()

    response = ranking_context["client"].post(
        f"/ai/rank-candidates/{ranking_context['job_id']}"
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total_applicants"] == 102
    assert payload["ranked_applicants"] == 100
    assert payload["offset"] == 0
    assert payload["next_offset"] == 100
    assert payload["truncated"] is True

    with ranking_context["sessions"]() as db:
        excluded = [db.get(Application, application_id) for application_id in ranking_context["application_ids"]]
        ranked = [db.get(Application, application_id) for application_id in extra_ids]
        assert all(row.ai_match_score is None for row in excluded)
        assert all(row.ai_match_reasoning is None for row in excluded)
        assert all(row.ai_match_score == 75.0 for row in ranked)
        assert all("stale score" not in (row.ai_match_reasoning or "") for row in ranked)

    second_response = ranking_context["client"].post(
        f"/ai/rank-candidates/{ranking_context['job_id']}",
        params={"offset": 100, "limit": 100},
    )
    assert second_response.status_code == 200, second_response.text
    second_payload = second_response.json()
    assert second_payload["total_applicants"] == 102
    assert second_payload["ranked_applicants"] == 2
    assert second_payload["offset"] == 100
    assert second_payload["next_offset"] == 102
    assert second_payload["truncated"] is False

    with ranking_context["sessions"]() as db:
        earlier = [db.get(Application, application_id) for application_id in extra_ids]
        newly_ranked = [db.get(Application, application_id) for application_id in ranking_context["application_ids"]]
        assert all(row.ai_match_score == 75.0 for row in earlier)
        assert sorted(row.ai_match_score for row in newly_ranked) == [61.0, 91.0]


def test_ai_ranking_reasoning_redacts_contacts_and_rejects_non_text():
    reasoning = (
        "Contact candidate@example.test or +91 98765 43210. "
        + "x" * (ai_router.MAX_AI_REASONING_CHARS + 200)
    )
    cleaned = ai_router._bounded_reasoning(reasoning)
    assert "candidate@example.test" not in cleaned
    assert "+91 98765 43210" not in cleaned
    assert "[redacted contact]" in cleaned
    assert len(cleaned) <= ai_router.MAX_AI_REASONING_CHARS
    assert ai_router._bounded_reasoning({"private": "value"}) == ""
    assert ai_router._bounded_reasoning(["not", "text"]) == ""


def test_ai_ranking_rejects_boolean_scores():
    with pytest.raises(Exception):
        ai_router._normalize_ai_score(True)


def test_ai_ranking_commit_failure_rolls_back_and_does_not_log_sql_parameters(
    ranking_context,
    monkeypatch,
    caplog,
):
    original_commit = Session.commit
    rollback_calls = {"count": 0}
    original_rollback = Session.rollback

    def fail_commit(session):
        session.flush()
        raise SQLAlchemyError("private-candidate@example.test SECRET_SQL_PARAMETER")

    def count_rollback(session):
        rollback_calls["count"] += 1
        return original_rollback(session)

    monkeypatch.setattr(Session, "commit", fail_commit)
    monkeypatch.setattr(Session, "rollback", count_rollback)
    response = ranking_context["client"].post(
        f"/ai/rank-candidates/{ranking_context['job_id']}"
    )
    assert response.status_code == 503, response.text
    assert rollback_calls["count"] >= 1
    assert "private-candidate@example.test" not in caplog.text
    assert "SECRET_SQL_PARAMETER" not in caplog.text

    monkeypatch.setattr(Session, "commit", original_commit)
    monkeypatch.setattr(Session, "rollback", original_rollback)
    with ranking_context["sessions"]() as db:
        rows = [db.get(Application, application_id) for application_id in ranking_context["application_ids"]]
        assert [row.ai_match_score for row in rows] == [0, 0]
        assert all(row.ai_match_reasoning == "previous score" for row in rows)


def test_async_ranking_run_is_idempotent_and_stores_only_references(ranking_context, monkeypatch):
    from app.models import CandidateRankingRun, ProcessingJob

    monkeypatch.setattr(ai_router.settings, "processing_queue_enabled", True)
    first = ranking_context["client"].post(
        f"/ai/rank-candidates/{ranking_context['job_id']}/runs"
    )
    assert first.status_code == 202, first.text
    payload = first.json()
    assert payload["status"] == "queued"
    assert payload["total_applicants"] == 2
    assert payload["processed_applicants"] == 0

    second = ranking_context["client"].post(
        f"/ai/rank-candidates/{ranking_context['job_id']}/runs"
    )
    assert second.status_code == 202, second.text
    assert second.json()["id"] == payload["id"]

    with ranking_context["sessions"]() as db:
        run = db.get(CandidateRankingRun, payload["id"])
        queue_job = db.get(ProcessingJob, run.processing_job_id)
        assert run.status == "queued"
        assert run.next_offset == 0
        assert queue_job.task_type == "candidate_ranking_batch"
        assert json.loads(queue_job.payload_json) == {"batch_size": 100, "offset": 0}
        assert "asha.personal@example.test" not in queue_job.payload_json
        assert db.query(ProcessingJob).count() == 1

    status_response = ranking_context["client"].get(f"/ai/ranking-runs/{payload['id']}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "queued"


def test_async_ranking_keeps_old_scores_until_every_snapshot_batch_completes(ranking_context, monkeypatch):
    from app import processing_queue, ranking_tasks
    from app.models import Application, CandidateRankingRun, ProcessingJob
    from app.ranking_tasks import handle_candidate_ranking_batch

    monkeypatch.setattr(ai_router.settings, "processing_queue_enabled", True)

    def fake_call_ai_text(prompt, **_kwargs):
        assert not db.in_transaction(), "Ranking must release its DB transaction before calling AI"
        candidate_rows = json.loads(prompt.split("Candidates:\n", 1)[1])
        return json.dumps([
            {
                "candidate_ref": row["candidate_ref"],
                "score": 75,
                "reasoning": "Relevant role evidence is present; confirm the details during human review.",
            }
            for row in candidate_rows
        ])

    monkeypatch.setattr(ranking_tasks, "call_ai_text", fake_call_ai_text)
    response = ranking_context["client"].post(
        f"/ai/rank-candidates/{ranking_context['job_id']}/runs"
    )
    assert response.status_code == 202, response.text
    run_id = response.json()["id"]

    with ranking_context["sessions"]() as db:
        run = db.get(CandidateRankingRun, run_id)
        run.batch_size = 1
        first_job = db.get(ProcessingJob, run.processing_job_id)
        first_job.payload_json = json.dumps({"offset": 0, "batch_size": 1})
        db.commit()

        first_claim = processing_queue.claim(db, max_concurrency=1)
        assert first_claim
        db.info["processing_lease"] = (first_claim[0], first_claim[4])
        handle_candidate_ranking_batch(db, run_id, {"offset": 0, "batch_size": 1})
        assert processing_queue.finish(db, first_claim[0], first_claim[4], complete=True)
        db.info.pop("processing_lease", None)

        db.expire_all()
        run = db.get(CandidateRankingRun, run_id)
        assert run.status == "running"
        assert run.processed_applicants == 1

        # An applicant added after the immutable ranking snapshot must not be
        # invalidated when this run publishes its results.
        late_user = User(
            email="late-applicant@example.test",
            username="late-applicant",
            hashed_password="test-only",
            role=UserRole.student,
            is_active=True,
        )
        db.add(late_user)
        db.flush()
        late_student = StudentProfile(
            user_id=late_user.id,
            full_name="Late Applicant",
            college="New College",
            degree="B.Tech",
            branch="Computer Science",
            graduation_year=2027,
            cgpa=8.8,
        )
        late_student.skills = ["Python"]
        db.add(late_student)
        db.flush()
        late_application = Application(
            student_id=late_student.id,
            job_id=ranking_context["job_id"],
            ai_match_score=88.0,
            ai_match_reasoning="outside the active snapshot",
        )
        db.add(late_application)
        db.commit()
        late_application_id = late_application.id

        saved = [db.get(Application, item) for item in ranking_context["application_ids"]]
        assert [row.ai_match_score for row in saved] == [0, 0]
        assert all(row.ai_match_reasoning == "previous score" for row in saved)

        second_claim = processing_queue.claim(db, max_concurrency=1)
        assert second_claim
        db.info["processing_lease"] = (second_claim[0], second_claim[4])
        handle_candidate_ranking_batch(db, run_id, {"offset": 1, "batch_size": 1})
        assert processing_queue.finish(db, second_claim[0], second_claim[4], complete=True)
        db.info.pop("processing_lease", None)

        db.expire_all()
        run = db.get(CandidateRankingRun, run_id)
        assert run.status == "completed"
        assert run.processed_applicants == 2
        assert run.scored_applicants == 2
        saved = [db.get(Application, item) for item in ranking_context["application_ids"]]
        assert [row.ai_match_score for row in saved] == [75.0, 75.0]
        assert all("previous score" not in (row.ai_match_reasoning or "") for row in saved)
        late_application = db.get(Application, late_application_id)
        assert late_application.ai_match_score == 88.0
        assert late_application.ai_match_reasoning == "outside the active snapshot"


def test_async_ranking_invalid_batch_marks_run_failed(ranking_context, monkeypatch):
    from app import processing_queue
    from app.models import CandidateRankingRun
    from app.processing_worker import ProcessingTaskError
    from app.ranking_tasks import handle_candidate_ranking_batch

    monkeypatch.setattr(ai_router.settings, "processing_queue_enabled", True)
    response = ranking_context["client"].post(
        f"/ai/rank-candidates/{ranking_context['job_id']}/runs"
    )
    assert response.status_code == 202, response.text
    run_id = response.json()["id"]

    with ranking_context["sessions"]() as db:
        claim = processing_queue.claim(db, max_concurrency=1)
        assert claim
        db.info["processing_lease"] = (claim[0], claim[4])
        with pytest.raises(ProcessingTaskError, match="RANKING_BATCH_PAYLOAD_INVALID"):
            handle_candidate_ranking_batch(db, run_id, {"offset": 0, "batch_size": 1})
        db.info.pop("processing_lease", None)

        run = db.get(CandidateRankingRun, run_id)
        assert run.status == "failed"
        assert run.error_code == "RANKING_BATCH_PAYLOAD_INVALID"
        assert run.completed_at is not None
        assert processing_queue.finish(
            db,
            claim[0],
            claim[4],
            complete=False,
            error_code="RANKING_BATCH_PAYLOAD_INVALID",
            retryable=False,
        )

    status_response = ranking_context["client"].get(f"/ai/ranking-runs/{run_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "failed"


def test_async_ranking_provider_failure_keeps_published_scores(ranking_context, monkeypatch):
    from app import processing_queue, ranking_tasks
    from app.models import Application, CandidateRankingRun
    from app.processing_worker import ProcessingTaskError
    from app.ranking_tasks import handle_candidate_ranking_batch
    from fastapi import HTTPException

    monkeypatch.setattr(ai_router.settings, "processing_queue_enabled", True)

    def unavailable_provider(*_args, **_kwargs):
        raise HTTPException(status_code=503, detail="AI provider unavailable")

    monkeypatch.setattr(ranking_tasks, "call_ai_text", unavailable_provider)
    response = ranking_context["client"].post(
        f"/ai/rank-candidates/{ranking_context['job_id']}/runs"
    )
    assert response.status_code == 202, response.text
    run_id = response.json()["id"]

    with ranking_context["sessions"]() as db:
        claim = processing_queue.claim(db, max_concurrency=1)
        assert claim
        db.info["processing_lease"] = (claim[0], claim[4])
        with pytest.raises(ProcessingTaskError) as failure:
            handle_candidate_ranking_batch(db, run_id, {"offset": 0, "batch_size": 100})
        assert failure.value.code == "AI_RANKING_PROVIDER_UNAVAILABLE"
        assert processing_queue.finish(
            db,
            claim[0],
            claim[4],
            complete=False,
            error_code=failure.value.code,
            retryable=failure.value.retryable,
        )
        db.info.pop("processing_lease", None)

        run = db.get(CandidateRankingRun, run_id)
        assert run.status == "retrying"
        assert run.error_code == "AI_RANKING_PROVIDER_UNAVAILABLE"
        saved = [db.get(Application, item) for item in ranking_context["application_ids"]]
        assert [row.ai_match_score for row in saved] == [0, 0]
        assert all(row.ai_match_reasoning == "previous score" for row in saved)

    status_response = ranking_context["client"].get(f"/ai/ranking-runs/{run_id}")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "retrying"


def test_async_ranking_disabled_exposes_only_a_stable_fallback_code(ranking_context, monkeypatch):
    monkeypatch.setattr(ai_router.settings, "processing_queue_enabled", False)
    response = ranking_context["client"].post(
        f"/ai/rank-candidates/{ranking_context['job_id']}/runs"
    )
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "ASYNC_RANKING_DISABLED"
    assert "not enabled" in response.json()["detail"]["message"].lower()
