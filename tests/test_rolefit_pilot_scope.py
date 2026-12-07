"""Hosted RoleFit must explicitly fence the approved synthetic rehearsal scope."""
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app import rolefit_pilot
from app.models import StudentProfile
from app.routers import rolefit
from app.utils import create_access_token
from test_rolefit_intelligence import _blueprint, _seed_consent, rolefit_app  # noqa: F401


def test_hosted_pilot_requires_exact_environment_postgres_and_complete_scope(monkeypatch):
    recruit, student, job = (str(uuid4()) for _ in range(3))
    settings = SimpleNamespace(is_production=False, auto_create_schema=False,
                               database_url="postgresql+psycopg://localhost/test")
    monkeypatch.setattr(rolefit_pilot, "get_settings", lambda: settings)
    monkeypatch.setenv("PLACEAI_ROLEFIT_ISOLATED_TEST", "1")
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_ENV", "preview")
    monkeypatch.delenv("RENDER", raising=False)
    for name, value in [
        ("PLACEAI_ROLEFIT_HOSTED_PILOT", "production"),
        ("PLACEAI_ROLEFIT_PILOT_RECRUITERS", recruit),
        ("PLACEAI_ROLEFIT_PILOT_STUDENTS", student),
        ("PLACEAI_ROLEFIT_PILOT_JOBS", job),
    ]:
        monkeypatch.setenv(name, value)
    with pytest.raises(HTTPException) as disabled:
        rolefit_pilot.pilot_scope()
    assert disabled.value.status_code == 404
    monkeypatch.setenv("PLACEAI_ROLEFIT_HOSTED_PILOT", "preview")
    assert rolefit_pilot.pilot_scope() == rolefit_pilot.PilotScope(
        frozenset({recruit}), frozenset({student}), frozenset({job}),
    )
    monkeypatch.setenv("PLACEAI_ROLEFIT_PILOT_STUDENTS", "*")
    with pytest.raises(HTTPException):
        rolefit_pilot.pilot_scope()
    monkeypatch.setenv("PLACEAI_ROLEFIT_PILOT_STUDENTS", student)
    settings.auto_create_schema = True
    with pytest.raises(HTTPException):
        rolefit_pilot.pilot_scope()


def test_hosted_scope_restricts_jobs_recruiters_and_evidence_before_scoring(rolefit_app, monkeypatch):
    data = rolefit_app
    c, owner, outsider = data.client, *data.headers[:2]
    campus, public = data.campus_job_id, data.public_job_id
    revision = _blueprint(c, owner, campus)[0].json()["id"]
    public_rev = _blueprint(c, owner, public)[0].json()["id"]
    _seed_consent(data, campus, revision, [data.assessed_student_id, data.self_student_id])
    observed = []
    original = rolefit.rolefit_evidence.rolefit_evidence_snapshot

    def track(db, user):
        observed.append(user.student_profile.id)
        return original(db, user)

    monkeypatch.setattr(rolefit.rolefit_evidence, "rolefit_evidence_snapshot", track)
    with data.sessions() as db:
        allowed, other = (db.get(StudentProfile, id).user for id in (data.assessed_student_id, data.self_student_id))
        scope = rolefit_pilot.PilotScope(frozenset({data.recruiter_user_id}),
                                        frozenset({allowed.id}), frozenset({campus}))
        student_headers = {"Authorization": "Bearer " + create_access_token(allowed.email, allowed.auth_version or 1)}
        outside_headers = {"Authorization": "Bearer " + create_access_token(other.email, other.auth_version or 1)}
    monkeypatch.setattr(rolefit, "pilot_scope", lambda: scope)
    assert c.get("/recruiters/rolefit/status", headers=outsider).status_code == 404
    assert c.get("/students/rolefit/status", headers=outside_headers).status_code == 404
    assert c.get(f"/students/rolefit/revisions/{public_rev}/sharing", headers=student_headers).status_code == 404
    assert c.get(f"/recruiters/rolefit/jobs/{public}/blueprints/latest", headers=owner).status_code == 404
    assert [entry["id"] for entry in c.get("/recruiters/rolefit/jobs", headers=owner).json()] == [campus]
    response = c.post(f"/recruiters/rolefit/jobs/{campus}/runs", headers=owner,
                      json={"request_id": str(uuid4()), "role_revision_id": revision})
    assert response.status_code == 201, response.text
    assert observed == [data.assessed_student_id]
    assert [candidate["student_id"] for candidate in response.json()["candidates"]] == observed
