"""Run the real signed-in student and recruiter flows on an isolated local app."""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4

import httpx
import pytest
from playwright.sync_api import expect, sync_playwright
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Application, ApprovalStatus, Job, RecruiterProfile, StudentProfile, User, UserRole
from app.utils import get_hashed_password
from test_rolefit_standalone_migration import _migration

ROOT = Path(__file__).resolve().parents[1]
PASSWORD = "Isolated browser test 2026!"
ROLE = "Synthetic Python internship"


@pytest.fixture
def rolefit_server(tmp_path):
    db_file = tmp_path / "rolefit-browser.sqlite"
    env = os.environ.copy()
    for key in ("VERCEL", "VERCEL_ENV", "RENDER"):
        env.pop(key, None)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    env.update({
        "ENVIRONMENT": "development", "DATABASE_URL": f"sqlite:///{db_file}",
        "AUTO_CREATE_SCHEMA": "true", "DEV_SHOW_RESET_TOKEN": "false",
        "JWT_SECRET_KEY": "rolefit-browser-access-secret-test-abcdefghijklmnopqrstuvwxyz",
        "JWT_REFRESH_SECRET_KEY": "rolefit-browser-refresh-secret-test-abcdefghijklmnopqrstuvwxyz",
        "BASE_URL": base, "ALLOWED_ORIGINS": base, "PLACEAI_ROLEFIT_ISOLATED_TEST": "1",
    })
    with (tmp_path / "server.log").open("w+") as log:
        proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.app:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=ROOT, env=env, stdout=log, stderr=log,
        )
        try:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                try:
                    with urlopen(base + "/health", timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    if proc.poll() is not None:
                        break
                    time.sleep(.15)
            else:
                pytest.fail("Synthetic RoleFit server did not start")
            if proc.poll() is not None:
                log.seek(0)
                pytest.fail(log.read())
            db = create_engine(f"sqlite:///{db_file}")
            try:
                with db.begin() as conn:
                    _migration("20261207_rolefit_0004")._install_sqlite(conn)
                with Session(db) as session, session.begin():
                    password = get_hashed_password(PASSWORD, check_breach=False)
                    student = User(username="browser-student", email="rolefit-student@example.com",
                                   hashed_password=password, role=UserRole.student, is_active=True, email_verified=True)
                    recruiter = User(username="browser-recruiter", email="rolefit-recruiter@example.com",
                                     hashed_password=password, role=UserRole.recruiter, is_active=True, email_verified=True)
                    session.add_all([student, recruiter])
                    session.flush()
                    profile = StudentProfile(user_id=student.id, full_name="Synthetic Student", college="Test College",
                                             degree="BTech", branch="CSE", graduation_year=2027, cgpa=8.2,
                                             skills_json='["Python variables"]', placement_opt_in=True, is_verified=True)
                    staff = RecruiterProfile(user_id=recruiter.id, full_name="Synthetic Recruiter",
                                              company_name="Synthetic Employer", is_verified=True)
                    session.add_all([profile, staff])
                    session.flush()
                    job = Job(recruiter_id=staff.id, title=ROLE, visibility="public", is_active=True,
                              description="A synthetic browser test for voluntary skill evidence sharing.",
                              approval_status=ApprovalStatus.approved)
                    job.required_skills = ["Python variables"]
                    session.add(job)
                    session.flush()
                    session.add(Application(job_id=job.id, student_id=profile.id))
            finally:
                db.dispose()
            yield base
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=8)


def _sign_in(page, base, role):
    def local_only(route):
        if not route.request.url.startswith(base + "/"):
            route.abort()
        else:
            route.fallback()
    page.route("**/*", local_only)
    page.goto(f"{base}/sign-in?role={role}", wait_until="domcontentloaded")
    form = page.locator("#role-login-form")
    form.locator("[name=email]").fill(f"rolefit-{role}@example.com")
    form.locator("[name=password]").fill(PASSWORD)
    form.locator("[type=submit]").click()
    skip = page.get_by_role("button", name="Skip for now")
    expect(skip.or_(page.locator("#app-shell:visible"))).to_be_visible(timeout=15000)
    if skip.is_visible():
        skip.click()
    expect(page.locator("#app-shell")).to_be_visible(timeout=15000)


def _open(page, view):
    nav = page.locator(f'#app-nav [data-view="{view}"]')
    expect(nav).to_be_attached(timeout=15000)
    if page.evaluate("matchMedia('(max-width: 760px)').matches"):
        launcher = page.locator('button.sidebar-trigger[data-action="toggle-sidebar"]')
        if launcher.is_visible():
            launcher.click()
    nav.click()


