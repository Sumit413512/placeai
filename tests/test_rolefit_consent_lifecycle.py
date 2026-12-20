from datetime import timedelta

import pytest

from app.models import StudentProfile, utcnow
from app.rolefit_consent import CONSENT_POLICY_VERSION, active_grant_id, record_choice
from test_rolefit_intelligence import _blueprint, rolefit_app  # noqa: F401


def test_grant_is_purpose_scoped_expires_and_regrant_replaces_identifier(rolefit_app):
    response, _ = _blueprint(rolefit_app.client, rolefit_app.headers[0], rolefit_app.public_job_id)
    revision = response.json()["id"]
    newer_blueprint, _ = _blueprint(rolefit_app.client, rolefit_app.headers[0], rolefit_app.public_job_id)
    assert revision != newer_blueprint.json()["id"]
    start = utcnow()
    with rolefit_app.sessions() as db:
        person = db.get(StudentProfile, rolefit_app.assessed_student_id)
        opts = {
            "student_id": person.id,
            "role_revision_id": revision,
            "placement_scope": "public_applicants",
        }
        action = dict(current_user_id=person.user_id, role_revision_id=revision,
                      placement_scope="public_applicants",
                      submitted_policy_version=CONSENT_POLICY_VERSION)
        assert active_grant_id(db, **opts, now=start) is None
        with pytest.raises(ValueError, match="Review"):
            record_choice(db, **(action | {"submitted_policy_version": "older-notice"}), action="grant", now=start)
        deadline = start + timedelta(days=5)
        grant = record_choice(db, **action, action="grant", now=start, sharing_deadline=deadline)
        assert grant.expires_at == deadline
        assert active_grant_id(db, **opts, now=start) == grant.id
        assert active_grant_id(db, **(opts | {"role_revision_id": newer_blueprint.json()["id"]}), now=start) is None
        assert active_grant_id(db, **(opts | {"placement_scope": "campus_drive:other"}), now=start) is None
        assert active_grant_id(db, **(opts | {"student_id": rolefit_app.self_student_id}), now=start) is None
        assert active_grant_id(db, **opts, now=deadline) is None
        at = start + timedelta(hours=2)
        duplicate = record_choice(db, **action, action="grant", now=at, sharing_deadline=deadline)
        assert duplicate.id == grant.id
        person.placement_opt_in = False
        withdrawn = record_choice(db, **action, action="withdraw", now=at)
        assert withdrawn.action == "withdraw"
        assert active_grant_id(db, **opts, now=at) is None
        with pytest.raises(PermissionError, match="placement opt-in"):
            record_choice(db, **action, action="grant", now=at, sharing_deadline=deadline)
        person.placement_opt_in = True
        fresh = record_choice(db, **action, action="grant", now=at, sharing_deadline=deadline)
        assert fresh.id != grant.id and fresh.event_number == 3
        assert active_grant_id(db, **opts, now=at) == fresh.id


def test_student_sharing_notice_grant_and_withdrawal_drive_recruiter_view(rolefit_app):
    from uuid import uuid4

    from app.models import Job
    from app.utils import create_access_token

    c = rolefit_app.client
    recruiter = rolefit_app.headers[0]
    job_id = rolefit_app.public_job_id
    initial, _ = _blueprint(c, recruiter, job_id)
    confirmed, _ = _blueprint(c, recruiter, job_id)
    revision = confirmed.json()["id"]

    def student_headers(student_id):
        with rolefit_app.sessions() as db:
            profile = db.get(StudentProfile, student_id)
            user = profile.user
            return {"Authorization": "Bearer " + create_access_token(user.email, user.auth_version or 1)}

    student = student_headers(rolefit_app.assessed_student_id)
    nonapplicant = student_headers(rolefit_app.self_student_id)
    job_notice = f"/students/rolefit/jobs/{job_id}/sharing"
    route = f"/students/rolefit/revisions/{revision}/sharing"
    assert c.get(job_notice, headers=nonapplicant).status_code == 404
    assert c.get(job_notice, headers=recruiter).status_code == 403
    choices_path = "/students/rolefit/choices"
    assert c.get(choices_path, headers=nonapplicant).json()["available"] == []
    own_choices = c.get(choices_path, headers=student)
    assert own_choices.status_code == 200 and own_choices.headers["cache-control"] == "private, no-store"
    assert [row["role_revision_id"] for row in own_choices.json()["available"]] == [revision]
    assert own_choices.json()["outstanding"] == []
    notice = c.get(job_notice, headers=student)
    assert notice.status_code == 200, notice.text
    assert notice.headers["cache-control"] == "private, no-store"
    assert notice.json()["recipient_company"] == "RoleFit Company"
    assert notice.json()["role_revision_id"] == revision and not notice.json()["sharing"]
    assert c.put(route, headers=student, json={"confirmation": True, "policy_version": "previous"}).status_code == 409
    assert c.put(route, headers=student, json={"confirmation": "true", "policy_version": CONSENT_POLICY_VERSION}).status_code == 422
    confirmation = {"confirmation": True, "policy_version": CONSENT_POLICY_VERSION}
    old_route = f"/students/rolefit/revisions/{initial.json()['id']}/sharing"
    assert c.put(old_route, headers=student, json=confirmation).status_code == 409
    assert c.put(route, headers=nonapplicant, json=confirmation).status_code == 404
    grant = c.put(route, headers=student, json=confirmation)
    assert grant.status_code == 200 and grant.json()["sharing"] is True
    assert c.get(route, headers=student).json()["sharing"] is True

    run = c.post(f"/recruiters/rolefit/jobs/{job_id}/runs", headers=recruiter,
                 json={"request_id": str(uuid4()), "role_revision_id": revision})
    assert run.status_code == 201, run.text
    assert [row["student_id"] for row in run.json()["candidates"]] == [rolefit_app.assessed_student_id]

    with rolefit_app.sessions() as db:
        # Withdrawal continues to work even after both role closure and student opt-out.
        db.get(Job, job_id).is_active = False
        db.commit()
    closed = c.get(choices_path, headers=student).json()
    assert closed["available"] == []
    assert [row["role_revision_id"] for row in closed["outstanding"]] == [revision]
    with rolefit_app.sessions() as db:
        db.get(StudentProfile, rolefit_app.assessed_student_id).placement_opt_in = False
        db.commit()
    assert c.get(choices_path, headers=student).json()["outstanding"] == []
    assert c.delete(route, headers=student).json() == {"sharing": False}
    assert c.delete(route, headers=student).json() == {"sharing": False}
    assert c.get(choices_path, headers=student).json()["outstanding"] == []
    with rolefit_app.sessions() as db:
        db.get(Job, job_id).is_active = True
        db.get(StudentProfile, rolefit_app.assessed_student_id).placement_opt_in = True
        db.commit()
    old = c.get(f"/recruiters/rolefit/runs/{run.json()['id']}", headers=recruiter)
    assert old.status_code == 200 and old.json()["candidates"] == []


@pytest.mark.parametrize("state_change", ["placement", "application", "account"])
def test_restoring_access_does_not_resurrect_an_invalidated_grant(rolefit_app, state_change):
    from uuid import uuid4

    from app.models import Application, ApplicationStatus
    from test_rolefit_intelligence import _seed_consent

    client, headers = rolefit_app.client, rolefit_app.headers[0]
    job = rolefit_app.public_job_id
    student_id = rolefit_app.assessed_student_id
    blueprint, _ = _blueprint(client, headers, job)
    revision_id = blueprint.json()["id"]
    _seed_consent(rolefit_app, job, revision_id, [student_id])

    def run():
        result = client.post(f"/recruiters/rolefit/jobs/{job}/runs", headers=headers,
                             json={"request_id": str(uuid4()), "role_revision_id": revision_id})
        assert result.status_code == 201, result.text
        return result.json()

    old = run()
    assert [row["student_id"] for row in old["candidates"]] == [student_id]
    with rolefit_app.sessions() as db:
        person = db.get(StudentProfile, student_id)
        if state_change == "placement":
            owner, attr, off, on = person, "placement_opt_in", False, True
        elif state_change == "account":
            owner, attr, off, on = person.user, "is_active", False, True
        else:
            owner = db.query(Application).filter_by(job_id=job, student_id=student_id).one()
            attr, off, on = "status", ApplicationStatus.withdrawn, ApplicationStatus.applied
        setattr(owner, attr, off)
        db.commit()
        setattr(owner, attr, on)
        db.commit()
    assert run()["candidates"] == []
    _seed_consent(rolefit_app, job, revision_id, [student_id])
    historic = client.get(f"/recruiters/rolefit/runs/{old['id']}", headers=headers)
    assert historic.status_code == 200 and historic.json()["candidates"] == []
    assert [row["student_id"] for row in run()["candidates"]] == [student_id]