def test_real_browser_rolefit_consent_run_shortlist_and_withdrawal(rolefit_server):
    with sync_playwright() as playwright:
        binary = os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
        browser = playwright.chromium.launch(headless=True, **({"executable_path": binary} if binary else {}))
        try:
            recruiter = browser.new_page(viewport={"width": 1280, "height": 850})
            delayed_status = []
            recruiter.route("**/recruiters/rolefit/status", lambda route: delayed_status.append(route))
            with recruiter.expect_request("**/recruiters/rolefit/status", timeout=15000):
                _sign_in(recruiter, rolefit_server, "recruiter")
            expect(recruiter.locator('#app-nav [data-view="jobs"]')).to_be_visible()
            expect(recruiter.locator('#app-nav [data-view="rolefit"]')).to_have_count(0)
            assert len(delayed_status) == 1
            delayed_status.pop().continue_()
            _open(recruiter, "rolefit")
            recruiter.get_by_role("button", name="Confirm criteria").click()
            expect(recruiter.get_by_text("Criteria confirmed.", exact=False)).to_be_visible()
            run = recruiter.get_by_role("button", name="Review matching candidates")
            run.click()
            expect(recruiter.get_by_text("No eligible candidates are currently sharing", exact=False)).to_be_visible()

            student = browser.new_page(viewport={"width": 390, "height": 844})
            _sign_in(student, rolefit_server, "student")
            _open(student, "rolefit-sharing")
            student.get_by_label("Role and company").select_option(label=f"{ROLE} · Synthetic Employer")
            checkbox = student.get_by_role("checkbox", name="I choose to share", exact=False)
            grant = student.get_by_role("button", name="Share evidence for this role")
            expect(grant).to_be_disabled()
            checkbox.check()
            grant.click()
            stop = student.get_by_role("button", name=f"Stop sharing for {ROLE} at Synthetic Employer")
            expect(stop).to_be_visible()
            student.set_viewport_size({"width": 320, "height": 800})
            assert student.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")

            run.click()
            expect(recruiter.get_by_role("heading", name="Synthetic Student")).to_be_visible()
            recruiter.get_by_text("Why this result?").click()
            expect(recruiter.get_by_text("Python variables: Self-reported", exact=False)).to_be_visible()
            shortlist = recruiter.get_by_role("button", name="Add to shortlist")
            shortlist.click()
            expect(recruiter.get_by_role("button", name="Remove from shortlist")).to_be_visible()
            stop.click()
            expect(stop).to_have_count(0)
            run.click()
            expect(recruiter.get_by_text("No eligible candidates are currently sharing", exact=False)).to_be_visible()
            expect(recruiter.get_by_role("heading", name="Synthetic Student")).to_have_count(0)
        finally:
            browser.close()


def test_real_http_rolefit_auth_and_role_round_trip(rolefit_server):
    with httpx.Client(base_url=rolefit_server, timeout=15, trust_env=False) as api:
        assert api.get("/recruiters/rolefit/status").status_code == 401
        identities = {}
        for actor in ("recruiter", "student"):
            login = api.post("/auth/login-role", json={
                "role": actor, "email": f"rolefit-{actor}@example.com", "password": PASSWORD,
            })
            assert login.status_code == 200, login.text
            identities[actor] = {"Authorization": "Bearer " + login.json()["access_token"]}
        owner, student = identities["recruiter"], identities["student"]
        assert api.get("/recruiters/rolefit/jobs", headers=student).status_code == 403
        jobs = api.get("/recruiters/rolefit/jobs", headers=owner).json()
        assert len(jobs) == 1 and jobs[0]["title"] == ROLE
        job_path = "/recruiters/rolefit/jobs/" + jobs[0]["id"]
        plan = api.get(job_path + "/suggested-blueprint", headers=owner)
        assert plan.status_code == 200, plan.text
        blueprint = api.post(job_path + "/blueprints", headers=owner, json={
            "request_id": str(uuid4()), "criteria": [
                {k: item[k] for k in ("label", "importance", "weight")} for item in plan.json()["criteria"]
            ],
        })
        assert blueprint.status_code == 201, blueprint.text
        version = blueprint.json()["id"]
        share = f"/students/rolefit/revisions/{version}/sharing"
        notice = api.get(share, headers=student)
        assert notice.status_code == 200 and notice.json()["sharing"] is False
        consent = api.put(share, headers=student, json={
            "policy_version": notice.json()["policy_version"], "confirmation": True,
        })
        assert consent.status_code == 200 and consent.json()["sharing"] is True
        run = api.post(job_path + "/runs", headers=owner, json={
            "request_id": str(uuid4()), "role_revision_id": version,
        })
        assert run.status_code == 201, run.text
        match = run.json()["candidates"]
        assert [entry["full_name"] for entry in match] == ["Synthetic Student"]
        run_path = "/recruiters/rolefit/runs/" + run.json()["id"]
        shortlist = api.put(run_path + f"/candidates/{match[0]['student_id']}/shortlist",
                            headers=owner, json={"shortlisted": True})
        assert shortlist.status_code == 200 and shortlist.json()["shortlisted"] is True
        assert api.delete(share, headers=student).status_code == 200
        old = api.get(run_path, headers=owner)
        assert old.status_code == 200 and old.json()["candidates"] == []
